from abc import ABC, abstractmethod
from functools import wraps
from typing import Callable, Any, Awaitable, Literal, ParamSpec

P = ParamSpec("P")


class Middleware(ABC):
    """Abstract base class for all middleware"""
    phase: Literal["pre_binding", "pre_validation", "post_validation"] = "post_validation"
    
    @abstractmethod
    async def handle(self, next_handler: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:
        """
        Handle the middleware logic
        
        Args:
            next_handler: The next handler in the chain
            *args, **kwargs: Arguments passed to the handler
            
        Returns:
            The response from the middleware chain
        """
        pass
    
    def __call__(self, func: Callable[P, Awaitable[Any]]) -> Callable[P, Awaitable[Any]]:
        """Make the middleware callable as a decorator"""
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            return await self.handle(func, *args, **kwargs)
        return wrapper
