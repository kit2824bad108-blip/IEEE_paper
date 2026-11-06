"""Resume upload and grounded extraction."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..schemas import ResumeParseResponse
from ..services.grounding import parse_resume

router = APIRouter(tags=["resumes"], dependencies=[Depends(require_token)])


@router.post(
    "/resumes/parse",
    response_model=ResumeParseResponse,
    summary="Parse a resume into evidence-grounded skills",
)
async def parse(
    learner_id: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
    use_llm: Annotated[bool, Form()] = True,
    session: Session = Depends(get_db),
) -> ResumeParseResponse:
    content = await file.read()
    return parse_resume(
        session,
        learner_id,
        file.filename or "resume.txt",
        content,
        use_llm=use_llm,
    )
