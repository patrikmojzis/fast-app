import hashlib
import json
from typing import Any, Callable, Awaitable

from quart import request, Response

from fast_app.contracts.middleware import Middleware


class EtagMiddleware(Middleware):
    """Middleware for handling ETags to enable HTTP caching"""
    
    async def handle(self, next_handler: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:
        # Call the original function
        response = await next_handler(*args, **kwargs)

        if isinstance(response, Response) and response.is_json:
            if response.status_code in {204, 205, 304}:
                return response
            res_string = json.dumps(await response.get_json())

            # Generate the ETag
            etag_value = hashlib.sha1(res_string.encode()).hexdigest()

            response.headers['ETag'] = etag_value

            if (
                request.method in {"GET", "HEAD"}
                and response.status_code == 200
                and request.headers.get('If-None-Match') == etag_value
            ):
                response.status_code = 304
                response.set_data(b"")
                response.headers.pop("Content-Length", None)

        return response


