import json
import uuid
import os
from datetime import datetime

from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from backend.workflow import get_workflow
from backend.state import State
from backend.sqlite_db import SQLiteDB
from backend.utils import with_timeout
from passlib.hash import bcrypt
import jwt

app = Flask(__name__)
# Use permissive CORS for development, allowing credentials
CORS(app)

JWT_SECRET = os.environ.get('JWT_SECRET', 'dev_secret_key')
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_SECONDS = 3600  # 1 hour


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
    if not data or 'message' not in data or not data['message']:
        return jsonify({"error": "Invalid request. 'message' field is required and cannot be empty."}), 400

    user_message = data['message']
    user_id = data.get('user_id')
    thread_id = data.get('thread_id', str(uuid.uuid4()))

    def generate():
        try:
            def execute_workflow():
                workflow = get_workflow()
                print(f"Workflow initialized: {workflow}")

                state = State({'query': user_message})
                print(f"State initialized: {state}")

                thread_config = {
                    "configurable": {
                        "thread_id": thread_id,
                    }
                }

                results = []
                # Stream intermediate results
                for chunk in workflow.stream({"query": state['query']}, config=thread_config):
                    print(chunk)
                    results.append({"progress": str(chunk)})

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
                
                results.append({
                    "answer": final_answer,
                    "graph": graph,
                    "thread_id": thread_id,
                    "further_questions": further_questions,
                })
                
                return results

            # Execute workflow with timeout
            results = with_timeout(execute_workflow)
            
            # Yield all results
            for result in results:
                yield json.dumps(result) + '\n'

        except TimeoutError:
            print("Chat request timed out")
            yield json.dumps({"error": "Request timed out, try again later"})
        except Exception as e:
            print(f"Error in chat endpoint: {str(e)}")
            yield json.dumps({"error": str(e)})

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