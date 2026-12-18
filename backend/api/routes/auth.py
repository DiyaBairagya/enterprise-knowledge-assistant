
import os
from datetime import timedelta

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, status

from backend.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from backend.core.config import settings
from backend.schemas.users import (
    UserLoginRequest,
    TokenResponse,
)


load_dotenv()

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# Demo employee accounts.
# Passwords are loaded from environment variables and hashed in memory.

DEMO_USER_CONFIG = {
    "hr_demo": {
        "user_id": "demo-hr-001",
        "name": "HR Demo User",
        "role": "HR",
        "department": "Human Resources",
        "password_env": "DEMO_HR_PASSWORD",
    },
    "it_demo": {
        "user_id": "demo-it-001",
        "name": "IT Demo User",
        "role": "IT",
        "department": "IT",
        "password_env": "DEMO_IT_PASSWORD",
    },
    "finance_demo": {
        "user_id": "demo-finance-001",
        "name": "Finance Demo User",
        "role": "Finance",
        "department": "Finance",
        "password_env": "DEMO_FINANCE_PASSWORD",
    },
    "admin_demo": {
        "user_id": "demo-admin-001",
        "name": "Admin Demo User",
        "role": "Admin",
        "department": "Administration",
        "password_env": "DEMO_ADMIN_PASSWORD",
    },
}


def load_demo_users() -> dict:
    """Load configured demo accounts with hashed passwords."""

    users = {}

    for username, configuration in DEMO_USER_CONFIG.items():
        password = os.getenv(configuration["password_env"])

        if not password:
            continue

        users[username] = {
            **{
                key: value
                for key, value in configuration.items()
                if key != "password_env"
            },
            "hashed_password": hash_password(password),
        }

    return users


DEMO_USERS = load_demo_users()


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(credentials: UserLoginRequest) -> TokenResponse:
    """Authenticate a demo employee and return a JWT."""

    user = DEMO_USERS.get(credentials.username)

    if user is None or not verify_password(
        credentials.password,
        user["hashed_password"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_data = {
        "user_id": user["user_id"],
        "name": user["name"],
        "role": user["role"],
        "department": user["department"],
    }

    expiration_minutes = (
        settings.jwt_access_token_expire_minutes
    )

    access_token = create_access_token(
        user_data=user_data,
        expires_delta=timedelta(
            minutes=expiration_minutes
        ),
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_seconds=expiration_minutes * 60,
    )
