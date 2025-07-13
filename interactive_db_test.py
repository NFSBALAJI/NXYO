#!/usr/bin/env python3
"""
Interactive Database Test
Simple command-line interface to test the hybrid database workflow.
"""

import sys
import os
import uuid
import signal
from typing import Optional

# Add the project root to Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from backend.database_workflow import get_hybrid_database_workflow
from backend.state import State


class InteractiveDBTest:
    """Interactive database testing interface."""
    
    def __init__(self):
        """Initialize the interactive test interface."""
        self.workflow = None
        self.running = True
        
        # Set up signal handling for graceful exit
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle interrupt signals gracefully."""
        print("\n\n👋 Goodbye! Thanks for testing the database workflow.")
        self.running = False
        sys.exit(0)
    
    def initialize_workflow(self):
        """Initialize the hybrid database workflow."""
        try:
            print("🚀 Initializing hybrid database workflow...")
            self.workflow = get_hybrid_database_workflow()
            print("✅ Workflow initialized successfully!")
            return True
        except Exception as e:
            print(f"❌ Failed to initialize workflow: {str(e)}")
            return False
    
    def get_user_input(self, prompt: str) -> Optional[str]:
        """
        Get user input with proper error handling.
        
        Args:
            prompt: The prompt to display to the user
            
        Returns:
            User input string or None if there's an error
        """
        try:
            # Check if stdin is available
            if not sys.stdin.isatty():
                print("❌ Interactive mode not available - stdin not connected to terminal")
                return None
            
            user_input = input(prompt).strip()
            return user_input if user_input else None
            
        except EOFError:
            print("\n❌ End of input detected. Exiting...")
            return None
        except KeyboardInterrupt:
            print("\n👋 Interrupted by user. Exiting...")
            return None
        except Exception as e:
            print(f"❌ Input error: {str(e)}")
            return None
    
    def process_question(self, question: str) -> bool:
        """
        Process a user question through the workflow.
        
        Args:
            question: The user's question
            
        Returns:
            True if successful, False otherwise
        """
        if not self.workflow:
            print("❌ Workflow not initialized")
            return False
        
        print(f"\n{'='*80}")
        print(f"🔍 Processing: {question}")
        print(f"{'='*80}")
        
        # Create unique thread config
        thread_config = {
            "configurable": {
                "thread_id": f"interactive-{uuid.uuid4().hex[:8]}"
            }
        }
        
        try:
            print("📊 Workflow Steps:")
            step_count = 0
            
            # Stream workflow execution
            for chunk in self.workflow.stream({"query": question}, config=thread_config):
                if chunk:
                    step_count += 1
                    node_names = list(chunk.keys())
                    print(f"  {step_count}. {' → '.join(node_names)}")
                    
                    # Show detailed information for key steps
                    for node_name, node_output in chunk.items():
                        if node_name == "db_validation" and isinstance(node_output, dict):
                            validation_met = node_output.get('database_considerations_met', False)
                            reason = node_output.get('validation_reason', 'No reason provided')
                            status = "✅ PASSED" if validation_met else "❌ FAILED"
                            print(f"     📋 Validation: {status}")
                            if not validation_met:
                                print(f"     📝 Reason: {reason[:100]}...")
                        
                        elif node_name == "db_query_generation" and isinstance(node_output, dict):
                            sql_query = node_output.get('sql_query', 'No query generated')
                            print(f"     🔧 Generated SQL ({len(sql_query)} chars): {sql_query[:100]}...")
                        
                        elif node_name == "hybrid_db_execution" and isinstance(node_output, dict):
                            content = node_output.get('complete_context', '')
                            print(f"     ⚡ Hybrid Execution: {len(content)} characters generated")
                        
                        elif node_name == "choose_role_to_answer_query" and isinstance(node_output, dict):
                            role = node_output.get('role', 'No role selected')
                            print(f"     👤 Role Selected: {role}")
            
            # Get final results
            final_state = self.workflow.get_state(config=thread_config)
            
            if final_state and final_state.values.get('answer'):
                print(f"\n{'='*80}")
                print("📋 FINAL ANSWER")
                print(f"{'='*80}")
                print(final_state.values['answer'])
                
                # Show additional info if available
                if final_state.values.get('graph'):
                    print(f"\n📊 Chart/Graph Information:")
                    print(final_state.values['graph'][:200] + "..." if len(final_state.values['graph']) > 200 else final_state.values['graph'])
                
                if final_state.values.get('further_questions'):
                    print(f"\n🤔 Follow-up Questions:")
                    print(final_state.values['further_questions'])
                
                return True
            else:
                print("❌ No final answer generated")
                return False
                
        except Exception as e:
            print(f"❌ Error processing question: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def show_help(self):
        """Show help information."""
        help_text = """
🔧 INTERACTIVE DATABASE TEST - HELP

Commands:
  - Type any question about law firm data
  - 'help' or '?' - Show this help
  - 'quit', 'exit', or Ctrl+C - Exit the program

Example Questions:
  • "What is the total revenue by attorney?"
  • "Show me the top 5 practice areas by billing rate"
  • "Which attorneys have the highest realization rates?"
  • "Generate a financial summary for Q4 2024"
  • "What are the average case values by practice area?"

Features:
  ✅ Real-time workflow step tracking
  ✅ SQL query generation and validation
  ✅ Hybrid database execution (fast + intelligent)
  ✅ Business intelligence formatting
  ✅ Chart/graph generation suggestions
  ✅ Follow-up question recommendations

Note: This uses the hybrid database workflow which combines:
- Direct SQL execution for speed and reliability
- LLM-based result formatting for business insights
"""
        print(help_text)
    
    def run(self):
        """Run the interactive test interface."""
        print("🔬 Interactive Database Test")
        print("=" * 50)
        print("This tool lets you test the hybrid database workflow interactively.")
        print("Type 'help' for usage information or 'quit' to exit.")
        print()
        
        # Initialize workflow
        if not self.initialize_workflow():
            print("❌ Cannot start without workflow. Exiting.")
            return
        
        print("\n✅ Ready! Ask me anything about your law firm data.")
        
        # Main interaction loop
        while self.running:
            try:
                print(f"\n{'-' * 80}")
                question = self.get_user_input("🤔 Enter your question: ")
                
                if question is None:
                    # EOF or other input error
                    break
                
                # Handle commands
                if question.lower() in ['quit', 'exit', 'q']:
                    break
                elif question.lower() in ['help', '?', 'h']:
                    self.show_help()
                    continue
                elif not question:
                    print("❓ Please enter a question or 'help' for usage information.")
                    continue
                
                # Process the question
                success = self.process_question(question)
                
                if success:
                    print("\n✅ Question processed successfully!")
                else:
                    print("\n❌ There was an issue processing your question.")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Unexpected error: {str(e)}")
                
        print("\n👋 Thanks for testing the database workflow!")


def main():
    """Main entry point."""
    try:
        test_interface = InteractiveDBTest()
        test_interface.run()
    except Exception as e:
        print(f"❌ Fatal error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()