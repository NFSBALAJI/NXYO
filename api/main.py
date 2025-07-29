"""
main.py - Nyxo Backend API main entrypoint

- Organizes FastAPI app, routers, and endpoints
- Handles WebSocket chat, authentication, user management, and chat history
- Integrates workflow engine and database
"""

import os
import json
import uuid
import time
import asyncio
from datetime import datetime
from typing import Dict, Optional, List

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, Depends, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from passlib.hash import bcrypt

from backend.workflow import get_workflow
from backend.state import State
from backend.sqlite_db import SQLiteDB
from backend.unified_sqlite_checkpointer import create_unified_checkpointer
from backend.auth import create_access_token, get_current_user, get_admin_user, decode_websocket_token
from backend.config import JWT_EXP_DELTA_SECONDS, LOGGING_CONFIG
from backend.logging_config import NyxoLogger, get_component_logger
from backend.logger_utils import log_websocket_event

# --- Logging Setup ---
NyxoLogger.configure(**LOGGING_CONFIG)
logger = get_component_logger("main_api")
logger.info("Starting Nyxo Backend API application")

# --- FastAPI App and Routers ---
app = FastAPI(title="Nyxo Backend API", version="1.0.0")
protected_router = APIRouter(dependencies=[Depends(get_current_user)])
admin_router = APIRouter(dependencies=[Depends(get_admin_user)])
public_router = APIRouter()

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Checkpointer Initialization ---
try:
    _unified_checkpointer = create_unified_checkpointer()
    _sync_checkpointer = _unified_checkpointer.get_checkpointer()
    logger.info("Synchronous checkpointer initialized and ready for use")
except Exception as e:
    logger.error(f"Failed to initialize checkpointer: {e}")
    raise

# --- Import refactored modules ---
from api.models import (
    ChatMessage, ClarificationRequest, UserSignup, UserLogin, HealthResponse, ChatHistoryResponse,
    TokenResponse, UserCreateRequest, UserCreateResponse, ChangePasswordRequest
)
from api.websocket_manager import ConnectionManager
from api.utils import convert_nodes_to_user_message, send_email

# --- Connection Manager ---
manager = ConnectionManager()

# --- Health Endpoint ---
@public_router.get('/health', response_model=HealthResponse)
async def health():
    """Health check endpoint for network connectivity testing"""
    logger.debug("Health check endpoint accessed")
    return HealthResponse(
        status='healthy',
        timestamp=datetime.utcnow().isoformat(),
        version='1.0.0'
    )

# --- Chat History Endpoint ---
@protected_router.get('/chat/history', response_model=ChatHistoryResponse)
async def get_chat_history(
    user_id: Optional[str] = Query(None),
    thread_id: Optional[str] = Query(None),
    limit: int = Query(10)
):
    logger.info(f"Chat history requested - user_id: {user_id}, thread_id: {thread_id}, limit: {limit}")
    if not (user_id or thread_id):
        logger.warning("Chat history request missing required parameters")
        raise HTTPException(status_code=400, detail="Either user_id or thread_id is required")
    db = SQLiteDB()
    try:
        db.connect()
        history = db.get_chat_history(user_id=user_id, thread_id=thread_id, limit=limit)
        logger.info(f"Retrieved {len(history)} chat history entries")
        return ChatHistoryResponse(history=history)
    except Exception as e:
        logger.error(f"Failed to retrieve chat history: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

# --- WebSocket Chat Handler ---
@app.websocket("/ws/chat/{client_id}")
async def websocket_chat(websocket: WebSocket, client_id: str, token: str = Query(...)):
    """WebSocket endpoint for real-time chat"""
    try:
        payload = decode_websocket_token(token)
        user_id = payload.get('user_id')
        from backend.user_pool_utils import UserPoolUtils
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            logger.warning(f"WebSocket authentication failed - invalid user_id: {user_id}")
            await websocket.close(code=4401, reason="Invalid user")
            return
        logger.info(f"WebSocket user {user_info['username']} authenticated with schema {user_info['schema']}")
    except Exception as e:
        logger.error(f"WebSocket authentication failed for client {client_id}: {e}")
        await websocket.close(code=4401, reason="Authentication failed")
        return
    await manager.connect(websocket, client_id)
    logger.info(f"WebSocket connected: {client_id} (authenticated as user {user_id} - {user_info['username']})")
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            logger.debug(f"Received WebSocket message from {client_id}: {message_data.get('message', 'clarification')[:100]}...")
            message_data['user_id'] = user_id
            await handle_chat_message(client_id, message_data)
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"WebSocket disconnected: {client_id}")
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {str(e)}")
        await manager.send_message(client_id, {"error": str(e)})
        manager.disconnect(client_id)

