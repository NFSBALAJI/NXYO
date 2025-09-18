"""
Report Analysis Logging Callback

This callback handler provides progress updates and logging for report analysis operations.
It sends specific progress messages based on the tools being used during report generation.
"""

from langchain_core.callbacks import BaseCallbackHandler


class ReportAnalysisLoggingCallback(BaseCallbackHandler):
    """Callback handler for report analysis operations with progress updates"""
    
    def __init__(self, logger, thread_id, user_id, progress_callback=None):
        super().__init__()
        self.logger = logger
        self.thread_id = thread_id
        self.user_id = user_id
        self.progress_callback = progress_callback
    
    def on_tool_start(self, serialized, input_str, **kwargs):
        """Handle tool start events and send progress updates"""
        tool_name = serialized.get('name', 'unknown')
        if tool_name == 'ls':
            print(f"[REPORT_LOGGING_CALLBACK] LS TOOL - Input: {input_str}")
        else:
            print(f"[REPORT_LOGGING_CALLBACK] Tool started: {tool_name} - Input: {input_str[:100]}...")
        
        # Send progress updates based on tool type
        if self.progress_callback:
            if any(report_keyword in tool_name.lower() for report_keyword in ['report', 'get_', 'firm_', 'attorney_', 'client_']):
                self.progress_callback(f"📊 Nyxo is fetching data from {tool_name}...")
            elif 'math' in tool_name.lower() or 'calculate' in tool_name.lower():
                self.progress_callback("🧮 Nyxo is performing calculations...")
            elif 'clarification' in tool_name.lower():
                self.progress_callback("❓ Nyxo needs clarification to provide accurate results...")
            elif 'format' in tool_name.lower():
                self.progress_callback("📝 Nyxo is formatting the data for presentation...")
        
        # Log report queries when report-related tools are called
        if any(report_keyword in tool_name.lower() for report_keyword in ['report', 'get_', 'firm_', 'attorney_', 'client_']):
            print(f"[REPORT_LOGGING_CALLBACK] Report tool detected: {tool_name}")
            self.logger.info(f"LLM-generated report query: {input_str}", extra={
                "workflow_step": "report_based_answer_node_report_query",
                "thread_id": self.thread_id,
                "user_id": self.user_id,
                "tool_name": tool_name,
                "report_query": input_str
            })
        else:
            print(f"[REPORT_LOGGING_CALLBACK] Non-report tool: {tool_name}")
