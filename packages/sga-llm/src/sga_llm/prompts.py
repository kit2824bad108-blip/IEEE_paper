"""The three normative prompts, verbatim, plus their hashes."""

from __future__ import annotations

import hashlib

PROMPT_EXTRACT = (
    "You are a precise information-extraction engine. From the resume text, extract "
    "every technical or professional skill. For each skill output: raw_term, "
    "normalized_candidate (standard industry name), confidence in [0,1], and the exact "
    "supporting span {start, end, quote} copied from the input. Never invent skills. "
    "If the text does not explicitly state or clearly imply a skill, do not output it. "
    "Output JSON only, matching the provided schema."
)

PROMPT_PREREQ = (
    "You are a curriculum-design expert. Given a list of skills for one domain, propose "
    "prerequisite edges (skill A must be learned before skill B). For each edge output "
    "prereq, successor, confidence in [0,1], and a rationale of at most 25 words. Only "
    "include edges that are pedagogically defensible. Output JSON only."
)

PROMPT_ROLE = (
    "You are a labour-market analyst. Given a role title, role description, and candidate "
    "skill list, output a relevance weight in [0,1] for every candidate skill, with a "
    "justification of at most 25 words. Use 0 for skills irrelevant to the role. Output "
    "JSON only."
)


def prompt_hash(prompt: str) -> str:
    """Stable SHA-256 of a prompt, used in the audit trail."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()
