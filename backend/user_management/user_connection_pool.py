"""
User-Level Connection Pool Manager
Manages separate database connection pools per user with database-driven schema retrieval.
Each user gets isolated, cached connections with their specific database schema.
"""

import time
import threading
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from backend.database.oracle_db import OracleDB
from backend.user_management.user_pool_utils import UserPoolUtils
import logging

# Set up logging
logger = logging.getLogger(__name__)

class UserConnectionPool:
    """Individual connection pool for a specific user"""
    
    def __init__(self, user_id: str, schema: str):
        self.user_id = user_id
        self.schema = schema
        self.last_accessed = datetime.now()
        self._oracle_db = None
        self._lock = threading.RLock()
        
        logger.info(f"Created connection pool for user {user_id} with schema {schema}")
    
    def get_oracle_connection(self):
        """Get direct Oracle connection for report execution"""
        with self._lock:
            if self._oracle_db is None:
                logger.info(f"Initializing Oracle connection for user {self.user_id} with schema {self.schema}")
                self._oracle_db = OracleDB(schema=self.schema)
            
            self.last_accessed = datetime.now()
            return self._oracle_db
    
    def clear_cache(self):
        """Clear all cached connections for this user"""
        with self._lock:
            self._oracle_db = None
            logger.info(f"Cache cleared for user {self.user_id}")
    
    def is_expired(self, max_idle_time: timedelta = timedelta(hours=1)) -> bool:
        """Check if this pool has been idle for too long"""
        return datetime.now() - self.last_accessed > max_idle_time


class UserConnectionPoolManager:
    """Manager for all user-specific connection pools"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._user_pools: Dict[str, UserConnectionPool] = {}
            self._lock = threading.RLock()
            UserConnectionPoolManager._initialized = True
            logger.info("User Connection Pool Manager initialized")
    
    def get_user_pool(self, user_id: str) -> Optional[UserConnectionPool]:
        """
        Get connection pool for a specific user, creating if needed.
        Always fetches schema from database to ensure consistency.
        """
        with self._lock:
            # Always fetch fresh schema from database
            schema = UserPoolUtils.get_user_schema(user_id)
            if schema is None:
                logger.error(f"Cannot create pool for user {user_id}: user not found or invalid")
                return None
            
            # Check if we have an existing pool
            if user_id in self._user_pools:
                existing_pool = self._user_pools[user_id]
                
                # Check if schema has changed - if so, recreate pool
                if existing_pool.schema != schema:
                    logger.info(f"Schema changed for user {user_id}: {existing_pool.schema} -> {schema}")
                    existing_pool.clear_cache()
                    del self._user_pools[user_id]
                else:
                    # Schema unchanged, return existing pool
                    return existing_pool
            
            # Create new pool with current database schema
            logger.info(f"Creating new connection pool for user {user_id} with schema {schema}")
            pool = UserConnectionPool(user_id, schema)
            self._user_pools[user_id] = pool
            return pool
    
    def get_user_oracle_connection(self, user_id: str):
        """Get Oracle connection for specific user"""
        pool = self.get_user_pool(user_id)
        if pool:
            return pool.get_oracle_connection()
        return None
    
    def clear_user_cache(self, user_id: str):
        """Clear cache for specific user"""
        with self._lock:
            if user_id in self._user_pools:
                self._user_pools[user_id].clear_cache()
                del self._user_pools[user_id]
                logger.info(f"Cleared cache for user {user_id}")
    
    def clear_all_caches(self):
        """Clear all user caches"""
        with self._lock:
            for pool in self._user_pools.values():
                pool.clear_cache()
            self._user_pools.clear()
            logger.info("Cleared all user connection caches")
    
    def cleanup_expired_pools(self, max_idle_time: timedelta = timedelta(hours=1)):
        """Remove expired user pools to free memory"""
        with self._lock:
            expired_users = []
            for user_id, pool in self._user_pools.items():
                if pool.is_expired(max_idle_time):
                    expired_users.append(user_id)
            
            for user_id in expired_users:
                logger.info(f"Cleaning up expired pool for user {user_id}")
                self._user_pools[user_id].clear_cache()
                del self._user_pools[user_id]
            
            if expired_users:
                logger.info(f"Cleaned up {len(expired_users)} expired connection pools")
    
    def get_active_user_count(self) -> int:
        """Get number of active user pools"""
        with self._lock:
            return len(self._user_pools)
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """Get statistics about user pools"""
        with self._lock:
            stats = {
                'active_users': len(self._user_pools),
                'pools': {}
            }
            
            for user_id, pool in self._user_pools.items():
                stats['pools'][user_id] = {
                    'schema': pool.schema,
                    'last_accessed': pool.last_accessed.isoformat(),
                    'has_oracle_connection': pool._oracle_db is not None
                }
            
            return stats


# Global instance
_user_connection_pool_manager = UserConnectionPoolManager()

def get_user_pooled_oracle(user_id: str):
    """Get pooled Oracle connection for specific user"""
    return _user_connection_pool_manager.get_user_oracle_connection(user_id)

def clear_user_connection_pool(user_id: str):
    """Clear connection pool for specific user"""
    _user_connection_pool_manager.clear_user_cache(user_id)

def clear_all_user_connection_pools():
    """Clear all user connection pools"""
    _user_connection_pool_manager.clear_all_caches()

def cleanup_expired_user_connection_pools():
    """Cleanup expired user connection pools"""
    _user_connection_pool_manager.cleanup_expired_pools()

def get_user_connection_pool_stats() -> Dict[str, Any]:
    """Get user connection pool statistics"""
    return _user_connection_pool_manager.get_pool_stats()
