"""Stage 3: role relevance weights.

Weights are clipped to [0, 1] and renormalized so the maximum is exactly 1.0.
Without an LLM, the curated role-skill matrix is authoritative.
"""

from __future__ import annotations

from pydantic import ValidationError

from .client import LLMClient, LLMError
from .prompts import PROMPT_ROLE, prompt_hash
from .schemas import (
    AuditRecord,
    ReviewItem,
    RoleWeightOutcome,
    RoleWeightResponse,
    TaxonomySkill,
)


def normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    """Clip to [0, 1] and scale so the largest weight is 1.0."""
    clipped = {key: max(0.0, min(1.0, float(value))) for key, value in weights.items()}
    top = max(clipped.values(), default=0.0)
    if top <= 0.0:
        return clipped
    return {key: round(value / top, 6) for key, value in clipped.items()}


def _audit(llm: LLMClient) -> list[AuditRecord]:
    calls = getattr(llm, "calls", None)
    if calls:
        latest = calls[-1]
        if isinstance(latest, AuditRecord):
            return [latest.model_copy(update={"stage": "role"})]
    return [AuditRecord(model=llm.model, prompt_hash=prompt_hash(PROMPT_ROLE), stage="role")]


def validate_role_weights(
    payload: dict[str, object],
    skill_ids: list[str],
    taxonomy: list[TaxonomySkill],
    *,
    audit: list[AuditRecord] | None = None,
) -> RoleWeightOutcome:
    """Validate an LLM payload and return complete, normalized weights."""
    parsed = RoleWeightResponse.model_validate(payload)
    lookup: dict[str, str] = {}
    for skill in taxonomy:
        for key in [skill.skill_id, skill.name, *skill.aliases]:
            lookup[key.casefold().strip()] = skill.skill_id
    weights = {skill_id: 0.0 for skill_id in skill_ids}
    review: list[ReviewItem] = []
    for item in parsed.weights:
        skill_id = lookup.get(item.skill.casefold().strip())
        if skill_id is None or skill_id not in weights:
            review.append(
                ReviewItem(
                    kind="role_weight",
                    reason="unknown_skill",
                    confidence=item.relevance,
                    payload=item.model_dump(),
                    prompt_hash=prompt_hash(PROMPT_ROLE),
                )
            )
            continue
        weights[skill_id] = max(weights[skill_id], item.relevance)
    return RoleWeightOutcome(weights=normalize_weights(weights), review=review, audit=audit or [])


def weight_skills(
    role: str,
    description: str,
    skill_ids: list[str],
    taxonomy: list[TaxonomySkill],
    llm: LLMClient | None = None,
    *,
    curated_weights: dict[str, float] | None = None,
) -> RoleWeightOutcome:
    """Assign role relevance weights, falling back to the curated matrix."""
    if llm is None:
        curated = {key: value for key, value in (curated_weights or {}).items() if key in skill_ids}
        if not curated:
            return RoleWeightOutcome(
                role=role,
                weights={skill_id: 0.0 for skill_id in skill_ids},
                review=[
                    ReviewItem(
                        kind="role_weight",
                        reason="no_curated_weights",
                        payload={"role": role},
                    )
                ],
            )
        return RoleWeightOutcome(
            role=role,
            weights=normalize_weights({skill_id: 0.0 for skill_id in skill_ids} | curated),
            audit=[AuditRecord(model="curated", prompt_hash="", stage="role")],
        )

    names = {skill.skill_id: skill.name for skill in taxonomy}
    listing = "\n".join(f"- {names.get(skill_id, skill_id)}" for skill_id in skill_ids)
    try:
        payload = llm.complete_json(
            PROMPT_ROLE,
            f"Role: {role}\nDescription: {description}\nCandidate skills:\n{listing}",
            stage="role",
        )
        outcome = validate_role_weights(payload, skill_ids, taxonomy, audit=_audit(llm))
        return outcome.model_copy(update={"role": role})
    except (LLMError, ValidationError, ValueError) as error:
        return weight_skills(
            role,
            description,
            skill_ids,
            taxonomy,
            llm=None,
            curated_weights=curated_weights,
        ).model_copy(
            update={
                "review": [
                    ReviewItem(
                        kind="role_weight",
                        reason=f"role_weighting_failed: {error}",
                        payload={"role": role},
                        prompt_hash=prompt_hash(PROMPT_ROLE),
                    )
                ]
            }
        )
