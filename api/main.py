import os
import json
import uuid
import time
import asyncio
import uvicorn
import jwt
from datetime import datetime
from typing import Dict, Optional, List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, Depends, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from backend.workflow import get_workflow
from backend.state import State
from backend.sqlite_db import SQLiteDB
from backend.unified_sqlite_checkpointer import create_unified_checkpointer
from passlib.hash import bcrypt

app = FastAPI(title="Nyxo Backend API", version="1.0.0")
api_router = APIRouter()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Use permissive CORS for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the unified checkpointer once at application startup
print("Initializing unified SQLite checkpointer...")
_unified_checkpointer = create_unified_checkpointer()
_sync_checkpointer = _unified_checkpointer.get_checkpointer()  # Use synchronous checkpointer
print(f"✓ Synchronous checkpointer initialized and ready for use")

# Initialize database connection pool at application startup
print("Initializing database connection pool...")
from backend.connection_pool import initialize_connection_pool_at_startup
initialize_connection_pool_at_startup()
print("✓ Database connection pool initialized and ready for use")

# Initialize agent pool at application startup
print("Initializing agent pool...")
from backend.agent_pool import initialize_agent_pool_at_startup
initialize_agent_pool_at_startup()
print("✓ Agent pool initialized and ready for use")

JWT_SECRET = os.environ.get('JWT_SECRET', 'dev_secret_key')
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_SECONDS = 3600  # 1 hour

# Pydantic models for request/response
class ChatMessage(BaseModel):
    message: str
    thread_id: Optional[str] = None
    user_id: Optional[str] = None

class ClarificationRequest(BaseModel):
    clarification: str
    thread_id: str
    user_id: Optional[str] = None

class UserSignup(BaseModel):
    email: str
    username: str
    password: str
    schema: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str

