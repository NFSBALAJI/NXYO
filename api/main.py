"""
main.py - Nyxo Backend API main entrypoint

This is the main entry point for the Nyxo Backend API server.
It imports the configured FastAPI app and starts the server.
"""

import os
import uvicorn

from backend.logging.logging_config import get_component_logger
from api.app import app

logger = get_component_logger("main_server")

if __name__ == '__main__':
    logger.info("Starting Nyxo Backend API server")
        
    cert_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'cert_.pem')
    key_path = os.path.join(os.path.dirname(__file__), '..', 'certs', 'key_.pem')
    resload_needed = os.getenv("NYXO_RELOAD_NEEDED",False)
    if os.path.exists(cert_path) and os.path.exists(key_path):
        # Run with SSL
        logger.info("SSL certificates found. Starting server with HTTPS on port 5001")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001,
            ssl_keyfile=key_path,
            ssl_certfile=cert_path,
        )
    else:
        logger.warning("SSL certificates not found. Running without SSL on port 5001")
        logger.info("Server will be available at http://localhost:5001")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=5001,
            reload=resload_needed
        )