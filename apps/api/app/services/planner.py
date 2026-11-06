"""Domain-to-instance compilation and roadmap services."""

from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime
from typing import Any

from sga_core import (
    Instance,
    Solution,
    best_plan_under_cap,
    compare_replans,
    residual_instance,
    solution_from_order,
    solve,
)
from sga_llm import TaxonomySkill
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    EvidenceRecord,
    Learner,
    PlanEventRecord,
    PrereqEdge,
    Roadmap,
    Role,
    Skill,
)
from ..problems import ProblemError
from ..schemas import (
    EvidenceOut,
    GapAnalysisRequest,
    GapAnalysisResponse,
    GapSkillOut,
    PlanDiff,
    PlanEventRequest,
    PlanEventResponse,
    RoadmapCreateRequest,
    RoadmapObjectiveOut,
    RoadmapResponse,
    RoadmapSolverOut,
    RoadmapTaskOut,
    ScheduleSlot,
)

DEFAULT_LEARNER_PRIORITY = 0.5
UNVERIFIED_MASTERY_CAP = 0.8
MIN_TASK_HOURS = 0.5
REGRET_THRESHOLD = 0.03


def taxonomy(session: Session) -> list[TaxonomySkill]:
    skills = session.scalars(select(Skill).order_by(Skill.id)).all()
    return [
        TaxonomySkill(
            skill_id=skill.id,
            name=skill.name,
            aliases=list(skill.aliases or []),
            taxonomy_code=skill.taxonomy_code,
            difficulty=skill.difficulty,
            base_hours=skill.base_hours,
        )
        for skill in skills
    ]


def skills_by_id(session: Session) -> dict[str, Skill]:
    return {skill.id: skill for skill in session.scalars(select(Skill)).all()}


def approved_edges(session: Session) -> list[tuple[str, str]]:
    rows = session.scalars(
        select(PrereqEdge).where(PrereqEdge.status == "approved")
    ).all()
    return [(row.prereq_id, row.successor_id) for row in rows]


def role_skill_ids(role: Role) -> list[str]:
    weights = role.skill_weights or {}
    return [
        skill_id
        for skill_id, weight in sorted(weights.items(), key=lambda item: (-item[1], item[0]))
        if weight > 0
    ]


def mastery_of(learner: Learner, skill_id: str) -> float:
    verified = set((learner.profile or {}).get("verified_masteries", []))
    current = float((learner.masteries or {}).get(skill_id, 0.0))
    current = max(0.0, min(1.0, current))
    if skill_id not in verified:
        current = min(current, UNVERIFIED_MASTERY_CAP)
    return current


def compile_instance(
    learner: Learner,
    role: Role,
    skills: dict[str, Skill],
    selected_ids: list[str],
    edges: list[tuple[str, str]],
) -> Instance:
    """Compile the domain objects into the planner's ``Instance`` contract."""
    ids = [skill_id for skill_id in selected_ids if skill_id in skills]
    index = {skill_id: position for position, skill_id in enumerate(ids)}
    priorities = (learner.profile or {}).get("priorities", {})
    costs = (learner.profile or {}).get("skill_costs", {})
    p: list[float] = []
    w: list[float] = []
    cost: list[float] = []
    for skill_id in ids:
        skill = skills[skill_id]
        mastery = mastery_of(learner, skill_id)
        hours = max(MIN_TASK_HOURS, skill.base_hours * skill.difficulty * (1.0 - 0.9 * mastery))
        relevance = float((role.skill_weights or {}).get(skill_id, 0.0))
        priority = float(priorities.get(skill_id, DEFAULT_LEARNER_PRIORITY))
        weight = max(0.0, min(1.0, 0.7 * relevance + 0.3 * priority))
        p.append(round(hours, 4))
        w.append(round(weight, 6))
        cost.append(float(costs.get(skill_id, 0.0)))
    instance_edges = [
        (index[prereq], index[successor])
        for prereq, successor in edges
        if prereq in index and successor in index
    ]
    return Instance(
        n=len(ids),
        p=p,
        w=w,
        cost=cost,
        edges=instance_edges,
        meta={"skill_ids": ids, "role_id": role.id, "learner_id": learner.id},
    )


def _readiness(learner: Learner, role: Role) -> float:
    weights = {key: float(value) for key, value in (role.skill_weights or {}).items() if value > 0}
    total = sum(weights.values())
    if total <= 0:
        return 0.0
    covered = sum(weight * mastery_of(learner, skill_id) for skill_id, weight in weights.items())
    return covered / total


