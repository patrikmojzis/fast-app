from typing import Any, assert_type

import pytest
from quart import Quart, Response

from fast_app.exceptions.common_exceptions import AppException
from fast_app.exceptions.http_exceptions import HttpException


@pytest.mark.asyncio
async def test_http_error_conversion_preserves_status_and_data() -> None:
    app = Quart(__name__)
    error = AppException("Duplicate", http_status_code=409, error_type="duplicate", data={"row": 3})
    http = assert_type(error.to_http_exception(), HttpException)
    assert_type(http.dict(), dict[str, Any])
    assert_type(http.error_type, str)
    assert_type(http.status_code, int | None)
    assert AppException("No status").to_http_exception().status_code is None

    async with app.app_context():
        response, status = assert_type(error.to_response(), tuple[Response, int | None])
        assert status == 409
        assert await response.get_json() == {
            "message": "Duplicate", "error_type": "duplicate", "data": {"row": 3},
        }
