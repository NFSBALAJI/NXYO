"""
Database Node Progress Enhancement System
Integrates detailed progress updates into database operations for law firm stakeholders.
"""

import time
import asyncio
import threading
from datetime import datetime
from typing import Dict, Any, Optional, Callable, List

# Progress messages organized by database operation phases
DATABASE_PROGRESS_MESSAGES = [
    "🔍 Analyzing your law firm database query requirements...",
    "📋 Understanding KPI metrics and data context...",
    "📂 Exploring attorney performance and revenue databases...",
    "🔎 Examining available practice areas and time periods...", 
    "📊 Validating data completeness and quality...",
    "⚙️ Generating optimized SQL query for law firm analytics...",
    "🔍 Applying business rules for accurate calculations...",
    "📐 Ensuring proper matter-level data grouping...",
    "📊 Executing query against Oracle database...",
    "⏳ Processing attorney performance records...",
    "💼 Calculating utilization and realization metrics...",
    "📈 Analyzing performance trends and patterns...",
    "💡 Identifying key insights and opportunities...",
    "📋 Formatting results for executive presentation...",
    "🎯 Adding industry benchmarks and context..."
]

# Educational insights for law firm stakeholders
EDUCATIONAL_INSIGHTS = [
    "💡 Attorney utilization = billable hours ÷ available hours (industry avg: 37%)",
    "💡 Realization rate = collected revenue ÷ billed amounts (target: 85%+)", 
    "💡 Revenue data grouped by matter for accurate case-level analysis",
    "💡 Performance metrics compared against industry benchmarks",
    "💡 Practice area analysis identifies strengths and growth opportunities"
]


class DatabaseNodeProgressManager:
    """Manages progress updates for database operations"""
    
    _instance = None
    _progress_callbacks = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseNodeProgressManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self._progress_callbacks = {}
            self.initialized = True
    
    def register_progress_callback(self, thread_id: str, callback: Callable[[str], Any]):
        """Register progress callback for a specific thread"""
        self._progress_callbacks[thread_id] = callback
    
    def unregister_progress_callback(self, thread_id: str):
        """Remove progress callback for a specific thread"""
        if thread_id in self._progress_callbacks:
            del self._progress_callbacks[thread_id]
    
    def emit_progress(self, thread_id: str, message: str):
        """Send progress message for a specific thread"""
        if thread_id in self._progress_callbacks:
            callback = self._progress_callbacks[thread_id]
            try:
                # Call the callback (now a regular function)
                callback(message)
            except Exception as e:
                print(f"Progress callback error for thread {thread_id}: {e}")
    
    def start_database_progress_flow(self, thread_id: str, query: str):
        """Start progress flow for database operations"""
        def progress_flow():
            total_messages = len(DATABASE_PROGRESS_MESSAGES)
            educational_interval = 3  # Show educational content every 3 messages
            
            for i, message in enumerate(DATABASE_PROGRESS_MESSAGES):
                self.emit_progress(thread_id, message)
                
                # Add educational content periodically
                if i > 0 and i % educational_interval == 0 and i < len(EDUCATIONAL_INSIGHTS):
                    educational_idx = min(i // educational_interval - 1, len(EDUCATIONAL_INSIGHTS) - 1)
                    time.sleep(0.3)  # Brief pause before educational content
                    self.emit_progress(thread_id, EDUCATIONAL_INSIGHTS[educational_idx])
                
                # Dynamic timing based on message position
                if i < 3:  # Initial analysis phase
                    delay = 0.8
                elif i < 7:  # Schema exploration phase  
                    delay = 0.6
                elif i < 11:  # Query generation phase
                    delay = 0.7
                elif i < 14:  # Execution phase
                    delay = 0.5
                else:  # Finalization phase
                    delay = 0.4
                
                # Don't delay after the last message
                if i < total_messages - 1:
                    time.sleep(delay)
        
        # Start progress in background thread
        thread = threading.Thread(target=progress_flow, daemon=True)
        thread.start()
        return thread


# Global progress manager instance
progress_manager = DatabaseNodeProgressManager()


def inject_database_progress(state: Dict[str, Any], thread_id: str) -> Dict[str, Any]:
    """
    Inject progress tracking into database node state
    This function should be called before database_node execution
    """
    # Get the query for context
    query = state.get('query', '')
    
    # Start progress flow
    progress_thread = progress_manager.start_database_progress_flow(thread_id, query)
    
    # Store thread reference in state for cleanup
    state['_progress_thread'] = progress_thread
    state['_thread_id'] = thread_id
    
    return state


def finalize_database_progress(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Finalize database progress and send completion message
    This function should be called after database_node execution
    """
    thread_id = state.get('_thread_id')
    progress_thread = state.get('_progress_thread')
    
    if thread_id and progress_thread:
        # Wait for progress to complete (with timeout)
        progress_thread.join(timeout=12)
        
        # Send final completion message
        elapsed_time = time.time() - getattr(progress_thread, 'start_time', time.time())
        progress_manager.emit_progress(
            thread_id, 
            f"✅ Database analysis complete! Generated comprehensive law firm insights."
        )
        
        # Cleanup
        progress_manager.unregister_progress_callback(thread_id)
    
    # Remove progress tracking from state
    if '_progress_thread' in state:
        del state['_progress_thread']
    if '_thread_id' in state:
        del state['_thread_id']
    
    return state


def create_database_progress_callback(websocket_callback, loop=None):
    """Create a progress callback that works with WebSocket"""
    def progress_callback(message: str):
        """Non-async progress callback that schedules async websocket send"""
        try:
            # Use provided loop
            event_loop = loop
            if event_loop is None:
                print(f"[DB Progress] No event loop provided, cannot send message: {message}")
                return
            
            if event_loop.is_closed():
                print(f"[DB Progress] Event loop is closed, cannot send message: {message}")
                return
            
            # Schedule the coroutine to run in the main thread
            future = asyncio.run_coroutine_threadsafe(
                websocket_callback({"progress": message}), 
                event_loop
            )
            # Don't wait for the result, just schedule it
            
        except Exception as e:
            print(f"[DB Progress] WebSocket progress callback error: {e}")
            print(f"[DB Progress] Failed message was: {message}")
    
    return progress_callback
