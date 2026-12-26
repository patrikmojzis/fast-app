import os
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Final, Optional, TypedDict, Literal

import jwt
from bson import ObjectId

from fast_app.exceptions.auth_exceptions import InvalidTokenTypeException, TokenExpiredException, InvalidTokenException
from fast_app.exceptions.common_exceptions import EnvMissingException
from fast_app.utils.datetime_utils import now

# Token types
ACCESS_TOKEN_TYPE: Final = "access"
REFRESH_TOKEN_TYPE: Final = "refresh"

# Token lifetimes (in seconds)
ACCESS_TOKEN_LIFETIME = int(os.getenv("ACCESS_TOKEN_LIFETIME", 60 * 15))  # 15 minutes
REFRESH_TOKEN_LIFETIME = int(os.getenv("REFRESH_TOKEN_LIFETIME", 60 * 60 * 24 * 7))  # 7 days
    
# JWT Algorithm
ALGORITHM = os.getenv("AUTH_JWT_ALGORITHM", "HS256")

class RefreshToken(TypedDict):
    sub: str | ObjectId  # User ID
    jti: str
    metadata: Optional[Dict[str, Any]]
    token_type: Literal["refresh"]
    iat: int
    exp: int

class AccessToken(TypedDict):
    sub: str | ObjectId  # User ID
    sid: str | ObjectId  # Auth ID
    metadata: Optional[Dict[str, Any]]
    token_type: Literal["access"]
    iat: int
    exp: int

def _validate_env():
    if not os.getenv("SECRET_KEY"):
        raise EnvMissingException("SECRET_KEY")


def hash_token_value(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def create_access_token(sub: str | ObjectId, sid: str | ObjectId, metadata: Optional[Dict[str, Any]] = None) -> str:
    """
    Create a JWT access token for a user.
    
    Args:
        sub: User ID
        sid: Auth ID
        metadata: Optional application data
        
    Returns:
        JWT access token string
    """
    _validate_env()

    present_time = now()
    
    payload: AccessToken = {
        "sub": str(sub),
        "sid": str(sid),
        "metadata": metadata,
        "token_type": ACCESS_TOKEN_TYPE,
        "iat": int(present_time.timestamp()),
        "exp": int((present_time + timedelta(seconds=ACCESS_TOKEN_LIFETIME)).timestamp()),
    }
    
    return jwt.encode(payload, os.getenv("SECRET_KEY"), algorithm=ALGORITHM)


def create_refresh_token(
    sub: str | ObjectId,
    metadata: Optional[Dict[str, Any]] = None,
    *,
    token_id: Optional[str] = None,
) -> str:
    """
    Create a JWT refresh token for a user.
    
    Args:
        sub: User ID
        metadata: Optional application data
        token_id: Optional token identifier
        
    Returns:
        JWT refresh token string
    """
    _validate_env()

    present_time = now()
    
    payload: RefreshToken = {
        "sub": str(sub),
        "jti": token_id or secrets.token_urlsafe(32),
        "metadata": metadata,
        "token_type": REFRESH_TOKEN_TYPE,
        "iat": int(present_time.timestamp()),
        "exp": int((present_time + timedelta(seconds=REFRESH_TOKEN_LIFETIME)).timestamp()),
    }
    
    return jwt.encode(payload, os.getenv("SECRET_KEY"), algorithm=ALGORITHM)


def decode_token(token: str, token_type: Optional[Literal["access", "refresh"]] = None) -> AccessToken | RefreshToken:
    """
    Decode and validate a JWT token.
    
    Args:
        token: JWT token string
        token_type: Expected token type (access/refresh), optional
        
    Returns:
        Decoded token payload
        
    Raises:
        InvalidTokenTypeException: If token type does not match the expected type
        TokenExpiredException: If token has expired
        InvalidTokenException: If token is invalid or malformed
    """
    _validate_env()

    try:
        payload = jwt.decode(
            token, 
            os.getenv("SECRET_KEY"), 
            algorithms=[ALGORITHM]
        )
        
        if token_type and payload.get("token_type") != token_type:
            raise InvalidTokenTypeException()
        
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpiredException()
    except jwt.InvalidTokenError:
        raise InvalidTokenException()
