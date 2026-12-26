import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from fast_app.utils.logging import get_log_file_path
from typing import Iterable, List, TypedDict
from fast_app.utils.datetime_utils import now

# Shared helpers for jobs
DEFAULT_LOG_ERRORS_CHECK_MINUTES: int = 5

class LogErrorEntry(TypedDict):
    """Typed dictionary for log error entries returned by get_error_entries"""
    timestamp: str
    logger: str
    level: str
    message: str
    traceback: List[str]


class LogErrorsChecker:
    def __init__(self, *, check_minutes: int = 5, log_file_path: Path = None):
        self.check_minutes = check_minutes
        self.log_file_path = log_file_path

        if not self.log_file_path:
            configured = get_log_file_path()
            if configured is not None:
                self.log_file_path = configured
            else:
                # Default to project root /log when used in user projects
                project_root = Path(os.getcwd())
                self.log_file_path = project_root / "log" / "app.log"

    def parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp from log entry"""
        try:
            # Format: "2025-07-19 07:32:26,112"
            # Remove milliseconds and parse
            timestamp_clean = timestamp_str.split(',')[0]
            return datetime.strptime(timestamp_clean, "%Y-%m-%d %H:%M:%S")
        except (ValueError, IndexError) as e:
            logging.warning(f"Could not parse timestamp '{timestamp_str}': {e}")
            return None
    
    def is_recent_entry(self, timestamp_str: str) -> bool:
        """Check if log entry is from the last 5 minutes"""
        entry_time = self.parse_timestamp(timestamp_str)
        if entry_time is None:
            return False
            
        cutoff_time = now() - timedelta(minutes=self.check_minutes)
        return entry_time >= cutoff_time
    
    def get_error_entries(self) -> List[LogErrorEntry]:
        """Parse log content and extract ERROR/CRITICAL entries from last `self.check_minutes` minutes"""
        if not self.log_file_path.exists():
                logging.warning(f"Log file not found: {self.log_file_path}")
                return []
            
        # Read the entire log file
        with open(self.log_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if not content.strip():
            return []

        lines = content.split('\n')
        errors = []
        current_error = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            parts = line.split(" - ", 3)
            if len(parts) == 4 and parts[2] in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
                if current_error and self.is_recent_entry(current_error["timestamp"]):
                    errors.append(current_error)

                timestamp, logger_name, level, message = parts
                current_error = None
                if level in {"ERROR", "CRITICAL"}:
                    current_error = {
                        "timestamp": timestamp,
                        "logger": logger_name,
                        "level": level,
                        "message": message,
                        "traceback": [],
                    }
            elif current_error:
                current_error["traceback"].append(line)

        # Don't forget the last error
        if current_error and self.is_recent_entry(current_error['timestamp']):
            errors.append(current_error)
            
        return errors


def process_traceback(traceback_lines: List[str]) -> List[str]:
    """Truncate long tracebacks to the first and last 10 lines."""
    if len(traceback_lines) > 20:
        first_10 = traceback_lines[:10]
        last_10 = traceback_lines[-10:]
        return first_10 + ["... (middle of traceback omitted) ..."] + last_10
    return traceback_lines


def gather_error_entries(*, check_minutes: int, log_file_paths: Iterable[Path] | None = None) -> List[LogErrorEntry]:
    """Collect error entries from one or multiple log files.

    If `log_file_paths` is None or empty, uses the default configured log file.
    """
    if log_file_paths:
        errors: List[LogErrorEntry] = []
        for p in log_file_paths:
            checker = LogErrorsChecker(check_minutes=check_minutes, log_file_path=Path(p))
            errors.extend(checker.get_error_entries())
        return errors
    return LogErrorsChecker(check_minutes=check_minutes).get_error_entries()