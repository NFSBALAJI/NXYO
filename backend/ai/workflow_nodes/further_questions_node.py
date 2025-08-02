from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.streaming.state import State
from langchain_core.prompts import PromptTemplate


def further_questions_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=SUGGEST_FURTHER_QUESTIONS_PROMPT,
        input_variables=["question", "answer"]
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'], "answer": state['answer']})
    return {"further_questions": response.content} 