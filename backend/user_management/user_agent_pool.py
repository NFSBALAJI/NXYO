"""
User-Level Agent Pool Manager
Manages separate agent pools per user with database-driven role retrieval.
Each user gets isolated, cached agents based on their role from database.
"""

import time
import threading
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import (
    DATA_BASE_NODE_PROMPT, DATABASE_USAGE_GUIDELINES, 
    PLAN_AND_ANSWER_PROMPT, CREATE_REPORT_SECTIONS_PROMPT, 
    PLAN_AND_ANSWER_PROMPT_V2, PLAN_AND_ANSWER_PROMPT_V4, PLAN_AND_ANSWER_PROMPT_V6, PLAN_AND_ANSWER_PROMPT_V7
)
from backend.ai.constants import REPORTS_LIST
from backend.core.utils import get_description_from_role_json
from backend.user_management.user_pool_utils import UserPoolUtils
import logging

# Set up logging
logger = logging.getLogger(__name__)

class UserAgentPool:
    """Individual agent pool for a specific user"""
    
    def __init__(self, user_id: str, role: str):
        self.user_id = user_id
        self.role = role
        self.last_accessed = datetime.now()
        self._database_agent = None
        self._planned_answer_agents = {}  # Cache per role-specific configurations
        self._sections_agent = None
        self._lock = threading.RLock()
        
        logger.info(f"Created agent pool for user {user_id} with role {role}")
    
    def get_database_agent(self, tools, db_dialect="oracle"):
        """Get cached database agent for this user"""
        with self._lock:
            if self._database_agent is None:
                logger.info(f"Creating database agent for user {self.user_id}")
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
                logger.info(f"Database agent created for user {self.user_id} in {agent_time:.2f}s")
            
            self.last_accessed = datetime.now()
            return self._database_agent
    
    def get_planned_answer_agent(self, tools, custom_role_key=None, state_schema=None):
        """Get cached planned answer agent for user's role"""
        with self._lock:
            # Use custom role key or default to user's role
            user_id_key = self.user_id
            
            if self.user_id not in self._planned_answer_agents:
                logger.info(f"Creating planned answer agent for user {self.user_id}")
                start_time = time.time()
                
                llm = GroqLLM().get_o4mini_ai_model()
                llm_gpt_5 = GroqLLM().get_gpt_5_ai_model()
                
                # Get role-specific description
                role_description = get_description_from_role_json(custom_role_key)
                
                prompt_template = PLAN_AND_ANSWER_PROMPT_V7
                
                self._planned_answer_agents[user_id_key] = create_react_agent(
                    llm_gpt_5,
                    tools=tools,
                    prompt=prompt_template.format(
                        role = custom_role_key,
                        description=role_description,
                        Report_tools_description=REPORTS_LIST
                    ),
                    state_schema=state_schema
                )
                
                agent_time = time.time() - start_time
                logger.info(f"Planned answer agent created for user {self.user_id} role {user_id_key} in {agent_time:.2f}s")
            else:
                logger.debug(f"Using cached planned answer agent for user {self.user_id} role {user_id_key}")
            
            self.last_accessed = datetime.now()
            return self._planned_answer_agents[user_id_key]
    
    def get_sections_agent(self, tools):
        """Get cached sections agent for this user"""
        with self._lock:
            if self._sections_agent is None:
                logger.info(f"Creating sections agent for user {self.user_id}")
                start_time = time.time()
                
                llm = GroqLLM().get_model()
                self._sections_agent = create_react_agent(
                    llm,
                    tools=tools,
                    prompt=CREATE_REPORT_SECTIONS_PROMPT
                )
                
                agent_time = time.time() - start_time
                logger.info(f"Sections agent created for user {self.user_id} in {agent_time:.2f}s")
            
            self.last_accessed = datetime.now()
            return self._sections_agent
    
    def clear_cache(self):
        """Clear all cached agents for this user"""
        with self._lock:
            self._database_agent = None
            self._planned_answer_agents = {}
            self._sections_agent = None
            logger.info(f"Agent cache cleared for user {self.user_id}")
    
    def is_expired(self, max_idle_time: timedelta = timedelta(hours=1)) -> bool:
        """Check if this pool has been idle for too long"""
        return datetime.now() - self.last_accessed > max_idle_time
    
    # Convenience methods for stateless execution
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
    
    def execute_planned_answer(self, question: str, tools, custom_role_key=None, previous_messages=None):
        """Execute a planned answer question using cached agent (stateless)"""
        agent = self.get_planned_answer_agent(tools, custom_role_key)
        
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


