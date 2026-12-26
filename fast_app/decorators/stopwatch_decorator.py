import inspect
from functools import wraps
from logging import Logger
from typing import Any, Callable, ParamSpec, TypeVar, overload

from fast_app.core.stopwatch import Stopwatch

P = ParamSpec("P")
R = TypeVar("R")


@overload
def stopwatch(func: Callable[P, R], *, logger: Logger | None = None) -> Callable[P, R]: ...


@overload
def stopwatch(
    func: None = None, *, logger: Logger | None = None
) -> Callable[[Callable[P, R]], Callable[P, R]]: ...


def stopwatch(
    func: Callable[..., Any] | None = None, *, logger: Logger | None = None
) -> Callable[..., Any]:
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
        if inspect.iscoroutinefunction(f):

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
    return decorator if func is None else decorator(func)
