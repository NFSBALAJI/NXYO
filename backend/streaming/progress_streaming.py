"""
Custom progress streaming handler for database_node in LangGraph workflows.
This module provides a way to stream progress updates from async generator nodes.
"""

import asyncio
import json
from typing import AsyncGenerator, Dict, Any, Optional
from collections import defaultdict

class ProgressStreamHandler:
    """Handles streaming progress updates from async generator nodes."""
    
    def __init__(self):
        self.active_streams = defaultdict(list)
        self.progress_callbacks = defaultdict(list)
    
    def register_progress_callback(self, thread_id: str, callback):
        """Register a callback function to receive progress updates for a thread."""
        self.progress_callbacks[thread_id].append(callback)
    
    def unregister_progress_callback(self, thread_id: str, callback):
        """Unregister a progress callback for a thread."""
        if thread_id in self.progress_callbacks:
            self.progress_callbacks[thread_id] = [
                cb for cb in self.progress_callbacks[thread_id] if cb != callback
            ]
    
    async def emit_progress(self, thread_id: str, progress_message: str):
        """Emit a progress message to all registered callbacks for a thread."""
        for callback in self.progress_callbacks.get(thread_id, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(progress_message)
                else:
                    callback(progress_message)
            except Exception as e:
                print(f"Error in progress callback: {e}")
    
    async def stream_database_node_with_progress(self, state: Dict[str, Any], thread_id: str) -> Dict[str, Any]:
        """
        Execute database_node with progress streaming.
        This replaces the direct database_node call in the workflow.
        """
        from backend.ai.exploration import database_node
        
        final_result = None
        
        # Stream progress updates
        async for update in database_node(state):
            if 'progress' in update:
                await self.emit_progress(thread_id, update['progress'])
            elif 'complete_context' in update:
                final_result = update['complete_context']
        
        return {'complete_context': final_result or "No result from database analysis"}
    
    async def stream_planned_answer_node_with_progress(self, state: Dict[str, Any], thread_id: str) -> Dict[str, Any]:
        """
        Execute create_planned_answer_node with progress streaming.
        This replaces the direct create_planned_answer_node call in the workflow.
        """
        from backend.ai.exploration import create_planned_answer_node
        
        final_result = None
        
        # Stream progress updates
        async for update in create_planned_answer_node(state):
            if 'progress' in update:
                await self.emit_progress(thread_id, update['progress'])
            elif 'complete_context' in update:
                final_result = update['complete_context']
        
        return {'complete_context': final_result or "No result from planned analysis"}

# Global progress handler instance
progress_handler = ProgressStreamHandler()
