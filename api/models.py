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
    lawfirm_id: Optional[int] = None
    lawfirm_name: Optional[str] = None

class UserCreateRequest(BaseModel):
    email: str
    username: str
    schema: Optional[str] = None
    role: str = 'user'
    lawfirm_id: Optional[int] = None

class UserCreateResponse(BaseModel):
    message: str
    user_id: int
    username: str
    email: str
    schema: Optional[str] = None
    role: str
    lawfirm_id: Optional[int] = None

class UserUpdateRequest(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    schema: Optional[str] = None
    role: Optional[str] = None
    lawfirm_id: Optional[int] = None

class UserResponse(BaseModel):
    id: str
    email: Optional[str] = None
    username: str
    created_at: Optional[str] = None
    schema: Optional[str] = None
    role: str = 'user'
    lawfirm_id: Optional[int] = None
    lawfirm_name: Optional[str] = None

class ChangePasswordRequest(BaseModel):
    username: str
    current_password: str
    new_password: str

# Lawfirm models
class LawfirmCreateRequest(BaseModel):
    name: str
    logo_path: Optional[str] = None
    custom_rules: Optional[str] = None
    memories: Optional[str] = None
    pdf_design: Optional[str] = None
    schema: Optional[str] = None

class LawfirmUpdateRequest(BaseModel):
    name: Optional[str] = None
    logo_path: Optional[str] = None
    custom_rules: Optional[str] = None
    memories: Optional[str] = None
    pdf_design: Optional[str] = None
    schema: Optional[str] = None

class LawfirmResponse(BaseModel):
    id: int
    name: str
    logo_path: Optional[str] = None
    custom_rules: Optional[str] = None
    memories: Optional[str] = None
    pdf_design: Optional[str] = None
    schema: Optional[str] = None
    created_at: str
    updated_at: str

class LawfirmListResponse(BaseModel):
    lawfirms: List[LawfirmResponse]
    total: int
