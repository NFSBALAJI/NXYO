from typing import List, Any, Dict, Optional
from backend.ai_tools import InternalToolkit
from backend.llm_model import GroqLLM
from backend.Prompts import CREATE_REPORT_SECTIONS_PROMPT, DATA_BASE_NODE_PROMPT, THINGS_TOCONSIDER_FOR_DB, THINGS_TOCONSIDER_FOR_DB_OPTIMIZED, WORKER_PROMPT, FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT, CREATE_CHART_PROMPT, PLAN_AND_ANSWER_PROMPT, SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.state import Section, WorkerState, State
from backend.utils import get_description_from_role_json
from .db_tools import get_sql_toolkit
from langchain_tavily import TavilySearch
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langchain.agents import AgentExecutor
from langgraph.types import Send
from langchain_core.output_parsers import JsonOutputParser
from backend.oracle_db import OracleDB
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain.agents.agent_types import AgentType
from langchain_core.globals import set_verbose, set_debug
from langchain_core.callbacks import CallbackManager, StdOutCallbackHandler

set_verbose(True)

def explorer_node(state: WorkerState, model: str = None) -> dict:
    from sqlalchemy import create_engine
    from backend.oracle_db import OracleDB
    from langchain_community.utilities import SQLDatabase
    from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    step = state['step']
    llm = GroqLLM(model).get_model() if model else GroqLLM().get_model()
    sql_toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tavily_tool = TavilySearch(max_results=5,topic="general")
    tools = [tavily_tool]
    tools.extend(sql_toolkit.get_tools())
    agent_exec = create_react_agent(llm,tools=tools,prompt=WORKER_PROMPT)
    query = (f"You are given a task to do the analysis based on context. Context is a one step of a plan to answer query for a law firm. "
             f"Make sure to make answer lawyer friendly."
             f"Given this context:\nDescription: {step.description} \n Analyze this information and provide relevant insights."
             f"When providing insights make sure to include relevant links. Also provide examples wherever possible. "
             f"If there are any industry standard practises include those as well. The analysis should be limited to 200 to 300 words. ")
    messages = [HumanMessage(content=query)]
    res = agent_exec.invoke({'messages':messages},{'recursion_limit': 40})
    
    if isinstance(messages[-1], AIMessage):
        desc = messages[-1].content
    else:
        desc = "No Response"
    return {"completed_steps": [desc]}

def assign_steps_node(state :State):
    from langgraph.types import Send
    return [Send("explorer_node",{'step' : s }) for s in state['plan'].steps]

def synthesizer_node(state: State) -> dict:
    completed_context = "\n".join(state["completed_steps"])
    return {"complete_context": completed_context}

def final_answer_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_PROMPT,
        input_variables=["context","role", "description"],
    )
    from .utils import get_description_from_role_json
    chain = prompt | llm
    response = chain.invoke({"context": state['complete_context'],"role": state['role'], "description": get_description_from_role_json(state["role"])})
    return {"answer": response.content}

def final_answer_node_data_base(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_DATABASE_PROMPT,
        input_variables=["context","question", "role", "description"],
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'],"context": state['complete_context'],"role": state['role'], "description": get_description_from_role_json(state["role"])})
    return {"answer": response.content}

def create_grpah_node(state: State):
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=CREATE_CHART_PROMPT,
        input_variables=["context"]
    )
    chain = prompt | llm
    response = chain.invoke({"context": state['complete_context']})
    return {"graph": response.content}

def create_planned_answer_node(state: State) -> dict:
    """
    Synchronous planning node that creates analysis using agent execution.
    Reverted from async implementation for better stability.
    """
    llm = GroqLLM().get_model()
    sql_toolkit = get_sql_toolkit(llm)
    tavily_tool = TavilySearch(max_results=8, topic="general", country="us")
    interal_toolkit = InternalToolkit()
    tools = [tavily_tool]
    tools.extend(sql_toolkit.get_tools())
    tools.extend(interal_toolkit.get_tools())
    
    from .utils import get_description_from_role_json, retry_on_rate_limit
    
    agent_exec = create_react_agent(
        llm, 
        tools=tools, 
        prompt=PLAN_AND_ANSWER_PROMPT.format(
            role=state['role'], 
            description=get_description_from_role_json(state["role"]),
            database_considerations=THINGS_TOCONSIDER_FOR_DB_OPTIMIZED
        )
    )
    
    try:
        message = HumanMessage(content=state['query'])
        
        # Use synchronous invoke with retry logic
        output = retry_on_rate_limit(
            agent_exec.invoke,
            {"messages": [message]},
            {'recursion_limit': 40}
        )
        
        messages = output['messages']
        for msg in messages:
            print(msg)
            
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Log messages for debugging
        print("#############################\n", final_answer, "\n#############################")
        
        return {"complete_context": final_answer}
        
    except Exception as e:
        print(f"Error in create_planned_answer_node: {str(e)}")
        return {"complete_context": f"Error processing analysis query: {str(e)}"}

def further_questions_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=SUGGEST_FURTHER_QUESTIONS_PROMPT,
        input_variables=["question", "answer"]
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'], "answer": state['answer']})
    return {"further_questions": response.content}

def create_sections_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    agent_exec = create_react_agent(llm, prompt=CREATE_REPORT_SECTIONS_PROMPT, tools=get_sql_toolkit(llm).get_tools())
    response = agent_exec.invoke({"messages": [HumanMessage(content=state['query'])]})
    messages = response['messages']
    parser = JsonOutputParser()
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    return {"sections": parser.parse(content)}



"""TODO: customer_contacts table has PII information.
matter_activities exclude flag y or n.
"""
def database_node(state) -> dict:
    """
    Synchronous database node that executes SQL queries and returns complete_context.
    """
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    question = state['query']
    from backend.llm_model import GroqLLM
    from .utils import retry_on_rate_limit
    
    llm = GroqLLM().get_model()
    internal_toolkit = InternalToolkit()
    tools = internal_toolkit.get_tools()
    tools.extend(get_sql_toolkit(llm).get_tools())

    sql_agent = create_react_agent(llm, tools=tools, 
                                   prompt=DATA_BASE_NODE_PROMPT.format(dialect=db.dialect, db_considerations=THINGS_TOCONSIDER_FOR_DB_OPTIMIZED))

    try:
        message = HumanMessage(content=question)
        
        # Use retry mechanism for rate limit handling
        res = retry_on_rate_limit(
            sql_agent.invoke, 
            {'messages': [message]}, 
            {'recursion_limit': 40}
        )
        messages = res['messages']
        
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Log messages for debugging
        print("#############################\n", final_answer, "\n#############################")
        
        return {"complete_context": final_answer}
        
    except Exception as e:
        print(f"Error in database_node: {str(e)}")
        return {"complete_context": f"Error processing database query: {str(e)}"}

def answer_query_with_search_context(state: dict) -> dict:
    """
    Uses Tavily search results as context to generate a response using LLM.
    Args:
        state (State): Current state containing the query
    Returns:
        dict: Updated state with search results and response
    """
    from backend.llm_model import GroqLLM
    from tavily import TavilyClient
    from langchain_core.prompts import PromptTemplate
    import os
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    llm = GroqLLM().get_model()
    client = TavilyClient(api_key=TAVILY_API_KEY)
    search_results = client.search(state['query'])
    context = search_results["results"]
    prompt = PromptTemplate(
        template="Use the following context to answer the query:\nContext: {context}\nQuery: {query}",
        input_variables=["query", "context"]
    )
    chain = prompt | llm
    response = chain.invoke({"query": state['query'], "context": context})
    return {"answer": response.content}