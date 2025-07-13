import json
import uuid
import os
from datetime import datetime

from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from backend.workflow import get_workflow
from backend.state import State
from backend.sqlite_db import SQLiteDB
from backend.unified_sqlite_checkpointer import create_unified_checkpointer
from passlib.hash import bcrypt
import jwt

app = Flask(__name__)
# Use permissive CORS for development, allowing credentials
CORS(app)

# Initialize the unified checkpointer once at application startup
print("Initializing unified SQLite checkpointer...")
_unified_checkpointer = create_unified_checkpointer()
_sync_checkpointer = _unified_checkpointer.get_checkpointer()  # Use synchronous checkpointer
print(f"✓ Synchronous checkpointer initialized and ready for use")

JWT_SECRET = os.environ.get('JWT_SECRET', 'dev_secret_key')
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_SECONDS = 3600  # 1 hour


def convert_nodes_to_user_message(node_names):
    """Convert workflow node names to user-friendly progress messages."""
    if not node_names:
        return None
    
    # Map node names to user-friendly messages
    node_mappings = {
        'choose_category': 'Nyxo is analyzing your question...',
        'choose_role_to_answer_query': 'Nyxo is preparing to answer...',
        'choose_query_type': 'Nyxo found the best approach',
        'database_node': 'Nyxo is analyzing your database query...',
        'create_grpah_node': 'Nyxo is creating visualizations...',
        'create_graph_node': 'Nyxo is creating visualizations...',
        'final_answer_node_data_base': 'Nyxo is formulating the final answer...',
        'final_answer_node': 'Nyxo is formulating the final answer...',
        'validate_output_of_query': 'Nyxo is validating the results...',
        'further_questions_node': 'Nyxo is generating follow-up questions...',
        'create_planned_answer_node': 'Nyxo is analyzing and planning response...',
        'general_query_answer': 'Nyxo is researching your question...',
        'create_analysis_plan': 'Nyxo is creating analysis plan...',
        'parallel_step_executor': 'Nyxo is executing analysis steps...',
        'consolidate_analysis': 'Nyxo is consolidating analysis results...',
        'final_analysis_answer': 'Nyxo is preparing comprehensive analysis...',
        'explorer_node': 'Nyxo is exploring information...',
        'synthesizer_node': 'Nyxo is synthesizing findings...',
        'create_sections_node': 'Nyxo is creating report sections...'
    }
    
    # Get the first node name and return corresponding message
    primary_node = node_names[0] if node_names else None
    return node_mappings.get(primary_node, 'Nyxo is processing your request...')


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint for network connectivity testing"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    }), 200


@app.route('/chat/history', methods=['GET'])
def get_chat_history():
    user_id = request.args.get('user_id')
    thread_id = request.args.get('thread_id')
    limit = request.args.get('limit', default=10, type=int)
    
    if not (user_id or thread_id):
        return jsonify({"error": "Either user_id or thread_id is required"}), 400
    
    db = SQLiteDB()
    db.connect()
    try:
        history = db.get_chat_history(user_id=user_id, thread_id=thread_id, limit=limit)
        response = jsonify({"history": history})
        return response
    except Exception as e:
        error_response = jsonify({"error": str(e)})
        return error_response, 500
    finally:
        db.close()

