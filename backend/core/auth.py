"""
JWT Authentication module for Nyxo Backend API.
Provides utilities for creating and validating JWT tokens, and user authentication.
"""
import jwt
from datetime import datetime, timedelta
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from backend.database.db_factory import create_database  
from backend.core.config import JWT_SECRET, JWT_ALGORITHM, JWT_EXP_DELTA_SECONDS

# Use HTTPBearer for Authorization: Bearer <token> pattern
security = HTTPBearer()

def create_access_token(data: dict) -> str:
    """Create a new JWT access token with the provided data."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(seconds=JWT_EXP_DELTA_SECONDS)
    to_encode.update({'exp': expire, 'iss': 'nyxo_backend'})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid authentication credentials')

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    """FastAPI dependency to get current authenticated user from JWT token."""
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get('user_id')
    if not user_id:
        raise HTTPException(status_code=401, detail='Invalid token payload')
    
    db = create_database()
    try:
        db.connect()
        user = db.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=401, detail='User not found')
        return user
    finally:
        db.close()

async def get_admin_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    """FastAPI dependency to get current authenticated admin user from JWT token."""
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get('user_id')
    user_role = payload.get('role', 'user')
    
    if not user_id:
        raise HTTPException(status_code=401, detail='Invalid token payload')
    
    if user_role != 'admin':
        raise HTTPException(status_code=403, detail='Admin access required')
    
    db = create_database()
    try:
        db.connect()
        user = db.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=401, detail='User not found')
        return user
    finally:
        db.close()

def decode_websocket_token(token: str) -> dict:
    """Decode token for WebSocket authentication where token comes as query param."""
    return decode_token(token)
