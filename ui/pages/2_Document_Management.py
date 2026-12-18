
import streamlit as st

from backend.ui.api_client import (
    APIError,
    upload_document,
    delete_document,
)
from backend.ui.auth_state import get_access_token


DEPARTMENTS = [
    "Human Resources",
    "IT",
    "Finance",
    "Administration",
]

ROLES = [
    "HR",
    "IT",
    "Finance",
    "Admin",
]


def initialize_document_state():
    """Initialize document management session state."""

    if "uploaded_documents" not in st.session_state:
        st.session_state["uploaded_documents"] = []


def render_upload_section():
    """Render the document upload interface."""

    st.subheader("Upload Documents")

    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "docx", "txt"],
        help="Supported formats: PDF, DOCX and TXT. Maximum size: 10 MB.",
    )

    department = st.selectbox(
        "Document Department",
        DEPARTMENTS,
    )

    allowed_roles = st.multiselect(
        "Roles Allowed to Access This Document",
        ROLES,
        default=[],
        help="Select the roles that should be able to retrieve this document.",
    )

    if st.button(
        "Upload and Ingest Document",
        type="primary",
        use_container_width=True,
    ):
        if uploaded_file is None:
            st.error("Please select a document first.")
            return

        if not allowed_roles:
            st.error("Select at least one authorized role.")
            return

        if uploaded_file.size > 10 * 1024 * 1024:
            st.error("The selected document exceeds the 10 MB limit.")
            return

        token = get_access_token()

        if not token:
            st.error("Your session has expired. Please log in again.")
            return

        try:
            with st.spinner("Uploading and processing document..."):
                result = upload_document(
                    file_name=uploaded_file.name,
                    file_bytes=uploaded_file.getvalue(),
                    department=department,
                    allowed_roles=allowed_roles,
                    token=token,
                    content_type=uploaded_file.type or "application/octet-stream",
                )

            document_id = result.get("document_id")

            if document_id:
                st.session_state["uploaded_documents"].append({
                    "document_id": document_id,
                    "filename": result.get("filename", uploaded_file.name),
                    "total_chunks": result.get("total_chunks", 0),
                    "status": result.get("status", "unknown"),
                })

            st.success(
                f"Document uploaded successfully: "
                f"{result.get('filename', uploaded_file.name)}"
            )

            st.write(f"Document ID: `{document_id}`")
            st.write(f"Chunks created: {result.get('total_chunks', 0)}")
            st.write(f"Status: {result.get('status', 'unknown')}")

            if result.get("message"):
                st.info(result["message"])

        except APIError as error:
            st.error(f"Document upload failed: {error}")


def render_uploaded_documents():
    """Display documents uploaded during the current session."""

    st.subheader("Recently Uploaded Documents")

    documents = st.session_state["uploaded_documents"]

    if not documents:
        st.info(
            "No documents have been uploaded during this session."
        )
        return

    for document in reversed(documents):
        with st.container(border=True):
            st.markdown(f"**{document['filename']}**")
            st.caption(f"ID: {document['document_id']}")
            st.write(f"Chunks: {document['total_chunks']}")
            st.write(f"Status: {document['status']}")

            if st.button(
                "Delete Document",
                key=f"delete_{document['document_id']}",
            ):
                token = get_access_token()

                if not token:
                    st.error("Your session has expired. Please log in again.")
                    return

                try:
                    with st.spinner("Deleting document..."):
                        result = delete_document(
                            document_id=document["document_id"],
                            token=token,
                        )

                    st.session_state["uploaded_documents"] = [
                        item
                        for item in documents
                        if item["document_id"] != document["document_id"]
                    ]

                    st.success(
                        result.get("message", "Document deleted successfully.")
                    )
                    st.rerun()

                except APIError as error:
                    st.error(f"Document deletion failed: {error}")


def render_document_management():
    """Render the document management page."""

    st.title("Document Management")

    st.write(
        "Upload company documents into the knowledge base "
        "and control access based on department and role."
    )

    initialize_document_state()

    render_upload_section()

    st.divider()

    render_uploaded_documents()


render_document_management()
