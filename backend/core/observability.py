import logging
import os
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from backend.core.config import settings

LOG_DIRECTORY = Path(__file__).resolve().parents[2] / "logs"
LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIRECTORY / "application.log"


def setup_logger(name: str = "enterprise_assistant") -> logging.Logger:
    """Configure and return a reusable application logger."""

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    log_level = getattr(
        logging,
        settings.log_level.upper(),
        logging.INFO,
    )

    logger.setLevel(log_level)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


logger = setup_logger()


def log_event(
    event: str,
    level: str = "info",
    **details,
) -> None:
    """Record an application event with optional details."""

    log_method = getattr(logger, level.lower(), None)

    if log_method is None or not callable(log_method):
        raise ValueError(f"Unsupported logging level: {level}")

    if not event.strip():
        raise ValueError("Event description cannot be empty.")

    if details:
        detail_string = " | ".join(f"{key}={value}" for key, value in details.items())
        log_method("%s | %s", event, detail_string)
    else:
        log_method("%s", event)


def log_exception(
    event: str,
    exception: Exception,
) -> None:
    """Record an exception with its traceback."""

    logger.exception(
        "%s | Error: %s",
        event,
        str(exception),
    )


# -------------------------------------------------------------------
# LangSmith observability
# -------------------------------------------------------------------

_langsmith_client = None


def _get_langsmith_client():
    """Create the LangSmith client only when tracing is enabled."""

    global _langsmith_client

    if os.getenv("LANGSMITH_TRACING", "").lower() != "true":
        return None

    if not os.getenv("LANGSMITH_API_KEY"):
        return None

    if _langsmith_client is None:
        try:
            from langsmith import Client

            _langsmith_client = Client()
        except Exception:
            logger.warning(
                "LangSmith client initialization failed. "
                "Continuing without external tracing."
            )
            return None

    return _langsmith_client


@contextmanager
def trace_operation(
    name: str,
    metadata: dict | None = None,
):
    """
    Trace an application operation in LangSmith.

    Only operation names, explicitly supplied metadata,
    execution status and duration are recorded.

    Document contents, prompts, queries and user credentials
    are not automatically captured.
    """

    trace = {"outputs": None}

    client = _get_langsmith_client()

    if client is None:
        yield trace
        return

    run_id = uuid.uuid4()
    start_time = datetime.now(timezone.utc)

    safe_metadata = {
        "application": "enterprise-knowledge-assistant",
        **(metadata or {}),
    }

    try:
        client.create_run(
            id=run_id,
            name=name,
            run_type="chain",
            inputs={"operation": name},
            metadata=safe_metadata,
            project_name=os.getenv(
                "LANGSMITH_PROJECT",
                "enterprise-knowledge-assistant",
            ),
            start_time=start_time,
        )
    except Exception as exc:
        logger.warning(
            "Could not create LangSmith trace | Error type: %s | Error: %s",
            type(exc).__name__,
            str(exc),
        )
        yield trace
        return

    try:
        yield trace

        client.update_run(
            run_id,
            outputs=trace["outputs"] or {"status": "completed"},
            end_time=datetime.now(timezone.utc),
        )

    except Exception as exc:
        try:
            client.update_run(
                run_id,
                error=type(exc).__name__,
                end_time=datetime.now(timezone.utc),
            )
        except Exception:
            logger.warning("Could not update LangSmith trace.")

        raise
