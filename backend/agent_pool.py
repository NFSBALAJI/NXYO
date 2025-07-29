"""
DEPRECATED: Global Agent Pool System
This file is deprecated as of User Management Phase 3.
All functionality has been replaced by user-specific agent pools.

Use backend.user_agent_pool instead:
- get_user_pooled_database_agent(user_id, tools, db_dialect) 
- get_user_pooled_planned_answer_agent(user_id, tools, custom_role_key)
- get_user_pooled_sections_agent(user_id, tools)

This ensures proper user isolation and role-based agent configuration.
"""

import warnings
from typing import Dict, Any


class DeprecatedAgentPool:
    """Deprecated global agent pool - use user-specific pools instead"""
    
    def __init__(self):
        warnings.warn(
            "Global AgentPool is deprecated. Use UserAgentPool from backend.user_agent_pool instead.",
            DeprecationWarning,
            stacklevel=2
        )
        
    def get_database_agent(self, tools, db_dialect="oracle"):
        raise NotImplementedError(
            "Global agent pool is deprecated. "
            "Use get_user_pooled_database_agent(user_id, tools, db_dialect) from backend.user_agent_pool"
        )
        
    def get_planned_answer_agent(self, tools, role="default"):
        raise NotImplementedError(
            "Global agent pool is deprecated. "
            "Use get_user_pooled_planned_answer_agent(user_id, tools, custom_role_key) from backend.user_agent_pool"
        )
        
    def get_sections_agent(self, tools):
        raise NotImplementedError(
            "Global agent pool is deprecated. "
            "Use get_user_pooled_sections_agent(user_id, tools) from backend.user_agent_pool"
        )


# Deprecated global instance
_agent_pool = DeprecatedAgentPool()


def get_pooled_database_agent(tools, db_dialect="oracle"):
    """DEPRECATED: Use get_user_pooled_database_agent(user_id, tools, db_dialect) instead"""
    warnings.warn(
        "Global agent pool is deprecated. Use get_user_pooled_database_agent(user_id, tools, db_dialect) "
        "from backend.user_agent_pool instead.",
        DeprecationWarning,
        stacklevel=2
    )
    raise NotImplementedError(
        "Global agent pool is deprecated. "
        "Use get_user_pooled_database_agent(user_id, tools, db_dialect) from backend.user_agent_pool"
    )


def get_pooled_planned_answer_agent(tools, role="default"):
    """DEPRECATED: Use get_user_pooled_planned_answer_agent(user_id, tools, custom_role_key) instead"""
    warnings.warn(
        "Global agent pool is deprecated. Use get_user_pooled_planned_answer_agent(user_id, tools, custom_role_key) "
        "from backend.user_agent_pool instead.",
        DeprecationWarning,
        stacklevel=2
    )
    raise NotImplementedError(
        "Global agent pool is deprecated. "
        "Use get_user_pooled_planned_answer_agent(user_id, tools, custom_role_key) from backend.user_agent_pool"
    )


def get_pooled_sections_agent(tools):
    """DEPRECATED: Use get_user_pooled_sections_agent(user_id, tools) instead"""
    warnings.warn(
        "Global agent pool is deprecated. Use get_user_pooled_sections_agent(user_id, tools) "
        "from backend.user_agent_pool instead.",
        DeprecationWarning,
        stacklevel=2
    )
    raise NotImplementedError(
        "Global agent pool is deprecated. "
        "Use get_user_pooled_sections_agent(user_id, tools) from backend.user_agent_pool"
    )


def clear_agent_pool():
    """DEPRECATED: Use clear_user_agent_pool(user_id) or clear_all_user_agent_pools() instead"""
    warnings.warn(
        "Global agent pool is deprecated. Use clear_user_agent_pool(user_id) or clear_all_user_agent_pools() "
        "from backend.user_agent_pool instead.",
        DeprecationWarning,
        stacklevel=2
    )
    raise NotImplementedError(
        "Global agent pool is deprecated. "
        "Use clear_user_agent_pool(user_id) or clear_all_user_agent_pools() from backend.user_agent_pool"
    )


def initialize_agent_pool_at_startup():
    """DEPRECATED: Agent pools are now created per-user on demand"""
    warnings.warn(
        "Global agent pool initialization is deprecated. User-specific agent pools are created on demand.",
        DeprecationWarning,
        stacklevel=2
    )
    print("[DEPRECATED] Global agent pool initialization is no longer needed")
    print("[INFO] User-specific agent pools will be created on demand when users make requests")
