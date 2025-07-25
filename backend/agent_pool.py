"""
Agent Pool for React Agent Caching
Optimizes agent creation by caching initialized React agents.
Agents are stateless and reused across different questions without conversation context.
"""

import time
from typing import Dict, Any, List
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
from backend.llm_model import GroqLLM
from backend.Prompts import DATA_BASE_NODE_PROMPT, DATABASE_USAGE_GUIDELINES, PLAN_AND_ANSWER_PROMPT, CREATE_REPORT_SECTIONS_PROMPT, PLAN_AND_ANSWER_PROMPT_V2, PLAN_AND_ANSWER_PROMPT_V4, THINGS_TOCONSIDER_FOR_DB_OPTIMIZED
from backend.utils import get_description_from_role_json


class AgentPool:
    """Singleton agent pool for caching React agents without conversation memory"""
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._database_agent = None
            self._planned_answer_agents = {}  # Cache per role
            self._sections_agent = None
            AgentPool._initialized = True
    
    def get_database_agent(self, tools, db_dialect="oracle"):
        """Get cached database agent"""
        if self._database_agent is None:
            print(f"[Agent Pool] Creating database React agent...")
            start_time = time.time()
            
            llm = GroqLLM().get_model()
            self._database_agent = create_react_agent(
                llm, 
                tools=tools,
                prompt=DATA_BASE_NODE_PROMPT.format(
                    dialect=db_dialect, 
                    db_considerations=DATABASE_USAGE_GUIDELINES
                )
            )
            
            agent_time = time.time() - start_time
            print(f"[Agent Pool] Database agent created in {agent_time:.2f}s")
        
        return self._database_agent
    
    def get_planned_answer_agent(self, tools, role="default"):
        """Get cached planned answer agent for specific role"""
        if role not in self._planned_answer_agents:
            print(f"[Agent Pool] Creating planned answer React agent for role: {role}...")
            start_time = time.time()
            
            llm = GroqLLM().get_o4mini_ai_model()
            self._planned_answer_agents[role] = create_react_agent(
                llm,
                tools=tools,
                prompt=PLAN_AND_ANSWER_PROMPT_V4.format(
                    role=role,
                    description=get_description_from_role_json(role),
                    database_considerations=DATABASE_USAGE_GUIDELINES
                )
            )
            
            agent_time = time.time() - start_time
            print(f"[Agent Pool] Planned answer agent for role '{role}' created in {agent_time:.2f}s")
        
        return self._planned_answer_agents[role]
    
    def get_sections_agent(self, tools):
        """Get cached sections agent"""
        if self._sections_agent is None:
            print(f"[Agent Pool] Creating sections React agent...")
            start_time = time.time()
            
            llm = GroqLLM().get_model()
            self._sections_agent = create_react_agent(
                llm,
                tools=tools,
                prompt=CREATE_REPORT_SECTIONS_PROMPT
            )
            
            agent_time = time.time() - start_time
            print(f"[Agent Pool] Sections agent created in {agent_time:.2f}s")
        
        return self._sections_agent
    
    def clear_cache(self):
        """Clear all cached agents (for testing/debugging)"""
        self._database_agent = None
        self._planned_answer_agents = {}
        self._sections_agent = None
        print("[Agent Pool] Agent cache cleared")
    
    def initialize_eagerly_with_tools(self, tools, db_dialect="oracle"):
        """Initialize agents eagerly at application startup"""
        print("[Agent Pool] Starting eager agent initialization...")
        startup_start = time.time()
        
        # Pre-create the most commonly used agents
        print("[Agent Pool] Creating database agent...")
        self.get_database_agent(tools, db_dialect)
        
        print("[Agent Pool] Creating sections agent...")
        self.get_sections_agent(tools)
        
        # Pre-create planned answer agent for default role
        print("[Agent Pool] Creating planned answer agent for default role...")
        self.get_planned_answer_agent(tools, "default")
        
        startup_time = time.time() - startup_start
        print(f"[Agent Pool] Eager agent initialization completed in {startup_time:.2f}s")
        print("[Agent Pool] ✅ Agents ready for immediate use!")
    
    # New convenience methods for stateless execution
    def execute_database_query(self, question: str, tools, db_dialect="oracle", previous_messages=None):
        """Execute a database question using cached agent (stateless)"""
        agent = self.get_database_agent(tools, db_dialect)
        
        # Build messages array
        messages = []
        if previous_messages:
            messages.extend(previous_messages)
        messages.append(HumanMessage(content=question))
        
        # Execute without thread_id for stateless operation
        return agent.invoke({"messages": messages})
    
    def execute_planned_answer(self, question: str, tools, role="default", previous_messages=None):
        """Execute a planned answer question using cached agent (stateless)"""
        agent = self.get_planned_answer_agent(tools, role)
        
        # Build messages array
        messages = []
        if previous_messages:
            messages.extend(previous_messages)
        messages.append(HumanMessage(content=question))
        
        # Execute without thread_id for stateless operation
        return agent.invoke({"messages": messages})
    
    def execute_sections_generation(self, question: str, tools, previous_messages=None):
        """Execute sections generation using cached agent (stateless)"""
        agent = self.get_sections_agent(tools)
        
        # Build messages array
        messages = []
        if previous_messages:
            messages.extend(previous_messages)
        messages.append(HumanMessage(content=question))
        
        # Execute without thread_id for stateless operation
        return agent.invoke({"messages": messages})


# Global instance
_agent_pool = AgentPool()

def get_pooled_database_agent(tools, db_dialect="oracle"):
    """Get pooled database React agent"""
    return _agent_pool.get_database_agent(tools, db_dialect)

def get_pooled_planned_answer_agent(tools, role="default"):
    """Get pooled planned answer React agent"""
    return _agent_pool.get_planned_answer_agent(tools, role)

def get_pooled_sections_agent(tools):
    """Get pooled sections React agent"""
    return _agent_pool.get_sections_agent(tools)

def clear_agent_pool():
    """Clear agent pool (for testing)"""
    _agent_pool.clear_cache()

def initialize_agent_pool_at_startup():
    """Initialize agent pool eagerly at application startup"""
    print("[Agent Pool] Initializing agents at application startup...")
    
    # Get tools from connection pool (which should already be initialized with cached tools)
    from backend.connection_pool import get_pooled_tools
    from backend.llm_model import GroqLLM
    from langchain_openai import ChatOpenAI
    
    # Initialize with GroqLLM tools (most common)
    groq_llm = GroqLLM().get_model()
    groq_tools = get_pooled_tools(groq_llm)
    
    # Initialize agents with GroqLLM tools
    _agent_pool.initialize_eagerly_with_tools(groq_tools, "oracle")
    
    # Also cache agents for OpenAI (commonly used in testing)
    openai_llm = GroqLLM().get_o4mini_ai_model()
    openai_tools = get_pooled_tools(openai_llm)
    
    # Create a few more agents with different configurations
    print("[Agent Pool] Creating additional agent variants...")
    _agent_pool.get_planned_answer_agent(openai_tools, "analyst")
    _agent_pool.get_planned_answer_agent(openai_tools, "partner")
    
    print("[Agent Pool] Startup agent initialization complete!")
