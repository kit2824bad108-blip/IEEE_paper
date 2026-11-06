"""Single-user bearer-token auth stub.

The token is configuration, not a password store.  This is deliberately a stub:
the evaluation artifact does not ship a user-account system.
"""

from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import Depends, Header

from .problems import ProblemError
from .settings import get_settings


def require_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> None:
    """Require ``Authorization: Bearer <SGA_TOKEN>``."""
    expected = get_settings().token
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ProblemError(
            401,
            "Unauthorized",
            "A bearer token is required.",
            type_suffix="unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
    supplied = authorization[7:].strip()
    if not hmac.compare_digest(supplied, expected):
        raise ProblemError(
            401,
            "Unauthorized",
            "The bearer token is not valid.",
            type_suffix="unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )


TokenGuard = Annotated[None, Depends(require_token)]