def _deadline_readiness(
    learner: Learner,
    role: Role,
    instance: Instance,
    ids: list[str],
    solution: Solution,
    weekly_hours: float,
    deadline_weeks: float | None,
) -> float:
    if deadline_weeks is None:
        return _readiness(learner, role)
    weights = {key: float(value) for key, value in (role.skill_weights or {}).items() if value > 0}
    total = sum(weights.values())
    if total <= 0:
        return 0.0
    completions = {ids[task]: solution.C[task] / weekly_hours for task in solution.order}
    covered = 0.0
    for skill_id, weight in weights.items():
        mastery = mastery_of(learner, skill_id)
        if completions.get(skill_id, float("inf")) <= deadline_weeks:
            mastery = 1.0
        covered += weight * mastery
    return covered / total


def _evidence(session: Session, learner_id: str, skill_id: str) -> list[EvidenceOut]:
    rows = session.scalars(
        select(EvidenceRecord)
        .where(
            EvidenceRecord.learner_id == learner_id,
            EvidenceRecord.skill_id == skill_id,
        )
        .order_by(EvidenceRecord.id.desc())
        .limit(3)
    ).all()
    return [
        EvidenceOut(
            skill_id=row.skill_id,
            quote=row.quote,
            span=row.span or {},
            source_document_id=row.source_document_id,
            similarity=row.similarity,
        )
        for row in rows
    ]


def _tasks(
    session: Session,
    learner: Learner,
    instance: Instance,
    ids: list[str],
    solution: Solution,
    weekly_hours: float,
    skill_names: dict[str, str],
) -> tuple[list[RoadmapTaskOut], list[ScheduleSlot]]:
    tasks: list[RoadmapTaskOut] = []
    schedule: list[ScheduleSlot] = []
    for task in solution.order:
        skill_id = ids[task]
        hours = instance.p[task]
        completion = solution.C[task]
        start_hours = max(0.0, completion - hours)
        week_start = max(1, int(math.floor(start_hours / weekly_hours)) + 1)
        week_end = max(week_start, int(math.ceil(completion / weekly_hours)))
        prerequisites = [ids[prereq] for prereq, successor in instance.edges if successor == task]
        tasks.append(
            RoadmapTaskOut(
                skill_id=skill_id,
                name=skill_names.get(skill_id, skill_id.replace("-", " ").title()),
                hours=round(hours, 3),
                weight=round(instance.w[task], 6),
                cost=round(instance.costs[task], 2),
                week_start=week_start,
                week_end=week_end,
                prerequisites=prerequisites,
                evidence=_evidence(session, learner.id, skill_id),
            )
        )
        schedule.append(
            ScheduleSlot(
                week=week_start,
                skill=skill_id,
                skill_id=skill_id,
                hours=round(hours, 3),
            )
        )
    return tasks, schedule


def _objective(
    learner: Learner,
    role: Role,
    instance: Instance,
    ids: list[str],
    solution: Solution,
    weekly_hours: float,
    deadline_weeks: float | None,
) -> RoadmapObjectiveOut:
    role_weight_total = sum(
        float(value) for value in (role.skill_weights or {}).values() if value > 0
    )
    covered_weight = (
        sum(float((role.skill_weights or {}).get(skill_id, 0.0)) for skill_id in ids)
        / role_weight_total
        if role_weight_total > 0
        else 0.0
    )
    return RoadmapObjectiveOut(
        Z=round(solution.Z, 6),
        calendar_weeks=round(
            (solution.C[solution.order[-1]] / weekly_hours) if solution.order else 0.0, 3
        ),
        total_cost=round(float(sum(instance.costs)), 2),
        readiness=round(_readiness(learner, role), 6),
        readiness_at_deadline=round(
            _deadline_readiness(
                learner, role, instance, ids, solution, weekly_hours, deadline_weeks
            ),
            6,
        ),
        covered_weight=round(covered_weight, 6),
    )


