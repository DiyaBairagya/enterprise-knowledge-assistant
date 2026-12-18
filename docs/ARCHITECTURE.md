# Enterprise GenAI Knowledge Assistant

## System Architecture

## 1. Project overview

The Enterprise GenAI Knowledge Assistant is a local prototype that
allows authenticated employees to ask natural-language questions about
enterprise documents. The semantic RAG path retrieves authorised
document chunks, supplies them to Google Gemini, and returns an answer
with source citations.

The repository also contains structured-file loading and retrieval
components. However, end-to-end structured and hybrid query execution is
not currently connected to the RAG pipeline. The query router is
heuristic-based.

## 2. Technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                Streamlit               User interface

  Backend API             FastAPI, Uvicorn        API endpoints and
                                                  request handling

  Validation              Pydantic                Request, response, and
                                                  domain schemas

  LLM                     Google Gemini           Answer generation
                          (`google-genai`)        

  Embeddings              Sentence Transformers   Local text embeddings

  Vector database         ChromaDB                Persistent vector
                                                  storage and similarity
                                                  search

  Structured file loading Pandas                  CSV and Excel parsing

  PDF processing          PyMuPDF                 PDF text extraction

  Word processing         python-docx             DOCX text extraction

  Authentication          JWT, bcrypt / Passlib   Authentication and
                                                  password verification

  Guardrails              NeMo Guardrails         Configured input and
                                                  output checks

  Evaluation              Custom metrics, RAGAS   RAG quality assessment

  Observability           LangSmith               RAG tracing

  Testing                 Pytest, HTTPX           Automated component and
                                                  API tests
  -----------------------------------------------------------------------

## 3. High-level architecture

The application is separated into two runtime processes.

1.  **Presentation layer**
    -   Streamlit login and navigation.
    -   Chat Assistant.
    -   Document Management.
    -   Evaluation Dashboard.
    -   System Monitoring.
2.  **API layer**
    -   FastAPI application.
    -   Authentication, chat, document, evaluation, and monitoring
        routes.
    -   JWT authentication and role-based endpoint authorization.
3.  **Service and orchestration layer**
    -   Chat and document services.
    -   Evaluation services.
    -   RAG pipeline and query router.
    -   Citation handling and guardrail checks.
4.  **Processing layer**
    -   Document extraction and preprocessing.
    -   Chunking and metadata assignment.
    -   Local embedding generation.
    -   Semantic retrieval.
    -   Separate structured-file loading and retrieval utilities.
5.  **Storage layer**
    -   Persistent ChromaDB collection `enterprise_knowledge`.
    -   Local document/upload storage.
    -   JSON evaluation dataset and generated reports.
    -   Application logs.
6.  **External services**
    -   Google Gemini for generation and RAGAS LLM-based metrics.
    -   LangSmith for tracing when configured.

The Streamlit frontend communicates with FastAPI through HTTP. Only the
FastAPI process accesses the persistent ChromaDB directory. The backend
is run with one Uvicorn worker for this prototype.

## 4. Document ingestion flow

1.  An authorised user uploads a supported document.
2.  The API validates the request and file.
3.  The appropriate loader extracts text and source information.
4.  Text processing prepares the extracted content.
5.  The chunker divides the text into retrieval-sized chunks.
6.  Source and access metadata are attached to each chunk.
7.  Sentence Transformers generates local embeddings.
8.  Chunks, embeddings, and metadata are stored in ChromaDB.

Source metadata is retained to support citations. The current UI
supports PDF, DOCX, and TXT uploads. CSV and Excel files have separate
structured-data loading support.

## 5. Semantic question-answering flow

1.  The user submits a question through Streamlit.
2.  FastAPI validates the JWT and constructs the authenticated user
    context.
3.  The input guardrail checks the user query.
4.  The query router classifies the request using deterministic
    heuristics.
5.  For semantic questions, the retriever embeds the query and searches
    ChromaDB.
6.  Retrieval filters by the authenticated user's department and checks
    each chunk's allowed roles before returning content.
7.  The RAG pipeline formats authorised chunks as source-labelled
    context.
8.  Gemini generates an answer using the retrieved context.
9.  The output guardrail checks the generated answer.
10. Citation handling maps cited source identifiers to retrieved source
    metadata.
11. The API returns the answer, citations, answerability information,
    and relevant response metadata.

If the retrieved evidence is insufficient, the assistant is expected to
avoid inventing an answer.

