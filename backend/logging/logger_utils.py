"""
Logger utilities and decorators for the Nyxo Backend application.

This module provides convenient utilities for adding logging to functions,
performance monitoring, and standardized log patterns.
"""

import time
import functools
import logging
from typing import Callable, Any, Dict, Optional
from .logging_config import get_component_logger, log_error_with_context


def log_function_call(component: str = None, 
                     log_args: bool = False, 
                     log_result: bool = False,
                     performance_threshold_ms: int = 1000):
    """
    Decorator to log function calls with optional performance monitoring.
    
    Args:
        component: Component name for the logger
        log_args: Whether to log function arguments
        log_result: Whether to log function result
        performance_threshold_ms: Log warning if execution exceeds this threshold
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Get logger for this function
            logger_name = component or func.__module__
            logger = get_component_logger(logger_name)
            
            # Extract thread_id from kwargs if available
            thread_id = kwargs.get('thread_id') or getattr(args[0] if args else None, 'thread_id', None)
            
            start_time = time.time()
            
            # Log function start
            extra = {
                "function": func.__name__,
                "workflow_step": f"function_{func.__name__}"
            }
            
            if thread_id:
                extra["thread_id"] = thread_id
                
            if log_args:
                extra["details"] = {
                    "args": str(args)[:200],  # Truncate long args
                    "kwargs": {k: str(v)[:200] for k, v in kwargs.items()}
                }
            
            logger.debug(f"Calling {func.__name__}", extra=extra)
            
            try:
                # Execute function
                result = func(*args, **kwargs)
                
                # Calculate execution time
                execution_time_ms = int((time.time() - start_time) * 1000)
                
                # Log completion
                log_extra = {
                    "function": func.__name__,
                    "workflow_step": f"function_{func.__name__}_complete",
                    "execution_time_ms": execution_time_ms
                }
                
                if thread_id:
                    log_extra["thread_id"] = thread_id
                
                if log_result and result is not None:
                    log_extra["details"] = {"result_type": type(result).__name__}
                
                # Log performance warning if threshold exceeded
                if execution_time_ms > performance_threshold_ms:
                    logger.warning(f"{func.__name__} execution exceeded threshold", extra=log_extra)
                else:
                    logger.debug(f"{func.__name__} completed", extra=log_extra)
                
                return result
                
            except Exception as e:
                # Calculate execution time for failed call
                execution_time_ms = int((time.time() - start_time) * 1000)
                
                # Log error with context
                error_context = {
                    "function": func.__name__,
                    "execution_time_ms": execution_time_ms
                }
                
                if log_args:
                    error_context["args"] = str(args)[:200]
                    error_context["kwargs"] = {k: str(v)[:200] for k, v in kwargs.items()}
                
                log_error_with_context(logger, e, thread_id, error_context)
                raise
                
        return wrapper
    return decorator


def log_database_query(logger: logging.Logger, 
                      query: str, 
                      thread_id: str = None,
                      params: Dict[str, Any] = None) -> None:
    """Log database query with sanitized content."""
    
    # Sanitize query for logging (remove sensitive data)
    sanitized_query = query[:200] + "..." if len(query) > 200 else query
    
    extra = {
        "workflow_step": "database_query",
        "query_length": len(query),
        "has_params": bool(params)
    }
    
    if thread_id:
        extra["thread_id"] = thread_id
        
    logger.debug("Executing database query", extra={
        **extra,
        "details": {"query_preview": sanitized_query}
    })


def log_llm_interaction(logger: logging.Logger,
                       model: str,
                       prompt_tokens: int = None,
                       completion_tokens: int = None,
                       thread_id: str = None,
                       execution_time_ms: int = None,
                       user_id: str = None,
                       total_tokens: int = None) -> None:
    """Log LLM interaction with token usage and performance."""
    
    extra = {
        "workflow_step": "llm_interaction",
        "model": model
    }
    
    if thread_id:
        extra["thread_id"] = thread_id
        
    if user_id:
        extra["user_id"] = user_id
        
    if execution_time_ms:
        extra["execution_time_ms"] = execution_time_ms
        
    details = {}
    if prompt_tokens is not None:
        details["prompt_tokens"] = prompt_tokens
    if completion_tokens is not None:
        details["completion_tokens"] = completion_tokens
    if total_tokens is not None:
        details["total_tokens"] = total_tokens
    elif prompt_tokens is not None and completion_tokens is not None:
        details["total_tokens"] = prompt_tokens + completion_tokens
        
    if details:
        extra["details"] = details
        
    logger.info("LLM interaction completed", extra=extra)


def log_request_token_summary(logger: logging.Logger,
                             thread_id: str = None,
                             user_id: str = None,
                             total_llm_calls: int = 0,
                             total_prompt_tokens: int = 0,
                             total_completion_tokens: int = 0,
                             total_tokens: int = 0,
                             model_usage: Dict[str, Any] = None,
                             execution_time_ms: int = None) -> None:
    """Log comprehensive token usage summary for an entire request."""
    
    extra = {
        "workflow_step": "request_token_summary",
        "total_llm_calls": total_llm_calls,
        "total_prompt_tokens": total_prompt_tokens,
        "total_completion_tokens": total_completion_tokens,
        "total_tokens": total_tokens
    }
    
    if thread_id:
        extra["thread_id"] = thread_id
        
    if user_id:
        extra["user_id"] = user_id
        
    if execution_time_ms:
        extra["execution_time_ms"] = execution_time_ms
        
    if model_usage:
        extra["model_usage"] = model_usage
        
    logger.info("Request token usage summary", extra=extra)


def log_websocket_event(logger: logging.Logger,
                       event_type: str,
                       client_id: str = None,
                       thread_id: str = None,
                       user_id: str = None,
                       message_size: int = None) -> None:
    """Log WebSocket events with client correlation."""
    
    extra = {
        "workflow_step": "websocket_event",
        "event_type": event_type
    }
    
    if client_id:
        extra["client_id"] = client_id
    if thread_id:
        extra["thread_id"] = thread_id
    if user_id:
        extra["user_id"] = user_id
    if message_size:
        extra["details"] = {"message_size_bytes": message_size}
        
    logger.info(f"WebSocket {event_type}", extra=extra)


def log_chart_generation(logger: logging.Logger,
                        chart_type: str,
                        thread_id: str = None,
                        generation_time_ms: int = None,
                        config_size_bytes: int = None,
                        data_points: int = None) -> None:
    """Log chart generation with metadata."""
    
    extra = {
        "workflow_step": "chart_generation",
        "chart_type": chart_type
    }
    
    if thread_id:
        extra["thread_id"] = thread_id
    if generation_time_ms:
        extra["execution_time_ms"] = generation_time_ms
        
    details = {}
    if config_size_bytes:
        details["config_size_bytes"] = config_size_bytes
    if data_points:
        details["data_points"] = data_points
        
    if details:
        extra["details"] = details
        
    logger.info("Chart generated", extra=extra)


class PerformanceMonitor:
    """Context manager for monitoring and logging performance metrics."""
    
    def __init__(self, 
                 logger: logging.Logger, 
                 operation: str,
                 thread_id: str = None,
                 threshold_ms: int = 1000):
        self.logger = logger
        self.operation = operation
        self.thread_id = thread_id
        self.threshold_ms = threshold_ms
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        
        extra = {
            "workflow_step": f"{self.operation}_start",
            "operation": self.operation
        }
        
        if self.thread_id:
            extra["thread_id"] = self.thread_id
            
        self.logger.debug(f"Starting {self.operation}", extra=extra)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        execution_time_ms = int((time.time() - self.start_time) * 1000)
        
        extra = {
            "workflow_step": f"{self.operation}_complete",
            "operation": self.operation,
            "execution_time_ms": execution_time_ms
        }
        
        if self.thread_id:
            extra["thread_id"] = self.thread_id
            
        # Choose log level based on performance and success
        if exc_type is not None:
            self.logger.error(f"{self.operation} failed", extra=extra, exc_info=True)
        elif execution_time_ms > self.threshold_ms:
            self.logger.warning(f"{self.operation} exceeded performance threshold", extra=extra)
        else:
            self.logger.info(f"{self.operation} completed", extra=extra)


def sanitize_for_logging(data: Any, max_length: int = 200) -> str:
    """Sanitize data for safe logging (remove PII, truncate long strings)."""
    
    if data is None:
        return "None"
        
    # Convert to string
    data_str = str(data)
    
    # Truncate if too long
    if len(data_str) > max_length:
        data_str = data_str[:max_length] + "..."
        
    # Remove potential PII patterns (basic implementation)
    import re
    
    # Remove email-like patterns
    data_str = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', data_str)
    
    # Remove phone-like patterns
    data_str = re.sub(r'\b\d{3}-?\d{3}-?\d{4}\b', '[PHONE]', data_str)
    
    # Remove SSN-like patterns
    data_str = re.sub(r'\b\d{3}-?\d{2}-?\d{4}\b', '[SSN]', data_str)
    
    return data_str


class LogSampler:
    """Utility for sampling high-frequency log messages."""
    
    def __init__(self, sample_rate: float = 0.1):
        """
        Initialize log sampler.
        
        Args:
            sample_rate: Fraction of messages to log (0.1 = 10%)
        """
        self.sample_rate = sample_rate
        self._counter = 0
        
    def should_log(self) -> bool:
        """Determine if current message should be logged based on sample rate."""
        import random
        return random.random() < self.sample_rate
        
    def should_log_periodic(self, period: int = 100) -> bool:
        """Log every Nth message instead of random sampling."""
        self._counter += 1
        return self._counter % period == 0
