from traceback import extract_tb

import pytest

from fast_app.core.middlewares.handle_http_exceptions_middleware import HandleHttpExceptionsMiddleware
from fast_app.exceptions.common_exceptions import AppException


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [RuntimeError("test"), AppException("example")])
async def test_debug_traceback_contains_only_the_original_middleware_call(
    error: Exception, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENV", "debug")

    async def endpoint() -> None:
        raise error

    with pytest.raises(type(error)) as caught:
        await HandleHttpExceptionsMiddleware().handle(endpoint)

    assert caught.value is error
    frames = extract_tb(error.__traceback__)
    assert [frame.name for frame in frames].count("handle") == 1
    assert frames[-1].name == "endpoint"
