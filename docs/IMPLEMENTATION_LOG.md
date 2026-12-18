# Implementation Log

## Enterprise GenAI Knowledge Assistant

## Project status

**Status:** Core prototype implemented; final documentation and
repository handoff in progress.

## 1. Environment and project foundation

  Task                                              Status
  ------------------------------------------------- -------------
  Python 3.11 environment and virtual environment   Complete
  Dependency installation and import checks         Complete
  Project package and directory structure           Complete
  Central configuration and environment template    Implemented
  Local embedding model setup                       Complete

## 2. Backend and RAG implementation

  Task                                            Status
  ----------------------------------------------- ------------------------------
  PDF, DOCX, and TXT extraction                   Implemented
  CSV and Excel structured-file loading           Implemented
  Text processing and chunking                    Implemented
  Local Sentence Transformers embeddings          Implemented
  Persistent ChromaDB storage                     Implemented
  Department- and role-aware semantic retrieval   Implemented
  Gemini answer generation                        Implemented
  Semantic query routing                          Implemented; heuristic-based
  Citation extraction and source mapping          Implemented
  Unsupported-question handling                   Implemented
  End-to-end structured and hybrid execution      Not connected

## 3. Security

  -----------------------------------------------------------------------
  Task                                Status
  ----------------------------------- -----------------------------------
  Password hashing and verification   Implemented

  JWT creation and validation         Implemented

  Backend role-based endpoint         Implemented and verified for
  authorization                       Admin-only document listing

  Department and allowed-role         Implemented; code-reviewed
  retrieval filters                   

  Admin-only document listing and     Implemented
  management                          

  NeMo input prompt-injection regex   Implemented and tested
  checks                              

  NeMo output sensitive-pattern       Implemented and tested
  checks                              
  -----------------------------------------------------------------------

The live HR query asking for an IT security policy returned an
insufficient-evidence response rather than disclosing unrelated
leave-policy content. A separate live prompt-injection request was
blocked by the input guardrail. A fake API-key pattern was blocked by
the output guardrail.

## 4. Frontend

  -----------------------------------------------------------------------
  Task                                Status
  ----------------------------------- -----------------------------------
  Streamlit authentication and        Implemented
  navigation                          

  Chat Assistant and citations        Implemented and exercised

  Document upload and deletion        Implemented and exercised

  Persistent document history from    Implemented and verified across
  backend                             logout/login

  Admin-only page visibility          Verified

  Evaluation Dashboard                Implemented

  System Monitoring dashboard         Opened and verified healthy
                                      application and ChromaDB status
  -----------------------------------------------------------------------

## 5. Evaluation and observability

  -----------------------------------------------------------------------
  Task                                Status
  ----------------------------------- -----------------------------------
  Evaluation dataset                  Created with 10 samples

  Custom evaluation metrics           Implemented and executed

  RAGAS integration                   Implemented and executed

  Evaluation report persistence       Implemented

  LangSmith tracing                   Configured; traces observed

  Application and vector-store        Implemented and visually verified
  monitoring                          
  -----------------------------------------------------------------------

The recorded full evaluation run completed with 7 of 9 answerable
samples passing the custom thresholds; the unsupported-question check
passed. RAGAS returned results for 7 of 9 answerable samples; two calls
encountered temporary provider 503 errors. These are results from the
current small dataset and run, not a general performance guarantee.

## 6. Key implementation decisions

1.  FastAPI owns backend logic and persistent ChromaDB access.
2.  Streamlit communicates with FastAPI through HTTP.
3.  Gemini is the generation provider.
4.  Sentence Transformers provides local embeddings.
5.  ChromaDB stores semantic document chunks and metadata.
6.  Department and role checks are enforced before retrieved context
    reaches the RAG pipeline.
7.  Structured files are handled separately from unstructured-document
    RAG.
8.  Query routing remains deterministic and heuristic-based.
9.  Custom evaluation and RAGAS are used as complementary evaluation
    approaches.
10. NeMo regex guardrails supplement, but do not replace, access control
    and grounding.
11. No additional paid infrastructure was introduced.

## 7. Remaining scope and limitations

-   Structured and hybrid query execution still needs end-to-end
    integration.
-   The heuristic query router may need a more advanced classifier if
    the use case expands.
-   Regex guardrails do not detect every possible attack or
    sensitive-data format.
-   Retrieval candidate limits and performance need evaluation against a
    larger corpus.
-   The local development prototype has not undergone production-scale
    load, resilience, or security certification.

## 8. Final handoff checklist

-   [ ] Replace this log's status if further implementation changes are
    made.
-   [ ] Confirm `.env` is excluded from Git and contains no committed
    secrets.
-   [ ] Review `.env.example` for placeholder values only.
-   [ ] Review `requirements.txt` and ensure the environment installs
    cleanly.
-   [ ] Remove temporary test documents and generated artifacts that
    should not be part of the repository.
-   [ ] Review the final Git diff before committing.
-   [ ] Prepare a demo using non-sensitive sample documents and demo
    credentials.
