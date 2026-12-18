# Enterprise GenAI Knowledge Assistant

An enterprise-oriented knowledge assistant that lets employees ask
natural-language questions about internal documents. It uses
retrieval-augmented generation (RAG), local semantic embeddings,
department- and role-aware retrieval, source citations, evaluation, and
monitoring.

## Features

-   **Document ingestion:** PDF, DOCX, and TXT files; CSV and Excel
    files have separate structured-data loading support.
-   **Semantic retrieval:** Sentence Transformers (`all-MiniLM-L6-v2`)
    creates local 384-dimensional embeddings stored in persistent
    ChromaDB.
-   **Grounded answers:** Google Gemini generates answers from retrieved
    context, with source references attached to responses.
-   **Access control:** JWT authentication, role checks, department
    filtering, and per-document allowed-role filtering are enforced by
    the backend.
-   **Guardrails:** NeMo Guardrails applies configured regex checks to
    user input and assistant output. The RAG pipeline also handles
    unsupported questions.
-   **Evaluation:** Custom evaluation metrics and RAGAS metrics are
    available through the evaluation workflow.
-   **Observability:** LangSmith tracing is configured for RAG
    operations.
-   **User interface:** Streamlit pages for chat, document management,
    evaluation, and system monitoring.

## Architecture

The application runs as two processes:

-   **FastAPI backend:** authentication, API routes, ingestion,
    retrieval, RAG orchestration, access control, ChromaDB access,
    evaluation, and monitoring.
-   **Streamlit frontend:** user interface that communicates with
    FastAPI over HTTP.

Only the FastAPI process accesses the persistent ChromaDB directory. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the detailed design.

## Technology stack

  Area                      Technology
  ------------------------- -------------------------------------------
  Frontend                  Streamlit
  Backend API               FastAPI, Uvicorn
  Validation and schemas    Pydantic
  LLM                       Google Gemini via `google-genai`
  Embeddings                Sentence Transformers, `all-MiniLM-L6-v2`
  Vector store              ChromaDB
  Structured file loading   Pandas
  PDF / DOCX extraction     PyMuPDF, python-docx
  Authentication            JWT, bcrypt / Passlib
  Guardrails                NeMo Guardrails
  Evaluation                Custom metrics, RAGAS
  Tracing                   LangSmith
  Tests                     Pytest, HTTPX

## Requirements

-   Windows, macOS, or Linux
-   Python 3.11
-   Git (optional, for version control)
-   A Google Gemini API key for answer generation and RAGAS LLM-based
    evaluation
-   A LangSmith tracing key is optional; tracing can be disabled if it
    is not configured

API availability, quotas, and any applicable usage charges are
controlled by the provider. Do not assume external API calls are
unlimited or permanently free.

## Setup

### 1. Clone or open the project

``` powershell
git clone <your-repository-url>
cd enterprise-knowledge-assistant
```

If the project is already on your computer, open its root directory in
VS Code instead.

### 2. Create and activate a virtual environment

``` powershell
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The first embedding-model use may download `all-MiniLM-L6-v2`. The model
then runs locally.

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as the
template. Set your own values for:

-   `GOOGLE_API_KEY`
-   `JWT_SECRET_KEY`
-   Demo-user passwords (`DEMO_HR_PASSWORD`, `DEMO_IT_PASSWORD`,
    `DEMO_FINANCE_PASSWORD`, `DEMO_ADMIN_PASSWORD`)

Keep `.env` private. Never commit API keys, JWT secrets, or passwords.
Use strong, unique values for secrets.

### 5. Start the backend

From the project root, with the virtual environment activated:

``` powershell
uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --workers 1
```

The API documentation is available at `http://127.0.0.1:8000/docs` while
the backend is running.

### 6. Start the frontend

Open a second terminal, activate the same virtual environment, and run:

``` powershell
streamlit run app.py --server.port 8501
```

Open `http://localhost:8501` in your browser.

## Using the application

1.  Sign in with a configured demo account.
2.  Use **Chat Assistant** to ask questions about documents accessible
    to that user.
3.  As an Admin, use **Document Management** to upload and delete
    supported documents and review the persisted document list.
4.  Use **Evaluation Dashboard** to run and review evaluation results.
5.  Use **System Monitoring** to inspect application and vector-store
    health.

The UI hides administrative pages from non-admin users, and the backend
independently enforces authorization. Hiding a page is not treated as a
security boundary.

## Evaluation

The evaluation dataset is stored in
`evaluation/evaluation_dataset.json`. The evaluation workflow produces
custom metric results and, when requested, RAGAS results. Run:

``` powershell
python -m evaluation.run_evaluation
```

To include RAGAS metrics:

``` powershell
python -m evaluation.run_evaluation --ragas
```

RAGAS invokes model and embedding services. It can consume API quota and
may be affected by provider rate limits or temporary service errors.
Avoid repeated full runs when a previous report is sufficient.

Reports are written under `evaluation/evaluation_report/`.

## Security and limitations

-   Backend JWT validation and role checks protect API endpoints.
-   Semantic retrieval filters by the user's department and then checks
    document allowed roles before returning chunks to the RAG pipeline.
-   The current semantic retrieval implementation uses a bounded
    candidate set; it is a prototype approach and should be load-tested
    and redesigned for large enterprise corpora.
-   NeMo checks currently use configured regex patterns. They are useful
    safeguards but do not provide comprehensive prompt-injection or
    data-loss prevention.
-   Structured CSV/XLSX loading and retrieval components exist, but
    end-to-end structured and hybrid query execution are not connected
    to the RAG pipeline yet.
-   The current query router uses deterministic heuristics, not an AI
    classifier.
-   The application is a local development prototype, not a production
    deployment. Production use would require additional security review,
    scalability testing, operational controls, backup/recovery, and
    deployment hardening.

## Project documentation

-   [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) --- components, data
    flow, security, and design decisions.
-   [`docs/IMPLEMENTATION_LOG.md`](docs/IMPLEMENTATION_LOG.md) ---
    implementation status and verification summary.

## License

Add the license selected for this project before public distribution.
