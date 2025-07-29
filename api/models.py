"""
models.py - Pydantic models for Nyxo Backend API
"""
from typing import Optional, List, Dict
from pydantic import BaseModel

class ChatMessage(BaseModel):
    message: str
    thread_id: Optional[str] = None
    user_id: Optional[str] = None

class ClarificationRequest(BaseModel):
    clarification: str
    thread_id: str
    user_id: Optional[str] = None

class UserSignup(BaseModel):
    email: str
    username: str
    password: str
    schema: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str

class ChatHistoryResponse(BaseModel):
    history: List[Dict]

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    username: str
    schema: Optional[str] = None
    role: str = 'user'
    expires_in: int
    must_change_password: bool

class UserCreateRequest(BaseModel):
    email: str
    username: str
    schema: Optional[str] = None
    role: str = 'user'

class UserCreateResponse(BaseModel):
    message: str
    user_id: int
    username: str
    email: str
    schema: Optional[str] = None
    role: str

class ChangePasswordRequest(BaseModel):
    username: str
    current_password: str
    new_password: str
