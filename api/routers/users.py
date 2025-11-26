"""
Users router for Nyxo Backend API

Handles admin user management functionality including create, get, and delete users.
"""

import secrets
from typing import List, Dict

from fastapi import APIRouter, HTTPException, Depends
from passlib.hash import bcrypt

from backend.database.db_factory import create_database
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
    
    valid_roles = ['admin', 'user']
    if user_data.role not in valid_roles:
        logger.warning(f"User creation attempt with invalid role: {user_data.role}")
        raise HTTPException(status_code=400, detail=f'Role must be one of: {", ".join(valid_roles)}')
    
    db = create_database()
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
        # Schema comes from lawfirm, not user, so pass None for schema
        db.add_user(user_data.email, user_data.username, password_hash, schema=None, role=user_data.role, lawfirm_id=user_data.lawfirm_id)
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
        
        # Get user with lawfirm to return schema from lawfirm
        user_with_lawfirm = db.get_user_with_lawfirm(user_row['id'])
        lawfirm_schema = user_with_lawfirm.get('lawfirm_schema') if user_with_lawfirm else None
        
        return UserCreateResponse(
            message="User created successfully",
            user_id=user_row['id'],
            username=user_row['username'],
            email=user_row['email'],
            schema=lawfirm_schema,  # Schema from lawfirm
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
    
    db = create_database()
    db.connect()
    try:
        # Get all users from database with lawfirm information
        cursor = db.connection.cursor()
        cursor.execute("""
            SELECT u.id, u.email, u.username, u.created_at, l.schema as lawfirm_schema, u.role, u.lawfirm_id, l.name as lawfirm_name
            FROM users u 
            LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
            ORDER BY u.created_at DESC
        """)
        users = cursor.fetchall()
        
        # Convert to list of user objects
        user_list = []
        columns = [description[0] for description in cursor.description]
        for user_row in users:
            # Handle both SQLite (tuple) and PostgreSQL (dict) row types
            if hasattr(user_row, 'keys'):
                # PostgreSQL RealDictRow - already a dict
                user_dict = dict(user_row)
            else:
                # SQLite Row or tuple
                user_dict = dict(zip(columns, user_row))
            
            # Convert datetime to string if needed
            created_at = user_dict.get('created_at')
            if created_at and hasattr(created_at, 'isoformat'):
                created_at = created_at.isoformat()
            
            user_list.append({
                "id": str(user_dict['id']),
                "email": user_dict.get('email'),
                "username": user_dict['username'],
                "created_at": created_at,
                "schema": user_dict.get('lawfirm_schema'),  # Schema from lawfirm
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
    
    db = create_database()
    db.connect()
    try:
        # Check if user exists first
        user = db.get_user_by_id(int(user_id))
        if not user:
            logger.warning(f"User deletion attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Don't allow deleting yourself
        current_user_id = str(current_user['id'])  # current_user is a sqlite3.Row, access by column name
        if user_id == current_user_id:
            logger.warning(f"Admin attempted to delete their own account: {user_id}")
            raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
        # Delete the user using the improved method
        result = db.delete_user(int(user_id))
        
        logger.info(f"User '{result['username']}' (ID: {user_id}) deleted successfully by admin. "
                   f"Deleted {result['chat_messages_deleted']} chat messages.")
        
        return {
            "message": f"User '{result['username']}' deleted successfully",
            "deleted_user_id": user_id,
            "chat_messages_deleted": result['chat_messages_deleted']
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
    
    db = create_database()
    db.connect()
    try:
        # Check if user exists
        cursor = db.connection.cursor()
        # Use db adapter method instead of raw SQL for database compatibility
        user = db.get_user_by_id(int(user_id))
        
        if not user:
            logger.warning(f"User lawfirm update attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        user_dict = user
        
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
    
    db = create_database()
    db.connect()
    try:
        users = db.get_users_by_lawfirm(lawfirm_id)
        
        # Convert to response format
        user_list = []
        for user in users:
            # Handle datetime conversion
            created_at = user.get('created_at')
            if created_at and hasattr(created_at, 'isoformat'):
                created_at = created_at.isoformat()
            
            user_list.append({
                "id": str(user['id']),
                "email": user.get('email'),
                "username": user['username'],
                "created_at": created_at,
                "schema": user.get('lawfirm_schema'),  # Schema from lawfirm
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


@router.put('/{user_id}', response_model=UserResponse)
async def update_user(
    user_id: str, 
    user_data: UserUpdateRequest, 
    current_user: dict = Depends(get_admin_user)
):
    """Update user details (admin only)"""
    logger.info(f"Admin user update request for user_id: {user_id}")
    
    # Validate input data
    if not any([user_data.email, user_data.username, user_data.schema, user_data.role, user_data.lawfirm_id is not None]):
        logger.warning(f"User update attempt with no fields to update for user_id: {user_id}")
        raise HTTPException(status_code=400, detail='At least one field must be provided for update')
    
    # Validate role if provided
    if user_data.role:
        valid_roles = ['admin', 'user']
        if user_data.role not in valid_roles:
            logger.warning(f"User update attempt with invalid role: {user_data.role}")
            raise HTTPException(status_code=400, detail=f'Role must be one of: {", ".join(valid_roles)}')
    
    db = create_database()
    db.connect()
    try:
        # Check if user exists
        user = db.get_user_by_id(int(user_id))
        if not user:
            logger.warning(f"User update attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Update user details - schema is no longer passed here as it comes from lawfirm
        db.update_user_details(
            int(user_id),
            email=user_data.email,
            username=user_data.username,
            schema=None,  # Schema comes from lawfirm, not user
            role=user_data.role,
            lawfirm_id=user_data.lawfirm_id
        )
        db.connection.commit()
        
        # Get updated user data with lawfirm schema
        updated_user_with_lawfirm = db.get_user_with_lawfirm(int(user_id))
        
        logger.info(f"User '{updated_user_with_lawfirm['username']}' (ID: {user_id}) updated successfully")
        
        return {
            "id": str(updated_user_with_lawfirm['id']),
            "email": updated_user_with_lawfirm.get('email'),
            "username": updated_user_with_lawfirm['username'],
            "created_at": updated_user_with_lawfirm.get('created_at'),
            "schema": updated_user_with_lawfirm.get('lawfirm_schema'),  # Schema from lawfirm
            "role": updated_user_with_lawfirm.get('role', 'user'),
            "lawfirm_id": updated_user_with_lawfirm.get('lawfirm_id'),
            "lawfirm_name": updated_user_with_lawfirm.get('lawfirm_name')
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update user: {str(e)}")
    finally:
        db.close()


@router.post('/{user_id}/reset-password')
async def reset_user_password(
    user_id: str, 
    current_user: dict = Depends(get_admin_user)
):
    """Reset user password (admin only)"""
    logger.info(f"Admin password reset request for user_id: {user_id}")
    
    db = create_database()
    db.connect()
    try:
        # Check if user exists
        user = db.get_user_by_id(int(user_id))
        if not user:
            logger.warning(f"Password reset attempt for non-existent user_id: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Generate a secure temporary password
        temp_password = password_validator.generate_strong_temp_password()
        password_hash = bcrypt.hash(temp_password)
        
        # Reset password in database
        db.reset_user_password(int(user_id), password_hash)
        db.connection.commit()
        
        # Send email with new temporary password
        try:
            html_body = f"""
            <!DOCTYPE html>
            <html>
              <head>
                <meta charset=\"UTF-8\">
                <title>Password Reset - Nyxo</title>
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
                  <div class=\"header\">Password Reset - Nyxo</div>
                  <div class=\"content\">
                    Hi {user['username']},<br><br>
                    Your password has been reset by an administrator. Your new temporary password is:
                  </div>
                  <div class=\"password-box\">{temp_password}</div>
                  <div class=\"content\">
                    Please use this password to log in.<br>
                    For your security, you will be required to change your password after your next login.
                  </div>
                  <div class=\"footer\">
                    This is an auto-generated email. Please do not reply.
                  </div>
                </div>
              </body>
            </html>
            """
            send_email(user['email'], "Password Reset - Nyxo", html_body)
        except Exception as e:
            logger.error(f"Failed to send password reset email to {user['email']}: {e}")
            # Don't fail the operation if email fails, just log it
        
        logger.info(f"Password reset successfully for user '{user['username']}' (ID: {user_id})")
        
        return {
            "message": f"Password reset successfully for user '{user['username']}'",
            "user_id": user_id,
            "username": user['username'],
            "email_sent": True
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reset password for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to reset password: {str(e)}")
    finally:
        db.close() 