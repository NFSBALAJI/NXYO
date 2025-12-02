"""
Main FastAPI application configuration for Nyxo Backend API

This module sets up the FastAPI app, middleware, and includes all routers.
"""

import os
import asyncio
from datetime import timedelta
from contextlib import asynccontextmanager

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

# --- Background task for pool cleanup ---
_cleanup_task = None

async def periodic_pool_cleanup():
    """Background task to periodically clean up expired user pools"""
    cleanup_interval = int(os.getenv("POOL_CLEANUP_INTERVAL_SECONDS", "300"))  # 5 minutes default
    max_idle_minutes = int(os.getenv("POOL_MAX_IDLE_MINUTES", "30"))  # 30 minutes default
    
    logger.info(f"Starting pool cleanup task (interval: {cleanup_interval}s, max_idle: {max_idle_minutes}m)")
    
    while True:
        try:
            await asyncio.sleep(cleanup_interval)
            
            # Import here to avoid circular imports
            from backend.user_management.user_agent_pool import _user_agent_pool_manager
            from backend.user_management.user_connection_pool import _user_connection_pool_manager
            
            max_idle = timedelta(minutes=max_idle_minutes)
            
            # Cleanup expired pools
            agent_stats_before = _user_agent_pool_manager.get_active_user_count()
            conn_stats_before = _user_connection_pool_manager.get_active_user_count()
            
            _user_agent_pool_manager.cleanup_expired_pools(max_idle)
            _user_connection_pool_manager.cleanup_expired_pools(max_idle)
            
            agent_stats_after = _user_agent_pool_manager.get_active_user_count()
            conn_stats_after = _user_connection_pool_manager.get_active_user_count()
            
            if agent_stats_before != agent_stats_after or conn_stats_before != conn_stats_after:
                logger.info(f"Pool cleanup: agents {agent_stats_before}->{agent_stats_after}, connections {conn_stats_before}->{conn_stats_after}")
            else:
                logger.debug(f"Pool cleanup: no expired pools (agents: {agent_stats_after}, connections: {conn_stats_after})")
                
        except asyncio.CancelledError:
            logger.info("Pool cleanup task cancelled")
            break
        except Exception as e:
            logger.error(f"Error in pool cleanup task: {e}")
            # Continue running despite errors

# --- Lifespan context manager ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    global _cleanup_task
    
    # Startup
    logger.info("Running startup tasks...")
    try:
        # Initialize database tables
        db = create_database()
        db.connect()
        db.create_tables()
        db.close()
        logger.info("✅ Database tables initialized successfully")
    except Exception as e:
        logger.error(f"❌ Error initializing database tables: {e}")
    
    # Start background cleanup task
    _cleanup_task = asyncio.create_task(periodic_pool_cleanup())
    logger.info("✅ Background pool cleanup task started")
    
    yield
    
    # Shutdown
    logger.info("Running shutdown tasks...")
    if _cleanup_task:
        _cleanup_task.cancel()
        try:
            await _cleanup_task
        except asyncio.CancelledError:
            pass
    
    # Clear all user pools on shutdown
    try:
        from backend.user_management.user_agent_pool import _user_agent_pool_manager
        from backend.user_management.user_connection_pool import _user_connection_pool_manager
        _user_agent_pool_manager.clear_all_caches()
        _user_connection_pool_manager.clear_all_caches()
        logger.info("✅ All user pools cleared on shutdown")
    except Exception as e:
        logger.error(f"Error clearing pools on shutdown: {e}")

# --- FastAPI App ---
app = FastAPI(title="Nyxo Backend API", version="1.0.0", lifespan=lifespan)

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