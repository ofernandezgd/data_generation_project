"""Structured logging configuration for the application"""
import os
import sys
import logging
import json
from datetime import datetime
from typing import Any, Dict
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        # Add request context if present
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        
        return json.dumps(log_data)


class SimpleColoredFormatter(logging.Formatter):
    """Colored formatter for console output (development)"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors"""
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # Format: [TIMESTAMP] LEVEL - MODULE.FUNCTION - MESSAGE
        formatted = (
            f"{color}[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
            f"{record.levelname:8s}{reset} - "
            f"{record.module}.{record.funcName} - "
            f"{record.getMessage()}"
        )
        
        # Add exception info if present
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"
        
        return formatted


def setup_logging(
    level: str = None,
    json_logs: bool = None,
    log_file: str = None
) -> None:
    """
    Setup application logging configuration
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_logs: Whether to use JSON format (default: False for dev, True for prod)
        log_file: Path to log file (optional)
    """
    # Get configuration from environment or use defaults
    log_level = level or os.getenv("LOG_LEVEL", "INFO")
    use_json = json_logs if json_logs is not None else os.getenv("LOG_FORMAT", "simple") == "json"
    log_file_path = log_file or os.getenv("LOG_FILE")
    
    # Create logs directory if using file logging
    if log_file_path:
        log_dir = Path(log_file_path).parent
        log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    
    if use_json:
        console_handler.setFormatter(StructuredFormatter())
    else:
        console_handler.setFormatter(SimpleColoredFormatter())
    
    root_logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file_path:
        file_handler = logging.FileHandler(log_file_path)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(StructuredFormatter())  # Always use JSON for files
        root_logger.addHandler(file_handler)
    
    # Set levels for noisy third-party libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("streamlit").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
    
    # Log initial configuration
    root_logger.info(
        f"Logging configured - Level: {log_level}, Format: {'JSON' if use_json else 'Simple'}, "
        f"File: {log_file_path or 'None'}"
    )


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class LogContext:
    """Context manager for adding contextual information to logs"""
    
    def __init__(self, **context):
        """
        Initialize log context
        
        Args:
            **context: Key-value pairs to add to log context
        """
        self.context = context
        self.old_factory = None
    
    def __enter__(self):
        """Enter context manager"""
        old_factory = logging.getLogRecordFactory()
        self.old_factory = old_factory
        
        def record_factory(*args, **kwargs):
            record = old_factory(*args, **kwargs)
            for key, value in self.context.items():
                setattr(record, key, value)
            return record
        
        logging.setLogRecordFactory(record_factory)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context manager"""
        if self.old_factory:
            logging.setLogRecordFactory(self.old_factory)


def log_function_call(func):
    """Decorator to log function calls with arguments and results"""
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        
        # Log function entry
        logger.debug(
            f"Calling {func.__name__}",
            extra={
                "extra_data": {
                    "function": func.__name__,
                    "args_count": len(args),
                    "kwargs_keys": list(kwargs.keys())
                }
            }
        )
        
        try:
            result = func(*args, **kwargs)
            
            # Log successful execution
            logger.debug(
                f"Completed {func.__name__}",
                extra={
                    "extra_data": {
                        "function": func.__name__,
                        "success": True
                    }
                }
            )
            
            return result
            
        except Exception as e:
            # Log exception
            logger.error(
                f"Error in {func.__name__}: {str(e)}",
                exc_info=True,
                extra={
                    "extra_data": {
                        "function": func.__name__,
                        "error": str(e),
                        "error_type": type(e).__name__
                    }
                }
            )
            raise
    
    return wrapper


# Initialize logging on module import
setup_logging()

