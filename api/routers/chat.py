"""
Chat router for Nyxo Backend API

Handles WebSocket chat, chat history, and thread management functionality.
"""

import json
import uuid
import time
import asyncio
from typing import Optional
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Query, Depends
from fastapi.responses import JSONResponse

from backend.ai.workflow import get_workflow
from backend.streaming.state import State
from backend.database.sqlite_db import SQLiteDB
from backend.core.auth import get_current_user, decode_websocket_token
from backend.logging.logging_config import get_component_logger
from api.models import ChatHistoryResponse
from api.websocket_manager import ConnectionManager
from api.utils import convert_nodes_to_user_message

logger = get_component_logger("chat_router")
router = APIRouter(prefix="/chat", tags=["chat"])

# Connection manager for WebSocket connections
manager = ConnectionManager()


@router.get('/history', response_model=ChatHistoryResponse)
async def get_chat_history(
    user_id: Optional[str] = Query(None),
    thread_id: Optional[str] = Query(None),
    limit: int = Query(10)
):
    """Get chat history for a user or thread"""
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


@router.delete('/thread/{thread_id}')
async def delete_thread(thread_id: str):
    """Delete a chat thread"""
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


async def handle_chat_message(client_id: str, data: dict, sync_checkpointer):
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
        schema = data.get('schema')
        # Use the synchronous checkpointer
        workflow = get_workflow(sync_checkpointer)
        logger.debug(f"Workflow initialized with synchronous checkpointer for thread {thread_id}")

        thread_config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }
        
        # Set up database progress callback for this client
        from backend.database.database_progress_system import progress_manager
        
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
            await _handle_clarification_response(client_id, user_message, thread_id, user_id, schema, workflow, thread_config)
        else:
            await _handle_new_message(client_id, user_message, thread_id, user_id, schema,workflow, thread_config)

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


