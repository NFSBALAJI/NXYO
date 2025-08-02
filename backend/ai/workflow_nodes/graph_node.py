from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import CREATE_CHART_PROMPT
from backend.streaming.state import State
from langchain_core.prompts import PromptTemplate


def create_grpah_node(state: State):
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=CREATE_CHART_PROMPT,
        input_variables=["context"]
    )
    chain = prompt | llm
    response = chain.invoke({"context": state['complete_context']})
    return {"graph": response.content} 