"""
Analysis workflow methods for the LangGraph analysis workflow nodes.
Contains functions for creating analysis plans, executing steps in parallel, and synthesizing results.
"""

import uuid
import asyncio
from typing import List, Dict, Any
from backend.state import State, AnalysisPlan, AnalysisStep
from backend.llm_model import GroqLLM
from backend.db_tools import get_sql_toolkit
from backend.ai_tools import InternalToolkit
from backend.database_workflow import get_hybrid_database_workflow
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langgraph.types import Send
from langchain_tavily import TavilySearch
from langchain.tools import tool


def create_analysis_plan_node(state: State, model: str = None) -> dict:
    """
    Create a detailed multi-step analysis plan using tools for informed planning.
    
    This planner has access to database schema and web search capabilities to create
    informed, dynamic analysis plans based on actual available data and tools.
    
    Args:
        state: The current state containing the user query
        model: Optional model name to use for LLM inference
        
    Returns:
        dict: Contains 'analysis_plan' with structured JSON analysis plan
    """
    
    query = state['query']
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Get database tools for schema inspection
    try:
        sql_toolkit = get_sql_toolkit(llm)
        db_info = sql_toolkit.get_database_info()
    except Exception as e:
        print(f"Warning: Could not get database info: {e}")
        db_info = "Database schema unavailable"
    
    # Create agent with tools for informed planning
    tools = []
    
    # Add database inspection tools
    try:
        sql_toolkit = get_sql_toolkit(llm)
        tools.extend(sql_toolkit.get_tools())
    except Exception as e:
        print(f"Warning: Could not add SQL tools: {e}")
    
    # Add search capability for planning
    try:
        search = TavilySearch()
        # Create a simple search tool function
        def planning_search(query: str) -> str:
            """Search for information to help with analysis planning."""
            result = search.invoke(f"law firm analysis {query} industry benchmarks")
            return str(result)
        
        search_tool = tool(planning_search)
        tools.append(search_tool)
    except Exception as e:
        print(f"Warning: Could not add search tool: {e}")
    
    planning_prompt = """
    You are an expert analysis planner for a law firm with access to database inspection tools and web search.
    
    Your task: Create a JSON analysis plan for this query: {query}
    
    FIRST: Use available tools to inspect the database schema and understand what data is available.
    SECOND: Use search to understand relevant industry context and benchmarks.
    THIRD: Create a dynamic, data-driven analysis plan.
    
    PLANNING PRINCIPLES:
    1. Only plan steps for data that actually exists in the database
    2. Design steps that can be executed independently (for parallel execution)
    3. Include specific SQL concepts or web search terms based on actual capabilities
    4. Focus on actionable insights and comparisons
    
    OUTPUT FORMAT: Return ONLY a valid JSON object with this structure:
    {{
        "plan_id": "unique_plan_id",
        "steps": [
            {{
                "step_id": 1,
                "description": "Clear description of what this step does",
                "specific_query": "Specific SQL query or search terms to use",
                "expected_output": "What this step should produce"
            }}
        ],
        "parallel_groups": [[1,2], [3]],
        "final_objective": "What the complete analysis should achieve"
    }}
    
    STEP DESIGN:
    - Workers have access to both database tools AND web search tools
    - Design steps that can be executed independently (for parallel execution)
    - Include specific SQL concepts or web search terms based on actual capabilities
    - Focus on actionable insights and comparisons
    - Do NOT include synthesis steps - synthesis will be handled separately
    
    Make the plan specific to available data, not generic. Use tools to inform your planning.
    """
    
    # Create agent with tools
    if tools:
        agent = create_react_agent(llm, tools)
        
        try:
            # Run agent with planning prompt
            result = agent.invoke({
                "messages": [HumanMessage(content=planning_prompt.format(query=query))]
            })
            
            # Extract the JSON plan from agent response
            agent_response = result["messages"][-1].content
            analysis_plan = parse_json_plan(agent_response, query)
            
            return {"analysis_plan": analysis_plan}
            
        except Exception as e:
            print(f"Error with tool-enabled planning: {e}")
            # Fallback to simple LLM planning
            return create_simple_llm_plan(query, llm)
    else:
        # No tools available, use simple LLM planning
        return create_simple_llm_plan(query, llm)


