"""
Routers module for Nyxo Backend API

This module contains all the API route handlers organized by functionality.
"""

from .auth import router as auth_router
from .users import router as users_router
from .chat import router as chat_router
from .health import router as health_router

__all__ = ['auth_router', 'users_router', 'chat_router', 'health_router'] 