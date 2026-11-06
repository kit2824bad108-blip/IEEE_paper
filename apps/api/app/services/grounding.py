"""Resume ingestion: text extraction, grounding and evidence persistence."""

from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from sga_llm import extract_skills, from_env
from sqlalchemy.orm import Session

from ..models import EvidenceRecord, Learner, ReviewRecord
from ..problems import ProblemError
from ..schemas import ResumeParseResponse
from .planner import taxonomy

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def extract_text(filename: str, content: bytes) -> str:
    """Extract plain text from PDF, DOCX or TXT."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if suffix == ".docx":
        document = Document(BytesIO(content))
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts).strip()
    if suffix in {".txt", ".md", ""}:
        return content.decode("utf-8", errors="replace").strip()
    raise ProblemError(
        415,
        "Unsupported document",
        "Upload a PDF, DOCX or plain-text resume.",
        type_suffix="unsupported-media-type",
    )


def parse_resume(
    session: Session,
    learner_id: str,
    filename: str,
    content: bytes,
    *,
    use_llm: bool = True,
) -> ResumeParseResponse:
    learner = session.get(Learner, learner_id)
    if learner is None:
        raise ProblemError(404, "Learner not found", f"No learner {learner_id!r}.")
    if not content:
        raise ProblemError(422, "Empty upload", "The uploaded document is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ProblemError(413, "Upload too large", "Resumes are limited to 5 MiB.")

    text = extract_text(filename, content)
    if len(text) < 20:
        raise ProblemError(
            422,
            "Unreadable document",
            "No usable text could be extracted from the document.",
        )
    source_document_id = f"doc_{uuid.uuid4().hex[:10]}"
    client = from_env() if use_llm else None
    outcome = extract_skills(
        text,
        taxonomy(session),
        client,
        source_document_id=source_document_id,
    )
    for accepted in outcome.accepted:
        session.add(
            EvidenceRecord(
                learner_id=learner.id,
                skill_id=accepted.skill_id,
                quote=accepted.evidence.quote,
                span=accepted.evidence.model_dump(mode="json"),
                source_document_id=source_document_id,
                similarity=accepted.evidence.score,
            )
        )
    for item in outcome.review:
        session.add(
            ReviewRecord(
                kind=item.kind,
                reason=item.reason,
                confidence=item.confidence,
                payload=item.payload,
                prompt_hash=item.prompt_hash,
            )
        )
    session.commit()
    return ResumeParseResponse(
        source_document_id=source_document_id,
        filename=filename,
        engine=client.model if client is not None else "curated",
        accepted=outcome.accepted,
        review=outcome.review,
        dropped=outcome.dropped,
    )
