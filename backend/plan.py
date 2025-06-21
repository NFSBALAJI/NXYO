from backend.Prompts import PLAN_TO_ANSWER, PLAN_TO_ANSWER_V2
from backend.llm_model import GroqLLM
from backend.state import State, QueryPlan
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langchain_core.output_parsers import JsonOutputParser
from .utils import get_description_from_role_json
from .db_tools import get_sql_toolkit
from langgraph.types import interrupt
def create_plan_to_answer_query(state: State, model:str=None):
    plan_schema = [
        ResponseSchema(name="steps", description="List of steps in the query plan", type="array",
                       sub_schema=[
                           ResponseSchema(name="description", description="Description of the step"),
                           ResponseSchema(name="reasoning", description="Reasoning for the step"),
                           ResponseSchema(name="action_items", description="List of action items for the step", type="array")
                       ]
                       )
    ]
    output_parser = StructuredOutputParser.from_response_schemas(plan_schema)
    format_instructions = output_parser.get_format_instructions()
    prompt = PromptTemplate(
        template=PLAN_TO_ANSWER,
        input_variables=["query","role","description"],
        partial_variables={"format_instructions": format_instructions}
    )
    if not model:
        llm = GroqLLM().get_model().with_structured_output(QueryPlan)
    else:
        llm = GroqLLM(model).get_model().with_structured_output(QueryPlan)
    chain = prompt | llm
    response = chain.invoke({"query": state['query'],"role": state['role'], "description": get_description_from_role_json(state["role"])})
    return {"plan": response}

def create_plan_to_answer_query_v2(state: State, model:str=None):
    plan_schema = [
        ResponseSchema(name="steps", description="List of steps in the query plan", type="array",
                       sub_schema=[
                           ResponseSchema(name="description", description="Description of the step")
                       ]
                       )
    ]
    output_parser = StructuredOutputParser.from_response_schemas(plan_schema)
    format_instructions = output_parser.get_format_instructions()
    prompt = PromptTemplate(
        template=PLAN_TO_ANSWER_V2,
        input_variables=["query","role","description"],
        partial_variables={"format_instructions": format_instructions}
    )
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    prompt_str = PLAN_TO_ANSWER_V2.format(role=state['role'], description=get_description_from_role_json(state["role"]))
    agen_exec = create_react_agent(llm,
                                   tools=get_sql_toolkit(llm).get_tools(),
                                   prompt=prompt_str,
                                   response_format=QueryPlan)
    query_with_format_inst = state['query'] + "\n .format output as as per response format.\n Make sure final answer just contains json and no additional explanation."
    response = agen_exec.invoke({'messages': [HumanMessage(content=query_with_format_inst)]})
    messages = response["messages"]
    if isinstance(messages[-1], AIMessage):
        res = messages[-1]
        desc = res.content
    else:
        desc = "No Response"
    desc = desc.lstrip('```json').rstrip('`')
    json_parser = JsonOutputParser(pydantic_object=QueryPlan)
    return {"plan": json_parser.parse(desc)}

def get_user_input_and_improve_plan(state: State, model: str = None) -> dict:
    from langgraph.types import interrupt
    value = interrupt({
        "text_to_revise":state["plan"]
    })
    return {
        "plan": value
    }


def human_in_the_loop(state: State, model: str = None) -> dict:
    """
    This function is a placeholder for human in the loop interaction.
    It can be used to get user input or feedback on the plan.
    """
    
    human_input = interrupt({"messages": state["messages"]})
    # When resumed, human_input will contain the human's response
    state["messages"].append({"role": "human", "content": human_input["data"]})
    return state