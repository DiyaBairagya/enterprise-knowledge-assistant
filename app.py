
import streamlit as st

from backend.ui.api_client import APIError, login as api_login
from backend.ui.auth_state import (
    initialize_session,
    set_authentication,
    is_authenticated,
    get_access_token,
    get_current_user,
    logout,
)


st.set_page_config(
    page_title="Enterprise Knowledge Assistant",
    page_icon=":material/psychology:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def render_login_page():
    """Display the login interface."""

    st.title("Enterprise Knowledge Assistant")
    st.subheader("Sign in to access your organization's knowledge base")

    st.write(
        "Enter your assigned account credentials to continue."
    )

    with st.form("login_form"):
        username = st.text_input(
            "Username",
            placeholder="Enter your username",
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )

        submitted = st.form_submit_button(
            "Sign in",
            use_container_width=True,
        )

    if submitted:
        if not username.strip() or not password:
            st.error("Please enter both username and password.")
            return

        try:
            token_response = api_login(
                username=username.strip(),
                password=password,
            )

            set_authentication(token_response)

            st.success("Login successful.")
            st.rerun()

        except APIError as error:
            st.error(str(error))

        except ValueError as error:
            st.error(str(error))


def render_sidebar():
    """Display the authenticated user's sidebar information."""

    user = get_current_user()

    if not user:
        return

    with st.sidebar:
        st.title("Knowledge Assistant")

        st.divider()

        st.write("**Logged-in User**")
        st.write(user["name"])

        st.caption(f"Role: {user['role']}")
        st.caption(f"Department: {user['department']}")

        st.divider()

        if st.button(
            "Logout",
            use_container_width=True,
        ):
            logout()
            st.rerun()


def run_application():
    """Initialize and run the authenticated application."""

    initialize_session()

    if not is_authenticated():
        render_login_page()
        st.stop()

    user = get_current_user()

    render_sidebar()

    chat_page = st.Page(
        "backend/ui/pages/1_Chat_Assistant.py",
        title="Chat Assistant",
        default=True,
    )

    pages = [chat_page]

    if user["role"] == "Admin":
        pages.extend([
            st.Page(
                "backend/ui/pages/2_Document_Management.py",
                title="Document Management",
            ),
            st.Page(
                "backend/ui/pages/3_Evaluation_Dashboard.py",
                title="Evaluation Dashboard",
            ),
            st.Page(
                "backend/ui/pages/4_System_Monitoring.py",
                title="System Monitoring",
            ),
        ])

    navigation = st.navigation(pages)
    navigation.run()


if __name__ == "__main__":
    run_application()
