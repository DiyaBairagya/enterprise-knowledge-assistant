# Enterprise GenAI Knowledge Assistant

An enterprise-oriented AI knowledge assistant that enables employees to ask natural-language questions about internal company documents and receive context-grounded answers with source citations.

Built using **Retrieval-Augmented Generation (RAG)**, FastAPI, Streamlit, Google Gemini, Sentence Transformers and ChromaDB, the application demonstrates how enterprise knowledge can be organized, retrieved and accessed through a role-aware AI interface.

<p align="center">

  ![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
  ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
  ![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit)
  ![RAG](https://img.shields.io/badge/Architecture-RAG-purple)
  ![ChromaDB](https://img.shields.io/badge/Vector%20Database-ChromaDB-orange)
  ![Status](https://img.shields.io/badge/Status-Prototype-yellow)

</p>

---

## Demo and Documentation

| Resource | Link |
|---|---|
| Application Demo | [Watch the demo on YouTube](https://youtu.be/vEWiceucL_E) |
| Technical Report | [Read the detailed PDF report](docs/report/Enterprise_GenAI_Knowledge_Assistant_Technical_Report.pdf) |
| Architecture | [System Architecture](docs/ARCHITECTURE.md) |
| Implementation Log | [Implementation Details](docs/IMPLEMENTATION_LOG.md) |


---

## Overview

Organizations maintain large amounts of information across policies, operational documents, employee guidelines and internal knowledge repositories.

Finding relevant information manually can be time-consuming. Traditional keyword-based search also struggles to understand the intent behind natural-language questions.

The Enterprise GenAI Knowledge Assistant addresses this problem through a RAG-based architecture.

Users can ask questions in natural language. The system retrieves relevant document content, supplies it to a language model and generates an answer supported by retrieved context.

The application also incorporates authentication, role-based access restrictions, document-level permissions, source citations, evaluation and monitoring.

## Key Features & Application Screenshots

### 1. Authentication and Access Control

- JWT-based authentication and secure password hashing.
- Role-based authorization for different user categories.
- Department-aware document retrieval.
- Per-document allowed-role restrictions.
- Backend-side permission enforcement.

![Login Page](docs/images/01-login.png)

*Figure 1: Secure login interface.*

---

### 2. AI Knowledge Assistant

- Natural-language question answering using Retrieval-Augmented Generation (RAG).
- Semantic retrieval powered by Sentence Transformers.
- Context-grounded responses generated using Google Gemini.
- Source citations for retrieved information.
- Handling of questions when sufficient supporting context is unavailable.

![AI Knowledge Assistant](docs/images/02-chat-assistant.png)

*Figure 2: AI-powered enterprise knowledge assistant with source citations.*

---

### 3. Document Management

- Administrative document upload and management.
- Supports PDF, DOCX and TXT formats.
- Document processing, text extraction and chunking.
- Access restrictions based on departments and roles.

![Document Management](docs/images/03-document-upload.png)

*Figure 3: Document upload and management interface.*

---

### 4. RAG Evaluation

- Custom evaluation metrics for assessing retrieval and response quality.
- RAGAS-based evaluation workflow.
- Assessment of faithfulness, answer relevance, citation correctness and retrieval precision.
- Evaluation dashboard for reviewing performance.

![Evaluation Dashboard](docs/images/04-evaluation-dashboard.png)

*Figure 4: RAG evaluation dashboard.*

![Evaluation Results](docs/images/05-evaluation-results.png)

*Figure 5: Detailed evaluation results.*

---

### 5. Guardrails

- NeMo Guardrails integration.
- Configured regex-based input and output checks.
- Basic handling of unsupported or potentially unsafe requests.

![Guardrails](docs/images/06-guardrails.png)

*Figure 6: Guardrails interface and validation.*

---

### 6. Observability with LangSmith

- LangSmith tracing integration.
- Visibility into RAG pipeline execution.
- Inspection of inputs, outputs, retrieval details and execution latency.

![LangSmith Dashboard](docs/images/07-langsmith-dashboard.png)

*Figure 7: LangSmith project dashboard.*

![LangSmith Tracing](docs/images/08-langsmith-tracing.png)

*Figure 8: RAG pipeline execution trace.*

---

### 7. System Monitoring

- Application health monitoring.
- Vector-store health checks.
- System monitoring dashboard.

![System Monitoring](docs/images/09-system-monitoring.png)

*Figure 9: Application and system monitoring dashboard.*
---

## System Architecture

The application follows a two-process architecture with a separate frontend and backend.

```mermaid
flowchart TD
    U[Employee / Admin] --> UI[Streamlit Frontend]
    UI --> API[FastAPI Backend]

    API --> AUTH[Authentication and Authorization]
    API --> ING[Document Ingestion]
    API --> RET[Semantic Retrieval]
    API --> RAG[RAG Pipeline]
    API --> EVAL[Evaluation Services]
    API --> MON[Monitoring]

    ING --> EMB[Sentence Transformers]
    EMB --> DB[(ChromaDB)]

    RET --> DB
    RET --> RAG

    RAG --> LLM[Google Gemini]
    RAG --> CIT[Source Citations]

    EVAL --> RAG
    MON --> OBS[LangSmith / Health Checks]
```

### Request Flow

1. A user authenticates through the Streamlit interface.
2. The frontend communicates with the FastAPI backend over HTTP.
3. The backend validates the user's identity and permissions.
4. The semantic retrieval component searches the vector database.
5. Retrieved content is filtered according to the user's department and document permissions.
6. Relevant context is passed to the RAG pipeline.
7. Google Gemini generates a context-grounded response.
8. The response and its source references are returned to the frontend.

**Design decision:** Only the FastAPI backend accesses the persistent ChromaDB directory. The Streamlit frontend communicates with the backend through API requests.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for additional design details.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.11 |
| Frontend | Streamlit |
| Backend | FastAPI, Uvicorn |
| Data Validation | Pydantic |
| Language Model | Google Gemini |
| LLM Integration | Google Gen AI SDK |
| Embedding Model | Sentence Transformers |
| Vector Database | ChromaDB |
| Document Processing | PyMuPDF, python-docx |
| Structured Data | Pandas, OpenPyXL |
| Authentication | JWT, Passlib |
| Guardrails | NeMo Guardrails |
| Evaluation | Custom Metrics, RAGAS |
| Observability | LangSmith |
| Testing | Pytest, HTTPX |

---

## Project Structure

```text
enterprise-knowledge-assistant/
│
├── backend/
│   ├── api/
│   │   └── routes/
│   ├── core/
│   ├── embeddings/
│   ├── guardrails/
│   ├── ingestion/
│   ├── rag/
│   ├── retrieval/
│   ├── schemas/
│   ├── services/
│   ├── ui/
│   └── vector_store/
│
├── data/
│   ├── company_documents/
│   └── test_documents/
│
├── docs/
│   ├── images/
│   ├── report/
│   │   └── Enterprise_GenAI_Knowledge_Assistant_Technical_Report.pdf
│   ├── ARCHITECTURE.md
│   └── IMPLEMENTATION_LOG.md
│
├── evaluation/
│   ├── consistency_check.py
│   ├── custom_metrics.py
│   ├── evaluation_dataset.json
│   └── run_evaluation.py
│
├── scripts/
├── tests/
├── ui/
│   └── pages/
│
├── app.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Installation and Setup

### Prerequisites

- Python 3.11
- Git
- Google Gemini API key for LLM-based generation and RAGAS evaluation
- Internet access for initial dependency and embedding-model downloads

A LangSmith API key is optional.

### 1. Clone the repository

```bash
git clone https://github.com/DiyaBairagya/enterprise-knowledge-assistant.git
cd enterprise-knowledge-assistant
```

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The first use of the embedding model may download `all-MiniLM-L6-v2`. Subsequent embedding operations run locally.

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as the template.

Configure the following values:

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` | Gemini API authentication |
| `JWT_SECRET_KEY` | JWT signing secret |
| `DEMO_HR_PASSWORD` | HR demo account |
| `DEMO_IT_PASSWORD` | IT demo account |
| `DEMO_FINANCE_PASSWORD` | Finance demo account |
| `DEMO_ADMIN_PASSWORD` | Admin demo account |

Use your own strong secrets and passwords.

**Never commit `.env` or expose API keys, JWT secrets or passwords.**

### 5. Start the FastAPI backend

From the project root:

```bash
uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --workers 1
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the Streamlit frontend

Open a second terminal, activate the virtual environment and run:

```bash
streamlit run app.py --server.port 8501
```

Open the application:

```text
http://localhost:8501
```

---

## Using the Application

1. Sign in using a configured demo account.
2. Navigate to the Chat Assistant.
3. Ask questions about documents accessible to your account.
4. Review the generated response and source references.
5. Sign in as an administrator to access Document Management.
6. Upload or manage supported documents.
7. Open the Evaluation Dashboard to run and review evaluation results.
8. Use System Monitoring to inspect application and vector-store health.

The backend independently enforces authorization. Hiding administrative pages in the frontend is not treated as a security boundary.

---

## Evaluation Framework

The project includes a custom evaluation workflow and RAGAS integration.

The evaluation dataset is maintained at:

```text
evaluation/evaluation_dataset.json
```

### Run Custom Evaluation

```bash
python -m evaluation.run_evaluation
```

### Run Evaluation with RAGAS

```bash
python -m evaluation.run_evaluation --ragas
```

### Evaluation Dimensions

| Metric | Purpose |
|---|---|
| Answer Relevance | Measures how well the response addresses the question |
| Faithfulness | Measures whether the response is supported by retrieved context |
| Citation Correctness | Checks the correctness of source references |
| Retrieval Precision | Evaluates the relevance of retrieved content |
| Context Precision | Assesses the relevance of retrieved context |
| Context Recall | Assesses whether relevant information is retrieved |
| Response Latency | Measures response-generation time |

Evaluation reports are generated under:

```text
evaluation/evaluation_report/
```

The generated reports are excluded from Git. Final evaluation results and their interpretation are documented separately in the technical PDF report.

---

## Security Considerations

Security-related implementation includes:

- JWT-based authentication.
- Hashed user passwords.
- Role-based API authorization.
- Department-level access filtering.
- Document-level role restrictions.
- Backend-side permission enforcement.
- Environment-based secret configuration.

The application is a prototype and should not be treated as production-ready enterprise infrastructure.

---

## Current Limitations

The following limitations are acknowledged in the current implementation:

1. Structured CSV/XLSX loading and retrieval components exist, but end-to-end structured and hybrid query execution is not yet connected to the RAG pipeline.
2. The current query router uses deterministic heuristics rather than an AI-based classifier.
3. Guardrail checks currently rely on configured regex patterns and do not provide comprehensive prompt-injection or data-loss prevention.
4. Semantic retrieval uses a bounded candidate set and requires further scalability evaluation for large enterprise corpora.
5. The current application is designed as a local development prototype and requires additional deployment hardening before production use.

---

## Future Improvements

Potential areas for further development include:

- End-to-end structured and hybrid retrieval.
- More advanced query classification and routing.
- Improved prompt-injection and sensitive-data protection.
- Expanded automated evaluation datasets.
- Retrieval optimization for larger document collections.
- Production-grade deployment, monitoring and scalability.
- Enhanced observability and performance analysis.

---

## License

A license should be added before public distribution. Until then, no open-source reuse permissions are granted by this repository.

---

**Enterprise GenAI Knowledge Assistant**
*Bringing enterprise knowledge closer through retrieval-augmented generation.*
