
import streamlit as st

from backend.ui.api_client import (
    APIError,
    get_application_health,
    get_vector_database_health,
    get_system_monitoring,
)
from backend.ui.auth_state import get_access_token


def render_application_health():
    """Display application health information."""

    st.subheader("Application Health")

    try:
        health = get_application_health()

        status = health.get("status", "unknown")

        if status.lower() in ("healthy", "ok", "running"):
            st.success(f"Application status: {status}")
        else:
            st.warning(f"Application status: {status}")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Application",
                health.get("application", "N/A"),
            )

        with col2:
            st.metric(
                "Environment",
                health.get("environment", "N/A"),
            )

        if health.get("timestamp"):
            st.caption(f"Last checked: {health['timestamp']}")

    except APIError as error:
        st.error(f"Unable to retrieve application health: {error}")


def render_vector_database_health():
    """Display vector database health information."""

    st.subheader("Vector Database Health")

    try:
        health = get_vector_database_health()

        status = health.get("status", "unknown")

        if status.lower() in ("healthy", "ok", "running"):
            st.success(f"Vector database status: {status}")
        else:
            st.warning(f"Vector database status: {status}")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Database",
                health.get("database", "N/A"),
            )

        with col2:
            st.metric(
                "Stored Chunks",
                health.get("stored_chunks", 0),
            )

    except APIError as error:
        st.error(f"Unable to retrieve vector database health: {error}")


def render_system_details():
    """Display administrative system monitoring information."""

    st.subheader("System Configuration")

    token = get_access_token()

    if not token:
        st.error("Your session has expired. Please log in again.")
        return

    try:
        system = get_system_monitoring(token)

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Application**")
            st.write(system.get("application", "N/A"))

            st.write("**Environment**")
            st.write(system.get("environment", "N/A"))

            st.write("**Debug Mode**")
            st.write(str(system.get("debug_mode", "N/A")))

        with col2:
            logging_info = system.get("logging", {})

            st.write("**Log Level**")
            st.write(logging_info.get("level", "N/A"))

            st.write("**Log File Configured**")
            st.write(str(logging_info.get("file_configured", "N/A")))

            if logging_info.get("file_path"):
                st.write("**Log File Path**")
                st.code(logging_info["file_path"])

        st.divider()

        vector_info = system.get("vector_database", {})

        st.write("**Vector Database Details**")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Database Status",
                vector_info.get("status", "N/A"),
            )

        with col2:
            st.metric(
                "Stored Chunks",
                vector_info.get("stored_chunks", 0),
            )

        if system.get("timestamp"):
            st.caption(f"Last checked: {system['timestamp']}")

    except APIError as error:
        st.error(f"Unable to retrieve system information: {error}")


def render_monitoring_page():
    """Render the complete system monitoring dashboard."""

    st.title("System Monitoring")

    st.write(
        "Monitor application availability, vector database health "
        "and backend system configuration."
    )

    if st.button("Refresh Monitoring Data"):
        st.rerun()

    render_application_health()

    st.divider()

    render_vector_database_health()

    st.divider()

    render_system_details()


render_monitoring_page()