class UserAgentPoolManager:
    """Manager for all user-specific agent pools"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._user_pools: Dict[str, UserAgentPool] = {}
            self._lock = threading.RLock()
            UserAgentPoolManager._initialized = True
            logger.info("User Agent Pool Manager initialized")
    
    def get_user_pool(self, user_id: str) -> Optional[UserAgentPool]:
        """
        Get agent pool for a specific user, creating if needed.
        Always fetches role from database to ensure consistency.
        """
        with self._lock:
            # Always fetch fresh role from database
            role = UserPoolUtils.get_user_role(user_id)
            if role is None:
                logger.error(f"Cannot create agent pool for user {user_id}: user not found or invalid")
                return None
            
            # Check if we have an existing pool
            if user_id in self._user_pools:
                existing_pool = self._user_pools[user_id]
                
                # Check if role has changed - if so, recreate pool
                if existing_pool.role != role:
                    logger.info(f"Role changed for user {user_id}: {existing_pool.role} -> {role}")
                    existing_pool.clear_cache()
                    del self._user_pools[user_id]
                else:
                    # Role unchanged, return existing pool
                    return existing_pool
            
            # Create new pool with current database role
            logger.info(f"Creating new agent pool for user {user_id} with role {role}")
            pool = UserAgentPool(user_id, role)
            self._user_pools[user_id] = pool
            return pool
    
    def get_user_database_agent(self, user_id: str, tools, db_dialect="oracle"):
        """Get database agent for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.get_database_agent(tools, db_dialect)
        return None
    
    def get_user_planned_answer_agent(self, user_id: str, tools, custom_role_key=None, state_schema=None):
        """Get planned answer agent for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.get_planned_answer_agent(tools, custom_role_key, state_schema)
        return None
    
    def get_user_sections_agent(self, user_id: str, tools):
        """Get sections agent for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.get_sections_agent(tools)
        return None
    
    # Convenience methods for stateless execution
    def execute_user_database_query(self, user_id: str, question: str, tools, db_dialect="oracle", previous_messages=None):
        """Execute database query for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.execute_database_query(question, tools, db_dialect, previous_messages)
        return None
    
    def execute_user_planned_answer(self, user_id: str, question: str, tools, custom_role_key=None, previous_messages=None):
        """Execute planned answer for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.execute_planned_answer(question, tools, custom_role_key, previous_messages)
        return None
    
    def execute_user_sections_generation(self, user_id: str, question: str, tools, previous_messages=None):
        """Execute sections generation for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.execute_sections_generation(question, tools, previous_messages)
        return None
    
    def clear_user_cache(self, user_id: str):
        """Clear cache for specific user"""
        with self._lock:
            if user_id in self._user_pools:
                self._user_pools[user_id].clear_cache()
                del self._user_pools[user_id]
                logger.info(f"Cleared agent cache for user {user_id}")
    
    def clear_all_caches(self):
        """Clear all user caches"""
        with self._lock:
            for pool in self._user_pools.values():
                pool.clear_cache()
            self._user_pools.clear()
            logger.info("Cleared all user agent caches")
    
    def cleanup_expired_pools(self, max_idle_time: timedelta = timedelta(hours=1)):
        """Remove expired user pools to free memory"""
        with self._lock:
            expired_users = []
            for user_id, pool in self._user_pools.items():
                if pool.is_expired(max_idle_time):
                    expired_users.append(user_id)
            
            for user_id in expired_users:
                logger.info(f"Cleaning up expired agent pool for user {user_id}")
                self._user_pools[user_id].clear_cache()
                del self._user_pools[user_id]
            
            if expired_users:
                logger.info(f"Cleaned up {len(expired_users)} expired agent pools")
    
    def get_active_user_count(self) -> int:
        """Get number of active user pools"""
        with self._lock:
            return len(self._user_pools)
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """Get statistics about user agent pools"""
        with self._lock:
            stats = {
                'active_users': len(self._user_pools),
                'pools': {}
            }
            
            for user_id, pool in self._user_pools.items():
                stats['pools'][user_id] = {
                    'role': pool.role,
                    'last_accessed': pool.last_accessed.isoformat(),
                    'cached_planned_answer_agents': len(pool._planned_answer_agents),
                    'has_database_agent': pool._database_agent is not None,
                    'has_sections_agent': pool._sections_agent is not None
                }
            
            return stats


# Global instance
_user_agent_pool_manager = UserAgentPoolManager()

def get_user_pooled_database_agent(user_id: str, tools, db_dialect="oracle"):
    """Get pooled database agent for specific user"""
    return _user_agent_pool_manager.get_user_database_agent(user_id, tools, db_dialect)

def get_user_pooled_planned_answer_agent(user_id: str, tools, custom_role_key=None, state_schema=None):
    """Get pooled planned answer agent for specific user"""
    return _user_agent_pool_manager.get_user_planned_answer_agent(user_id, tools, custom_role_key, state_schema)

def get_user_pooled_sections_agent(user_id: str, tools):
    """Get pooled sections agent for specific user"""
    return _user_agent_pool_manager.get_user_sections_agent(user_id, tools)

def execute_user_pooled_database_query(user_id: str, question: str, tools, db_dialect="oracle", previous_messages=None):
    """Execute pooled database query for specific user"""
    return _user_agent_pool_manager.execute_user_database_query(user_id, question, tools, db_dialect, previous_messages)

def execute_user_pooled_planned_answer(user_id: str, question: str, tools, custom_role_key=None, previous_messages=None):
    """Execute pooled planned answer for specific user"""
    return _user_agent_pool_manager.execute_user_planned_answer(user_id, question, tools, custom_role_key, previous_messages)

def execute_user_pooled_sections_generation(user_id: str, question: str, tools, previous_messages=None):
    """Execute pooled sections generation for specific user"""
    return _user_agent_pool_manager.execute_user_sections_generation(user_id, question, tools, previous_messages)

def clear_user_agent_pool(user_id: str):
    """Clear agent pool for specific user"""
    _user_agent_pool_manager.clear_user_cache(user_id)

def clear_all_user_agent_pools():
    """Clear all user agent pools"""
    _user_agent_pool_manager.clear_all_caches()

def cleanup_expired_user_agent_pools():
    """Cleanup expired user agent pools"""
    _user_agent_pool_manager.cleanup_expired_pools()

def get_user_agent_pool_stats() -> Dict[str, Any]:
    """Get user agent pool statistics"""
    return _user_agent_pool_manager.get_pool_stats()