async def _handle_clarification_response(client_id: str, user_message: str, thread_id: str, user_id: str, schema:str, workflow, thread_config):
    """Handle clarification response - resume workflow"""
    logger.info(f"Handling clarification response for thread {thread_id}")
    
    try:
        # Resume the workflow using Command pattern
        from langgraph.types import Command
        
        logger.debug(f"Resuming workflow with clarification for thread {thread_id}")
        
        # Check current state before resuming
        current_state = workflow.get_state(config=thread_config)
        logger.debug(f"Current workflow state before resume: {current_state}")
        
        # Use streaming approach to handle multiple interrupts properly
        logger.debug(f"Starting workflow stream after clarification for thread {thread_id}")
        
        # Stream the workflow to handle multiple interrupts
        chunk_count = 0
        for chunk in workflow.stream(
            Command(resume=user_message),
            config=thread_config
        ):
            chunk_count += 1
            logger.info(f"[CHUNK {chunk_count}] Workflow chunk received for thread {thread_id}: {list(chunk.keys()) if chunk else 'empty'}")
            logger.debug(f"[CHUNK {chunk_count}] Full chunk content: {chunk}")
            
            # Check if this chunk contains an interrupt
            if '__interrupt__' in chunk:
                logger.info(f"Workflow interrupt detected during clarification handling for thread {thread_id}")
                interrupt_info = chunk['__interrupt__']
                
                # Handle different interrupt formats
                interrupt_data = None
                interrupt_id = None
                
                if hasattr(interrupt_info, 'value') and isinstance(interrupt_info.value, dict):
                    interrupt_data = interrupt_info.value
                    interrupt_id = getattr(interrupt_info, 'id', None)
                elif isinstance(interrupt_info, tuple) and len(interrupt_info) > 0:
                    interrupt_obj = interrupt_info[0]
                    if hasattr(interrupt_obj, 'value') and isinstance(interrupt_obj.value, dict):
                        interrupt_data = interrupt_obj.value
                        interrupt_id = getattr(interrupt_obj, 'id', None)
                elif isinstance(interrupt_info, dict):
                    # Direct dict format
                    interrupt_data = interrupt_info
                    interrupt_id = interrupt_info.get('id')
                
                if interrupt_data and interrupt_data.get('type') == 'human_clarification':
                    logger.info(f"Sending additional clarification request for thread {thread_id}: {interrupt_data.get('question', 'Please provide clarification')}")
                    await manager.send_message(client_id, {
                        "clarification_needed": True,
                        "question": interrupt_data.get('question', 'Please provide clarification'),
                        "thread_id": thread_id,
                        "interrupt_id": interrupt_id
                    })
                    return
                else:
                    logger.warning(f"Unknown interrupt type during clarification handling for thread {thread_id}: {interrupt_data}")
            
            # Log which nodes are executing
            if chunk:
                node_names = [key for key in chunk.keys() if key != '__interrupt__']
                if node_names:
                    logger.info(f"[CHUNK {chunk_count}] Executing nodes: {node_names}")
        
        logger.info(f"Workflow stream completed for thread {thread_id}. Total chunks processed: {chunk_count}")
        
        # If we get here, the workflow completed without additional interrupts
        logger.debug(f"Workflow stream completed for thread {thread_id}")
        
        # Get the final state after completion
        final_state = workflow.get_state(config=thread_config)
        logger.info(f"Final workflow state after completion for thread {thread_id}:")
        logger.info(f"  - Current node: {getattr(final_state, 'next', 'None')}")
        logger.info(f"  - State values keys: {list(final_state.values.keys()) if final_state.values else 'None'}")
        logger.info(f"  - complete_context length: {len(final_state.values.get('complete_context', '')) if final_state.values.get('complete_context') else 0}")
        logger.info(f"  - answer length: {len(final_state.values.get('answer', '')) if final_state.values.get('answer') else 0}")
        logger.info(f"  - graph present: {bool(final_state.values.get('graph'))}")
        logger.info(f"  - further_questions present: {bool(final_state.values.get('further_questions'))}")
        
        final_answer = final_state.values.get('answer', '')
        graph = final_state.values.get('graph', None)
        further_questions = final_state.values.get('further_questions', None)
        complete_context = final_state.values.get('complete_context', '')
        
        # If we have complete_context but no answer, the workflow didn't complete the full flow
        if complete_context and not final_answer:
            logger.warning(f"Workflow stopped after report_based_answer_node. complete_context exists but no final answer generated.")
            logger.info(f"This suggests the workflow didn't progress through: create_grpah_node -> final_answer_node_data_base -> further_questions_node")
        
        logger.info(f"Workflow completed successfully for thread {thread_id}")
        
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
            user_id=user_id,
            graph_data=graph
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
        # Handle any remaining errors
        logger.error(f"Workflow error during clarification handling: {workflow_error}")
        
        # Try to extract interrupt information from the exception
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