def parse_json_plan(agent_response: str, query: str) -> dict:
    """
    Parse JSON plan from agent response.
    
    Args:
        agent_response: Raw response from planning agent
        query: Original user query
        
    Returns:
        dict: Parsed analysis plan or fallback plan
    """
    import json
    import re
    
    try:
        # Try to extract JSON from response
        # Look for JSON block in the response
        json_match = re.search(r'\{.*\}', agent_response, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            plan = json.loads(json_str)
            
            # Validate required fields
            if 'steps' in plan and 'parallel_groups' in plan:
                return plan
        
        # If parsing fails, create fallback
        return create_fallback_plan(query)
        
    except Exception as e:
        print(f"Error parsing JSON plan: {e}")
        return create_fallback_plan(query)


def create_simple_llm_plan(query: str, llm) -> dict:
    """
    Create analysis plan using simple LLM without tools.
    
    Args:
        query: User query
        llm: Language model instance
        
    Returns:
        dict: Contains analysis plan
    """
    
    simple_prompt = f"""
    Create a JSON analysis plan for this law firm query: {query}
    
    Return ONLY valid JSON with this structure:
    {{
        "plan_id": "plan_id",
        "steps": [
            {{
                "step_id": 1,
                "description": "Query relevant database information",
                "specific_query": "General database query for relevant data",
                "expected_output": "Database results"
            }},
            {{
                "step_id": 2,
                "description": "Research industry benchmarks",
                "specific_query": "law firm industry benchmarks analysis",
                "expected_output": "Industry research"
            }}
        ],
        "parallel_groups": [[1, 2]],
        "final_objective": "Provide comprehensive analysis with recommendations"
    }}
    """
    
    try:
        response = llm.invoke(simple_prompt)
        response_content = response.content if hasattr(response, 'content') else str(response)
        plan = parse_json_plan(response_content, query)
        return {"analysis_plan": plan}
    except Exception as e:
        print(f"Error in simple LLM planning: {e}")
        fallback_plan = create_fallback_plan(query)
        return {"analysis_plan": fallback_plan}


# def create_structured_plan(plan_content: str, query: str) -> dict:
#     """
#     DEPRECATED: This function is no longer used. 
#     The new approach uses JSON-based planning with tool access.
#     """
#     pass


def create_fallback_plan(query: str) -> dict:
    """
    Create a simple fallback analysis plan when plan generation fails.
    
    Args:
        query: User query
        
    Returns:
        dict: Basic JSON analysis plan
    """
    
    plan_id = f"fallback_{uuid.uuid4().hex[:8]}"
    
    plan = {
        "plan_id": plan_id,
        "steps": [
            {
                "step_id": 1,
                "description": "Query relevant database information for the analysis",
                "specific_query": f"Analyze database for information related to: {query}",
                "expected_output": "Database query results and analysis"
            },
            {
                "step_id": 2,
                "description": "Search for relevant industry benchmarks and trends",
                "specific_query": f"law firm industry benchmarks {query}",
                "expected_output": "Industry research and benchmarking data"
            }
        ],
        "parallel_groups": [[1, 2]],
        "final_objective": "Provide data-driven analysis with actionable recommendations"
    }
    
    return plan


def parallel_step_executor_node(state: State, model: str = None) -> dict:
    """
    Execute analysis steps using worker nodes with tool access.
    
    This function takes the JSON analysis plan and executes each step using
    specialized worker functions that have access to appropriate tools.
    
    Args:
        state: Current state containing analysis plan
        model: Optional model name to use for LLM inference
        
    Returns:
        dict: Contains execution results from all steps
    """
    
    analysis_plan = state.get('analysis_plan')
    if not analysis_plan:
        return {"error": "No analysis plan found"}
    
    steps = analysis_plan.get('steps', [])
    parallel_groups = analysis_plan.get('parallel_groups', [])
    
    print(f"🔄 Executing analysis plan with {len(steps)} steps in {len(parallel_groups)} parallel groups")
    
    # Track all step results
    all_step_results = {}
    
    # Execute each parallel group
    for group_index, group_step_ids in enumerate(parallel_groups):
        print(f"📋 Executing parallel group {group_index + 1}: steps {group_step_ids}")
        
        # Get steps for this group
        group_steps = [step for step in steps if step['step_id'] in group_step_ids]
        
        # Execute each step in the group using unified worker
        for step in group_steps:
            step_id = step['step_id']
            print(f"  🔧 Executing step {step_id}: {step['description']}")
            
            try:
                # Use unified worker that has access to all tools
                result = unified_worker_node(step, state, all_step_results, model)
                
                all_step_results[step_id] = {
                    "step": step,
                    "result": result,
                    "status": "success"
                }
                
                print(f"    ✅ Step {step_id} completed successfully")
                
            except Exception as e:
                error_msg = f"Step {step_id} failed: {str(e)}"
                print(f"    ❌ {error_msg}")
                
                all_step_results[step_id] = {
                    "step": step,
                    "result": error_msg,
                    "status": "failed"
                }
    
    return {
        "group_execution_results": all_step_results,
        "parallel_execution_complete": True
    }


def unified_worker_node(step: dict, state: State, previous_results: dict, model: str = None) -> str:
    """
    Unified worker node that has access to all tools (database and web search).
    Workers can use any tool combination needed to complete their analysis step.
    
    Args:
        step: Step configuration from JSON plan
        state: Current state
        previous_results: Results from previous steps
        model: Optional model name
        
    Returns:
        str: Analysis results from this step
    """
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Collect all available tools
    tools = []
    
    # Add database tools
    try:
        sql_toolkit = get_sql_toolkit(llm)
        tools.extend(sql_toolkit.get_tools())
    except Exception as e:
        print(f"Warning: Could not add SQL tools: {e}")
    
    # Add search tools
    try:
        search = TavilySearch()
        
        def search_tool_func(query: str) -> str:
            """Search for law firm industry information."""
            result = search.invoke(query)
            return str(result)
        
        search_tool = tool(search_tool_func)
        tools.append(search_tool)
    except Exception as e:
        print(f"Warning: Could not add search tools: {e}")
    
    # Add internal tools
    try:
        internal_toolkit = InternalToolkit()
        tools.extend(internal_toolkit.get_tools())
    except Exception as e:
        print(f"Warning: Could not add internal tools: {e}")
    
    if not tools:
        return "No tools available for analysis"
    
    # Create unified analysis agent
    agent = create_react_agent(llm, tools)
    
    # Create context-aware prompt
    context_info = ""
    if previous_results:
        context_info = "\n\nContext from previous steps:\n"
        for step_id, result_data in previous_results.items():
            if result_data.get('status') == 'success':
                context_info += f"Step {step_id}: {result_data['result'][:200]}...\n"
    
    unified_prompt = f"""
    You are an expert analyst for a law firm with access to database tools, web search, and internal tools.
    
    ANALYSIS STEP TO COMPLETE:
    Description: {step['description']}
    Specific Query Focus: {step.get('specific_query', 'General analysis')}
    Expected Output: {step.get('expected_output', 'Analysis results')}
    
    Original User Query: {state['query']}
    {context_info}
    
    AVAILABLE TOOLS:
    - Database tools: Query firm's internal data, explore schema, run SQL queries
    - Web search tools: Find industry benchmarks, trends, best practices
    - Internal tools: Access date information and other firm-specific utilities
    
    INSTRUCTIONS:
    1. Use the most appropriate tool(s) for this specific analysis step
    2. Combine database insights with external research when relevant
    3. Provide quantitative results with actual numbers where possible
    4. Focus on actionable insights for the law firm
    5. Be specific and data-driven in your analysis
    6. If using database tools, explain what the data means in business context
    7. If using search tools, focus on credible sources and specific benchmarks
    
    Complete this analysis step using the available tools to provide comprehensive insights.
    """
    
    try:
        result = agent.invoke({
            "messages": [HumanMessage(content=unified_prompt)]
        })
        
        return result["messages"][-1].content
        
    except Exception as e:
        return f"Unified worker failed: {str(e)}"


def synthesis_analysis_node(state: State, model: str = None) -> dict:
    """
    Separate node for synthesizing results from all analysis steps.
    This node runs after all parallel steps are complete and cannot run in parallel.
    
    Args:
        state: Current state with all execution results
        model: Optional model name
        
    Returns:
        dict: Synthesized analysis with insights and recommendations
    """
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Get all execution results
    execution_results = state.get('group_execution_results', {})
    
    if not execution_results:
        return {"synthesis_result": "No analysis results available for synthesis"}
    
    # Collect all successful results for synthesis
    synthesis_data = []
    
    for step_id, result_data in execution_results.items():
        if result_data.get('status') == 'success':
            step_info = result_data.get('step', {})
            step_result = result_data.get('result', '')
            
            synthesis_data.append({
                "step_id": step_id,
                "description": step_info.get('description', ''),
                "result": step_result
            })
    
    if not synthesis_data:
        return {"synthesis_result": "No successful analysis results available for synthesis"}
    
    # Format synthesis data
    formatted_data = []
    for data in synthesis_data:
        formatted_data.append(f"""
== Step {data['step_id']} ==
Description: {data['description']}
Results: {data['result']}
""")
    
    synthesis_prompt = f"""
    You are a strategic business analyst for a law firm. Synthesize the following analysis results:
    
    Original Query: {state['query']}
    
    ANALYSIS RESULTS TO SYNTHESIZE:
    {''.join(formatted_data)}
    
    SYNTHESIS REQUIREMENTS:
    1. **Executive Summary**: Key findings in 2-3 sentences
    2. **Data-Driven Insights**: Compare internal performance vs industry benchmarks where available
    3. **Strengths & Opportunities**: What the firm does well and where to improve
    4. **Specific Recommendations**: Actionable steps with priorities
    5. **Implementation Guidance**: How to act on these insights
    6. **Success Metrics**: How to measure progress
    
    Format your response with clear sections and specific, actionable insights.
    Focus on strategic value and business impact for the law firm.
    Ensure recommendations are practical and achievable.
    """
    
    try:
        response = llm.invoke(synthesis_prompt)
        synthesis_result = response.content if hasattr(response, 'content') else str(response)
        
        return {"synthesis_result": synthesis_result}
        
    except Exception as e:
        return {"synthesis_result": f"Synthesis failed: {str(e)}"}


def consolidate_analysis_node(state: State, model: str = None) -> dict:
    """
    Consolidate all analysis results into a comprehensive final answer.
    Now works with the separate synthesis node results.
    
    Args:
        state: Current state with synthesis results
        model: Optional model name
        
    Returns:
        dict: Consolidated analysis results
    """
    
    # Get synthesis result from the separate synthesis node
    synthesis_result = state.get('synthesis_result', '')
    
    if synthesis_result:
        # Use synthesis result as the main answer
        consolidated_answer = synthesis_result
    else:
        # Fallback: combine all successful execution results
        execution_results = state.get('group_execution_results', {})
        all_results = []
        for step_id, result_data in execution_results.items():
            if result_data.get('status') == 'success':
                all_results.append(result_data.get('result', ''))
        
        consolidated_answer = "\n\n".join(all_results) if all_results else "No analysis results available"
    
    return {
        "analysis_synthesis": consolidated_answer,
        "analysis_complete": True
    }


def final_analysis_answer_node(state: State, model: str = None) -> dict:
    """
    Format the final analysis answer in a professional, structured format.
    
    Args:
        state: Current state with analysis synthesis
        model: Optional model name
        
    Returns:
        dict: Final formatted answer
    """
    
    analysis_synthesis = state.get('analysis_synthesis', '')
    
    if not analysis_synthesis:
        return {"answer": "Analysis completed but no synthesis results available."}
    
    # Format the final answer
    final_answer = f"""# Deep Analysis Results

{analysis_synthesis}

---
*This analysis was generated using a multi-step approach combining internal firm data with industry research and benchmarks.*
"""
    
    return {"answer": final_answer}
