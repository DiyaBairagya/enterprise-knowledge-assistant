
import streamlit as st
import jwt


def initialize_session() -> None:
    """Initialize authentication-related session state."""

    defaults = {
        "access_token": None,
        "current_user": None,
        "is_authenticated": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def set_authentication(token_response: dict) -> None:
    """Store the JWT and extract display information from its claims."""

    access_token = token_response.get("access_token")

    if not access_token:
        raise ValueError("Authentication response contains no access token.")

    try:
        # Decode claims for UI display only.
        # The backend remains responsible for verifying the JWT.
        user_data = jwt.decode(
            access_token,
            options={
                "verify_signature": False,
                "verify_exp": False,
            },
        )

    except jwt.PyJWTError as error:
        raise ValueError(
            "Unable to read user information from the access token."
        ) from error

    required_fields = [
        "user_id",
        "name",
        "role",
        "department",
    ]

    if not all(user_data.get(field) for field in required_fields):
        raise ValueError("Access token is missing required user information.")

    st.session_state["access_token"] = access_token
    st.session_state["current_user"] = {
        field: user_data[field]
        for field in required_fields
    }
    st.session_state["is_authenticated"] = True


def is_authenticated() -> bool:
    """Check whether a user is currently logged in."""

    initialize_session()

    return (
        st.session_state["is_authenticated"]
        and st.session_state["access_token"] is not None
    )


def get_access_token() -> str | None:
    """Return the current user's access token."""

    initialize_session()

    return st.session_state["access_token"]


def get_current_user() -> dict | None:
    """Return the current user's display information."""

    initialize_session()

    return st.session_state["current_user"]


def logout() -> None:
    """Clear authentication information from the session."""

    st.session_state["access_token"] = None
    st.session_state["current_user"] = None
    st.session_state["is_authenticated"] = False
