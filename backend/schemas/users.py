from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class UserContext(BaseModel):
    """Authenticated user's identity and access context."""

    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    department: str = Field(min_length=1)


class UserLoginRequest(BaseModel):
    """Credentials submitted during login."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """JWT access token returned after successful authentication."""

    model_config = ConfigDict(extra="forbid")

    access_token: str = Field(min_length=1)
    token_type: Literal["bearer"] = "bearer"
    expires_in_seconds: int = Field(gt=0)