async def _handle_new_message(client_id: str, user_message: str, thread_id: str, user_id: str, schema:str, workflow, thread_config):
    """Handle normal message - start new workflow"""
    logger.info(f"Starting new workflow for thread {thread_id}")
    state = State({
        'query': user_message, 
        'thread_id': thread_id, 
        'user_id': user_id,
        'schema': schema  # Add user_id for user-specific pool access
    })
    logger.debug(f"State initialized: {state}")
    
    # Send immediate initial progress message
    await manager.send_message(client_id, {"progress": "Nyxo is starting to analyze your question..."})
    
    step_times = {}
    last_node_name = None
    database_progress_started = False
    database_progress_count = 0
    
    try:
        logger.debug(f"Starting workflow stream for thread {thread_id}")
        # Use the async context manager to stream from the workflow
        async with _run_in_thread(workflow.stream({"query": state['query'], "thread_id": thread_id, "user_id": user_id, "schema": schema}, config=thread_config)) as queue:
            while True:
                chunk = await queue.get()
                if chunk is None:
                    break
                
                if isinstance(chunk, Exception):
                    # Re-raise the exception from the thread in the main async context
                    logger.error(f"Workflow exception in thread: {chunk}")
                    raise chunk
                current_node_name = None
                if isinstance(chunk, dict):
                    # For 'updates' or 'values' modes
                    current_node_name = next((key for key in chunk if key != '__interrupt__'), None)
                    # Optionally, use node name in a more official way if streaming mode or future API gives it elsewhere
                    if "langgraph_node" in chunk:
                        current_node_name = chunk["langgraph_node"]
                elif hasattr(chunk, "metadata") and "langgraph_node" in chunk.metadata:
                    current_node_name = chunk.metadata["langgraph_node"]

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
                
                # Check for interrupts first - improved interrupt detection
                if '__interrupt__' in chunk:
                    logger.info(f"Workflow interrupt detected for thread {thread_id}")
                    interrupt_info = chunk['__interrupt__']
                    
                    # Handle different interrupt formats
                    interrupt_data = None
                    interrupt_id = None
                    
                    if hasattr(interrupt_info, 'value') and isinstance(interrupt_info.value, dict):
                        interrupt_data = interrupt_info.value
                        interrupt_id = getattr(interrupt_info, 'id', None)
                    elif isinstance(interrupt_info, tuple) and len(interrupt_info) > 0:
                        interrupt_obj = interrupt_info[0]
                        if hasattr(interrupt_obj, 'value') and isinstance(interrupt_obj.value, dict):
                            interrupt_data = interrupt_obj.value
                            interrupt_id = getattr(interrupt_obj, 'id', None)
                    elif isinstance(interrupt_info, dict):
                        # Direct dict format
                        interrupt_data = interrupt_info
                        interrupt_id = interrupt_info.get('id')
                    
                    if interrupt_data and interrupt_data.get('type') == 'human_clarification':
                        logger.info(f"Sending clarification request for thread {thread_id}: {interrupt_data.get('question', 'Please provide clarification')}")
                        await manager.send_message(client_id, {
                            "clarification_needed": True,
                            "question": interrupt_data.get('question', 'Please provide clarification'),
                            "thread_id": thread_id,
                            "interrupt_id": interrupt_id
                        })
                        return
                    else:
                        logger.warning(f"Unknown interrupt type for thread {thread_id}: {interrupt_data}")
                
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
                
                # Report-based answer node progress is handled by the callback system
                # No need for additional progress messages here
                if current_node_name == 'report_based_answer_node':
                    if not database_progress_started:
                        # Send an initial message that we're starting report analysis
                        initial_report_message = convert_nodes_to_user_message([current_node_name])
                        if initial_report_message:
                            await manager.send_message(client_id, {"progress": initial_report_message})
                        database_progress_started = True
                        logger.debug(f"Report-based answer node processing started for thread {thread_id}")
                    continue  # Subsequent report progress is handled by callbacks
                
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
            user_id=user_id,
            graph_data=graph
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
        if "interrupt" in str(workflow_error).lower() or "GraphInterrupt" in str(type(workflow_error)):
            logger.info(f"Workflow requires clarification for thread {thread_id}")
            
            # Try to extract interrupt information from the exception
            try:
                # First, try to get interrupt info directly from the exception
                interrupt_data = None
                interrupt_id = None
                
                # Check if the exception has interrupt information
                if hasattr(workflow_error, 'value') and isinstance(workflow_error.value, dict):
                    interrupt_data = workflow_error.value
                    interrupt_id = getattr(workflow_error, 'id', None)
                elif hasattr(workflow_error, 'args') and len(workflow_error.args) > 0:
                    # Check if the first argument contains interrupt info
                    first_arg = workflow_error.args[0]
                    if hasattr(first_arg, 'value') and isinstance(first_arg.value, dict):
                        interrupt_data = first_arg.value
                        interrupt_id = getattr(first_arg, 'id', None)
                
                # If we found interrupt data directly, use it
                if interrupt_data and interrupt_data.get('type') == 'human_clarification':
                    logger.info(f"Found clarification request in exception for thread {thread_id}: {interrupt_data.get('question', 'Please provide clarification')}")
                    await manager.send_message(client_id, {
                        "clarification_needed": True,
                        "question": interrupt_data.get('question', 'Please provide clarification'),
                        "thread_id": thread_id,
                        "interrupt_id": interrupt_id
                    })
                    return
                
                # If not found in exception, try to get from workflow state
                current_state = workflow.get_state(config=thread_config)
                
                # Try different ways to access interrupt information
                interrupt_found = False
                
                # Method 1: Check if state has tasks with interrupts
                if hasattr(current_state, 'tasks'):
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
                                    interrupt_found = True
                                    return
                
                # Method 2: Check if state has interrupt information directly
                if hasattr(current_state, 'interrupts'):
                    interrupts = getattr(current_state, 'interrupts', [])
                    for interrupt_data in interrupts:
                        if isinstance(interrupt_data, dict) and interrupt_data.get('type') == 'human_clarification':
                            await manager.send_message(client_id, {
                                "clarification_needed": True,
                                "question": interrupt_data.get('question', 'Please provide clarification'),
                                "thread_id": thread_id,
                                "interrupt_id": interrupt_data.get('id')
                            })
                            interrupt_found = True
                            return
                
                # Method 3: Check if state values contain interrupt information
                state_values = getattr(current_state, 'values', {})
                if 'interrupt' in state_values:
                    interrupt_data = state_values['interrupt']
                    if isinstance(interrupt_data, dict) and interrupt_data.get('type') == 'human_clarification':
                        await manager.send_message(client_id, {
                            "clarification_needed": True,
                            "question": interrupt_data.get('question', 'Please provide clarification'),
                            "thread_id": thread_id,
                            "interrupt_id": interrupt_data.get('id')
                        })
                        interrupt_found = True
                        return
                
                # If no interrupt found in state, use fallback
                if not interrupt_found:
                    logger.warning(f"Interrupt detected but no clarification data found in state for thread {thread_id}")
                    await manager.send_message(client_id, {
                        "clarification_needed": True, 
                        "question": "Please provide additional information to help answer your question.",
                        "thread_id": thread_id
                    })
                    return
                    
            except Exception as state_error:
                logger.error(f"Error extracting interrupt information for thread {thread_id}: {state_error}")
                # Fallback for other interrupt formats - don't save to database
                await manager.send_message(client_id, {
                    "clarification_needed": True, 
                    "question": "Please provide additional information to help answer your question.",
                    "thread_id": thread_id
                })
                return
        else:
            # Re-raise non-interrupt errors
            logger.error(f"Workflow error for thread {thread_id}: {workflow_error}")
            raise workflow_error


