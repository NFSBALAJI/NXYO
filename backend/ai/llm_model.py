import logging
from typing import Any, Dict, Type, List
from langchain.output_parsers import StructuredOutputParser,ResponseSchema
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os
from langchain_openai.embeddings.base import OpenAIEmbeddings
import openai
import numpy as np

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

# Load environment variables from .env file
load_dotenv()

# Make environment variables available at module level
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

class GroqLLM:
    def __init__(self, model_name: str = "meta-llama/llama-4-maverick-17b-128e-instruct"):
        """
        Initialize the GroqLLM class.

        Args:
            model_name (str): The name of the Groq model to use. Defaults to mixtral-8x7b-32768.
        """
        self.model = ChatGroq(
            model_name=model_name,
            temperature=0.1,
            max_tokens=4096,
        )
        self.open_ai_model = ChatOpenAI(
            model_name="gpt-4.1-2025-04-14",
            temperature=0.1,
            max_tokens=4096,
            openai_api_key=OPENAI_API_KEY,
            stream_usage=True,  # Enable token usage tracking in streaming
        )
        reasoning = {
                "effort": "medium",  # 'low', 'medium', or 'high'
        }
        self.open_ai_gpt5_model = ChatOpenAI(
            model_name="gpt-5-2025-08-07",
            max_tokens=4096,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning,
            stream_usage=True,  # Enable token usage tracking in streaming
        )
        
        self.open_o4mini_ai_model = ChatOpenAI(
            model_name="o4-mini-2025-04-16",
            max_tokens=10000,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning,
            stream_usage=True,  # Enable token usage tracking in streaming
        )
        self.open_gpt_5_mini_ai_model = ChatOpenAI(
            model_name="gpt-5-mini-2025-08-07",
            max_tokens=10000,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning,
            stream_usage=True,  # Enable token usage tracking in streaming
        )
        self.open_gpt_5_ai_model = ChatOpenAI(
            model_name="gpt-5-2025-08-07",
            max_tokens=10000,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning,
            stream_usage=True,  # Enable token usage tracking in streaming
        )
        
        # Initialize OpenAI client for embeddings
        if OPENAI_API_KEY:
            self.openai_client = openai.OpenAI(api_key=OPENAI_API_KEY)
        else:
            self.openai_client = None

    def get_model(self):
        return self.open_ai_model
    
    def get_o4mini_ai_model(self):
        return self.open_o4mini_ai_model

    def get_gpt_5_mini_ai_model(self):
        return self.open_gpt_5_mini_ai_model

    def get_gpt_5_ai_model(self):
        return self.open_gpt_5_ai_model
    
    def get_structured_response(
        self,
        output_schema: Type[BaseModel],
        prompt_template: str,
        query: str
    ) -> Dict[str, Any]:
        """
        Generate a structured response using the Groq model.

        Args:
            output_schema (Dict[str, Any]): The expected structure of the output.
            prompt_template (str): The template for the prompt.
            query (str): The user's query.

        Returns:
            Dict[str, Any]: The structured response matching the output_schema.
        """
        try:
            # Create the output parser
            parser = StructuredOutputParser.from_json_schema(output_schema)
            format_instructions = parser.get_format_instructions()

            # Create the prompt template
            prompt = PromptTemplate(
                template=prompt_template + "\n{format_instructions}\n{query}",
                input_variables=["query"],
                partial_variables={"format_instructions": format_instructions}
            )

            # Generate the formatted prompt
            formatted_prompt = prompt.format(query=query)

            # Get the response from the model
            response = self.model.with_structured_output(output_schema)

            # Parse the response
            structured_response = parser.parse(response.content)
            return structured_response

        except OutputParserException as e:
            return {"error": f"Failed to parse response: {str(e)}"}
        except Exception as e:
            return {"error": f"An error occurred: {str(e)}"}

    def set_model(self, model_name: str, temperature: float = 0.1, max_tokens: int = 4096) -> None:
            """
            Change the Groq model configuration.

            Args:
                model_name (str): The name of the new Groq model to use.
                temperature (float): The sampling temperature to use. Defaults to 0.1.
                max_tokens (int): The maximum number of tokens to generate. Defaults to 4096.
            """
            self.model = ChatGroq(
                model_name=model_name,
                temperature=temperature,
                max_tokens=max_tokens,
            )
    
    def get_embeddings_model(self):
        return OpenAIEmbeddings(model="text-embedding-3-small")

    @staticmethod
    def fetch_llm_response_gpt4(res: dict) -> str:
        messages = res['messages']
        
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        return final_answer

    @staticmethod
    def fetch_llm_response_gpt5(res: dict, logger: logging.Logger) -> str:
        messages = res['messages']
            
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"

        if final_answer and isinstance(final_answer, list) and 'text' in final_answer[0]:
            text_content = final_answer[0]['text']
            logger.info(f"Final answer extracted: {len(text_content)} characters")
        else:
            text_content = final_answer
        return text_content