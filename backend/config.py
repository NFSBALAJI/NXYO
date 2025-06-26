"""
Configuration settings for the nyxo backend application.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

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

# LLM configuration
LLM_CONFIG = {
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0.1")),
    "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "4096")),
}

# Chat API configuration
CHAT_API_CONFIG = {
    "timeout_seconds": int(os.getenv("CHAT_API_TIMEOUT_SECONDS", "360")),  # 6 minutes default
}
