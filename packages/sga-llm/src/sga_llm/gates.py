"""Deterministic grounding gates.

The model proposes; these functions dispose.  A skill survives only if its
evidence span is found in the source, its confidence clears the gate, and its
name maps unambiguously to the local taxonomy.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from .schemas import EvidenceSpan, TaxonomySkill

SPAN_THRESHOLD = 0.85
CONFIDENCE_THRESHOLD = 0.60
NORMALIZATION_THRESHOLD = 0.82
AMBIGUITY_MARGIN = 0.02


def normalize_text(text: str) -> str:
    """Lowercase and collapse whitespace for fuzzy comparisons."""
    return re.sub(r"\s+", " ", text.casefold()).strip()


def char_ngrams(text: str, size: int = 3) -> Counter[str]:
    """Character n-gram histogram used by the deterministic embedding proxy."""
    normalized = normalize_text(text)
    padded = f"  {normalized} "
    if len(padded) <= size:
        return Counter([padded])
    return Counter(padded[index : index + size] for index in range(len(padded) - size + 1))


def cosine_similarity(left: Counter[str], right: Counter[str]) -> float:
    """Cosine similarity between two sparse histograms."""
    if not left or not right:
        return 0.0
    dot = sum(value * right.get(key, 0) for key, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


@dataclass(frozen=True)
class NormalizationResult:
    """Outcome of mapping a raw term to the local taxonomy."""

    skill_id: str | None
    score: float
    ambiguous: bool
    candidates: list[tuple[str, float]] = field(default_factory=list)
    reason: str = ""


def normalize_term(
    term: str,
    taxonomy: list[TaxonomySkill],
    threshold: float = NORMALIZATION_THRESHOLD,
) -> NormalizationResult:
    """Map ``term`` to a taxonomy skill at cosine >= ``threshold``.

    Exact alias matches win immediately.  Otherwise character-trigram cosine
    similarity is used.  A near-tie between two skills is returned as
    ambiguous so the caller can queue it for human review instead of guessing.
    """
    wanted = normalize_text(term)
    if not wanted:
        return NormalizationResult(None, 0.0, False, reason="empty_term")

    for skill in taxonomy:
        if wanted in {normalize_text(skill.name)} | {normalize_text(a) for a in skill.aliases}:
            return NormalizationResult(skill.skill_id, 1.0, False, [(skill.skill_id, 1.0)])

    term_grams = char_ngrams(term)
    scored: list[tuple[str, float]] = []
    for skill in taxonomy:
        best = max(
            (
                cosine_similarity(term_grams, char_ngrams(candidate))
                for candidate in [skill.name, *skill.aliases]
            ),
            default=0.0,
        )
        scored.append((skill.skill_id, best))
    scored.sort(key=lambda item: (-item[1], item[0]))

    if not scored or scored[0][1] < threshold:
        return NormalizationResult(
            None, scored[0][1] if scored else 0.0, False, scored[:3], "below_threshold"
        )

    best_id, best_score = scored[0]
    ambiguous = (
        len(scored) > 1
        and scored[1][1] >= threshold
        and (best_score - scored[1][1]) <= AMBIGUITY_MARGIN
    )
    if ambiguous:
        return NormalizationResult(None, best_score, True, scored[:3], "ambiguous")
    return NormalizationResult(best_id, best_score, False, scored[:3])


@dataclass(frozen=True)
class SpanCheck:
    """Outcome of verifying an evidence quote against the source."""

    span: EvidenceSpan | None
    score: float
    reason: str


def verify_span(
    source: str,
    quote: str,
    start: int | None = None,
    end: int | None = None,
    threshold: float = SPAN_THRESHOLD,
) -> SpanCheck:
    """Verify that ``quote`` really appears in ``source``.

    Exact substring matches are accepted first, including a supplied span.  If
    the model paraphrased whitespace, token-set similarity >= ``threshold``
    against a sentence/line window is accepted and the window's offsets are
    returned.  Otherwise the extraction is dropped.
    """
    quote = quote.strip()
    if not quote:
        return SpanCheck(None, 0.0, "empty_quote")

    if start is not None and end is not None and 0 <= start < end <= len(source):
        candidate = source[start:end]
        score = fuzz.token_set_ratio(quote, candidate) / 100.0
        if score >= threshold:
            return SpanCheck(
                EvidenceSpan(start=start, end=end, quote=candidate, score=score),
                score,
                "verified_supplied_span",
            )

    exact = source.find(quote)
    if exact >= 0:
        return SpanCheck(
            EvidenceSpan(start=exact, end=exact + len(quote), quote=quote, score=1.0),
            1.0,
            "verified_exact",
        )

    best_score = 0.0
    best_span: EvidenceSpan | None = None
    for match in re.finditer(r"[^.\n]+[.\n]?", source):
        window = match.group(0).strip()
        if not window:
            continue
        score = fuzz.token_set_ratio(quote, window) / 100.0
        if score > best_score:
            best_score = score
            leading = len(match.group(0)) - len(match.group(0).lstrip())
            window_start = match.start() + leading
            best_span = EvidenceSpan(
                start=window_start,
                end=window_start + len(window),
                quote=window,
                score=score,
            )
    if best_span is not None and best_score >= threshold:
        return SpanCheck(best_span, best_score, "verified_fuzzy_window")
    return SpanCheck(None, best_score, "span_not_found")
