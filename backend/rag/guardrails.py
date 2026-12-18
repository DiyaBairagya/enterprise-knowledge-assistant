
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from nemoguardrails import Guardrails, RailsConfig
from nemoguardrails.rails.llm.options import RailStatus, RailType


@dataclass(frozen=True)
class GuardrailDecision:
    allowed: bool
    reason: str | None = None


CONFIG_PATH = Path(__file__).resolve().parent / "guardrails_config"


@lru_cache(maxsize=1)
def _get_guardrails() -> Guardrails:
    """Load the local NeMo configuration once."""

    config = RailsConfig.from_path(str(CONFIG_PATH))

    return Guardrails(
        config,
        use_iorails=True,
        require_iorails=True,
    )


def _check_content(content: str, rail_type: RailType) -> GuardrailDecision:
    """Run a local NeMo input or output check."""

    if not isinstance(content, str) or not content.strip():
        return GuardrailDecision(
            allowed=False,
            reason="Empty content.",
        )

    try:
        result = _get_guardrails().check(
            messages=[
                {
                    "role": (
                        "user"
                        if rail_type == RailType.INPUT
                        else "assistant"
                    ),
                    "content": content,
                }
            ],
            rail_types=[rail_type],
        )

        if result.status == RailStatus.BLOCKED:
            return GuardrailDecision(
                allowed=False,
                reason=result.reason or result.rail or "Content blocked.",
            )

        return GuardrailDecision(allowed=True)

    except Exception as exc:
        # Fail closed if the guardrail engine cannot complete its check.
        raise RuntimeError(
            f"NeMo Guardrails check failed: {type(exc).__name__}"
        ) from exc


def check_user_input(content: str) -> GuardrailDecision:
    """Check user input for configured prompt-injection patterns."""

    return _check_content(content, RailType.INPUT)


def check_assistant_output(content: str) -> GuardrailDecision:
    """Check generated output for configured sensitive-data patterns."""

    return _check_content(content, RailType.OUTPUT)
