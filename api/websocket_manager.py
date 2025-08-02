"""
websocket_manager.py - WebSocket connection manager and helpers for Nyxo Backend API
"""
import json
from typing import Dict
from fastapi import WebSocket
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("websocket_manager")

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        logger.debug("ConnectionManager initialized")
    
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"WebSocket connection established for client: {client_id}")
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"WebSocket connection closed for client: {client_id}")
        else:
            logger.warning(f"Attempted to disconnect non-existent client: {client_id}")
    
    async def send_message(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            try:
                await websocket.send_text(json.dumps(message))
                logger.debug(f"Message sent to client {client_id}: {type(message.get('progress', message.get('answer', 'unknown')))}")
            except Exception as e:
                logger.error(f"WebSocket send error for {client_id}: {e}")
                self.disconnect(client_id)
        else:
            logger.warning(f"Attempted to send message to non-existent client: {client_id}")
