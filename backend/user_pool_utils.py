"""
User Pool Utilities for Database-Driven Schema Management
Provides centralized utilities for fetching user information from database.
This ensures database is the single source of truth for user configuration.
"""

import logging
from typing import Optional, Dict, Any, Tuple
from .sqlite_db import SQLiteDB

# Set up logging
logger = logging.getLogger(__name__)

class UserPoolUtils:
    """Utility class for user-related database operations"""
    
    @staticmethod
    def get_user_info_from_db(user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complete user information from database
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Optional[Dict[str, Any]]: User information dictionary or None if not found
            
        Format:
            {
                'id': user_id,
                'email': user_email,
                'username': username,
                'schema': schema,
                'role': role,
                'created_at': created_at
            }
        """
        try:
            db = SQLiteDB()
            db.connect()
            
            user_row = db.get_user_by_id(user_id)
            if not user_row:
                logger.warning(f"User not found in database: {user_id}")
                return None

            # Support both dict and tuple return types for backward compatibility
            if isinstance(user_row, dict):
                user_info = {
                    'id': user_row.get('id'),
                    'email': user_row.get('email'),
                    'username': user_row.get('username'),
                    'schema': user_row.get('schema'),
                    'role': user_row.get('role', 'user'),
                    'created_at': user_row.get('created_at')
                }
            else:
                # Fallback to tuple (legacy)
                user_info = {
                    'id': user_row[0],
                    'email': user_row[1] if len(user_row) > 1 else None,
                    'username': user_row[2] if len(user_row) > 2 else None,
                    'schema': user_row[5] if len(user_row) > 5 else None,
                    'role': user_row[6] if len(user_row) > 6 else 'user',
                    'created_at': user_row[4] if len(user_row) > 4 else None
                }

            logger.info(f"Retrieved user info from database: {user_id}")
            return user_info
            
        except Exception as e:
            logger.error(f"Error fetching user info from database for {user_id}: {e}")
            return None
        finally:
            try:
                db.close()
            except:
                pass
    
    @staticmethod
    def get_user_schema(user_id: str) -> Optional[str]:
        """
        Get user's database schema from database
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Optional[str]: User's database schema or default schema if none set
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            return None
        
        schema = user_info.get('schema')
        
        # Apply default schema logic if no schema is set
        if not schema:
            role = user_info.get('role', 'user')
            schema = UserPoolUtils.get_default_schema_for_role(role)
            logger.info(f"Using default schema for user {user_id} with role {role}: {schema}")
        
        return schema
    
    @staticmethod
    def get_user_role(user_id: str) -> Optional[str]:
        """
        Get user's role from database
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Optional[str]: User's role or 'user' as default
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            return None
        
        return user_info.get('role', 'user')
    
    @staticmethod
    def get_default_schema_for_role(role: str) -> str:
        """
        Get default database schema based on user role
        
        Args:
            role (str): User role ('admin' or 'user')
            
        Returns:
            str: Default schema name
        """
        if role == 'admin':
            return 'Almazanlaw_AI'
        else:
            return 'AI_DEMO'
    
    @staticmethod
    def validate_user_exists(user_id: str) -> bool:
        """
        Validate that a user exists in the database
        
        Args:
            user_id (str): The user ID to validate
            
        Returns:
            bool: True if user exists, False otherwise
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        return user_info is not None
    
    @staticmethod
    def get_user_schema_and_role(user_id: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Get both schema and role for a user in a single database call
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Tuple[Optional[str], Optional[str]]: (schema, role) or (None, None) if not found
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            return None, None
        
        schema = user_info.get('schema')
        role = user_info.get('role', 'user')
        
        # Apply default schema logic if no schema is set
        if not schema:
            schema = UserPoolUtils.get_default_schema_for_role(role)
        
        return schema, role

# Convenience functions for backward compatibility
def get_user_info_from_db(user_id: str) -> Optional[Dict[str, Any]]:
    """Convenience function to get user info from database"""
    return UserPoolUtils.get_user_info_from_db(user_id)

def get_user_schema(user_id: str) -> Optional[str]:
    """Convenience function to get user schema from database"""
    return UserPoolUtils.get_user_schema(user_id)

def get_user_role(user_id: str) -> Optional[str]:
    """Convenience function to get user role from database"""
    return UserPoolUtils.get_user_role(user_id)

def validate_user_exists(user_id: str) -> bool:
    """Convenience function to validate user exists"""
    return UserPoolUtils.validate_user_exists(user_id)

def get_user_schema_and_role(user_id: str) -> Tuple[Optional[str], Optional[str]]:
    """Convenience function to get schema and role"""
    return UserPoolUtils.get_user_schema_and_role(user_id)
