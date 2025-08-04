"""
Users router for Nyxo Backend API

Handles admin user management functionality including create, get, and delete users.
"""

import secrets
from typing import List, Dict

from fastapi import APIRouter, HTTPException, Depends
from passlib.hash import bcrypt

from backend.database.sqlite_db import SQLiteDB
from backend.core.auth import get_admin_user
from backend.core.password_validation import password_validator
from backend.logging.logging_config import get_component_logger
from api.models import UserCreateRequest, UserCreateResponse, UserUpdateRequest, UserResponse
from api.utils import send_email

logger = get_component_logger("users_router")
router = APIRouter(prefix="/users", tags=["user_management"])


@router.post('', response_model=UserCreateResponse)
async def create_user(user_data: UserCreateRequest, current_user: dict = Depends(get_admin_user)):
    """Create a new user (admin only)"""
    logger.info(f"Admin user creation request for username: {user_data.username}")
    
    if not (user_data.email and user_data.username):
        logger.warning(f"User creation attempt with missing fields for username: {user_data.username}")
        raise HTTPException(status_code=400, detail='Email and username are required.')
    
    valid_schemas = ['Almazanlaw_AI', 'AI_DEMO']
    if user_data.schema and user_data.schema not in valid_schemas:
        logger.warning(f"User creation attempt with invalid schema: {user_data.schema}")
        raise HTTPException(status_code=400, detail=f'Schema must be one of: {", ".join(valid_schemas)}')
    
    valid_roles = ['admin', 'user']
    if user_data.role not in valid_roles:
        logger.warning(f"User creation attempt with invalid role: {user_data.role}")
        raise HTTPException(status_code=400, detail=f'Role must be one of: {", ".join(valid_roles)}')
    
    db = SQLiteDB()
    db.connect()
    try:
        # Generate a secure temporary password that meets strong password requirements
        temp_password = password_validator.generate_strong_temp_password()
        password_hash = bcrypt.hash(temp_password)
        
        # Add must_change_password column if not present
        try:
            db.connection.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1")
        except Exception:
            pass  # Ignore if already exists
        
        # Add user to database with must_change_password flag and lawfirm_id
        db.add_user(user_data.email, user_data.username, password_hash, user_data.schema, user_data.role, lawfirm_id=user_data.lawfirm_id)
        db.connection.commit()
        
        user_row = db.get_user_by_username(user_data.username)
        logger.info(f"User created successfully: {user_data.username} (ID: {user_row['id']})")
        
        # Send email with temporary password
        try:
            html_body = f"""
            <!DOCTYPE html>
            <html>
              <head>
                <meta charset=\"UTF-8\">
                <title>Welcome to Nyxo!</title>
                <style>
                  body {{ font-family: Arial, sans-serif; background: #f7f7f7; margin: 0; padding: 0; }}
                  .container {{ background: #fff; max-width: 480px; margin: 40px auto; border-radius: 8px; box-shadow: 0 2px 8px #e0e0e0; padding: 32px; }}
                  .header {{ color: #2d3e50; font-size: 24px; font-weight: bold; margin-bottom: 16px; }}
                  .content {{ color: #444; font-size: 16px; margin-bottom: 24px; }}
                  .password-box {{ background: #f0f4f8; border: 1px solid #d1e3f8; border-radius: 6px; padding: 16px; font-size: 18px; font-weight: bold; color: #1a237e; margin-bottom: 24px; text-align: center; letter-spacing: 1px; }}
                  .footer {{ color: #888; font-size: 13px; text-align: center; margin-top: 32px; }}
                </style>
              </head>
              <body>
                <div class=\"container\">
                  <div class=\"header\">Welcome to Nyxo, {user_data.username}!</div>
                  <div class=\"content\">
                    Hi your username is : {user_data.username},<br><br>
                    Your temporary password is:
                  </div>
                  <div class=\"password-box\">{temp_password}</div>
                  <div class=\"content\">
                    Please use this password to log in.<br>
                    For your security, we recommend changing your password after your first login.
                  </div>
                  <div class=\"footer\">
                    This is an auto-generated email. Please do not reply.
                  </div>
                </div>
              </body>
            </html>
            """
            send_email(user_data.email, "Your Nyxo Temporary Password", html_body)
        except Exception as e:
            logger.error(f"Failed to send email to {user_data.email}: {e}")
            db.delete_user(user_row['id'])  # Rollback user creation
            db.connection.commit()
            logger.warning(f"User creation rolled back due to email failure for {user_data.username}")
            raise HTTPException(status_code=500, detail=str(e))
        
        return UserCreateResponse(
            message="User created successfully",
            user_id=user_row['id'],
            username=user_row['username'],
            email=user_row['email'],
            schema=user_row.get('schema'),
            role=user_row.get('role', 'user')
        )
    except Exception as e:
        if "already exists" in str(e):
            logger.warning(f"User creation failed - user already exists: {user_data.username}")
            raise HTTPException(status_code=409, detail="Email or username already exists")
        else:
            logger.error(f"User creation failed for {user_data.username}: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('', response_model=List[UserResponse])
async def get_users(current_user: dict = Depends(get_admin_user)):
    """Get all users (admin only)"""
    logger.info("Admin users list request")
    
    db = SQLiteDB()
    db.connect()
    try:
        # Get all users from database with lawfirm information
        cursor = db.connection.cursor()
        cursor.execute("""
            SELECT u.id, u.email, u.username, u.created_at, u.schema, u.role, u.lawfirm_id, l.name as lawfirm_name
            FROM users u 
            LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
            ORDER BY u.created_at DESC
        """)
        users = cursor.fetchall()
        
        # Convert to list of user objects
        user_list = []
        for user_row in users:
            columns = [description[0] for description in cursor.description]
            user_dict = dict(zip(columns, user_row))
            user_list.append({
                "id": str(user_dict['id']),
                "email": user_dict.get('email'),
                "username": user_dict['username'],
                "created_at": user_dict.get('created_at'),
                "schema": user_dict.get('schema'),
                "role": user_dict.get('role', 'user'),
                "lawfirm_id": user_dict.get('lawfirm_id'),
                "lawfirm_name": user_dict.get('lawfirm_name')
            })
        
        logger.info(f"Retrieved {len(user_list)} users for admin")
        return user_list
    except Exception as e:
        logger.error(f"Failed to retrieve users: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve users: {str(e)}")
    finally:
        db.close()


@router.delete('/{user_id}')
async def delete_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    """Delete a user (admin only)"""
    logger.info(f"Admin user deletion request for user_id: {user_id}")
    
    db = SQLiteDB()
    db.connect()
    try:
        # Check if user exists
        cursor = db.connection.cursor()
        cursor.execute("SELECT id, username FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        
        if not user_row:
            logger.warning(f"User deletion attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Convert to dictionary with column names
        columns = [description[0] for description in cursor.description]
        user_dict = dict(zip(columns, user_row))
        
        # Don't allow deleting yourself
        current_user_id = str(current_user[0])  # current_user is a sqlite3.Row, id is first column
        if user_id == current_user_id:
            logger.warning(f"Admin attempted to delete their own account: {user_id}")
            raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
        # Delete the user
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.connection.commit()
        
        logger.info(f"User '{user_dict['username']}' (ID: {user_id}) deleted successfully by admin")
        
        return {
            "message": f"User '{user_dict['username']}' deleted successfully",
            "deleted_user_id": user_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")
    finally:
        db.close()


@router.put('/{user_id}/lawfirm')
async def update_user_lawfirm(
    user_id: str, 
    lawfirm_id: int, 
    current_user: dict = Depends(get_admin_user)
):
    """Update a user's lawfirm association (admin only)"""
    logger.info(f"Admin request to update user {user_id} lawfirm to {lawfirm_id}")
    
    db = SQLiteDB()
    db.connect()
    try:
        # Check if user exists
        cursor = db.connection.cursor()
        cursor.execute("SELECT id, username FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        
        if not user_row:
            logger.warning(f"User lawfirm update attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Convert to dictionary with column names
        columns = [description[0] for description in cursor.description]
        user_dict = dict(zip(columns, user_row))
        
        # Update user's lawfirm association
        db.update_user_lawfirm(int(user_id), lawfirm_id)
        db.connection.commit()
        
        logger.info(f"User '{user_dict['username']}' lawfirm updated to {lawfirm_id}")
        
        return {
            "message": f"User '{user_dict['username']}' lawfirm updated successfully",
            "user_id": user_id,
            "lawfirm_id": lawfirm_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user {user_id} lawfirm: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update user lawfirm: {str(e)}")
    finally:
        db.close()


@router.get('/lawfirm/{lawfirm_id}', response_model=List[UserResponse])
async def get_users_by_lawfirm(
    lawfirm_id: int, 
    current_user: dict = Depends(get_admin_user)
):
    """Get all users belonging to a specific lawfirm (admin only)"""
    logger.info(f"Admin request to get users for lawfirm {lawfirm_id}")
    
    db = SQLiteDB()
    db.connect()
    try:
        users = db.get_users_by_lawfirm(lawfirm_id)
        
        # Convert to response format
        user_list = []
        for user in users:
            user_list.append({
                "id": str(user['id']),
                "email": user.get('email'),
                "username": user['username'],
                "created_at": user.get('created_at'),
                "schema": user.get('schema'),
                "role": user.get('role', 'user'),
                "lawfirm_id": user.get('lawfirm_id'),
                "lawfirm_name": user.get('lawfirm_name')
            })
        
        logger.info(f"Retrieved {len(user_list)} users for lawfirm {lawfirm_id}")
        return user_list
    except Exception as e:
        logger.error(f"Failed to retrieve users for lawfirm {lawfirm_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve users: {str(e)}")
    finally:
        db.close() 