"""
Main FastAPI application configuration for Nyxo Backend API

This module sets up the FastAPI app, middleware, and includes all routers.
"""

import os

from fastapi import FastAPI, Query, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from backend.database.unified_checkpointer import create_unified_checkpointer
from backend.database.db_factory import create_database
from backend.logging.logging_config import NyxoLogger, get_component_logger
from backend.core.config import LOGGING_CONFIG
from api.routers import auth_router, users_router, chat_router, health_router, lawfirm_router, pdf_export_router, excel_export_router, schemas_router, reports_router

# --- Logging Setup ---
NyxoLogger.configure(**LOGGING_CONFIG)
logger = get_component_logger("main_app")
logger.info("Starting Nyxo Backend API application")

# --- FastAPI App ---
app = FastAPI(title="Nyxo Backend API", version="1.0.0")

# --- Startup Event ---
@app.on_event("startup")
async def startup_event():
    """Initialize database tables on application startup"""
    logger.info("Running startup tasks...")
    try:
        # Initialize database tables
        db = create_database()
        db.connect()
        db.create_tables()  # This will create chat_history, users, schemas, and lawfirm tables
        db.close()
        logger.info("✅ Database tables initialized successfully")
    except Exception as e:
        logger.error(f"❌ Error initializing database tables: {e}")
        # Don't fail startup, just log the error

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Checkpointer Initialization ---
try:
    _unified_checkpointer = create_unified_checkpointer()
    _sync_checkpointer = _unified_checkpointer.get_checkpointer()
    logger.info("Synchronous checkpointer initialized and ready for use")
except Exception as e:
    logger.error(f"Failed to initialize checkpointer: {e}")
    raise

# --- Include Routers ---
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api/admin")
app.include_router(lawfirm_router, prefix="/api/admin")
app.include_router(schemas_router, prefix="/api/admin")
app.include_router(chat_router, prefix="/api")
app.include_router(health_router, prefix="/api")
app.include_router(pdf_export_router, prefix="/api")
app.include_router(excel_export_router, prefix="/api")
app.include_router(reports_router, prefix="/api")

# --- WebSocket Endpoint ---
@app.websocket("/ws/chat/{client_id}")
async def websocket_chat(websocket: WebSocket, client_id: str, token: str = Query(...)):
    """WebSocket endpoint for real-time chat"""
    logger.info(f"WebSocket connection attempt for client {client_id} with token: {token[:20]}...")
    from api.routers.chat import websocket_chat as chat_handler
    await chat_handler(websocket, client_id, token, _sync_checkpointer)

logger.info("All routes registered successfully") 