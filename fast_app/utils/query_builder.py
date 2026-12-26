from typing import TYPE_CHECKING, Any, Awaitable, Callable, Generic, Self, TypeVar

if TYPE_CHECKING:
    from fast_app.contracts.model import Model

TModel = TypeVar("TModel", bound="Model")


class QueryBuilder(Generic[TModel]):
    def __init__(
        self, model_class: type[TModel], query: dict[str, Any] | None = None
    ) -> None:
        self.model_class = model_class
        self.query = query.copy() if query is not None else {}
        self.sort_options: tuple[Any, ...] | None = None
        self.limit_value: int | None = None
        self.skip_value: int | str | None = None
        self._pending_coroutines: list[Awaitable[dict[str, Any]]] = []

    async def __build_kwargs(self) -> dict[str, Any]:
        """Build kwargs for the query"""
        kwargs: dict[str, Any] = {}
        if self.sort_options is not None:
            kwargs['sort'] = self.sort_options
        if self.limit_value is not None:
            kwargs['limit'] = self.limit_value
        if self.skip_value is not None:
            kwargs['skip'] = int(self.skip_value)
        return kwargs
    
    async def find(self) -> list[TModel]:
        """Execute the query and return results"""
        await self._apply_pending_coroutines()
        
        return await self.model_class.find(self.query.copy(), **(await self.__build_kwargs()))

    async def find_one(self) -> TModel | None:
        """Execute the query and return a single result"""
        # Apply any pending coroutines
        await self._apply_pending_coroutines()
        
        return await self.model_class.find_one(self.query.copy(), **(await self.__build_kwargs()))
        
    async def count(self) -> int:
        """Count matching documents"""
        # Apply any pending coroutines
        await self._apply_pending_coroutines()
        
        return await self.model_class.count(self.query.copy())
        
    def limit(self, value: int | None) -> Self:
        """Set limit"""
        self.limit_value = value
        return self
        
    def skip(self, value: int | str | None) -> Self:
        """Set skip"""
        self.skip_value = value
        return self
        
    def sort(self, *args: Any) -> Self:
        """Set sort options"""
        if len(args) == 2 and isinstance(args[0], str) and isinstance(args[1], int):
            self.sort_options = (args,)
        elif len(args) == 1 and isinstance(args[0], list) and all(
            isinstance(pair, (list, tuple)) for pair in args[0]
        ):
            self.sort_options = tuple(args[0])
        else:
            self.sort_options = args
        return self
    
    async def _apply_pending_coroutines(self) -> None:
        """Apply any pending async scope results"""
        for coroutine in self._pending_coroutines:
            query_update = await coroutine
            self.query.update(query_update)
        self._pending_coroutines = []
    
    # This allows extending with custom scopes
    def __getattr__(self, name: str) -> Callable[..., "QueryBuilder[TModel]"]:
        if hasattr(self.model_class, f"scope_{name}"):
            scope_method = getattr(self.model_class, f"scope_{name}")
            
            def scope_wrapper(*args: Any, **kwargs: Any) -> "QueryBuilder[TModel]":
                # Run the scope method
                result = scope_method(self.query, *args, **kwargs)
                
                # If it's a coroutine, add to pending list
                if hasattr(result, "__await__"):
                    self._pending_coroutines.append(result)
                else:
                    # Handle synchronous scope directly
                    self.query = result
                
                return self
                
            return scope_wrapper
            
        raise AttributeError(f"No scope named '{name}' on {self.model_class.__name__}")