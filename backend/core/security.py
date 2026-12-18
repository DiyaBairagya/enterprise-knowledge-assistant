
from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidTokenError
from passlib.context import CryptContext

from backend.core.config import settings


password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


def hash_password(password: str) -> str:
    """Generate a secure hash for a password."""

    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty.")

    return password_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a password against its stored hash."""

    if not plain_password or not hashed_password:
        return False

    return password_context.verify(
        plain_password,
        hashed_password,
    )


def create_access_token(
    user_data: dict,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""

    if not isinstance(user_data, dict) or not user_data:
        raise ValueError("User data must be a non-empty dictionary.")

    required_fields = {
        "user_id",
        "name",
        "role",
        "department",
    }

    if not required_fields.issubset(user_data):
        raise ValueError("User data is missing required fields.")

    expiration = datetime.now(timezone.utc) + (
        expires_delta
        or timedelta(
            minutes=settings.jwt_access_token_expire_minutes
        )
    )

    payload = {
        **user_data,
        "exp": expiration,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""

    if not isinstance(token, str) or not token.strip():
        raise ValueError("Access token cannot be empty.")

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )

        required_fields = {
            "user_id",
            "name",
            "role",
            "department",
        }

        if not required_fields.issubset(payload):
            raise ValueError("Token is missing required user information.")

        return payload

    except InvalidTokenError as exc:
        raise ValueError("Invalid or expired access token.") from exc
