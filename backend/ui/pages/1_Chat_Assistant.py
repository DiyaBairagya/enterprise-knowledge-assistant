
import streamlit as st

from backend.ui.api_client import APIError, ask_question
from backend.ui.auth_state import (
    get_access_token,
    is_authenticated,
)


def render_citations(citations: list[dict]) -> None:
    """Display citations using their original source identifiers."""

    if not citations:
        return

    with st.expander("View Sources"):
        for index, citation in enumerate(citations, start=1):
            source_id = citation.get("source_id", index)

            st.markdown(f"**Source {source_id}**")

            st.write(
                citation.get("source_filename", "Unknown file")
            )

            if citation.get("page_number") is not None:
                st.caption(f"Page: {citation['page_number']}")

            if citation.get("section_heading"):
                st.caption(
                    f"Section: {citation['section_heading']}"
                )

            if citation.get("excerpt"):
                st.write(citation["excerpt"])


def render_chat_page():
    st.title("Knowledge Assistant")

    st.caption(
        "Ask questions about your organization's "
        "documents and knowledge base."
    )

    if not is_authenticated():
        st.warning("Please log in to access the assistant.")
        st.stop()

    token = get_access_token()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Display previous conversation messages.
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            render_citations(message.get("citations", []))

    query = st.chat_input("Ask a question...")

    if query:
        st.session_state.chat_history.append(
            {"role": "user", "content": query}
        )

        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):
            with st.spinner("Searching the knowledge base..."):
                try:
                    response = ask_question(query, token)

                    answer = response.get(
                        "answer",
                        "No answer was returned.",
                    )
                    citations = response.get("citations", [])

                    st.markdown(answer)
                    render_citations(citations)

                    st.session_state.chat_history.append(
                        {
                            "role": "assistant",
                            "content": answer,
                            "citations": citations,
                        }
                    )

                except APIError as error:
                    error_message = str(error)
                    st.error(error_message)

                    st.session_state.chat_history.append(
                        {
                            "role": "assistant",
                            "content": f"Error: {error_message}",
                        }
                    )


render_chat_page()