def create_roadmap(
    session: Session,
    request: RoadmapCreateRequest,
) -> Roadmap:
    """Solve and persist roadmap version 1."""
    learner = session.get(Learner, request.learner_id)
    if learner is None:
        raise ProblemError(404, "Learner not found", f"No learner {request.learner_id!r}.")
    role = session.get(Role, request.role_id)
    if role is None:
        raise ProblemError(404, "Role not found", f"No role {request.role_id!r}.")
    skills = skills_by_id(session)
    ids = role_skill_ids(role)
    if not ids:
        raise ProblemError(422, "Empty role", "The role has no weighted skills.")
    weekly_hours = request.weekly_hours or learner.weekly_hours_budget
    deadline_weeks = (
        request.deadline_weeks if request.deadline_weeks is not None else learner.deadline_weeks
    )
    edges = approved_edges(session)

    if request.cost_cap is not None:
        full_instance = compile_instance(learner, role, skills, ids, edges)
        point, _ = best_plan_under_cap(full_instance, request.cost_cap, weekly_hours)
        selected = [ids[index] for index in point.selected]
        if not selected:
            raise ProblemError(
                422,
                "Cost cap too low",
                "The cost cap excludes every task, including zero-cost prerequisites.",
            )
    else:
        selected = ids

    instance = compile_instance(learner, role, skills, selected, edges)
    solution = solve(instance, request.solver)
    skill_names = {skill_id: skill.name for skill_id, skill in skills.items()}
    tasks, schedule = _tasks(
        session, learner, instance, selected, solution, weekly_hours, skill_names
    )
    objective = _objective(
        learner, role, instance, selected, solution, weekly_hours, deadline_weeks
    )
    roadmap = Roadmap(
        id=f"rm_{uuid.uuid4().hex[:10]}",
        learner_id=learner.id,
        role_id=role.id,
        version=1,
        selected_skills=selected,
        tasks=[task.model_dump(mode="json") for task in tasks],
        order=[ids[index] for index in solution.order],
        objective=objective.model_dump(mode="json"),
        edges=[[selected[a], selected[b]] for a, b in instance.edges],
        solver=solution.solver.model_dump(mode="json"),
        state={
            "completed": [],
            "failed": [],
            "started": None,
            "weekly_hours": weekly_hours,
            "deadline_weeks": deadline_weeks,
        },
        replan_history=[],
    )
    session.add(roadmap)
    session.commit()
    session.refresh(roadmap)
    return roadmap


def _response(
    *,
    roadmap_id: str,
    learner_id: str,
    role_id: str,
    role_title: str,
    version: int,
    selected: list[str],
    objective: RoadmapObjectiveOut,
    order: list[str],
    schedule: list[ScheduleSlot],
    tasks: list[RoadmapTaskOut],
    edges: list[list[str]],
    solver: dict[str, Any],
    state: dict[str, Any],
    history: list[dict[str, Any]],
    created_at: datetime | None,
    updated_at: datetime | None,
) -> RoadmapResponse:
    solver_info = RoadmapSolverOut.model_validate(
        {
            "name": solver.get("name", "unknown"),
            "gap": solver.get("gap", 0.0),
            "expanded": solver.get("expanded", 0),
            "bound": solver.get("bound"),
            "wall_ms": solver.get("wall_ms", 0.0),
        }
    )
    return RoadmapResponse(
        roadmap_id=roadmap_id,
        learner_id=learner_id,
        role_id=role_id,
        role_title=role_title,
        version=version,
        selected_skills=selected,
        objective=objective,
        order=order,
        schedule=schedule,
        tasks=tasks,
        edges=edges,
        solver=solver_info,
        state=state,
        replan_history=history,
        created_at=created_at,
        updated_at=updated_at,
    )


def roadmap_response(session: Session, roadmap: Roadmap) -> RoadmapResponse:
    role = session.get(Role, roadmap.role_id)
    return _response(
        roadmap_id=roadmap.id,
        learner_id=roadmap.learner_id,
        role_id=roadmap.role_id,
        role_title=role.title if role else roadmap.role_id,
        version=roadmap.version,
        selected=list(roadmap.selected_skills or []),
        objective=RoadmapObjectiveOut.model_validate(roadmap.objective or {}),
        order=list(roadmap.order or []),
        schedule=[
            ScheduleSlot(
                week=int(task["week_start"]),
                skill=str(task["skill_id"]),
                skill_id=str(task["skill_id"]),
                hours=float(task["hours"]),
            )
            for task in (roadmap.tasks or [])
        ],
        tasks=[RoadmapTaskOut.model_validate(task) for task in (roadmap.tasks or [])],
        edges=[[str(left), str(right)] for left, right in (roadmap.edges or [])],
        solver=dict(roadmap.solver or {}),
        state=dict(roadmap.state or {}),
        history=list(roadmap.replan_history or []),
        created_at=roadmap.created_at,
        updated_at=roadmap.updated_at,
    )


