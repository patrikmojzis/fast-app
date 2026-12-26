import inspect
from functools import wraps
from typing import Any

from fast_app.core.stopwatch import Stopwatch


def stopwatch(func=None, *, logger=None):
    """
    Decorator that times the execution of a sync or async function using the Stopwatch class.
    
    Args:
        func: The function to be decorated (when used as @stopwatch)
        logger: Optional logger instance for logging timing results
    
    Example usage:
        @stopwatch
        def my_function():
            # Code to time
            pass
            
        # Or with logger
        @stopwatch(logger=my_logger)
        def my_function():
            # Code to time
            pass
    """
    def decorator(f):
        if inspect.iscoroutinefunction(f) or inspect.iscoroutinefunction(
            getattr(f, "__call__", None)
        ):

            @wraps(f)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                with Stopwatch(logger=logger):
                    return await f(*args, **kwargs)

            return async_wrapper

        @wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with Stopwatch(logger=logger):
                return f(*args, **kwargs)

        return wrapper

    # Handle both @stopwatch and @stopwatch() syntax
    if func is None:
        return decorator
    else:
        return decorator(func)
