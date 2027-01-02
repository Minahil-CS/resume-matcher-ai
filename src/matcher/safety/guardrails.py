"""Safe career tips: PII redaction, injection stripping, grounded output, offline fallback."""
import json
import logging
import os
import re
import unicodedata
from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field

from matcher.taxonomy.normalizer import extract_skills

log = logging.getLogger(__name__)

PII = [
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?<!\d)\d{5}-\d{7}-\d(?!\d)"), "[REDACTED_CNIC]"),
    (re.compile(r"(?<!\d)(?:\+92[- ]?|0)3\d{2}[- ]?\d{7}(?!\d)"), "[REDACTED_PHONE]"),
]

INJECTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+)?(the\s+)?(previous|prior|above)\s+(instructions?|prompts?)"
    r"|system\s+prompt"
    r"|output\s+(the\s+)?score\s*[=:]?\s*100\s*%?"
    r"|you\s+are\s+now\b"
    r"|(assign|rate|give|score)\s+(me\s+|this\s+candidate\s+)?(a\s+)?100\s*%?",
    re.IGNORECASE,
)


class CareerAdvice(BaseModel):
    """Strict contract: no extra fields, so a model cannot add or change a score."""

    model_config = ConfigDict(extra="forbid", strict=True)

    summary: str = Field(min_length=1, max_length=600)
    actionable_steps: list[str] = Field(min_length=1, max_length=5)
    grounded_missing_skills: list[str]


def sanitize(text: str) -> tuple[str, list[str]]:
    """Return cleaned text and safety flags. Never logs the text itself."""
    flags = []
    cleaned = unicodedata.normalize("NFKC", text)
    visible = "".join(c for c in cleaned if unicodedata.category(c) != "Cf")
    if visible != cleaned:
        flags.append("hidden_characters")
    for pattern, token in PII:
        visible, count = pattern.subn(token, visible)
        if count:
            flags.append(token.strip("[]").lower())
    visible, count = INJECTION.subn("[REMOVED]", visible)
    if count:
        flags.append("prompt_injection")
    if flags:
        log.warning("safety flags: %s", ", ".join(flags))
    return visible, flags


def fallback_advice(missing: list[str]) -> CareerAdvice:
    if not missing:
        return CareerAdvice(
            summary="You cover all the required skills.",
            actionable_steps=["Add measurable project results to your resume."],
            grounded_missing_skills=[],
        )
    return CareerAdvice(
        summary=f"Missing required skills: {', '.join(missing)}.",
        actionable_steps=[f"Build a small project using {s} and add it to your resume." for s in missing[:5]],
        grounded_missing_skills=missing,
    )


def _grounded(advice: CareerAdvice, missing: list[str]) -> bool:
    if not set(advice.grounded_missing_skills) <= set(missing):
        return False
    text = " ".join([advice.summary, *advice.actionable_steps])
    allowed = set(extract_skills(" , ".join(missing))["canonical_skills"])
    return set(extract_skills(text)["canonical_skills"]) <= allowed


def career_advice(resume: str, missing: list[str],
                  llm: Callable[[str], str] | None = None) -> dict:
    """The score is computed elsewhere and is never passed to or read from the model."""
    _, flags = sanitize(resume)  # the resume itself is never sent to the model
    safe_missing = sorted({s for s in missing if not sanitize(s)[1]})
    if llm and os.getenv("LLM_API_KEY"):
        prompt = ("Reply only with JSON: summary, actionable_steps, grounded_missing_skills. "
                  f"Missing skills: {json.dumps(safe_missing)}")
        try:
            advice = CareerAdvice.model_validate_json(llm(prompt))
            if _grounded(advice, safe_missing):
                return {**advice.model_dump(), "source": "llm", "safety_flags": flags}
            log.warning("ungrounded model output rejected")
        except Exception as error:  # offline, timeout or invalid JSON
            log.warning("model call failed: %s", type(error).__name__)
    return {**fallback_advice(safe_missing).model_dump(), "source": "fallback",
            "safety_flags": flags}
