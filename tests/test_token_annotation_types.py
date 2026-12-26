from typing import Any, Dict, Literal, Optional, assert_type, get_type_hints

from fast_app.core.jwt_auth import (
    ACCESS_TOKEN_TYPE,
    REFRESH_TOKEN_TYPE,
    AccessToken,
    RefreshToken,
    create_access_token,
    create_refresh_token,
    decode_token,
)


def check_narrowing(payload: AccessToken | RefreshToken) -> None:
    if payload["token_type"] == ACCESS_TOKEN_TYPE:
        assert_type(payload, AccessToken)
    else:
        assert_type(payload, RefreshToken)


def test_token_annotations_match_the_public_constants_and_defaults() -> None:
    kinds = get_type_hints(decode_token)["token_type"]
    assert kinds == Literal["access", "refresh"] | None
    assert get_type_hints(AccessToken)["token_type"] == Literal["access"]
    assert get_type_hints(RefreshToken)["token_type"] == Literal["refresh"]
    assert (ACCESS_TOKEN_TYPE, REFRESH_TOKEN_TYPE) == ("access", "refresh")
    for create in (create_access_token, create_refresh_token):
        assert get_type_hints(create)["metadata"] == Optional[Dict[str, Any]]