## 6. Query routing and current execution scope

The router identifies three query categories:

  -----------------------------------------------------------------------
  Query type              Intended strategy       Current status
  ----------------------- ----------------------- -----------------------
  Semantic                Retrieve document       Implemented and
                          chunks and generate a   exercised
                          grounded answer         

  Structured              Execute validated       Routing and retrieval
                          operations against      components exist;
                          structured datasets     end-to-end execution is
                                                  not connected

  Hybrid                  Combine semantic        Not connected
                          document evidence and   end-to-end
                          structured results      
  -----------------------------------------------------------------------

The current router is heuristic-based. It is not an LLM-based or trained
machine-learning classifier. Structured operations must remain
controlled and validated; the system must not execute arbitrary
model-generated Python or SQL.

## 7. Authentication and access control

The backend is the security boundary.

-   Users are represented by a user ID, name, role, and department.
-   JWTs are signed and validated by the backend, including expiry and
    required claims.
-   Protected endpoints reject missing or invalid credentials.
-   Role-restricted endpoints enforce permissions on the backend.
-   Semantic retrieval applies a department filter in ChromaDB and
    checks allowed roles before chunks are passed to the RAG pipeline.
-   The frontend hides administrative pages from non-admin users, but
    backend authorization remains authoritative.
-   Secrets are loaded from environment configuration and must not be
    committed to source control.

The current document-list endpoint is Admin-only.

## 8. Citations and answer grounding

The RAG pipeline labels retrieved context with source identifiers.
Citation handling maps model-referenced source identifiers back to
retrieved chunks and their metadata.

Depending on the source format, metadata can include filename, page,
section, or other available location details. The assistant should
distinguish supported answers from insufficient evidence and must not
invent source references.

## 9. Guardrails

NeMo Guardrails is configured with local regex checks:

-   Input patterns detect selected prompt-injection phrases.
-   Output patterns detect selected credential-like key-value strings
    and private-key markers.
-   The RAG pipeline checks input before retrieval and generated output
    before returning it.
-   Guardrail errors fail closed.

These checks are pattern-based and limited to the configured
expressions. They are not comprehensive semantic prompt-injection
detection or enterprise data-loss prevention. Access control and source
grounding remain separate, essential protections.

## 10. Evaluation

The evaluation workflow uses a JSON dataset and custom metrics,
including answer relevance, faithfulness, citation correctness,
retrieval precision, and latency. Unsupported-question handling is also
checked.

RAGAS integration adds faithfulness, answer relevancy, context
precision, and context recall measurements. RAGAS calls external model
and embedding services and is subject to provider quotas, latency, and
temporary errors. Evaluation reports are stored under
`evaluation/evaluation_report/`.

Evaluation scores are measurements on the current dataset, not a
guarantee of production performance.

## 11. Observability and monitoring

The application exposes a System Monitoring page that displays
application health, vector database health, collection information,
stored chunk count, environment configuration, and logging information.

LangSmith tracing is configured for RAG operations when tracing
credentials and settings are available. Sensitive credentials should not
be written to logs or trace metadata.

## 12. Runtime and local development

**Backend**

``` powershell
uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --workers 1
```

**Frontend**

``` powershell
streamlit run app.py --server.port 8501
```

The frontend is available at `http://localhost:8501`; FastAPI's
interactive API documentation is available at
`http://127.0.0.1:8000/docs`.

## 13. Known limitations and production considerations

-   Structured and hybrid query execution is not connected end-to-end.
-   Query classification is heuristic-based.
-   Regex guardrails cover only configured patterns.
-   Semantic retrieval uses a bounded candidate set and needs further
    evaluation for large corpora.
-   The prototype uses local persistence and a single backend worker.
-   Production deployment would require additional threat modelling,
    security review, load and concurrency testing, robust ingestion
    lifecycle management, backups, monitoring/alerting, and deployment
    hardening.

## 14. Architectural principles

1.  Separate frontend and backend responsibilities.
2.  Keep application logic modular.
3.  Centralise configuration and secrets.
4.  Enforce authentication and authorisation on the backend.
5.  Filter access before context reaches the LLM.
6.  Ground answers in retrieved sources.
7.  Keep structured operations constrained and validated.
8.  Evaluate quality with reproducible datasets.
9.  Keep infrastructure proportionate to the prototype.
10. Document limitations rather than claiming unsupported capabilities.
