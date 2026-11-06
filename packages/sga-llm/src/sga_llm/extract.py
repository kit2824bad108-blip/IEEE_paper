"""Stage 1: resume -> evidence-grounded skills.

With no LLM configured, the curated taxonomy is scanned directly, so the
product still works.  With an LLM, every extraction must pass the span,
confidence and normalization gates; failures are dropped or queued, never
silently approved.
"""

from __future__ import annotations

import re

from pydantic import ValidationError

from .client import LLMClient, LLMError
from .gates import (
    CONFIDENCE_THRESHOLD,
    SPAN_THRESHOLD,
    normalize_term,
    verify_span,
)
from .prompts import PROMPT_EXTRACT, prompt_hash
from .schemas import (
    AcceptedSkill,
    AuditRecord,
    DroppedSkill,
    EvidenceSpan,
    ExtractionOutcome,
    ExtractionResponse,
    ReviewItem,
    TaxonomySkill,
)


def _latest_audit(llm: LLMClient) -> list[AuditRecord]:
    calls = getattr(llm, "calls", None)
    if calls:
        latest = calls[-1]
        if isinstance(latest, AuditRecord):
            return [latest.model_copy(update={"stage": "extract"})]
    return [AuditRecord(model=llm.model, prompt_hash=prompt_hash(PROMPT_EXTRACT), stage="extract")]


def _term_pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)


def curated_extract(
    text: str,
    taxonomy: list[TaxonomySkill],
    source_document_id: str,
) -> ExtractionOutcome:
    """Deterministic extraction using curated names and aliases."""
    accepted: list[AcceptedSkill] = []
    for skill in taxonomy:
        for candidate in [skill.name, *skill.aliases]:
            match = _term_pattern(candidate).search(text)
            if match is None:
                continue
            accepted.append(
                AcceptedSkill(
                    raw_term=match.group(0),
                    skill_id=skill.skill_id,
                    confidence=0.99,
                    evidence=EvidenceSpan(
                        start=match.start(),
                        end=match.end(),
                        quote=text[match.start() : match.end()],
                        score=1.0,
                    ),
                )
            )
            break
    return ExtractionOutcome(
        source_document_id=source_document_id,
        accepted=accepted,
        audit=[
            AuditRecord(
                model="curated",
                prompt_hash="",
                stage="extract",
            )
        ],
    )


def extract_skills(
    text: str,
    taxonomy: list[TaxonomySkill],
    llm: LLMClient | None = None,
    *,
    source_document_id: str = "resume",
    confidence_threshold: float = CONFIDENCE_THRESHOLD,
    span_threshold: float = SPAN_THRESHOLD,
) -> ExtractionOutcome:
    """Extract skills, applying all three grounding gates."""
    if llm is None:
        return curated_extract(text, taxonomy, source_document_id)

    try:
        payload = llm.complete_json(
            PROMPT_EXTRACT,
            f"RESUME:\n{text}",
            stage="extract",
        )
        parsed = ExtractionResponse.model_validate(payload)
    except (LLMError, ValidationError, ValueError) as error:
        return ExtractionOutcome(
            source_document_id=source_document_id,
            review=[
                ReviewItem(
                    kind="skill",
                    reason=f"extraction_failed: {error}",
                    prompt_hash=prompt_hash(PROMPT_EXTRACT),
                )
            ],
            audit=_latest_audit(llm),
        )

    accepted_by_skill: dict[str, AcceptedSkill] = {}
    review: list[ReviewItem] = []
    dropped: list[DroppedSkill] = []

    for extraction in parsed.skills:
        span_check = verify_span(
            text,
            extraction.span.quote,
            extraction.span.start,
            extraction.span.end,
            threshold=span_threshold,
        )
        if span_check.span is None:
            dropped.append(
                DroppedSkill(
                    raw_term=extraction.raw_term,
                    reason=f"span_gate: {span_check.reason}",
                    confidence=extraction.confidence,
                )
            )
            continue
        if extraction.confidence < confidence_threshold:
            dropped.append(
                DroppedSkill(
                    raw_term=extraction.raw_term,
                    reason="confidence_gate",
                    confidence=extraction.confidence,
                )
            )
            continue

        normalization = normalize_term(
            extraction.normalized_candidate or extraction.raw_term,
            taxonomy,
        )
        if normalization.skill_id is None:
            review.append(
                ReviewItem(
                    kind="skill",
                    reason=(
                        "ambiguous_taxonomy" if normalization.ambiguous else "unresolved_taxonomy"
                    ),
                    confidence=extraction.confidence,
                    payload={
                        "raw_term": extraction.raw_term,
                        "candidate": extraction.normalized_candidate,
                        "candidates": normalization.candidates,
                    },
                    prompt_hash=prompt_hash(PROMPT_EXTRACT),
                )
            )
            continue

        existing = accepted_by_skill.get(normalization.skill_id)
        candidate = AcceptedSkill(
            raw_term=extraction.raw_term,
            skill_id=normalization.skill_id,
            confidence=extraction.confidence,
            evidence=span_check.span,
        )
        if existing is None or candidate.confidence > existing.confidence:
            accepted_by_skill[normalization.skill_id] = candidate

    return ExtractionOutcome(
        source_document_id=source_document_id,
        accepted=sorted(accepted_by_skill.values(), key=lambda item: -item.confidence),
        review=review,
        dropped=dropped,
        audit=_latest_audit(llm),
    )
