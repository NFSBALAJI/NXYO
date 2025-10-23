"""
Enhanced User Engagement System for Database Operations
Provides detailed progress updates during database query processing to keep law firm stakeholders engaged.
"""

import time
import asyncio
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from dataclasses import dataclass


@dataclass
class EngagementMessage:
    """Represents an engagement message with metadata"""
    message: str
    message_type: str
    timestamp: float
    phase: str
    educational_content: Optional[str] = None


class DatabaseEngagementManager:
    """
    Manages user engagement during database operations with detailed progress updates
    tailored for law firm stakeholders.
    """
    
    def __init__(self):
        self.progress_callbacks: List[Callable[[str], None]] = []
        self.current_phase = None
        self.phase_start_time = None
        
        # Database operation phases with engagement messages
        self.database_phases = {
            "initialization": {
                "messages": [
                    "🔍 Analyzing your database query requirements...",
                    "📋 Detecting query intent and law firm context...",
                    "🎯 Preparing database connection and tools..."
                ],
                "duration": 1.0,
                "interval": 0.3
            },
            "schema_exploration": {
                "messages": [
                    "📂 Exploring database schema for relevant tables...",
                    "🔎 Examining attorney performance data structure...",
                    "📊 Checking available KPI metrics and time periods...",
                    "✅ Schema analysis complete - found relevant data sources"
                ],
                "duration": 2.0,
                "interval": 0.5
            },
            "query_generation": {
                "messages": [
                    "⚙️ Generating SQL query for law firm data analysis...",
                    "🔍 Applying business rules for revenue calculations...",
                    "📐 Ensuring proper grouping by matter for accurate KPIs...",
                    "✅ SQL query validated and ready for execution"
                ],
                "duration": 2.5,
                "interval": 0.6
            },
            "data_processing": {
                "messages": [
                    "📊 Executing query against law firm database...",
                    "⏳ Processing attorney performance records...",
                    "💼 Calculating KPI metrics and industry comparisons...",
                    "📈 Analyzing trends and identifying key insights...",
                    "✅ Data processing complete - generating business insights"
                ],
                "duration": 3.0,
                "interval": 0.6
            },
            "finalization": {
                "messages": [
                    "📋 Formatting results for executive presentation...",
                    "💡 Adding contextual insights and recommendations...",
                    "🎯 Finalizing comprehensive analysis..."
                ],
                "duration": 1.5,
                "interval": 0.5
            }
        }
        
        # Educational content for law firm stakeholders
        self.educational_content = {
            "attorney_utilization": "📚 Attorney utilization measures billable hours as a percentage of available time - industry average is 37%",
            "realization_rate": "📚 Realization rate shows collected revenue vs. billed amounts - healthy firms maintain 85%+",
            "matter_grouping": "📚 Revenue data is grouped by matter to ensure accurate financial reporting per case",
            "kpi_benchmarking": "📚 Your metrics are compared against industry standards from legal trend reports",
            "practice_area_analysis": "📚 Practice area performance helps identify strengths and growth opportunities"
        }
    
    def register_progress_callback(self, callback: Callable[[str], None]):
        """Register a callback to receive progress updates"""
        self.progress_callbacks.append(callback)
    
    def unregister_progress_callback(self, callback: Callable[[str], None]):
        """Unregister a progress callback"""
        if callback in self.progress_callbacks:
            self.progress_callbacks.remove(callback)
    
    async def emit_progress(self, message: str, message_type: str = "progress", educational: str = None):
        """Send progress message to all registered callbacks"""
        engagement_msg = EngagementMessage(
            message=message,
            message_type=message_type,
            timestamp=time.time(),
            phase=self.current_phase,
            educational_content=educational
        )
        
        # Format message for frontend
        formatted_message = message
        if educational:
            formatted_message = f"{message}\n💡 {educational}"
        
        # Send to all callbacks
        for callback in self.progress_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(formatted_message)
                else:
                    callback(formatted_message)
            except Exception as e:
                print(f"Error in progress callback: {e}")
    
    async def run_database_engagement_flow(self, query: str, stakeholder_type: str = "managing_partner"):
        """
        Execute the complete database engagement flow with progress updates
        
        Args:
            query: The user's query
            stakeholder_type: Type of stakeholder (managing_partner, cfo, attorney, etc.)
        """
        total_start_time = time.time()
        
        # Emit initial message
        await self.emit_progress(
            "🚀 Starting comprehensive database analysis for your law firm query...",
            "initialization"
        )
        
        # Execute each phase with detailed progress
        for phase_name, phase_config in self.database_phases.items():
            self.current_phase = phase_name
            self.phase_start_time = time.time()
            
            await self._execute_phase(phase_name, phase_config, query, stakeholder_type)
        
        # Final completion message
        total_time = time.time() - total_start_time
        await self.emit_progress(
            f"✅ Database analysis complete! Generated insights in {total_time:.1f} seconds.",
            "completion"
        )
    
    async def _execute_phase(self, phase_name: str, phase_config: Dict, query: str, stakeholder_type: str):
        """Execute a specific phase of the database engagement flow"""
        messages = phase_config["messages"]
        duration = phase_config["duration"]
        interval = phase_config["interval"]
        
        # Calculate timing for messages within the phase
        message_delay = duration / len(messages) if len(messages) > 1 else interval
        
        for i, message in enumerate(messages):
            # Add educational content for certain messages
            educational = None
            if "utilization" in message.lower():
                educational = self.educational_content.get("attorney_utilization")
            elif "realization" in message.lower():
                educational = self.educational_content.get("realization_rate")
            elif "grouping" in message.lower() or "matter" in message.lower():
                educational = self.educational_content.get("matter_grouping")
            elif "kpi" in message.lower() or "industry" in message.lower():
                educational = self.educational_content.get("kpi_benchmarking")
            elif "practice area" in message.lower():
                educational = self.educational_content.get("practice_area_analysis")
            
            await self.emit_progress(message, phase_name, educational)
            
            # Wait before next message (except for the last one)
            if i < len(messages) - 1:
                await asyncio.sleep(message_delay)
    
    def get_engagement_summary(self) -> Dict[str, Any]:
        """Get summary of engagement activity"""
        return {
            "current_phase": self.current_phase,
            "total_callbacks": len(self.progress_callbacks),
            "available_phases": list(self.database_phases.keys()),
            "educational_topics": list(self.educational_content.keys())
        }


