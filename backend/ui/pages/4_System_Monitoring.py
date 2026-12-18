
import streamlit as st

from backend.ui.api_client import (
    APIError,
    get_application_health,
    get_vector_database_health,
    get_system_monitoring,
)
from backend.ui.auth_state import get_access_token, is_authenticated


def display_health_card(title, data):
    st.subheader(title)

    if not data:
        st.warning("No health information available.")
        return

    status = data.get("status", "unknown")

    if status.lower() in ("healthy", "ok", "connected"):
        st.success(f"Status: {status.upper()}")
    else:
        st.warning(f"Status: {status.upper()}")

    for key, value in data.items():
        if key != "status":
            st.write(f"**{key.replace('_', ' ').title()}:** {value}")


def render_system_monitoring_page():
    st.title("System Monitoring")

    st.caption(
        "Monitor application health, vector database status "
        "and system configuration."
    )

    if not is_authenticated():
        st.warning("Please log in to access system monitoring.")
        st.stop()

    token = get_access_token()

    if st.button("Refresh Monitoring Data", type="primary"):
        st.rerun()

    st.divider()

    st.subheader("Application Health")

    try:
        application_health = get_application_health()
        display_health_card(
            "Application Status",
            application_health,
        )
    except APIError as error:
        st.error(f"Unable to retrieve application health: {error}")

    st.divider()

    st.subheader("Vector Database")

    try:
        vector_health = get_vector_database_health()
        display_health_card(
            "Vector Database Status",
            vector_health,
        )
    except APIError as error:
        st.error(f"Unable to retrieve vector database health: {error}")

    st.divider()

    st.subheader("System Information")

    try:
        system_data = get_system_monitoring(token)

        if not system_data:
            st.info("No system monitoring information available.")
        else:
            for key, value in system_data.items():
                st.write(
                    f"**{key.replace('_', ' ').title()}:** {value}"
                )

    except APIError as error:
        st.error(f"Unable to retrieve system information: {error}")


render_system_monitoring_page()
