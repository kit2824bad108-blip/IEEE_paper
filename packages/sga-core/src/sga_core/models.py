"""Typed contracts shared by every solver in :mod:`sga_core`.

``Instance`` is the exact planner input contract from the specification:
``n`` tasks with processing times ``p``, weights ``w`` and monetary costs
``cost``, linked by ``(prerequisite, successor)`` edges.

``Solution`` is the output contract.  Its ``Z`` is always recomputed from the
returned order by :func:`sga_core.validation.solution_from_order`; solvers do
not report incremental bookkeeping.
"""

from __future__ import annotations

from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Instance(BaseModel):
    """A single-machine scheduling instance with precedence constraints."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    n: int = Field(ge=0, le=5000)
    p: list[float] = Field(description="Processing times (expected learning hours).")
    w: list[float] = Field(description="Non-negative task weights.")
    cost: list[float] = Field(
        default_factory=list,
        description="Optional monetary cost per task; empty means all zero.",
    )
    edges: list[tuple[int, int]] = Field(
        default_factory=list,
        description="(prerequisite, successor) index pairs.",
    )
    meta: dict[str, Any] = Field(default_factory=dict)

    @field_validator("p", "w")
    @classmethod
    def _finite_non_negative(cls, values: list[float]) -> list[float]:
        for value in values:
            if value < 0 or value != value or value in (float("inf"), float("-inf")):
                raise ValueError("p and w must be finite and non-negative")
        return values

    @field_validator("cost")
    @classmethod
    def _finite_cost(cls, values: list[float]) -> list[float]:
        for value in values:
            if value < 0 or value != value or value == float("inf"):
                raise ValueError("cost must be finite and non-negative")
        return values

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if len(self.p) != self.n:
            raise ValueError(f"p has {len(self.p)} entries but n={self.n}")
        if len(self.w) != self.n:
            raise ValueError(f"w has {len(self.w)} entries but n={self.n}")
        if self.cost and len(self.cost) != self.n:
            raise ValueError(f"cost has {len(self.cost)} entries but n={self.n}")
        for prereq, successor in self.edges:
            if not (0 <= prereq < self.n and 0 <= successor < self.n):
                raise ValueError(f"edge {(prereq, successor)} is out of bounds")
            if prereq == successor:
                raise ValueError(f"self-loop at task {prereq}")
        return self

    @property
    def costs(self) -> list[float]:
        """Per-task monetary costs, materialising zeros when omitted."""
        return self.cost if self.cost else [0.0] * self.n


class SolverInfo(BaseModel):
    """Metadata that makes a solver's result auditable."""

    model_config = ConfigDict(extra="allow")

    name: str
    gap: float = 0.0
    expanded: int = 0
    bound: float | None = None
    wall_ms: float = 0.0


class Solution(BaseModel):
    """A feasible roadmap order together with its recomputed objective."""

    model_config = ConfigDict(extra="forbid")

    order: list[int]
    C: list[float]
    Z: float
    is_linear_extension: bool
    solver: SolverInfo

    @property
    def calendar_weeks(self) -> float:
        """For a weekly budget of one hour per week, machine time is weeks."""
        return max(self.C, default=0.0)