@asynccontextmanager
async def _run_in_thread(gen):
    """Context manager to run generator in a separate thread"""
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()
    
    def producer():
        try:
            for item in gen:
                loop.call_soon_threadsafe(queue.put_nowait, item)
        except Exception as e:
            logger.error(f"Error in workflow producer thread: {e}")
            logger.error(f"Error type: {type(e)}")
            logger.error(f"Error details: {str(e)}")
            # Log the full traceback for debugging
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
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


# WebSocket endpoint (not part of the router, but related to chat functionality)
async def websocket_chat(websocket: WebSocket, client_id: str, token: str, sync_checkpointer=None):
    """WebSocket endpoint for real-time chat"""
    logger.info(f"Processing WebSocket connection for client {client_id}")
    try:
        logger.debug(f"Decoding token for client {client_id}")
        payload = decode_websocket_token(token)
        user_id = payload.get('user_id')
        logger.debug(f"Token decoded successfully for user_id: {user_id}")
        
        from backend.user_management.user_pool_utils import UserPoolUtils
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
            message_data['schema'] = user_info['schema']
            await handle_chat_message(client_id, message_data, sync_checkpointer)
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"WebSocket disconnected: {client_id}")
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {str(e)}")
        await manager.send_message(client_id, {"error": str(e)})
        manager.disconnect(client_id) 