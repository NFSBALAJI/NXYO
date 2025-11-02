"""
Routers module for Nyxo Backend API

This module contains all the API route handlers organized by functionality.
"""

from .auth import router as auth_router
from .users import router as users_router
from .chat import router as chat_router
from .health import router as health_router
from .lawfirm import router as lawfirm_router
from .schemas import router as schemas_router
from .pdf_export import router as pdf_export_router
from .excel_export import router as excel_export_router
from .reports import router as reports_router

__all__ = ['auth_router', 'users_router', 'chat_router', 'health_router', 'lawfirm_router', 'schemas_router', 'pdf_export_router', 'excel_export_router', 'reports_router'] 