import json
import time
import logging
from typing import Callable, Any
import requests
import signal
from contextlib import contextmanager
import concurrent.futures
import threading

from dotenv import load_dotenv
import os

def get_description_from_role_json(role :str):
    load_dotenv()  # Load environment variables from .env file
    roles_json_path = os.getenv("ROLES_JSON_PATH", "backend/roles.json")
    with open(roles_json_path, 'r') as file:
        data = json.load(file)
        for item in data["roles"]:
            if item["role"] == role:
                return item["description"]
    return None

def check_if_general_or_law(state):
    if "GENERAL" in state['category']:
        return "GENERAL"
    else:
        return "LAW_KPI"

def check_if_data_or_analysis(state):
    if "DATABASE" in state['query_type']:
        return "DATABASE"
    elif "ANALYSIS" in state['query_type']:
        return "ANALYSIS"
    else:
        return "REPORT"
    
def check_if_is_valid(state):
    """
    Check if the output of the query is valid.
    
    Args:
        state: The current state of the workflow
        
    Returns:
        "VALID" if the output is valid, "INVALID" otherwise
    """
    if state['is_valid']:
        return "VALID"
    else:
        return "INVALID"

def retry_on_rate_limit(func: Callable, *args, max_retries: int = None, sleep_seconds: int = None, **kwargs) -> Any:
    """
    Retry a function call with exponential backoff on rate limit errors.
    
    Args:
        func: The function to retry
        *args: Positional arguments for the function
        max_retries: Maximum number of retries (default: from config)
        sleep_seconds: Sleep duration between retries (default: from config)
        **kwargs: Keyword arguments for the function
        
    Returns:
        The result of the function call
        
    Raises:
        Exception: The last exception encountered if all retries are exhausted
    """
    # Import config here to avoid circular imports
    from backend.core.config import RATE_LIMIT_RETRY_CONFIG
    
    if max_retries is None:
        max_retries = RATE_LIMIT_RETRY_CONFIG["max_retries"]
    if sleep_seconds is None:
        sleep_seconds = RATE_LIMIT_RETRY_CONFIG["sleep_seconds"]
    
    last_exception = None
    
    for attempt in range(max_retries + 1):  # +1 for initial attempt
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Check if it's a GraphInterrupt - if so, re-raise immediately
            if "GraphInterrupt" in str(type(e)) or "interrupt" in str(type(e)).lower():
                # Re-raise GraphInterrupt immediately without retrying
                raise e
            
            # Check if it's a rate limit error (HTTP 429)
            is_rate_limit_error = False
            
            # Check different ways the 429 error might surface
            if hasattr(e, 'status_code') and e.status_code == 429:
                is_rate_limit_error = True
            elif hasattr(e, 'response') and hasattr(e.response, 'status_code') and e.response.status_code == 429:
                is_rate_limit_error = True
            elif hasattr(e, 'code') and e.code == 429:
                is_rate_limit_error = True
            # Check for common rate limit error messages (be more specific)
            elif any(phrase in str(e).lower() for phrase in ['rate limit exceeded', 'too many requests', 'quota exceeded', 'rate_limit_exceeded']):
                is_rate_limit_error = True
            # Check specifically for OpenAI rate limit errors
            elif 'openai' in str(type(e)).lower() and ('429' in str(e) or 'rate limit' in str(e).lower()):
                is_rate_limit_error = True
            
            if is_rate_limit_error and attempt < max_retries:
                logging.warning(f"Rate limit error encountered (attempt {attempt + 1}/{max_retries + 1}). Sleeping for {sleep_seconds} seconds...")
                time.sleep(sleep_seconds)
                last_exception = e
                continue
            else:
                # If it's not a rate limit error or we've exhausted retries, raise the exception
                raise e
    
    # This should never be reached, but just in case
    if last_exception:
        raise last_exception

@contextmanager
def timeout_context(seconds: int):
    """
    Context manager for setting a timeout on operations.
    
    Args:
        seconds: Timeout duration in seconds
        
    Raises:
        TimeoutError: If the operation exceeds the specified timeout
    """
    def timeout_handler(signum, frame):
        raise TimeoutError(f"Operation timed out after {seconds} seconds")
    
    # Check if we're in the main thread - only use signal-based timeout in main thread
    if threading.current_thread() is threading.main_thread():
        try:
            # Set up the signal handler
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(seconds)
            
            try:
                yield
            finally:
                # Clean up: cancel the alarm and restore the old handler
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)
        except ValueError as e:
            # If signal setup fails (e.g., on some systems), fall back to no timeout
            if "signal only works in main thread" in str(e):
                yield
            else:
                raise
    else:
        # In non-main threads, we can't use signals, so just yield without timeout
        # The timeout will be handled at a higher level by with_timeout using ThreadPoolExecutor
        yield


def with_timeout(func: Callable, timeout_seconds: int = None, *args, **kwargs) -> Any:
    """
    Execute a function with a timeout.
    
    Args:
        func: The function to execute
        timeout_seconds: Timeout duration in seconds (default: from config or 360)
        *args: Positional arguments for the function
        **kwargs: Keyword arguments for the function
        
    Returns:
        The result of the function call
        
    Raises:
        TimeoutError: If the function execution exceeds the timeout
    """
    # Import config here to avoid circular imports
    from backend.core.config import CHAT_API_CONFIG
    
    if timeout_seconds is None:
        timeout_seconds = CHAT_API_CONFIG["timeout_seconds"]
    
    # If we're in the main thread, use the signal-based timeout context
    if threading.current_thread() is threading.main_thread():
        with timeout_context(timeout_seconds):
            return func(*args, **kwargs)
    else:
        # If we're in a worker thread, use ThreadPoolExecutor for timeout
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(func, *args, **kwargs)
            try:
                return future.result(timeout=timeout_seconds)
            except concurrent.futures.TimeoutError:
                raise TimeoutError(f"Operation timed out after {timeout_seconds} seconds")
