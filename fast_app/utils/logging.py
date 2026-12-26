import logging
import os
import sys
from pathlib import Path

_logging_configured = False
_log_file_path: Path | None = None
_file_handler: logging.FileHandler | None = None

def setup_logging(log_file_name: str | None = None):
    """
    Setup logging for the application.

    Log levels:
    - CRITICAL
    - ERROR
    - WARNING
    - INFO
    - DEBUG
    - NOTSET
    """
    global _logging_configured, _log_file_path, _file_handler
    
    # Get the project root directory using the current working directory
    project_root = Path.cwd()
    log_dir = project_root / "log"
    file_name = log_file_name if log_file_name else os.getenv('LOG_FILE_NAME', 'app.log')
    log_file = log_dir / file_name
    
    # If already configured and path matches, skip reconfiguration
    if _logging_configured and _log_file_path == log_file:
        return

    # Ensure log directory exists
    log_dir.mkdir(exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(os.getenv('LOG_LEVEL', 'DEBUG').upper())
    
    # Open the replacement before detaching the active handlers.
    file_handler = logging.FileHandler(str(log_file), mode='a')
    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    root_logger.handlers.clear()
    if _file_handler is not None:
        _file_handler.close()
    _file_handler = file_handler
    root_logger.addHandler(file_handler)
    
    # Add console handler for debug environment
    if os.getenv('ENV') == 'debug':
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter('%(levelname)s - %(name)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    
    # Set up global exception handler to catch uncaught exceptions
    def log_uncaught_exception(exc_type, exc_value, exc_traceback):
        # Don't log KeyboardInterrupt (Ctrl+C)
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        # Log all other uncaught exceptions
        logging.critical(
            "Uncaught exception crashed the application", 
            exc_info=(exc_type, exc_value, exc_traceback)
        )
    
    # Install the global exception handler
    sys.excepthook = log_uncaught_exception
    
    _log_file_path = log_file

    _logging_configured = True
    logging.debug("Logging configured successfully with global exception handling")


def get_log_file_path() -> Path | None:
    return _log_file_path
