from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT
from backend.streaming.state import State
from langchain_core.prompts import PromptTemplate
from backend.core.utils import get_description_from_role_json


def final_answer_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_PROMPT,
        input_variables=["context","role", "description"],
    )
    chain = prompt | llm
    
    # Get role with safe access - should be set by choose_role_to_answer_query
    role = state.get('role')
    if not role:
        return {"answer": "Error: Role not specified. The choose_role_to_answer_query node must be executed first."}
    
    response = chain.invoke({"context": state['complete_context'],"role": role, "description": get_description_from_role_json(role)})
    return {"answer": response.content}


def final_answer_node_data_base(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_DATABASE_PROMPT,
        input_variables=["context","question", "role", "description"],
    )
    chain = prompt | llm
    
    # Get role with safe access - should be set by choose_role_to_answer_query
    role = state.get('role')
    if not role:
        return {"answer": "Error: Role not specified. The choose_role_to_answer_query node must be executed first."}
    
    response = chain.invoke({"question": state['query'],"context": state['complete_context'],"role": role, "description": get_description_from_role_json(role)})
    return {"answer": response.content} 