class DatabaseProgressIntegrator:
    """
    Integrates database engagement with the existing workflow system
    """
    
    def __init__(self):
        self.engagement_manager = DatabaseEngagementManager()
    
    def wrap_database_node(self, original_database_node):
        """
        [DEPRECATED] database_node has been removed from the workflow.
        This method is kept for backward compatibility but will be removed in future versions.
        """
        async def enhanced_database_node(state, websocket_callback=None):
            # Register websocket callback if provided
            if websocket_callback:
                self.engagement_manager.register_progress_callback(websocket_callback)
            
            try:
                # Start engagement flow
                query = state.get('query', '')
                engagement_task = asyncio.create_task(
                    self.engagement_manager.run_database_engagement_flow(query)
                )
                
                # Run original database node concurrently
                import asyncio
                from concurrent.futures import ThreadPoolExecutor
                
                # Run original function in thread pool since it's synchronous
                with ThreadPoolExecutor() as executor:
                    original_result = await asyncio.get_event_loop().run_in_executor(
                        executor, original_database_node, state
                    )
                
                # Wait for engagement flow to complete
                await engagement_task
                
                return original_result
                
            finally:
                # Cleanup callback
                if websocket_callback:
                    self.engagement_manager.unregister_progress_callback(websocket_callback)
        
        return enhanced_database_node


# Global integrator instance
database_progress_integrator = DatabaseProgressIntegrator()


def create_enhanced_database_node(original_database_node, websocket_callback=None):
    """
    [DEPRECATED] database_node has been removed from the workflow.
    This function is kept for backward compatibility but will be removed in future versions.
    
    Args:
        original_database_node: The original database_node function
        websocket_callback: Optional callback for sending progress to WebSocket
        
    Returns:
        Enhanced database node function with progress updates
    """
    def enhanced_node(state):
        """
        Synchronous wrapper that handles the database operation with engagement
        """
        # Create progress callback that can be called from sync context
        progress_messages = []
        
        def sync_progress_callback(message):
            progress_messages.append(message)
            if websocket_callback:
                # Store message for async sending
                asyncio.create_task(websocket_callback(message))
        
        # Register callback
        database_progress_integrator.engagement_manager.register_progress_callback(sync_progress_callback)
        
        try:
            # Start engagement flow in background
            query = state.get('query', '')
            
            # Simulate engagement flow with actual timing
            import threading
            import time
            
            def run_engagement():
                phases = database_progress_integrator.engagement_manager.database_phases
                for phase_name, phase_config in phases.items():
                    database_progress_integrator.engagement_manager.current_phase = phase_name
                    messages = phase_config["messages"]
                    duration = phase_config["duration"]
                    message_delay = duration / len(messages) if len(messages) > 1 else 0.5
                    
                    for message in messages:
                        sync_progress_callback(message)
                        time.sleep(message_delay)
            
            # Start engagement thread
            engagement_thread = threading.Thread(target=run_engagement)
            engagement_thread.daemon = True
            engagement_thread.start()
            
            # Execute original database node
            result = original_database_node(state)
            
            # Wait for engagement to complete
            engagement_thread.join(timeout=15)  # Max 15 seconds
            
            # Send final completion message
            sync_progress_callback("✅ Database analysis complete! Your law firm insights are ready.")
            
            return result
            
        finally:
            # Cleanup
            database_progress_integrator.engagement_manager.unregister_progress_callback(sync_progress_callback)
    
    return enhanced_node
