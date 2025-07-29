"""
DEPRECATED: Global Connection Pool

This file has been deprecated in favor of user-specific connection pools.
All database operations now use user-specific pools for schema isolation.

Original functionality moved to:
- backend/user_connection_pool.py - User-specific connection pools
- backend/user_agent_pool.py - User-specific agent pools

DO NOT USE: This module will be removed in a future update.
"""

import warnings

def _deprecated_warning():
    """Issue deprecation warning for global connection pool usage"""
    warnings.warn(
        "Global connection pool is deprecated. Use user-specific pools from "
        "backend.user_connection_pool instead.",
        DeprecationWarning,
        stacklevel=3
    )

def get_pooled_database():
    """DEPRECATED: Use get_user_pooled_database(user_id) instead"""
    _deprecated_warning()
    raise NotImplementedError(
        "Global connection pool is deprecated. "
        "Use get_user_pooled_database(user_id) from backend.user_connection_pool"
    )

def get_pooled_tools(llm):
    """DEPRECATED: Use get_user_pooled_tools(user_id, llm) instead"""  
    _deprecated_warning()
    raise NotImplementedError(
        "Global connection pool is deprecated. "
        "Use get_user_pooled_tools(user_id, llm) from backend.user_connection_pool"
    )

def get_pooled_oracle():
    """DEPRECATED: Use get_user_pooled_oracle(user_id) instead"""
    _deprecated_warning()
    raise NotImplementedError(
        "Global connection pool is deprecated. "
        "Use get_user_pooled_oracle(user_id) from backend.user_connection_pool"
    )

def clear_connection_pool():
    """DEPRECATED: Use clear_user_connection_pool(user_id) instead"""
    _deprecated_warning()
    raise NotImplementedError(
        "Global connection pool is deprecated. "
        "Use clear_user_connection_pool(user_id) from backend.user_connection_pool"
    )

def initialize_connection_pool_at_startup():
    """DEPRECATED: User-specific pools are created on-demand"""
    _deprecated_warning()
    print("[DEPRECATED] Global connection pool initialization skipped - using user-specific pools")

# For backwards compatibility during transition
class DatabaseConnectionPool:
    """DEPRECATED: Placeholder class for backwards compatibility"""
    
    def __init__(self):
        _deprecated_warning()
        raise NotImplementedError("Global connection pool is deprecated")

# Deprecated global instance
_connection_pool = None