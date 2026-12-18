
import streamlit as st

from backend.ui.api_client import (
    APIError,
    upload_document,
    delete_document,
    get_uploaded_documents,
)
from backend.ui.auth_state import get_access_token, is_authenticated


def render_document_management_page():
    st.title("Document Management")

    st.caption(
        "Upload, organize and manage documents in the "
        "enterprise knowledge base."
    )

    if not is_authenticated():
        st.warning("Please log in to access document management.")
        st.stop()

    token = get_access_token()

    st.subheader("Upload a Document")

    with st.form("document_upload_form"):
        uploaded_file = st.file_uploader(
            "Choose a document",
            type=["pdf", "docx", "txt"],
            help="Supported formats: PDF, DOCX and TXT. Maximum size: 10 MB.",
        )

        department = st.selectbox(
            "Department",
            ["Human Resources", "IT", "Finance", "Administration"],
        )

        allowed_roles = st.multiselect(
            "Roles allowed to access this document",
            ["HR", "IT", "Finance", "Admin"],
            default=["Admin"],
        )

        submit = st.form_submit_button(
            "Upload Document",
            type="primary",
        )

        if submit:
            if uploaded_file is None:
                st.error("Please select a document first.")

            elif not allowed_roles:
                st.error("Select at least one authorized role.")

            else:
                try:
                    result = upload_document(
                        file_name=uploaded_file.name,
                        file_bytes=uploaded_file.getvalue(),
                        department=department,
                        allowed_roles=allowed_roles,
                        token=token,
                        content_type=(
                            uploaded_file.type
                            or "application/octet-stream"
                        ),
                    )

                    st.success(
                        f"Successfully uploaded {result['filename']}."
                    )
                    st.write(
                        f"Document ID: {result['document_id']}"
                    )
                    st.write(
                        f"Chunks created: {result['total_chunks']}"
                    )

                    st.rerun()

                except APIError as error:
                    st.error(f"Upload failed: {error}")

    st.divider()

    st.subheader("Uploaded Documents")

    try:
        documents = get_uploaded_documents(token)

    except APIError as error:
        st.error(f"Unable to retrieve documents: {error}")
        return

    if not documents:
        st.info("No documents are currently available.")
        return

    st.caption(f"Total documents: {len(documents)}")

    for document in documents:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**{document['filename']}**")

                st.caption(
                    f"Chunks: {document['total_chunks']} | "
                    f"Status: {document['status']}"
                )

                st.caption(
                    f"Department: {document['department']}"
                )

                st.caption(
                    "Allowed roles: "
                    + ", ".join(document["allowed_roles"])
                )

            with col2:
                if st.button(
                    "Delete",
                    key=f"delete_{document['document_id']}",
                    type="secondary",
                ):
                    try:
                        result = delete_document(
                            document["document_id"],
                            token,
                        )

                        st.success(
                            result.get(
                                "message",
                                "Document deleted successfully.",
                            )
                        )

                        st.rerun()

                    except APIError as error:
                        st.error(f"Deletion failed: {error}")


render_document_management_page()

