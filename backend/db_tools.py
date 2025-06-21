from backend.llm_model import GroqLLM
from backend.oracle_db import OracleDB
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from sqlalchemy import create_engine

def get_sql_toolkit(llm):
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    return SQLDatabaseToolkit(db=db, llm=llm)

def get_db_dialect():
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    return db.dialect

def get_info_from_db(state, model:str=None):
    from backend.Prompts import GET_INFO_FROM_DB_PROMPT
    from langchain_core.messages import HumanMessage, AIMessage
    from langgraph.prebuilt import create_react_agent
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    dialect = get_db_dialect()
    agent_exec = create_react_agent(llm,
                                    prompt=GET_INFO_FROM_DB_PROMPT.format(dialect=dialect,tok_k=100),
                                    tools = toolkit.get_tools())
    message = HumanMessage(content=state['query'])
    output = agent_exec.invoke({"messages": [message]})
    messages = output['messages']
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    return {'complete_context': content}