class ChatHistoryResponse(BaseModel):
    history: List[Dict]

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
    
    async def send_message(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                # Log the error for debugging
                print(f"WebSocket send error for {client_id}: {e}")
                # Connection is probably closed, remove it
                self.disconnect(client_id)

manager = ConnectionManager()

def convert_nodes_to_user_message(node_names):
    """Convert workflow node names to user-friendly progress messages."""
    if not node_names:
        return None
    
    # Map node names to user-friendly messages
    node_mappings = {
        'choose_category': 'Nyxo is analyzing your question...',
        'choose_role_to_answer_query': 'Nyxo is preparing to answer...',
        'choose_query_type': 'Nyxo found the best approach',
        'database_node': 'Nyxo is searching the database...',  # Provide a default message for database operations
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


@api_router.get('/health', response_model=HealthResponse)
async def health():
    """Health check endpoint for network connectivity testing"""
    return HealthResponse(
        status='healthy',
        timestamp=datetime.utcnow().isoformat(),
        version='1.0.0'
    )


@api_router.get('/chat/history', response_model=ChatHistoryResponse)
async def get_chat_history(
    user_id: Optional[str] = Query(None),
    thread_id: Optional[str] = Query(None),
    limit: int = Query(10)
):
    if not (user_id or thread_id):
        raise HTTPException(status_code=400, detail="Either user_id or thread_id is required")
    
    db = SQLiteDB()
    try:
        db.connect()
        history = db.get_chat_history(user_id=user_id, thread_id=thread_id, limit=limit)
        return ChatHistoryResponse(history=history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.websocket("/ws/chat/{client_id}")
async def websocket_chat(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    print(f"WebSocket connected: {client_id}")
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Process the message
            await handle_chat_message(client_id, message_data)
            
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        print(f"WebSocket disconnected: {client_id}")
    except Exception as e:
        print(f"WebSocket error for {client_id}: {str(e)}")
        await manager.send_message(client_id, {"error": str(e)})
        manager.disconnect(client_id)


async def handle_chat_message(client_id: str, data: dict):
    """Handle chat messages received via WebSocket"""
    try:
        # Check if this is a clarification request (has clarification field and thread_id)
        is_clarification = 'clarification' in data and 'thread_id' in data
        
        if is_clarification:
            # Validate clarification request
            if not data.get('clarification') or not data.get('thread_id'):
                await manager.send_message(client_id, {
                    "error": "Invalid clarification request. 'clarification' and 'thread_id' fields are required."
                })
                return
            user_message = data['clarification']
            thread_id = data['thread_id']
        else:
            # Validate regular message request
            if not data or 'message' not in data or not data['message']:
                await manager.send_message(client_id, {
                    "error": "Invalid request. 'message' field is required and cannot be empty."
                })
                return
            user_message = data['message']
            thread_id = data.get('thread_id', str(uuid.uuid4()))
        
        user_id = data.get('user_id')

        # Use the synchronous checkpointer
        workflow = get_workflow(_sync_checkpointer)
        print(f"Workflow initialized with synchronous checkpointer: {workflow}")

        thread_config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }
        
        # Set up database progress callback for this client
        from backend.database_progress_system import progress_manager
        
        # Store reference to the main event loop for cross-thread communication
        main_event_loop = asyncio.get_running_loop()
        
        def database_progress_callback(message: str):
            """Callback to send database progress messages to WebSocket client"""
            try:
                if main_event_loop and not main_event_loop.is_closed():
                    # Schedule coroutine in the main event loop from any thread
                    # Don't wait for the result to avoid blocking database operations
                    future = asyncio.run_coroutine_threadsafe(
                        manager.send_message(client_id, {"progress": message}),
                        main_event_loop
                    )
                    print(f"[DB Progress] ✅ Scheduled message: {message}")
                    
                    # Optional: Add a done callback to log success/failure without blocking
                    def log_result(fut):
                        try:
                            fut.result()  # This will raise an exception if the coroutine failed
                            print(f"[DB Progress] ✅ Message delivered: {message[:50]}...")
                        except Exception as e:
                            print(f"[DB Progress] ⚠️ Message delivery failed: {type(e).__name__}: {e}")
                    
                    future.add_done_callback(log_result)
                else:
                    print(f"[DB Progress] ❌ Main event loop not available: {message}")
            except Exception as e:
                print(f"[DB Progress] ❌ Error scheduling message: {type(e).__name__}: {e}")
                print(f"[DB Progress] Failed message: {message}")
        
        # Register the callback for this thread
        progress_manager.register_progress_callback(thread_id, database_progress_callback)
        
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
                
                await manager.send_message(client_id, {
                    "answer": final_answer,
                    "graph": graph,
                    "thread_id": thread_id,
                    "further_questions": further_questions,
                })
                
            except Exception as workflow_error:
                # Handle subsequent interrupts if needed
                if "interrupt" in str(workflow_error).lower():
                    current_state = workflow.get_state(config=thread_config)
                    interrupts = getattr(current_state, 'tasks', [])
                    for task in interrupts:
                        if hasattr(task, 'interrupts') and task.interrupts:
                            for interrupt_data in task.interrupts:
                                if isinstance(interrupt_data, dict) and interrupt_data.get('type') == 'human_clarification':
                                    await manager.send_message(client_id, {
                                        "clarification_needed": True,
                                        "question": interrupt_data.get('question', 'Please provide clarification'),
                                        "thread_id": thread_id,
                                        "interrupt_id": task.id if hasattr(task, 'id') else None
                                    })
                                    return
                    
                    # Fallback for other interrupt formats
                    await manager.send_message(client_id, {
                        "clarification_needed": True, 
                        "question": "Please provide additional information to help answer your question.",
                        "thread_id": thread_id
                    })
                else:
                    # Re-raise non-interrupt errors
                    raise workflow_error
                    
        else:
            # Handle normal message - start new workflow
            state = State({'query': user_message, 'thread_id': thread_id})
            print(f"State initialized: {state}")
            
            # Send immediate initial progress message
            await manager.send_message(client_id, {"progress": "Nyxo is starting to analyze your question..."})
            
            step_times = {}
            last_node_name = None
            database_progress_started = False
            database_progress_count = 0
            
            try:
                # Execute workflow in a separate thread to avoid blocking the event loop
                from contextlib import asynccontextmanager
                from concurrent.futures import ThreadPoolExecutor

                @asynccontextmanager
                async def run_in_thread(gen):
                    loop = asyncio.get_running_loop()
                    queue = asyncio.Queue()
                    
                    def producer():
                        try:
                            for item in gen:
                                loop.call_soon_threadsafe(queue.put_nowait, item)
                        except Exception as e:
                            print(f"Error in workflow producer thread: {e}")
                            loop.call_soon_threadsafe(queue.put_nowait, e)
                        finally:
                            loop.call_soon_threadsafe(queue.put_nowait, None)
                    
                    # Run the producer in a separate thread
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = loop.run_in_executor(executor, producer)
                        try:
                            yield queue
                        finally:
                            # Optional: cleanup if needed, e.g., future.cancel()
                            pass

                # Use the async context manager to stream from the workflow
                async with run_in_thread(workflow.stream({"query": state['query'], "thread_id": thread_id}, config=thread_config)) as queue:
                    while True:
                        chunk = await queue.get()
                        if chunk is None:
                            break
                        
                        if isinstance(chunk, Exception):
                            # Re-raise the exception from the thread in the main async context
                            raise chunk

                        print(f"Workflow chunk: {chunk}")

                        current_node_name = next((key for key in chunk if key != '__interrupt__'), None)

                        if current_node_name:
                            now = time.time()
                            if last_node_name and last_node_name != current_node_name and 'end' not in step_times.get(last_node_name, {}):
                                step_times[last_node_name]['end'] = now
                                elapsed = now - step_times[last_node_name]['start']
                                print(f"[{datetime.fromtimestamp(now).isoformat()}] Step '{last_node_name}' finished. Time taken: {elapsed:.2f} seconds.")

                            if current_node_name not in step_times:
                                step_times[current_node_name] = {'start': now}
                                print(f"[{datetime.fromtimestamp(now).isoformat()}] Step '{current_node_name}' started.")
                            
                            last_node_name = current_node_name
                        
                        # Check for interrupts first
                        if '__interrupt__' in chunk:
                            interrupt_info = chunk['__interrupt__']
                            if hasattr(interrupt_info, 'value') and isinstance(interrupt_info.value, dict):
                                interrupt_data = interrupt_info.value
                                if interrupt_data.get('type') == 'human_clarification':
                                    await manager.send_message(client_id, {
                                        "clarification_needed": True,
                                        "question": interrupt_data.get('question', 'Please provide clarification'),
                                        "thread_id": thread_id,
                                        "interrupt_id": getattr(interrupt_info, 'id', None)
                                    })
                                    return
                            elif isinstance(interrupt_info, tuple) and len(interrupt_info) > 0:
                                interrupt_obj = interrupt_info[0]
                                if hasattr(interrupt_obj, 'value') and isinstance(interrupt_obj.value, dict):
                                    interrupt_data = interrupt_obj.value
                                    if interrupt_data.get('type') == 'human_clarification':
                                        await manager.send_message(client_id, {
                                            "clarification_needed": True,
                                            "question": interrupt_data.get('question', 'Please provide clarification'),
                                            "thread_id": thread_id,
                                            "interrupt_id": getattr(interrupt_obj, 'id', None)
                                        })
                                        return
                        
                        # Database node progress is handled by the callback system
                        # No need for additional progress messages here
                        if current_node_name == 'database_node':
                            if not database_progress_started:
                                # Send an initial message that we're starting database work
                                initial_db_message = convert_nodes_to_user_message([current_node_name])
                                if initial_db_message:
                                    await manager.send_message(client_id, {"progress": initial_db_message})
                                database_progress_started = True
                            continue  # Subsequent database progress is handled by callbacks
                        
                        # Send progress messages for all other workflow nodes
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
                                    
                                    await manager.send_message(client_id, {"progress": progress_message})

                if last_node_name and 'end' not in step_times.get(last_node_name, {}):
                    now = time.time()
                    step_times[last_node_name]['end'] = now
                    elapsed = now - step_times[last_node_name]['start']
                    print(f"[{datetime.fromtimestamp(now).isoformat()}] Step '{last_node_name}' finished. Time taken: {elapsed:.2f} seconds.")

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
                
                await manager.send_message(client_id, {
                    "answer": final_answer,
                    "graph": graph,
                    "thread_id": thread_id,
                    "further_questions": further_questions,
                })
                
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
                                    await manager.send_message(client_id, {
                                        "clarification_needed": True,
                                        "question": interrupt_data.get('question', 'Please provide clarification'),
                                        "thread_id": thread_id,
                                        "interrupt_id": task.id if hasattr(task, 'id') else None
                                    })
                                    return
                    
                    # Fallback for other interrupt formats - don't save to database
                    await manager.send_message(client_id, {
                        "clarification_needed": True, 
                        "question": "Please provide additional information to help answer your question.",
                        "thread_id": thread_id
                    })
                else:
                    # Re-raise non-interrupt errors
                    raise workflow_error

    except TimeoutError:
        print("Chat request timed out")
        await manager.send_message(client_id, {"error": "Request timed out, try again later"})
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        await manager.send_message(client_id, {"error": str(e)})
    finally:
        # Cleanup database progress callback
        try:
            progress_manager.unregister_progress_callback(thread_id)
        except:
            pass  # Ignore cleanup errors


@api_router.delete('/chat/thread/{thread_id}')
async def delete_thread(thread_id: str):
    db = SQLiteDB()
    db.connect()
    try:
        db.delete_thread(thread_id)
        return JSONResponse(content={'detail': 'Thread deleted'}, status_code=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@api_router.post('/auth/signup')
async def signup(user_data: UserSignup):
    if not (user_data.email and user_data.username and user_data.password):
        raise HTTPException(status_code=400, detail='Email, username, and password are required.')
    
    db = SQLiteDB()
    db.connect()
    db.create_user_table()
    try:
        password_hash = bcrypt.hash(user_data.password)
        db.add_user(
            email=user_data.email, 
            username=user_data.username, 
            password_hash=password_hash, 
            schema=user_data.schema
        )
        return JSONResponse(content={'detail': 'User created successfully.'}, status_code=201)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.close()


@api_router.post('/auth/login')
async def login(user_data: UserLogin):
    if not (user_data.username and user_data.password):
        raise HTTPException(status_code=400, detail='Username and password are required.')
    
    db = SQLiteDB()
    db.connect()
    try:
        user_row = db.get_user_by_username(user_data.username)
        if not user_row:
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        if not bcrypt.verify(user_data.password, user_row['password_hash']):
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        payload = {
            'user_id': user_row['id'],
            'username': user_row['username'],
            'exp': datetime.utcnow().timestamp() + JWT_EXP_DELTA_SECONDS,
            'iss': 'nyxo_backend'
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        
        return JSONResponse(content={
            'detail': 'Login successful.', 
            'user_id': user_row['id'], 
            'token': token
        }, status_code=200)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# Legacy HTTP endpoint for backwards compatibility (optional)
@api_router.post('/chat')
async def chat_http(message_data: ChatMessage):
    """HTTP endpoint for chat - streams response as Server-Sent Events"""
    from fastapi.responses import StreamingResponse
    
    async def generate_response():
        # This would need to be adapted to work with async streaming
        # For now, we'll return a simple message directing users to WebSocket
        yield f"data: {json.dumps({'message': 'Please use WebSocket endpoint /ws/chat/{{client_id}} for real-time chat'})}\n\n"
    
    return StreamingResponse(generate_response(), media_type="text/plain")


app.include_router(api_router, prefix="/api")


if __name__ == '__main__':
        
    cert_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'cert_.pem')
    key_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'key_.pem')
    
    if os.path.exists(cert_path) and os.path.exists(key_path):
        # Run with SSL
        print("SSL certificates found. Starting server with HTTPS...")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001,
            ssl_keyfile=key_path,
            ssl_certfile=cert_path,
            reload=True
        )
    else:
        print("SSL certificates not found. Running without SSL...")
        print("Server will be available at http://localhost:5001")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001,
            reload=True
        )