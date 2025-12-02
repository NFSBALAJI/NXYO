"""
Health router for Nyxo Backend API

Handles health check and utility endpoints.
"""

from datetime import datetime
import json
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.logging.logging_config import get_component_logger
from api.models import HealthResponse, ChatMessage

logger = get_component_logger("health_router")
router = APIRouter(tags=["health"])


@router.get('/health', response_model=HealthResponse)
async def health():
    """Health check endpoint for network connectivity testing"""
    logger.debug("Health check endpoint accessed")
    return HealthResponse(
        status='healthy',
        timestamp=datetime.utcnow().isoformat(),
        version='1.0.0'
    )


@router.get('/health/detailed')
async def health_detailed():
    """Detailed health check with pool statistics for monitoring"""
    try:
        from backend.user_management.user_agent_pool import _user_agent_pool_manager
        from backend.user_management.user_connection_pool import _user_connection_pool_manager
        
        agent_stats = _user_agent_pool_manager.get_pool_stats()
        connection_stats = _user_connection_pool_manager.get_pool_stats()
        
        return {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0.0',
            'pools': {
                'agent_pools': {
                    'active_users': agent_stats['active_users'],
                    'max_idle_minutes': int(os.getenv("POOL_MAX_IDLE_MINUTES", "30")),
                },
                'connection_pools': {
                    'active_users': connection_stats['active_users'],
                },
            },
            'config': {
                'workers': int(os.getenv("UVICORN_WORKERS", "1")),
                'cleanup_interval_seconds': int(os.getenv("POOL_CLEANUP_INTERVAL_SECONDS", "300")),
            }
        }
    except Exception as e:
        logger.error(f"Error in detailed health check: {e}")
        return {
            'status': 'degraded',
            'timestamp': datetime.utcnow().isoformat(),
            'error': str(e)
        }


@router.post('/chat')
async def chat_http(message_data: ChatMessage):
    """Legacy HTTP endpoint for chat - streams response as Server-Sent Events"""
    logger.info("Legacy HTTP chat endpoint accessed")
    
    async def generate_response():
        # This would need to be adapted to work with async streaming
        # For now, we'll return a simple message directing users to WebSocket
        yield f"data: {json.dumps({'message': 'Please use WebSocket endpoint /ws/chat/{{client_id}} for real-time chat'})}\n\n"
    
    return StreamingResponse(generate_response(), media_type="text/plain") 