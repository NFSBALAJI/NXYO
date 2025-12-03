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
    reload_needed = os.getenv("NYXO_RELOAD_NEEDED", "false").lower() == "true"
    
    # Worker configuration - use multiple workers in production for better concurrency
    workers = int(os.getenv("UVICORN_WORKERS", "1"))
    timeout_keep_alive = int(os.getenv("UVICORN_TIMEOUT_KEEP_ALIVE", "120"))
    port = int(os.getenv("UVICORN_PORT", "5001"))
    # Common uvicorn config
    uvicorn_config = {
        "host": "0.0.0.0",
        "port": port,
        "timeout_keep_alive": timeout_keep_alive,
        "limit_concurrency": 100,  # Limit concurrent connections
        "limit_max_requests": 10000,  # Restart workers after N requests to prevent memory leaks
    }
    
    if os.path.exists(cert_path) and os.path.exists(key_path):
        # Run with SSL
        logger.info(f"SSL certificates found. Starting server with HTTPS on port {port} with {workers} worker(s)")
        uvicorn.run(
            "api.app:app",
            ssl_keyfile=key_path,
            ssl_certfile=cert_path,
            workers=workers if not reload_needed else 1,
            reload=reload_needed,
            **uvicorn_config
        )
    else:
        logger.warning(f"SSL certificates not found. Running without SSL on port {port} with {workers} worker(s)")
        logger.info(f"Server will be available at http://localhost:{port}")
        uvicorn.run(
            "api.app:app",
            workers=workers if not reload_needed else 1,
            reload=reload_needed,
            **uvicorn_config
        )