@app.route('/chat', methods=['POST','OPTIONS'])
def chat():
    if request.method == 'OPTIONS':
        return '', 200

    print('Headers:', dict(request.headers))
    print('Raw data:', request.data)
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print('JSON decode error:', e)
        return jsonify({"error": "Malformed JSON."}), 400
    print('Parsed JSON:', data)
    
    # Check if this is a clarification request (has clarification field and thread_id)
    is_clarification = 'clarification' in data and 'thread_id' in data
    
    if is_clarification:
        # Validate clarification request
        if not data.get('clarification') or not data.get('thread_id'):
            return jsonify({"error": "Invalid clarification request. 'clarification' and 'thread_id' fields are required."}), 400
        user_message = data['clarification']
        thread_id = data['thread_id']
    else:
        # Validate regular message request
        if not data or 'message' not in data or not data['message']:
            return jsonify({"error": "Invalid request. 'message' field is required and cannot be empty."}), 400
        user_message = data['message']
        thread_id = data.get('thread_id', str(uuid.uuid4()))
    
    user_id = data.get('user_id')

    def generate():
        try:
            # Use the synchronous checkpointer
            workflow = get_workflow(_sync_checkpointer)
            print(f"Workflow initialized with synchronous checkpointer: {workflow}")

            thread_config = {
                "configurable": {
                    "thread_id": thread_id,
                }
            }
            
            if is_clarification:
                # Handle clarification response - resume workflow
                try:
                    # Resume the workflow using Command pattern
                    from langgraph.types import Command
                    
                    # Use invoke with Command(resume=...) instead of async
                    resume_result = workflow.invoke(
                        Command(resume={"type": "accept", "clarification": user_message}),
                        config=thread_config
                    )
                    
                    # Get the final state after resume
                    final_state = workflow.get_state(config=thread_config)
                    final_answer = final_state.values.get('answer', '')
                    graph = final_state.values.get('graph', None)
                    further_questions = final_state.values.get('further_questions', None)
                    
                    # Save the clarification and response to database
                    db = SQLiteDB()
                    db.connect()
                    
                    # Get the original question from the workflow state
                    original_question = final_state.values.get('query', 'Unknown question')
                    
                    # Save only the original question (clarification details are for LLM processing only)
                    db.save_chat_message(
                        message=original_question,
                        response=final_answer,
                        thread_id=thread_id,
                        user_id=user_id
                    )
                    db.close()
                    
                    yield json.dumps({
                        "answer": final_answer,
                        "graph": graph,
                        "thread_id": thread_id,
                        "further_questions": further_questions,
                    }) + '\n'
                    
                except Exception as workflow_error:
                    # Handle subsequent interrupts if needed
                    if "interrupt" in str(workflow_error).lower():
                        current_state = workflow.get_state(config=thread_config)
                        interrupts = getattr(current_state, 'tasks', [])
                        for task in interrupts:
                            if hasattr(task, 'interrupts') and task.interrupts:
                                for interrupt_data in task.interrupts:
                                    if isinstance(interrupt_data, dict) and interrupt_data.get('type') == 'human_clarification':
                                        yield json.dumps({
                                            "clarification_needed": True,
                                            "question": interrupt_data.get('question', 'Please provide clarification'),
                                            "thread_id": thread_id,
                                            "interrupt_id": task.id if hasattr(task, 'id') else None
                                        }) + '\n'
                                        return
                        
                        # Fallback for other interrupt formats
                        yield json.dumps({
                            "clarification_needed": True, 
                            "question": "Please provide additional information to help answer your question.",
                            "thread_id": thread_id
                        }) + '\n'
                    else:
                        # Re-raise non-interrupt errors
                        raise workflow_error
                        
            else:
                # Handle normal message - start new workflow
                state = State({'query': user_message})
                print(f"State initialized: {state}")
                
                # Send immediate initial progress message
                yield json.dumps({"progress": "Nyxo is starting to analyze your question..."}) + '\n'
                
                try:
                    # Execute workflow and stream progress using synchronous stream
                    for chunk in workflow.stream({"query": state['query']}, config=thread_config):
                        print(f"Workflow chunk: {chunk}")
                        
                        # Check for interrupts first
                        if '__interrupt__' in chunk:
                            interrupt_info = chunk['__interrupt__']
                            if hasattr(interrupt_info, 'value') and isinstance(interrupt_info.value, dict):
                                interrupt_data = interrupt_info.value
                                if interrupt_data.get('type') == 'human_clarification':
                                    yield json.dumps({
                                        "clarification_needed": True,
                                        "question": interrupt_data.get('question', 'Please provide clarification'),
                                        "thread_id": thread_id,
                                        "interrupt_id": getattr(interrupt_info, 'id', None)
                                    }) + '\n'
                                    return
                            elif isinstance(interrupt_info, tuple) and len(interrupt_info) > 0:
                                interrupt_obj = interrupt_info[0]
                                if hasattr(interrupt_obj, 'value') and isinstance(interrupt_obj.value, dict):
                                    interrupt_data = interrupt_obj.value
                                    if interrupt_data.get('type') == 'human_clarification':
                                        yield json.dumps({
                                            "clarification_needed": True,
                                            "question": interrupt_data.get('question', 'Please provide clarification'),
                                            "thread_id": thread_id,
                                            "interrupt_id": getattr(interrupt_obj, 'id', None)
                                        }) + '\n'
                                        return
                        
                        # Send progress messages for workflow nodes
                        if chunk:
                            node_names = list(chunk.keys())
                            if node_names and '__interrupt__' not in chunk:
                                progress_message = convert_nodes_to_user_message(node_names)
                                if progress_message:
                                    # Add specific context for certain node types
                                    if 'choose_query_type' in node_names and chunk.get('choose_query_type', {}).get('query_type') == 'DATABASE':
                                        progress_message += " Looking in database to get more information..."
                                    elif 'choose_query_type' in node_names and chunk.get('choose_query_type', {}).get('query_type') == 'ANALYSIS':
                                        progress_message += " Going for a deeper analysis to get answer..."
                                    
                                    yield json.dumps({"progress": progress_message}) + '\n'
                    
                    # Get final answer and save to database
                    final_state = workflow.get_state(config=thread_config)
                    final_answer = final_state.values.get('answer', '')
                    graph = final_state.values.get('graph', None)
                    further_questions = final_state.values.get('further_questions', None)
                    
                    # Save the chat message to SQLite database
                    db = SQLiteDB()
                    db.connect()
                    db.save_chat_message(
                        message=user_message,
                        response=final_answer,
                        thread_id=thread_id,
                        user_id=user_id
                    )
                    db.close()
                    
                    yield json.dumps({
                        "answer": final_answer,
                        "graph": graph,
                        "thread_id": thread_id,
                        "further_questions": further_questions,
                    }) + '\n'
                    
                except Exception as workflow_error:
                    # Check if this is an interrupt (human clarification needed)
                    if "interrupt" in str(workflow_error).lower():
                        # Get the current state to extract interrupt info
                        current_state = workflow.get_state(config=thread_config)
                        
                        # Check if we have an interrupt with clarification request
                        interrupts = getattr(current_state, 'tasks', [])
                        for task in interrupts:
                            if hasattr(task, 'interrupts') and task.interrupts:
                                for interrupt_data in task.interrupts:
                                    if isinstance(interrupt_data, dict) and interrupt_data.get('type') == 'human_clarification':
                                        # Don't save to database - just return clarification request
                                        yield json.dumps({
                                            "clarification_needed": True,
                                            "question": interrupt_data.get('question', 'Please provide clarification'),
                                            "thread_id": thread_id,
                                            "interrupt_id": task.id if hasattr(task, 'id') else None
                                        }) + '\n'
                                        return
                        
                        # Fallback for other interrupt formats - don't save to database
                        yield json.dumps({
                            "clarification_needed": True, 
                            "question": "Please provide additional information to help answer your question.",
                            "thread_id": thread_id
                        }) + '\n'
                    else:
                        # Re-raise non-interrupt errors
                        raise workflow_error

        except TimeoutError:
            print("Chat request timed out")
            yield json.dumps({"error": "Request timed out, try again later"}) + '\n'
        except Exception as e:
            print(f"Error in chat endpoint: {str(e)}")
            yield json.dumps({"error": str(e)}) + '\n'

    response = Response(
        stream_with_context(generate()),
        mimetype='application/json'
    )
    return response

