"""
User Pool Utilities for Database-Driven Schema Management
Provides centralized utilities for fetching user information from database.
This ensures database is the single source of truth for user configuration.
"""

import logging
from typing import Optional, Dict, Any, Tuple
from backend.database.db_factory import create_database

# Set up logging
logger = logging.getLogger(__name__)

class UserPoolUtils:
    """Utility class for user-related database operations"""
    
    @staticmethod
    def get_user_info_from_db(user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complete user information from database including lawfirm schema
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Optional[Dict[str, Any]]: User information dictionary or None if not found
            
        Format:
            {
                'id': user_id,
                'email': user_email,
                'username': username,
                'schema': lawfirm_schema,  # Schema comes from lawfirm, not user
                'role': role,
                'created_at': created_at,
                'lawfirm_id': lawfirm_id,
                'lawfirm_name': lawfirm_name
            }
        """
        try:
            db = create_database()
            db.connect()
            
            # Get user with lawfirm information (includes lawfirm_schema)
            user_with_lawfirm = db.get_user_with_lawfirm(int(user_id))
            if not user_with_lawfirm:
                logger.warning(f"User not found in database: {user_id}")
                return None

            # Use lawfirm_schema instead of user schema
            user_info = {
                'id': user_with_lawfirm['id'],
                'email': user_with_lawfirm['email'],
                'username': user_with_lawfirm['username'],
                'schema': user_with_lawfirm.get('lawfirm_schema'),  # Schema from lawfirm
                'role': user_with_lawfirm['role'] if user_with_lawfirm['role'] is not None else 'user',
                'created_at': user_with_lawfirm['created_at'],
                'lawfirm_id': user_with_lawfirm.get('lawfirm_id'),
                'lawfirm_name': user_with_lawfirm.get('lawfirm_name')
            }

            logger.info(f"Retrieved user info from database: {user_id} with lawfirm schema: {user_info.get('schema')}")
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
        Get user's database schema from their associated lawfirm
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Optional[str]: Lawfirm's database schema or None if user has no lawfirm
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            logger.error(f"User {user_id} not found in database")
            return None
        
        # Schema now comes from lawfirm
        schema = user_info.get('schema')
        
        if not schema:
            lawfirm_id = user_info.get('lawfirm_id')
            if lawfirm_id:
                logger.warning(f"User {user_id} has lawfirm {lawfirm_id} but no schema defined for that lawfirm")
            else:
                logger.warning(f"User {user_id} has no associated lawfirm")
            return None
        
        logger.info(f"Using schema from lawfirm for user {user_id}: {schema}")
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
        DEPRECATED: Schema should come from lawfirm, not role.
        This method is kept for backward compatibility but should not be used.
        
        Args:
            role (str): User role ('admin' or 'user')
            
        Returns:
            str: Default schema name
        """
        logger.warning("get_default_schema_for_role is deprecated. Schema should come from lawfirm.")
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
        Get both schema (from lawfirm) and role for a user in a single database call
        
        Args:
            user_id (str): The user ID to lookup
            
        Returns:
            Tuple[Optional[str], Optional[str]]: (lawfirm_schema, role) or (None, None) if not found
        """
        user_info = UserPoolUtils.get_user_info_from_db(user_id)
        if not user_info:
            return None, None
        
        # Schema comes from lawfirm, not user
        schema = user_info.get('schema')
        role = user_info.get('role', 'user')
        
        if not schema:
            logger.warning(f"User {user_id} has no lawfirm schema available")
        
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
