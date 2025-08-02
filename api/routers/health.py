"""
Health router for Nyxo Backend API

Handles health check and utility endpoints.
"""

from datetime import datetime
import json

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


@router.post('/chat')
async def chat_http(message_data: ChatMessage):
    """Legacy HTTP endpoint for chat - streams response as Server-Sent Events"""
    logger.info("Legacy HTTP chat endpoint accessed")
    
    async def generate_response():
        # This would need to be adapted to work with async streaming
        # For now, we'll return a simple message directing users to WebSocket
        yield f"data: {json.dumps({'message': 'Please use WebSocket endpoint /ws/chat/{{client_id}} for real-time chat'})}\n\n"
    
    return StreamingResponse(generate_response(), media_type="text/plain") 