async def handle_chat_message(client_id: str, data: dict):
    """Handle chat messages received via WebSocket"""
    try:
        # Check if this is a clarification request (has clarification field and thread_id)
        is_clarification = 'clarification' in data and 'thread_id' in data
        
        if is_clarification:
            logger.info(f"Processing clarification request for client {client_id}, thread {data.get('thread_id')}")
            # Validate clarification request
            if not data.get('clarification') or not data.get('thread_id'):
                logger.warning(f"Invalid clarification request from client {client_id}")
                await manager.send_message(client_id, {
                    "error": "Invalid clarification request. 'clarification' and 'thread_id' fields are required."
                })
                return
            user_message = data['clarification']
            thread_id = data['thread_id']
        else:
            logger.info(f"Processing new chat message for client {client_id}")
            # Validate regular message request
            if not data or 'message' not in data or not data['message']:
                logger.warning(f"Invalid message request from client {client_id}")
                await manager.send_message(client_id, {
                    "error": "Invalid request. 'message' field is required and cannot be empty."
                })
                return
            user_message = data['message']
            thread_id = data.get('thread_id', str(uuid.uuid4()))
            logger.debug(f"New thread created: {thread_id}")
        
        user_id = data.get('user_id')

        # Use the synchronous checkpointer
        workflow = get_workflow(_sync_checkpointer)
        logger.debug(f"Workflow initialized with synchronous checkpointer for thread {thread_id}")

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
                    logger.debug(f"Database progress message scheduled: {message}")
                    
                    # Optional: Add a done callback to log success/failure without blocking
                    def log_result(fut):
                        try:
                            fut.result()  # This will raise an exception if the coroutine failed
                            logger.debug(f"Database progress message delivered: {message[:50]}...")
                        except Exception as e:
                            logger.error(f"Database progress message delivery failed: {type(e).__name__}: {e}")
                    
                    future.add_done_callback(log_result)
                else:
                    logger.error(f"Main event loop not available for progress message: {message}")
            except Exception as e:
                logger.error(f"Error scheduling database progress message: {type(e).__name__}: {e}")
                logger.error(f"Failed message: {message}")
        
        # Register the callback for this thread
        progress_manager.register_progress_callback(thread_id, database_progress_callback)
        
        if is_clarification:
            logger.info(f"Handling clarification response for thread {thread_id}")
            # Handle clarification response - resume workflow
            try:
                # Resume the workflow using Command pattern
                from langgraph.types import Command
                
                logger.debug(f"Resuming workflow with clarification for thread {thread_id}")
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
                
                logger.info(f"Workflow resumed successfully for thread {thread_id}")
                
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
                logger.debug(f"Chat message saved to database for thread {thread_id}")
                
                response = {
                    "answer": final_answer,
                    "thread_id": thread_id,
                    "further_questions": further_questions,
                }
                if graph is not None:
                    response["graph"] = graph

                await manager.send_message(client_id, response)
                
            except Exception as workflow_error:
                # Handle subsequent interrupts if needed
                if "interrupt" in str(workflow_error).lower():
                    logger.info(f"Workflow requires additional clarification for thread {thread_id}")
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
                    logger.error(f"Workflow error during clarification handling: {workflow_error}")
                    raise workflow_error
                    
        else:
            # Handle normal message - start new workflow
            logger.info(f"Starting new workflow for thread {thread_id}")
            state = State({
                'query': user_message, 
                'thread_id': thread_id, 
                'user_id': user_id  # Add user_id for user-specific pool access
            })
            logger.debug(f"State initialized: {state}")
            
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
                            logger.error(f"Error in workflow producer thread: {e}")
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

                logger.debug(f"Starting workflow stream for thread {thread_id}")
                # Use the async context manager to stream from the workflow
                async with run_in_thread(workflow.stream({"query": state['query'], "thread_id": thread_id, "user_id": user_id}, config=thread_config)) as queue:
                    while True:
                        chunk = await queue.get()
                        if chunk is None:
                            break
                        
                        if isinstance(chunk, Exception):
                            # Re-raise the exception from the thread in the main async context
                            logger.error(f"Workflow exception in thread: {chunk}")
                            raise chunk

                        logger.debug(f"Workflow chunk received: {list(chunk.keys()) if chunk else 'empty'}")

                        current_node_name = next((key for key in chunk if key != '__interrupt__'), None)

                        if current_node_name:
                            now = time.time()
                            if last_node_name and last_node_name != current_node_name and 'end' not in step_times.get(last_node_name, {}):
                                step_times[last_node_name]['end'] = now
                                elapsed = now - step_times[last_node_name]['start']
                                logger.info(f"Workflow step '{last_node_name}' completed in {elapsed:.2f} seconds")

                            if current_node_name not in step_times:
                                step_times[current_node_name] = {'start': now}
                                logger.info(f"Workflow step '{current_node_name}' started")
                            
                            last_node_name = current_node_name
                        
                        # Check for interrupts first
                        if '__interrupt__' in chunk:
                            logger.info(f"Workflow interrupt detected for thread {thread_id}")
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
                                logger.debug(f"Database node processing started for thread {thread_id}")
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
                    logger.info(f"Final workflow step '{last_node_name}' completed in {elapsed:.2f} seconds")

                # Get final answer and save to database
                final_state = workflow.get_state(config=thread_config)
                final_answer = final_state.values.get('answer', '')
                graph = final_state.values.get('graph', None)
                further_questions = final_state.values.get('further_questions', None)
                
                logger.info(f"Workflow completed successfully for thread {thread_id}")
                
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
                logger.debug(f"Chat message saved to database for thread {thread_id}")
                
                response = {
                    "answer": final_answer,
                    "thread_id": thread_id,
                    "further_questions": further_questions,
                }
                if graph is not None:
                    response["graph"] = graph

                await manager.send_message(client_id, response)
                
            except Exception as workflow_error:
                # Check if this is an interrupt (human clarification needed)
                if "interrupt" in str(workflow_error).lower():
                    logger.info(f"Workflow requires clarification for thread {thread_id}")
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
                    logger.error(f"Workflow error for thread {thread_id}: {workflow_error}")
                    raise workflow_error

    except TimeoutError:
        logger.error(f"Chat request timed out for client {client_id}")
        await manager.send_message(client_id, {"error": "Request timed out, try again later"})
    except Exception as e:
        logger.error(f"Error in chat endpoint for client {client_id}: {str(e)}")
        await manager.send_message(client_id, {"error": str(e)})
    finally:
        # Cleanup database progress callback
        try:
            progress_manager.unregister_progress_callback(thread_id)
            logger.debug(f"Progress callback unregistered for thread {thread_id}")
        except:
            pass  # Ignore cleanup errors