def gap_analysis(session: Session, request: GapAnalysisRequest) -> GapAnalysisResponse:
    learner = session.get(Learner, request.learner_id)
    if learner is None:
        raise ProblemError(404, "Learner not found", f"No learner {request.learner_id!r}.")
    role = session.get(Role, request.role_id)
    if role is None:
        raise ProblemError(404, "Role not found", f"No role {request.role_id!r}.")
    ids = role_skill_ids(role)
    skills = skills_by_id(session)
    missing: list[GapSkillOut] = []
    mastered: list[GapSkillOut] = []
    for skill_id in ids:
        relevance = float((role.skill_weights or {}).get(skill_id, 0.0))
        mastery = mastery_of(learner, skill_id)
        row = GapSkillOut(
            skill_id=skill_id,
            name=skills[skill_id].name if skill_id in skills else skill_id,
            relevance=relevance,
            mastery=mastery,
            gap=round(relevance * (1.0 - mastery), 6),
        )
        (missing if mastery < 0.999 else mastered).append(row)
    missing.sort(key=lambda item: -item.gap)
    instance = compile_instance(learner, role, skills, ids, approved_edges(session))
    solution = solve(instance, "auto")
    weekly = learner.weekly_hours_budget
    return GapAnalysisResponse(
        learner_id=learner.id,
        role_id=role.id,
        role_title=role.title,
        readiness=round(_readiness(learner, role), 6),
        readiness_at_deadline=round(
            _deadline_readiness(
                learner, role, instance, ids, solution, weekly, learner.deadline_weeks
            ),
            6,
        ),
        deadline_weeks=learner.deadline_weeks,
        missing_skills=missing,
        mastered_skills=mastered,
    )


def _diff(previous: list[str], current: list[str]) -> PlanDiff:
    previous_set = set(previous)
    current_set = set(current)
    common = previous_set & current_set
    return PlanDiff(
        added=sorted(current_set - previous_set),
        removed=sorted(previous_set - current_set),
        reordered=[
            skill_id
            for skill_id in current
            if skill_id in common and previous.index(skill_id) != current.index(skill_id)
        ],
    )


