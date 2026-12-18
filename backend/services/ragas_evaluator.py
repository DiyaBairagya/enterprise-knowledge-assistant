
from functools import lru_cache

from google import genai
from ragas.llms import llm_factory
from ragas.embeddings import GoogleEmbeddings
from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
)

from backend.core.config import settings


@lru_cache(maxsize=1)
def _get_gemini_client():
    """Create and cache the Gemini client."""

    return genai.Client(
        api_key=settings.google_api_key.get_secret_value()
    )


@lru_cache(maxsize=1)
def get_ragas_llm():
    """Create and cache the Gemini evaluation model."""

    return llm_factory(
        model=settings.gemini_model,
        provider="google",
        client=_get_gemini_client(),
        temperature=0.0,
        max_tokens=2048,
    )


@lru_cache(maxsize=1)
def get_ragas_embeddings():
    """Create and cache Google evaluation embeddings."""

    return GoogleEmbeddings(
        client=_get_gemini_client(),
        model="gemini-embedding-001",
    )


@lru_cache(maxsize=1)
def get_ragas_metrics():
    """Create and cache RAGAS evaluation metrics."""

    llm = get_ragas_llm()
    embeddings = get_ragas_embeddings()

    return {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(
            llm=llm,
            embeddings=embeddings,
        ),
        "context_precision": ContextPrecision(llm=llm),
        "context_recall": ContextRecall(llm=llm),
    }

async def evaluate_with_ragas(
    question: str,
    answer: str,
    reference: str,
    retrieved_contexts: list[str],
) -> dict[str, float]:
    metrics = get_ragas_metrics()

    metric_inputs = {
        "faithfulness": {
            "user_input": question,
            "response": answer,
            "retrieved_contexts": retrieved_contexts,
        },
        "answer_relevancy": {
            "user_input": question,
            "response": answer,
        },
        "context_precision": {
            "user_input": question,
            "reference": reference,
            "retrieved_contexts": retrieved_contexts,
        },
        "context_recall": {
            "user_input": question,
            "reference": reference,
            "retrieved_contexts": retrieved_contexts,
        },
    }

    scores = {}

    for metric_name, metric in metrics.items():
        result = await metric.ascore(**metric_inputs[metric_name])
        scores[metric_name] = round(float(result.value), 4)

    return scores