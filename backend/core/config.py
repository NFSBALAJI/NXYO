"""
Configuration settings for the nyxo backend application.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file (if exists)
# override=False ensures Docker's environment variables take precedence
load_dotenv(override=False)

# Retry configuration for handling OpenAI rate limits (HTTP 429)
RATE_LIMIT_RETRY_CONFIG = {
    "max_retries": int(os.getenv("RATE_LIMIT_MAX_RETRIES", "3")),
    "sleep_seconds": int(os.getenv("RATE_LIMIT_SLEEP_SECONDS", "30")),
}

# Other configuration settings can be added here
# Database configuration
ORACLE_DB_CONFIG = {
    "connection_timeout": int(os.getenv("DB_CONNECTION_TIMEOUT", "30")),
}

# PostgreSQL configuration
DATABASE_CONFIG = {
    "url": os.getenv("DATABASE_URL"),
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "db": os.getenv("POSTGRES_DB", "nyxo_db"),
    "user": os.getenv("POSTGRES_USER", "nyxo_user"),
    "password": os.getenv("POSTGRES_PASSWORD", "nyxo_password"),
    "use_postgres": os.getenv("USE_POSTGRES", "false").lower() == "true",
}

# LLM configuration
LLM_CONFIG = {
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0.1")),
    "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "4096")),
}

# Chat API configuration
CHAT_API_CONFIG = {
    "timeout_seconds": int(os.getenv("CHAT_API_TIMEOUT_SECONDS", "360")),  # 6 minutes default
}

# JWT configuration
JWT_CONFIG = {
    "secret": os.getenv("JWT_SECRET", "dev_secret_key_change_in_production"),
    "algorithm": os.getenv("JWT_ALGORITHM", "HS256"),
    "expiration_seconds": int(os.getenv("JWT_EXP_DELTA_SECONDS", "3600"))  # 1 hour
}

# Logging configuration
LOGGING_CONFIG = {
    "log_level": os.getenv("LOG_LEVEL", "DEBUG").upper(),
    "log_dir": os.getenv("LOG_DIR", "logs"),
    "max_bytes": int(os.getenv("LOG_MAX_BYTES", "10485760")),  # 10MB
    "backup_count": int(os.getenv("LOG_BACKUP_COUNT", "30")),  # 30 days
    "console_output": os.getenv("LOG_CONSOLE_OUTPUT", "true").lower() == "true",
}

# Export for easy importing
JWT_SECRET = JWT_CONFIG["secret"]
JWT_ALGORITHM = JWT_CONFIG["algorithm"] 
JWT_EXP_DELTA_SECONDS = JWT_CONFIG["expiration_seconds"]