def handle_event(
    session: Session,
    roadmap_id: str,
    request: PlanEventRequest,
) -> PlanEventResponse:
    """Apply one learner event, optionally previewing it without persistence."""
    roadmap = session.get(Roadmap, roadmap_id)
    if roadmap is None:
        raise ProblemError(404, "Roadmap not found", f"No roadmap {roadmap_id!r}.")
    learner = session.get(Learner, roadmap.learner_id)
    role = session.get(Role, roadmap.role_id)
    if learner is None or role is None:
        raise ProblemError(409, "Roadmap is orphaned", "Learner or role no longer exists.")

    state = dict(roadmap.state or {})
    completed_ids = set(state.get("completed", []))
    failed_ids = set(state.get("failed", []))
    weekly_hours = float(state.get("weekly_hours", learner.weekly_hours_budget))
    deadline_weeks = state.get("deadline_weeks", learner.deadline_weeks)
    selected = list(roadmap.selected_skills or [])
    order = list(roadmap.order or [])
    skills = skills_by_id(session)

    event_type = request.type
    payload = request.payload
    if event_type == "skill_completed":
        skill_id = str(payload.get("skill_id", ""))
        if skill_id not in selected:
            raise ProblemError(422, "Unknown skill", f"Skill {skill_id!r} is not in this roadmap.")
        completed_ids.add(skill_id)
    elif event_type == "skill_failed":
        skill_id = str(payload.get("skill_id", ""))
        if skill_id not in selected:
            raise ProblemError(422, "Unknown skill", f"Skill {skill_id!r} is not in this roadmap.")
        failed_ids.add(skill_id)
        if payload.get("started"):
            state["started"] = skill_id
    elif event_type == "budget_change":
        weekly_hours = float(payload.get("weekly_hours", weekly_hours))
        if weekly_hours <= 0:
            raise ProblemError(422, "Invalid budget", "weekly_hours must be positive.")
    elif event_type == "deadline_change":
        value = payload.get("deadline_weeks")
        deadline_weeks = float(value) if value is not None else None
        if deadline_weeks is not None and deadline_weeks <= 0:
            raise ProblemError(422, "Invalid deadline", "deadline_weeks must be positive.")
    elif event_type == "role_change":
        new_role_id = str(payload.get("role_id", ""))
        new_role = session.get(Role, new_role_id)
        if new_role is None:
            raise ProblemError(404, "Role not found", f"No role {new_role_id!r}.")
        role = new_role
        roadmap.role_id = role.id
        selected = role_skill_ids(role)
        order = [skill_id for skill_id in order if skill_id in selected]

    # A transient view keeps previews pure: the real learner row is only
    # mutated when the event is committed.
    view_masteries = dict(learner.masteries or {})
    if event_type == "skill_completed":
        view_masteries[str(payload.get("skill_id"))] = 1.0
    learner_view = Learner(
        id=learner.id,
        name=learner.name,
        weekly_hours_budget=learner.weekly_hours_budget,
        deadline_weeks=learner.deadline_weeks,
        cost_budget=learner.cost_budget,
        masteries=view_masteries,
        profile=dict(learner.profile or {}),
    )

    instance = compile_instance(learner_view, role, skills, selected, approved_edges(session))
    index = {skill_id: position for position, skill_id in enumerate(selected)}
    order_indices = [index[skill_id] for skill_id in order if skill_id in index]
    completed_indices = {index[skill_id] for skill_id in completed_ids if skill_id in index}
    failed_indices = {index[skill_id] for skill_id in failed_ids if skill_id in index}
    started_id = state.get("started")
    started_index = index.get(started_id) if started_id in index else None
    outcome = compare_replans(
        instance,
        order_indices,
        completed_indices,
        failed_indices,
        started=started_index,
        threshold=REGRET_THRESHOLD,
    )
    triggered = outcome.trigger and outcome.relative_regret > REGRET_THRESHOLD
    chosen_indices = (
        outcome.full_order
        if triggered
        else [position for position in order_indices if position not in completed_indices]
    )

    residual, sources = residual_instance(instance, completed_indices, failed_indices)
    residual_order = [sources.index(position) for position in chosen_indices]
    if residual.n == 0:
        residual_solution = solve(residual, "auto")
    else:
        residual_solution = solution_from_order(residual, residual_order)
    residual_skill_ids = [selected[position] for position in sources]
    remaining_ids = [residual_skill_ids[index] for index in residual_solution.order]
    tasks, schedule = _tasks(
        session,
        learner_view,
        residual,
        residual_skill_ids,
        residual_solution,
        weekly_hours,
        {skill_id: skill.name for skill_id, skill in skills.items()},
    )
    objective = _objective(
        learner_view,
        role,
        residual,
        residual_skill_ids,
        residual_solution,
        weekly_hours,
        deadline_weeks,
    )
    new_state = {
        "completed": sorted(completed_ids),
        "failed": sorted(failed_ids),
        "started": state.get("started"),
        "weekly_hours": weekly_hours,
        "deadline_weeks": deadline_weeks,
    }
    diff = _diff(order, remaining_ids)
    strategy = "full_replan" if triggered else "keep_current"
    history_entry = {
        "event": event_type,
        "payload": payload,
        "version": roadmap.version + 1,
        "regret": round(outcome.regret, 6),
        "relative_regret": round(outcome.relative_regret, 6),
        "tau": round(outcome.tau, 6),
        "strategy": strategy,
        "created_at": datetime.now(UTC).isoformat(),
    }
    new_history = [*(roadmap.replan_history or []), history_entry]
    new_solver = residual_solution.solver.model_dump(mode="json")
    new_edges = [
        [residual_skill_ids[first], residual_skill_ids[second]] for first, second in residual.edges
    ]

    if not request.preview:
        if event_type == "skill_completed":
            learner.masteries = {**(learner.masteries or {}), str(payload.get("skill_id")): 1.0}
        roadmap.version += 1
        roadmap.selected_skills = remaining_ids
        roadmap.order = remaining_ids
        roadmap.tasks = [task.model_dump(mode="json") for task in tasks]
        roadmap.objective = objective.model_dump(mode="json")
        roadmap.edges = new_edges
        roadmap.solver = new_solver
        roadmap.state = new_state
        roadmap.replan_history = new_history
        session.add(
            PlanEventRecord(
                roadmap_id=roadmap.id,
                version=roadmap.version,
                type=event_type,
                payload=payload,
                resulting_version=roadmap.version,
            )
        )
        session.commit()
        session.refresh(roadmap)

    response = _response(
        roadmap_id=roadmap.id,
        learner_id=roadmap.learner_id,
        role_id=role.id,
        role_title=role.title,
        version=roadmap.version,
        selected=remaining_ids,
        objective=objective,
        order=remaining_ids,
        schedule=schedule,
        tasks=tasks,
        edges=new_edges,
        solver=new_solver,
        state=new_state,
        history=new_history,
        created_at=roadmap.created_at,
        updated_at=datetime.now(UTC) if not request.preview else roadmap.updated_at,
    )
    if request.preview:
        response = response.model_copy(update={"version": roadmap.version + 1})
    return PlanEventResponse(
        roadmap=response,
        diff=diff,
        regret=round(outcome.regret, 6),
        relative_regret=round(outcome.relative_regret, 6),
        tau=round(outcome.tau, 6),
        strategy=strategy,
        triggered=triggered,
    )
