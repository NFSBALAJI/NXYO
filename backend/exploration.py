from typing import List
from backend.llm_model import GroqLLM
from backend.Prompts import CREATE_REPORT_SECTIONS_PROMPT, WORKER_PROMPT, FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT, CREATE_CHART_PROMPT, PLAN_AND_ANSWER_PROMPT, SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.state import Section, WorkerState, State
from .db_tools import get_sql_toolkit
from langchain_tavily import TavilySearch
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langgraph.types import Send
from langchain_core.output_parsers import JsonOutputParser
from backend.oracle_db import OracleDB
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain.agents.agent_types import AgentType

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
    res = agent_exec.invoke({'messages':messages})
    messages = res['messages']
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
        input_variables=["context","question"],
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'],"context": state['complete_context']})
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

def create_planned_answer_node(state: State):
    llm = GroqLLM().get_model()
    sql_toolkit = get_sql_toolkit(llm)
    tavily_tool = TavilySearch(max_results=5,topic="general")
    tools = [tavily_tool]
    tools.extend(sql_toolkit.get_tools())
    from backend.workflow_methods import current_date_tool
    tools.append(current_date_tool)
    from .utils import get_description_from_role_json
    agent_exec = create_react_agent(llm, tools=tools, prompt=PLAN_AND_ANSWER_PROMPT.format(role=state['role'], description=get_description_from_role_json(state["role"])))
    message = HumanMessage(content=state['query'])
    output = agent_exec.invoke({"messages": [message]})
    messages = output['messages']
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    return {"answer": content}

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
def database_node(state):
    
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    question = state['query']
    from backend.llm_model import GroqLLM
    llm = GroqLLM().get_model()
    sql_agent = create_sql_agent(llm=llm, db=db, agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,top_k=50000,verbose=True)
    res = sql_agent.invoke({'input': f"""
    You are an agent designed to interact with a SQL database.
Given an input question, create a syntactically correct {db.dialect} query to run,
then look at the results of the query and return the answer. Unless the user
specifies a specific number of examples they wish to obtain.

You can order the results by a relevant column. 
Never query for all the columns from a specific table,only ask for the relevant columns given the question. 
The amounts in revenue table are individual amounts not total amounts. So MAKE SURE to sum them up. DO NOT SKIP THIS.
When considering collection amounts take discount into account. use billed time amount from revenue unless otherwise specified.

If rate is being calculated use percentage instead of floats.

You MUST double check your query before executing it. If you get an error while
executing a query, rewrite the query and try again.

You MUST double check all calculated values in final answer. 
If you get any incorrect calculated values, do not include them in the final answer.

DO NOT make any DML statements (INSERT, UPDATE, DELETE, DROP etc.) to the
database.

To start you should ALWAYS look at the tables in the database to see what you
can query. Do NOT skip this step.

Make sure the answer to question is formatted in markdown format.
     Question:\n {question}\n
"""})
    print("#############################\n", res['output'], "\n#############################")
    return {"complete_context": res['output']}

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