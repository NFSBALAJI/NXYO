"""
Centralized logging configuration for the Nyxo Backend application.

This module provides structured logging with daily rotation, context preservation,
and environment-based log level configuration.
"""

import os
import logging
import logging.handlers
import json
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs JSON structured logs with context fields."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        # Base log structure
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "component": getattr(record, 'component', record.name),
            "message": record.getMessage(),
        }
        
        # Add thread_id if available
        if hasattr(record, 'thread_id'):
            log_entry["thread_id"] = record.thread_id
            
        # Add user_id if available
        if hasattr(record, 'user_id'):
            log_entry["user_id"] = record.user_id
            
        # Add workflow_step if available
        if hasattr(record, 'workflow_step'):
            log_entry["workflow_step"] = record.workflow_step
            
        # Add execution_time_ms if available
        if hasattr(record, 'execution_time_ms'):
            log_entry["execution_time_ms"] = record.execution_time_ms
            
        # Add extra details if available
        if hasattr(record, 'details'):
            log_entry["details"] = record.details
            
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_entry, default=str)


class NyxoLogger:
    """Centralized logger factory for the Nyxo application."""
    
    _loggers: Dict[str, logging.Logger] = {}
    _configured = False
    
    @classmethod
    def configure(cls, 
                  log_level: str = None,
                  log_dir: str = "logs",
                  max_bytes: int = 10 * 1024 * 1024,  # 10MB
                  backup_count: int = 30,  # 30 days
                  console_output: bool = True) -> None:
        """Configure logging system with daily rotation and structured format."""
        
        if cls._configured:
            return
            
        # Determine log level from environment or parameter
        if log_level is None:
            log_level = os.getenv("LOG_LEVEL", "INFO").upper()
            
        numeric_level = getattr(logging, log_level, logging.INFO)
        
        # Create logs directory
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(numeric_level)
        
        # Clear any existing handlers
        root_logger.handlers.clear()
        
        # Create structured formatter
        structured_formatter = StructuredFormatter()
        
        # Create main application log file handler
        file_handler = logging.FileHandler(
            filename=log_path / "nyxo-backend.log",
            encoding='utf-8'
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(structured_formatter)
        root_logger.addHandler(file_handler)
        
        # Create console handler for development/debugging
        if console_output:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(numeric_level)
            
            # Use simpler format for console in development
            if os.getenv("ENVIRONMENT", "development").lower() == "development":
                console_formatter = logging.Formatter(
                    '%(asctime)s - %(levelname)s - %(name)s - %(message)s'
                )
            else:
                console_formatter = structured_formatter
                
            console_handler.setFormatter(console_formatter)
            root_logger.addHandler(console_handler)
        
        # Create error-only handler for critical issues
        error_handler = logging.FileHandler(
            filename=log_path / "nyxo-backend-errors.log",
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(structured_formatter)
        root_logger.addHandler(error_handler)
        
        cls._configured = True
        
        # Log the configuration
        logger = cls.get_logger("logging_config")
        logger.info("Logging system configured", extra={
            "log_level": log_level,
            "log_dir": str(log_path),
            "max_bytes": max_bytes,
            "backup_count": backup_count,
            "console_output": console_output
        })
    
    @classmethod
    def get_logger(cls, name: str, component: str = None) -> logging.Logger:
        """Get or create a logger with the specified name and component."""
        
        if not cls._configured:
            cls.configure()
            
        if name not in cls._loggers:
            logger = logging.getLogger(name)
            
            # Add component attribute for structured logging
            if component:
                logger = LoggerAdapter(logger, {"component": component})
                
            cls._loggers[name] = logger
            
        return cls._loggers[name]


class LoggerAdapter(logging.LoggerAdapter):
    """Adapter to add context fields to log records."""
    
    def __init__(self, logger: logging.Logger, extra: Dict[str, Any]):
        super().__init__(logger, extra)
        
    def process(self, msg: str, kwargs: Dict[str, Any]) -> tuple:
        """Process log message and add context from extra fields."""
        
        # Merge adapter extra with call-time extra
        if 'extra' in kwargs:
            kwargs['extra'].update(self.extra)
        else:
            kwargs['extra'] = self.extra.copy()
            
        return msg, kwargs


def get_component_logger(component: str, 
                        thread_id: str = None, 
                        user_id: str = None) -> logging.Logger:
    """
    Get a logger configured for a specific component with optional context.
    
    Args:
        component: Component name (e.g., 'lawkpi_agent', 'database_node')
        thread_id: Optional thread/session ID for correlation
        user_id: Optional user ID for correlation
        
    Returns:
        Configured logger instance
    """
    logger = NyxoLogger.get_logger(component)
    
    # Add context if provided
    extra = {"component": component}
    if thread_id:
        extra["thread_id"] = thread_id
    if user_id:
        extra["user_id"] = user_id
        
    return LoggerAdapter(logger, extra)


def log_workflow_start(logger: logging.Logger, 
                      query: str, 
                      thread_id: str,
                      user_id: str = None,
                      workflow_phase: str = "initialization") -> None:
    """Log workflow start with standard context."""
    import hashlib
    
    query_hash = hashlib.sha256(query.encode()).hexdigest()[:8]
    
    logger.info("Starting workflow", extra={
        "workflow_step": "start",
        "query_hash": query_hash,
        "workflow_phase": workflow_phase,
        "thread_id": thread_id,
        "user_id": user_id
    })


def log_workflow_end(logger: logging.Logger,
                    thread_id: str,
                    execution_time_ms: int,
                    success: bool = True,
                    error: str = None) -> None:
    """Log workflow completion with performance metrics."""
    
    level = logging.INFO if success else logging.ERROR
    message = "Workflow completed" if success else "Workflow failed"
    
    extra = {
        "workflow_step": "end",
        "thread_id": thread_id,
        "execution_time_ms": execution_time_ms,
        "success": success
    }
    
    if error:
        extra["error"] = error
        
    logger.log(level, message, extra=extra)


def log_database_operation(logger: logging.Logger,
                          operation: str,
                          thread_id: str,
                          execution_time_ms: int,
                          result_rows: int = None,
                          query_complexity: str = None,
                          cache_hit: bool = False) -> None:
    """Log database operation with performance metrics."""
    
    logger.info(f"Database {operation} completed", extra={
        "workflow_step": "database_operation",
        "thread_id": thread_id,
        "execution_time_ms": execution_time_ms,
        "result_rows": result_rows,
        "query_complexity": query_complexity,
        "cache_hit": cache_hit
    })


def log_error_with_context(logger: logging.Logger,
                          error: Exception,
                          thread_id: str = None,
                          context: Dict[str, Any] = None) -> None:
    """Log error with full context for debugging."""
    
    extra = {
        "error_type": type(error).__name__,
        "error_message": str(error)
    }
    
    if thread_id:
        extra["thread_id"] = thread_id
        
    if context:
        extra["details"] = context
        
    logger.error("Error occurred", extra=extra, exc_info=True)


# Initialize logging on module import
if not os.getenv("SKIP_LOGGING_INIT"):
    NyxoLogger.configure()
