"""
Authentication router for Nyxo Backend API

Handles user login and password change functionality.
"""

import secrets
import smtplib
from email.mime.text import MIMEText
from typing import Dict

from fastapi import APIRouter, HTTPException, Depends
from passlib.hash import bcrypt

from backend.database.db_factory import create_database
from backend.core.auth import create_access_token, get_current_user, get_admin_user
from backend.core.config import JWT_EXP_DELTA_SECONDS
from backend.core.password_validation import password_validator
from backend.logging.logging_config import get_component_logger
from api.models import UserLogin, TokenResponse, ChangePasswordRequest
from api.utils import send_email

logger = get_component_logger("auth_router")
router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post('/login', response_model=TokenResponse)
async def login(user_data: UserLogin):
    """User login endpoint"""
    logger.info(f"Login attempt for username: {user_data.username}")
    
    if not (user_data.username and user_data.password):
        logger.warning(f"Login attempt with missing credentials for username: {user_data.username}")
        raise HTTPException(status_code=400, detail='Username and password are required.')
    
    db = create_database()
    db.connect()
    try:
        user_row = db.get_user_by_username(user_data.username)
        if not user_row:
            logger.warning(f"Login attempt with non-existent username: {user_data.username}")
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        if not bcrypt.verify(user_data.password, user_row['password_hash']):
            logger.warning(f"Login attempt with invalid password for username: {user_data.username}")
            raise HTTPException(status_code=401, detail='Invalid username or password.')
        
        # Get user info with lawfirm data from database for user pools initialization
        try:
            # Get user with lawfirm information
            user_with_lawfirm = db.get_user_with_lawfirm(user_row["id"])
            if not user_with_lawfirm:
                logger.error(f"Failed to get user with lawfirm data for user ID: {user_row['id']}")
                raise HTTPException(status_code=500, detail="Internal server error")
            
            # Use column names for reliability - schema comes from lawfirm, not user
            user_schema = user_with_lawfirm.get("lawfirm_schema")  # Schema from lawfirm table
            user_role = user_with_lawfirm["role"] if "role" in user_with_lawfirm.keys() else "user"
            must_change_password = bool(user_with_lawfirm["must_change_password"]) if "must_change_password" in user_with_lawfirm.keys() else False
            user_id = str(user_with_lawfirm["id"])
            username = user_with_lawfirm["username"]
            email = user_with_lawfirm["email"] if "email" in user_with_lawfirm.keys() else None
            lawfirm_id = user_with_lawfirm["lawfirm_id"] if "lawfirm_id" in user_with_lawfirm.keys() else None
            lawfirm_name = user_with_lawfirm["lawfirm_name"] if "lawfirm_name" in user_with_lawfirm.keys() else None
        except Exception as e:
            logger.error(f"Error mapping user row to fields: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")
        
        logger.info(f"Successful login for user: {username} (ID: {user_id})")
        
        # Initialize user pools with database schema during login
        from backend.user_management.user_connection_pool import _user_connection_pool_manager
        from backend.user_management.user_agent_pool import _user_agent_pool_manager
        
        logger.debug(f"Initializing user pools for {username} (ID: {user_id})")
        
        # Pre-warm user pools for immediate use
        try:
            connection_pool = _user_connection_pool_manager.get_user_pool(user_id)
            agent_pool = _user_agent_pool_manager.get_user_pool(user_id)
            
            if connection_pool and agent_pool:
                logger.info(f"User pools initialized successfully for {username}")
            else:
                logger.warning(f"Failed to initialize pools for {username}")
        except Exception as pool_error:
            logger.error(f"Pool initialization error for {username}: {pool_error}")
            # Don't fail login if pool initialization fails
        
        # Create minimal JWT token (no schema - database is source of truth)
        token_data = {
            'user_id': user_id,
            'username': username,
            'role': user_role,  # Keep role for quick access control
            'email': email
        }
        token = create_access_token(token_data)
        
        logger.debug(f"JWT token created for user: {username}")
        
        # Return response with schema and lawfirm info for frontend display but NOT in JWT token
        return TokenResponse(
            access_token=token,
            user_id=user_id,
            username=username,
            schema=user_schema,  # Return schema for frontend display/logging
            role=user_role,
            expires_in=JWT_EXP_DELTA_SECONDS,
            must_change_password=must_change_password,
            lawfirm_id=lawfirm_id,
            lawfirm_name=lawfirm_name
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error for username {user_data.username}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.post('/change-password')
async def change_password(data: ChangePasswordRequest):
    """Change user password endpoint"""
    logger.info(f"Password change request for username: {data.username}")
    
    db = create_database()
    db.connect()
    try:
        user_row = db.get_user_by_username(data.username)
        if not user_row:
            logger.warning(f"Password change attempt for non-existent user: {data.username}")
            raise HTTPException(status_code=404, detail='User not found.')
        
        if not bcrypt.verify(data.current_password, user_row['password_hash']):
            logger.warning(f"Password change attempt with incorrect current password for user: {data.username}")
            raise HTTPException(status_code=401, detail='Current password is incorrect.')
        
        # Validate new password strength
        is_valid, errors = password_validator.validate_password(data.new_password, is_temporary=False)
        if not is_valid:
            logger.warning(f"Password change attempt with weak password for user: {data.username}")
            raise HTTPException(status_code=400, detail=f'Password does not meet security requirements: {"; ".join(errors)}')
        
        new_hash = bcrypt.hash(data.new_password)
        cursor = db.connection.cursor()
        cursor.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 0 WHERE username = ?", 
            (new_hash, data.username)
        )
        db.connection.commit()
        
        logger.info(f"Password changed successfully for user: {data.username}")
        return {"message": "Password changed successfully."}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password change error for user {data.username}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('/password-requirements')
async def get_password_requirements():
    """Get password requirements for frontend display"""
    return {
        "regular": password_validator.get_password_requirements(is_temporary=False),
        "temporary": password_validator.get_password_requirements(is_temporary=True)
    } 