@protected_router.delete('/chat/thread/{thread_id}')
async def delete_thread(thread_id: str):
    logger.info(f"Delete thread request for thread_id: {thread_id}")
    db = SQLiteDB()
    db.connect()
    try:
        db.delete_thread(thread_id)
        logger.info(f"Thread {thread_id} deleted successfully")
        return JSONResponse(content={'detail': 'Thread deleted'}, status_code=200)
    except Exception as e:
        logger.error(f"Failed to delete thread {thread_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@public_router.post('/auth/login', response_model=TokenResponse)
async def login(user_data: UserLogin):
    logger.info(f"Login attempt for username: {user_data.username}")
    
    if not (user_data.username and user_data.password):
        logger.warning(f"Login attempt with missing credentials for username: {user_data.username}")
        raise HTTPException(status_code=400, detail='Username and password are required.')
    
    db = SQLiteDB()
    db.connect()
    try:
        user_row = db.get_user_by_username(user_data.username)
        if not user_row:
            logger.warning(f"Login attempt with non-existent username: {user_data.username}")
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        if not bcrypt.verify(user_data.password, user_row[3]):  # password_hash is the fourth column
            logger.warning(f"Login attempt with invalid password for username: {user_data.username}")
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        # Get user info from database for user pools initialization
        try:
            # Use column names for reliability
            user_schema = user_row["schema"] if "schema" in user_row.keys() else None
            user_role = user_row["role"] if "role" in user_row.keys() else "user"
            must_change_password = bool(user_row["must_change_password"]) if "must_change_password" in user_row.keys() else False
            user_id = str(user_row["id"])
            username = user_row["username"]
            email = user_row["email"] if "email" in user_row.keys() else None
        except Exception as e:
            logger.error(f"Error mapping user row to fields: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")
        
        logger.info(f"Successful login for user: {username} (ID: {user_id})")
        
        # Initialize user pools with database schema during login
        from backend.user_connection_pool import _user_connection_pool_manager
        from backend.user_agent_pool import _user_agent_pool_manager
        
        logger.debug(f"Initializing user pools for {username} (ID: {user_id})")
        
        # Pre-warm user pools for immediate use
        try:
            connection_pool = _user_connection_pool_manager.get_user_pool(user_id)
            agent_pool = _user_agent_pool_manager.get_user_pool(user_id)
            
            if connection_pool and agent_pool:
                logger.info(f"User pools initialized successfully for {username}")
            else:
                logger.warning(f"Failed to initialize pools for {username}")
        except Exception as pool_error:
            logger.error(f"Pool initialization error for {username}: {pool_error}")
            # Don't fail login if pool initialization fails
        
        # Create minimal JWT token (no schema - database is source of truth)
        token_data = {
            'user_id': user_id,
            'username': username,
            'role': user_role,  # Keep role for quick access control
            'email': email
        }
        token = create_access_token(token_data)
        
        logger.debug(f"JWT token created for user: {username}")
        
        # Return response with schema for frontend display but NOT in JWT token
        return TokenResponse(
            access_token=token,
            user_id=user_id,
            username=username,
            schema=user_schema,  # Return schema for frontend display/logging
            role=user_role,
            expires_in=JWT_EXP_DELTA_SECONDS,
            must_change_password=must_change_password
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error for username {user_data.username}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# Admin-only endpoint for creating users
@admin_router.post('/users', response_model=UserCreateResponse)
async def create_user(user_data: UserCreateRequest, current_user: dict = Depends(get_admin_user)):
    """Create a new user (admin only)"""
    import secrets
    import smtplib
    from email.mime.text import MIMEText
    from dotenv import load_dotenv

    logger.info(f"Admin user creation request for username: {user_data.username}")
    if not (user_data.email and user_data.username):
        logger.warning(f"User creation attempt with missing fields for username: {user_data.username}")
        raise HTTPException(status_code=400, detail='Email and username are required.')
    valid_schemas = ['Almazanlaw_AI', 'AI_DEMO']
    if user_data.schema and user_data.schema not in valid_schemas:
        logger.warning(f"User creation attempt with invalid schema: {user_data.schema}")
        raise HTTPException(status_code=400, detail=f'Schema must be one of: {", ".join(valid_schemas)}')
    valid_roles = ['admin', 'user']
    if user_data.role not in valid_roles:
        logger.warning(f"User creation attempt with invalid role: {user_data.role}")
        raise HTTPException(status_code=400, detail=f'Role must be one of: {", ".join(valid_roles)}')
    db = SQLiteDB()
    db.connect()
    try:
        # Generate a secure temporary password
        temp_password = secrets.token_urlsafe(10)
        password_hash = bcrypt.hash(temp_password)
        # Add user to database with must_change_password flag
        # Add must_change_password column if not present
        try:
            db.connection.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1")
        except Exception:
            pass  # Ignore if already exists
        db.add_user(user_data.email, user_data.username, password_hash, user_data.schema, user_data.role)

        db.connection.commit()
        user_row = db.get_user_by_username(user_data.username)
        logger.info(f"User created successfully: {user_data.username} (ID: {user_row[0]})")
        # Send email with temporary password
        try:
            html_body = f"""
            <!DOCTYPE html>
            <html>
              <head>
                <meta charset=\"UTF-8\">
                <title>Welcome to Nyxo!</title>
                <style>
                  body {{ font-family: Arial, sans-serif; background: #f7f7f7; margin: 0; padding: 0; }}
                  .container {{ background: #fff; max-width: 480px; margin: 40px auto; border-radius: 8px; box-shadow: 0 2px 8px #e0e0e0; padding: 32px; }}
                  .header {{ color: #2d3e50; font-size: 24px; font-weight: bold; margin-bottom: 16px; }}
                  .content {{ color: #444; font-size: 16px; margin-bottom: 24px; }}
                  .password-box {{ background: #f0f4f8; border: 1px solid #d1e3f8; border-radius: 6px; padding: 16px; font-size: 18px; font-weight: bold; color: #1a237e; margin-bottom: 24px; text-align: center; letter-spacing: 1px; }}
                  .footer {{ color: #888; font-size: 13px; text-align: center; margin-top: 32px; }}
                </style>
              </head>
              <body>
                <div class=\"container\">
                  <div class=\"header\">Welcome to Nyxo, {user_data.username}!</div>
                  <div class=\"content\">
                    Hi your username is : {user_data.username},<br><br>
                    Your temporary password is:
                  </div>
                  <div class=\"password-box\">{temp_password}</div>
                  <div class=\"content\">
                    Please use this password to log in.<br>
                    For your security, we recommend changing your password after your first login.
                  </div>
                  <div class=\"footer\">
                    This is an auto-generated email. Please do not reply.
                  </div>
                </div>
              </body>
            </html>
            """
            send_email(user_data.email, html_body, subject="Your Nyxo Temporary Password")
        except Exception as e:
            logger.error(f"Failed to send email to {user_data.email}: {e}")
            db.delete_user(user_row[0])  # Rollback user creation
            db.connection.commit()
            logger.warning(f"User creation rolled back due to email failure for {user_data.username}")
            raise HTTPException(status_code=500, detail=str(e))
        return UserCreateResponse(
            message="User created successfully",
            user_id=user_row[0],
            username=user_row[2],
            email=user_row[1],
            schema=user_row[5] if len(user_row) > 5 and user_row[5] else None,
            role=user_row[6] if len(user_row) > 6 and user_row[6] else 'user'
        )
    except Exception as e:
        if "already exists" in str(e):
            logger.warning(f"User creation failed - user already exists: {user_data.username}")
            raise HTTPException(status_code=409, detail="Email or username already exists")
        else:
            logger.error(f"User creation failed for {user_data.username}: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# Admin endpoint to get all users
@admin_router.get('/users')
async def get_users(current_user: dict = Depends(get_admin_user)):
    """Get all users (admin only)"""
    logger.info("Admin users list request")
    db = SQLiteDB()
    db.connect()
    try:
        # Get all users from database
        cursor = db.connection.cursor()
        cursor.execute("SELECT id, email, username, created_at, schema, role FROM users ORDER BY created_at DESC")
        users = cursor.fetchall()
        
        # Convert to list of user objects
        user_list = []
        for user_row in users:
            user_list.append({
                "id": str(user_row[0]),
                "email": user_row[1] if user_row[1] else None,
                "username": user_row[2],
                "created_at": user_row[3] if len(user_row) > 3 else None,
                "schema": user_row[4] if len(user_row) > 4 and user_row[4] else None,  # Admin can see schema
                "role": user_row[5] if len(user_row) > 5 and user_row[5] else 'user'
            })
        
        logger.info(f"Retrieved {len(user_list)} users for admin")
        return user_list
    except Exception as e:
        logger.error(f"Failed to retrieve users: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve users: {str(e)}")
    finally:
        db.close()


# Admin endpoint to delete a user
@admin_router.delete('/users/{user_id}')
async def delete_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    """Delete a user (admin only)"""
    logger.info(f"Admin user deletion request for user_id: {user_id}")
    db = SQLiteDB()
    db.connect()
    try:
        # Check if user exists
        cursor = db.connection.cursor()
        cursor.execute("SELECT id, username FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        
        if not user_row:
            logger.warning(f"User deletion attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Don't allow deleting yourself
        current_user_id = str(current_user[0])  # current_user is a sqlite3.Row, id is first column
        if user_id == current_user_id:
            logger.warning(f"Admin attempted to delete their own account: {user_id}")
            raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
        # Delete the user
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.connection.commit()
        
        logger.info(f"User '{user_row[1]}' (ID: {user_id}) deleted successfully by admin")
        
        return {
            "message": f"User '{user_row[1]}' deleted successfully",
            "deleted_user_id": user_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")
    finally:
        db.close()


# Password change endpoint for users
@public_router.post('/auth/change-password')
async def change_password(data: ChangePasswordRequest):
    db = SQLiteDB()
    db.connect()
    try:
        user_row = db.get_user_by_username(data.username)
        if not user_row:
            raise HTTPException(status_code=404, detail='User not found.')
        if not bcrypt.verify(data.current_password, user_row[3]):
            raise HTTPException(status_code=401, detail='Current password is incorrect.')
        new_hash = bcrypt.hash(data.new_password)
        cursor = db.connection.cursor()
        cursor.execute("UPDATE users SET password_hash = ?, must_change_password = 0 WHERE username = ?", (new_hash, data.username))
        db.connection.commit()
        return {"message": "Password changed successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# Legacy HTTP endpoint for backwards compatibility (optional)
@public_router.post('/chat')
async def chat_http(message_data: ChatMessage):
    """HTTP endpoint for chat - streams response as Server-Sent Events"""
    logger.info("Legacy HTTP chat endpoint accessed")
    async def generate_response():
        # This would need to be adapted to work with async streaming
        # For now, we'll return a simple message directing users to WebSocket
        yield f"data: {json.dumps({'message': 'Please use WebSocket endpoint /ws/chat/{{client_id}} for real-time chat'})}\n\n"
    
    return StreamingResponse(generate_response(), media_type="text/plain")


# Include all routers
app.include_router(protected_router, prefix="/api")
app.include_router(admin_router, prefix="/api/admin")
app.include_router(public_router, prefix="/api")

logger.info("All routes registered successfully")

if __name__ == '__main__':
    logger.info("Starting Nyxo Backend API server")
        
    cert_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'cert_.pem')
    key_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'key_.pem')
    
    if os.path.exists(cert_path) and os.path.exists(key_path):
        # Run with SSL
        logger.info("SSL certificates found. Starting server with HTTPS on port 5001")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001,
            ssl_keyfile=key_path,
            ssl_certfile=cert_path,
        )
    else:
        logger.warning("SSL certificates not found. Running without SSL on port 5001")
        logger.info("Server will be available at http://localhost:5001")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001
        )