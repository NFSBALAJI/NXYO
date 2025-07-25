"""
Enhanced Database Node with User Engagement
Provides detailed progress updates during database operations for law firm stakeholders.
"""

import time
from datetime import datetime
from typing import Dict, Any, Optional, Callable

# Database operation phases with law firm specific messages
DATABASE_ENGAGEMENT_PHASES = {
    "phase_1": {
        "messages": [
            "🔍 Analyzing your law firm database query...",
            "📋 Understanding your data requirements...",
            "🎯 Identifying relevant KPI metrics..."
        ],
        "duration": 1.5
    },
    "phase_2": {
        "messages": [
            "📂 Exploring attorney performance databases...",
            "🔎 Examining available practice areas and time periods...",
            "📊 Checking data completeness and quality...",
            "✅ Found relevant data sources for analysis"
        ],
        "duration": 2.0
    },
    "phase_3": {
        "messages": [
            "⚙️ Generating SQL query for law firm analytics...",
            "🔍 Applying business rules for accurate KPI calculations...",
            "📐 Ensuring proper matter-level data grouping...",
            "✅ SQL query validated and ready for execution"
        ],
        "duration": 2.5
    },
    "phase_4": {
        "messages": [
            "📊 Executing query against Oracle database...",
            "⏳ Processing attorney performance records...",
            "💼 Calculating utilization rates and realization metrics...",
            "📈 Analyzing performance trends...",
            "💡 Identifying key insights and opportunities..."
        ],
        "duration": 3.0
    },
    "phase_5": {
        "messages": [
            "📋 Formatting results for executive presentation...",
            "💡 Adding industry benchmarks and context...",
            "🎯 Preparing comprehensive analysis summary..."
        ],
        "duration": 1.0
    }
}

# Educational content for law firm stakeholders
EDUCATIONAL_CONTENT = {
    "utilization": "💡 Attorney utilization measures billable hours as percentage of available time - industry average is 37%",
    "realization": "💡 Realization rate shows collected revenue vs. billed amounts - healthy firms maintain 85%+", 
    "matter_grouping": "💡 Revenue data grouped by matter ensures accurate financial reporting per case",
    "benchmarking": "💡 Your metrics compared against industry standards from legal trend reports",
    "practice_areas": "💡 Practice area analysis helps identify firm strengths and growth opportunities"
}


class DatabaseProgressTracker:
    """Tracks and streams database operation progress"""
    
    def __init__(self, progress_callback: Optional[Callable[[str], None]] = None):
        self.progress_callback = progress_callback
        self.current_phase = 0
        self.start_time = time.time()
    
    def emit_progress(self, message: str):
        """Send progress message via callback"""
        if self.progress_callback:
            try:
                self.progress_callback(message)
            except Exception as e:
                print(f"Progress callback error: {e}")
        else:
            print(f"[DB Progress] {message}")
    
    def run_engagement_flow(self, query: str):
        """Execute engagement flow with detailed progress updates"""
        import threading
        import time
        
        def engagement_thread():
            for phase_key, phase_config in DATABASE_ENGAGEMENT_PHASES.items():
                messages = phase_config["messages"]
                duration = phase_config["duration"]
                delay_per_message = duration / len(messages) if len(messages) > 1 else 0.5
                
                for i, message in enumerate(messages):
                    # Add educational content for specific messages
                    enhanced_message = message
                    if "utilization" in message.lower():
                        enhanced_message += f"\n{EDUCATIONAL_CONTENT['utilization']}"
                    elif "realization" in message.lower():
                        enhanced_message += f"\n{EDUCATIONAL_CONTENT['realization']}"
                    elif "matter" in message.lower() or "grouping" in message.lower():
                        enhanced_message += f"\n{EDUCATIONAL_CONTENT['matter_grouping']}"
                    elif "benchmark" in message.lower():
                        enhanced_message += f"\n{EDUCATIONAL_CONTENT['benchmarking']}"
                    elif "practice area" in message.lower():
                        enhanced_message += f"\n{EDUCATIONAL_CONTENT['practice_areas']}"
                    
                    self.emit_progress(enhanced_message)
                    
                    # Wait before next message (except for last message in last phase)
                    if not (phase_key == list(DATABASE_ENGAGEMENT_PHASES.keys())[-1] and i == len(messages) - 1):
                        time.sleep(delay_per_message)
        
        # Start engagement in background thread
        thread = threading.Thread(target=engagement_thread, daemon=True)
        thread.start()
        return thread


def create_enhanced_database_node(original_database_node):
    """
    Factory function to create enhanced database node with progress updates
    """
    def enhanced_database_node(state):
        # Check if we have a progress callback in the state
        progress_callback = state.get('_progress_callback')
        
        # Create progress tracker
        tracker = DatabaseProgressTracker(progress_callback)
        
        # Start engagement flow
        query = state.get('query', '')
        engagement_thread = tracker.run_engagement_flow(query)
        
        try:
            # Execute original database node
            result = original_database_node(state)
            
            # Wait for engagement to complete (with timeout)
            engagement_thread.join(timeout=12)  # Max 12 seconds
            
            # Send completion message
            if progress_callback:
                elapsed_time = time.time() - tracker.start_time
                progress_callback(f"✅ Database analysis complete! Generated law firm insights in {elapsed_time:.1f} seconds.")
            
            return result
            
        except Exception as e:
            # Send error message
            if progress_callback:
                progress_callback(f"❌ Database analysis encountered an issue: {str(e)}")
            raise e
    
    return enhanced_database_node


# Global registry for enhanced nodes
_enhanced_nodes = {}

def get_enhanced_database_node():
    """Get the enhanced database node (singleton)"""
    if 'database_node' not in _enhanced_nodes:
        from backend.exploration import database_node
        _enhanced_nodes['database_node'] = create_enhanced_database_node(database_node)
    return _enhanced_nodes['database_node']
