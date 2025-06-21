from backend.Prompts import CATEGORY_PROMPT, QUERY_TYPE_PROMPT, Role_Decision
from backend.llm_model import GroqLLM
from backend.state import State, Category, FirmRole, QueryType
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain_core.prompts import PromptTemplate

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
    category = output.step
    return {"category": category}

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
    return {"role": role}