@app.route('/chat/thread/<thread_id>', methods=['DELETE'])
def delete_thread(thread_id):
    db = SQLiteDB()
    db.connect()
    try:
        db.delete_thread(thread_id)
        return jsonify({'detail': 'Thread deleted'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/auth/signup', methods=['POST'])
def signup():
    data = request.get_json(force=True)
    email = data.get('email')
    username = data.get('username')
    password = data.get('password')
    schema = data.get('schema')
    if not (email and username and password):
        return jsonify({'error': 'Email, username, and password are required.'}), 400
    db = SQLiteDB()
    db.connect()
    db.create_user_table()
    try:
        password_hash = bcrypt.hash(password)
        db.add_user(email=email, username=username, password_hash=password_hash, schema=schema)
        return jsonify({'detail': 'User created successfully.'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    finally:
        db.close()

@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json(force=True)
    username = data.get('username')
    password = data.get('password')
    if not (username and password):
        return jsonify({'error': 'Username and password are required.'}), 400
    db = SQLiteDB()
    db.connect()
    try:
        user_row = db.get_user_by_username(username)
        if not user_row:
            return jsonify({'error': 'Invalid username or password.'}), 401
        if not bcrypt.verify(password, user_row['password_hash']):
            return jsonify({'error': 'Invalid username or password.'}), 401
        payload = {
            'user_id': user_row['id'],
            'username': user_row['username'],
            'exp': datetime.utcnow().timestamp() + JWT_EXP_DELTA_SECONDS,
            'iss': 'nyxo_backend'
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return jsonify({'detail': 'Login successful.', 'user_id': user_row['id'], 'token': token}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.cli.command('init-users-table')
def init_users_table():
    """Create the users table in the database."""
    db = SQLiteDB()
    db.connect()
    db.create_user_table()
    db.close()
    print('Users table created.')

if __name__ == '__main__':
    cert_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'cert.pem')
    key_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'key.pem')
    if not (os.path.exists(cert_path) and os.path.exists(key_path)):
        print("SSL certificates not found. Generating self-signed certificates...")
        os.system('cd "$(dirname "$0")" && ./generate_dev_ssl.sh')
    ssl_context = (cert_path, key_path)
    app.run(debug=True, host='0.0.0.0', port=5001)

# For Flask CLI to discover the app
app.cli.load_app = lambda: app