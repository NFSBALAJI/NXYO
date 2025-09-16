from backend.ai.Prompts import CATEGORY_PROMPT, QUERY_TYPE_PROMPT, VALIDATOR_NODE_PROMPT, Role_Decision
from backend.ai.llm_model import GroqLLM
from backend.logging.logging_config import get_component_logger
from backend.streaming.state import State, Category, FirmRole, QueryType
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain_core.prompts import PromptTemplate

# Initialize logger for exploration module
category_decision_logger = get_component_logger("category_decision")

def make_category_decision(state: State, model:str=None):
    
    category_schema = [ResponseSchema(name="step", description="The category of the query")]
    output_parser = StructuredOutputParser.from_response_schemas(category_schema)
    format_instructions = output_parser.get_format_instructions()
    prompt = PromptTemplate(
        template=CATEGORY_PROMPT,
        input_variables=["query"],
        partial_variables={"format_instructions": format_instructions}
    )
    if not model:
        llm = GroqLLM().get_model().with_structured_output(Category)
    else:
        llm = GroqLLM(model).get_model().with_structured_output(Category)
    chain = prompt | llm
    output = chain.invoke({"query": state['query']})
    print(f"Category output {output}")
    category = output.step
    
    # Return both the category decision and the cleared state variables
    return {
        "category": category, 
        "graph": '',
        "critique_on_report_selection": "",
        "selected_reports": "",
        "answer": "",
        "complete_context": "",
    }

def make_query_type_decision(state: State, model:str=None):
    query_type_schema = [ResponseSchema(name="type", description="The type of the query")]
    output_parser = StructuredOutputParser.from_response_schemas(query_type_schema)
    format_instructions = output_parser.get_format_instructions()
    prompt = PromptTemplate(
        template=QUERY_TYPE_PROMPT,
        input_variables=["query"],
        partial_variables={"format_instructions": format_instructions}
    )
    if not model:
        llm = GroqLLM().get_model().with_structured_output(QueryType)
    else:
        llm = GroqLLM(model).get_model().with_structured_output(QueryType)
    chain = prompt | llm
    output = chain.invoke({"query": state['query']})
    category = output.type
    return {"query_type": category}

def choose_role_to_answer_query(state: State, model:str=None):
    role_schema = [ResponseSchema(name="role", description="The role of the person in the law firm")]
    output_parser = StructuredOutputParser.from_response_schemas(role_schema)
    format_instructions = output_parser.get_format_instructions()
    prompt = PromptTemplate(
        template=Role_Decision,
        input_variables=["query"],
        partial_variables={"format_instructions": format_instructions}
    )
    if not model:
        llm = GroqLLM().get_model().with_structured_output(FirmRole)
    else:
        llm = GroqLLM(model).get_model().with_structured_output(FirmRole)
    chain = prompt | llm
    output = chain.invoke({"query": state['query']})
    role = output.role
    category_decision_logger.info(f"Chosen role for query '{state['query']}': {role}")
    return {"role": role}

def validate_output_of_query(state: State):
    logger = get_component_logger("validate_output_of_query", thread_id=state['thread_id'], user_id=state['user_id'])
    """
    Validate the output to make sure there is not hallucination or invalid response.
    """
    final_answer = state['answer']
    query= state['query']
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=VALIDATOR_NODE_PROMPT,
        input_variables=["query", "context"],
    )
    chain = prompt | llm
    response = chain.invoke({"query": query, "context": final_answer})
    if response.content == "VALID":
        return {"is_valid": True}
    else:
        logger.error(f"Invalid output of query: {response.content}")
        return {"is_valid": False, "error": response.content.split(",")[1]}
    
def retrun_fall_back(state: State):
    """
    Return a fallback response in case of an error.
    """
    return {"error": "An error occurred while processing the query. Please try again later." + state.get("error", "")}