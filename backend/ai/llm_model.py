from typing import Any, Dict, Type, List
from langchain.output_parsers import StructuredOutputParser,ResponseSchema
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os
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
        )
        reasoning = {
                "effort": "medium",  # 'low', 'medium', or 'high'
        }
        self.open_ai_gpt5_model = ChatOpenAI(
            model_name="gpt-5-2025-08-07",
            max_tokens=4096,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning
        )
        
        self.open_o4mini_ai_model = ChatOpenAI(
            model_name="o4-mini-2025-04-16",
            max_tokens=4096,
            openai_api_key=OPENAI_API_KEY,
            reasoning=reasoning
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
    
    def create_embeddings(self, texts: List[str], model: str = "text-embedding-3-small") -> List[List[float]]:
        """
        Create embeddings using OpenAI's embedding API.
        
        Args:
            texts (List[str]): List of texts to embed
            model (str): The embedding model to use. Defaults to "text-embedding-3-small"
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        if not self.openai_client:
            raise ValueError("OpenAI client not initialized. Please check OPENAI_API_KEY environment variable.")
        
        # Validate input
        if not texts:
            raise ValueError("No texts provided for embedding")
        
        # Filter out empty strings
        valid_texts = [text.strip() for text in texts if text and text.strip()]
        if not valid_texts:
            raise ValueError("No valid texts found after filtering")
        
        try:
            response = self.openai_client.embeddings.create(
                model=model,
                input=valid_texts
            )
            
            # Extract embeddings from response
            embeddings = [embedding.embedding for embedding in response.data]
            return embeddings
            
        except Exception as e:
            raise Exception(f"Failed to create embeddings: {str(e)}")
    
    def create_single_embedding(self, text: str, model: str = "text-embedding-3-small") -> List[float]:
        """
        Create embedding for a single text using OpenAI's embedding API.
        
        Args:
            text (str): Text to embed
            model (str): The embedding model to use. Defaults to "text-embedding-3-small"
            
        Returns:
            List[float]: Embedding vector
        """
        embeddings = self.create_embeddings([text], model)
        return embeddings[0] if embeddings else []
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1 (List[float]): First embedding vector
            embedding2 (List[float]): Second embedding vector
            
        Returns:
            float: Cosine similarity score between 0 and 1
        """
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
            return float(similarity)
            
        except Exception as e:
            raise Exception(f"Failed to calculate similarity: {str(e)}")

    @staticmethod
    def fetch_llm_response_gpt4(res: dict) -> str:
        messages = res['messages']
        
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        return final_answer

    @staticmethod
    def fetch_llm_response_gpt5(res: dict) -> str:
        messages = res['messages']
            
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"

        if final_answer and isinstance(final_answer, list) and 'text' in final_answer[0]:
            text_content = final_answer[0]['text']
        else:
            text_content = final_answer
        return text_content