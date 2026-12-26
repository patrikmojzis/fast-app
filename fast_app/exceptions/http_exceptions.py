from typing import Any

from quart import Response, jsonify

from fast_app.utils.serialisation import serialise, get_exception_error_type


class HttpException(Exception):
    def __init__(
        self, status_code: int | None, *, error_type: str | None = None,
        message: str | None = None, data: Any = None,
    ) -> None:
        super().__init__(message)
        self._message = message
        self._error_type = error_type or get_exception_error_type(self)
        self._status_code = status_code
        self._data = data

    def dict(self) -> dict[str, Any]:
        return {
            "error_type": self._error_type,
            "message": self._message,
            "data": self._data
        }

    @property
    def status_code(self) -> int | None:
        return self._status_code

    @property
    def error_type(self) -> str:
        return self._error_type

    def to_response(self) -> tuple[Response, int | None]:
        return jsonify(serialise(self.dict())), self.status_code


class UnauthorizedException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=401,
            **kwargs
        )
class ServerErrorException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=500,
            **kwargs
        )

class UnprocessableEntityException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=422,
            **kwargs
        )

class ForbiddenException(HttpException):
    def __init__(self,  **kwargs):
        super().__init__(
            status_code=403,
            **kwargs
        )

class TooManyRequestsException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=429,
            **kwargs
        )

class NotFoundException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=404,
            **kwargs
        )

class BadRequestException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=400,
            **kwargs
        )

class PayloadTooLargeException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=413,
            **kwargs
        )

class PaymentRequiredException(HttpException):
    def __init__(self, **kwargs):
        super().__init__(
            status_code=402,
            **kwargs
        )
