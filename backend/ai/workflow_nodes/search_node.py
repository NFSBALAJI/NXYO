import os
from typing import Dict
from backend.ai.llm_model import GroqLLM
from langchain_core.prompts import PromptTemplate
from tavily import TavilyClient


def answer_query_with_search_context(state: dict) -> dict:
    """
    Uses Tavily search results as context to generate a response using LLM.
    Args:
        state (State): Current state containing the query
    Returns:
        dict: Updated state with search results and response
    """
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