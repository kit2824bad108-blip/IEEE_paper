"""E4: (a) order-sensitive objective, (b) validated edge extraction.

E4b uses a clearly labelled offline surrogate: a small verified edge set with
injected direction errors, unknown terms, schema failures and redundant
shortcuts.  No model is called, so the arithmetic is reproducible.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
from matplotlib import pyplot as plt
from sga_core import old_objective_invariance_check
from sga_llm.prereq import validate_edge_proposals
from sga_llm.schemas import PrereqEdgeProposal, TaxonomySkill
from sga_synth import GenerationConfig, generate

from eval.figures import ACCENT, PALETTE, WARM, save, style_axes
from eval.runner import ExperimentResult

SKILLS = [
    "python",
    "sql",
    "statistics",
    "pandas",
    "machine-learning",
    "deep-learning",
    "deployment",
    "monitoring",
]

TAXONOMY = [
    TaxonomySkill(skill_id=skill_id, name=skill_id.replace("-", " ").title())
    for skill_id in SKILLS
]

TRUE_EDGES: set[tuple[str, str]] = {
    ("python", "sql"),
    ("sql", "statistics"),
    ("statistics", "machine-learning"),
    ("machine-learning", "deep-learning"),
    ("python", "pandas"),
    ("pandas", "machine-learning"),
    ("machine-learning", "deployment"),
    ("deployment", "monitoring"),
}


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    rows: list[dict[str, Any]] = []
    rows.extend(_invariance_rows(config, seed))
    rows.extend(_edge_rows(config, seed))

    invariance = [row for row in rows if row["part"] == "E4a"]
    edges = [row for row in rows if row["part"] == "E4b"]
    summary = {
        "E4a": {
            "instances": len(invariance),
            "orders": int(config.get("orders", 200)),
            "published_variance_max": float(
                max(row["published_variance"] for row in invariance)
            ),
            "published_varying_instances": int(
                sum(1 for row in invariance if row["published_variance"] > 1e-12)
            ),
            "new_varying_instances": int(
                sum(1 for row in invariance if row["new_range"] > 1e-9)
            ),
            "max_new_range": float(max(row["new_range"] for row in invariance)),
            "mean_new_variance": float(
                np.mean([row["new_variance"] for row in invariance])
            ),
        },
        "E4b": {
            "cases": len(edges),
            "raw_precision": float(np.mean([row["precision_raw"] for row in edges])),
            "validated_precision": float(
                np.mean([row["precision_validated"] for row in edges])
            ),
            "raw_recall": float(np.mean([row["recall_raw"] for row in edges])),
            "validated_recall": float(
                np.mean([row["recall_validated"] for row in edges])
            ),
            "raw_cycle_rate": float(np.mean([row["raw_has_cycle"] for row in edges])),
            "validated_cycle_rate": float(
                np.mean([row["validated_has_cycle"] for row in edges])
            ),
            "schema_error_rate": float(
                np.mean(
                    [
                        row["schema_errors"] / max(row["raw_proposals"], 1)
                        for row in edges
                    ]
                )
            ),
            "review_load": float(np.mean([row["review_count"] for row in edges])),
            "surrogate": "offline injected-edge benchmark, no LLM call",
        },
    }
    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _invariance_rows(config: dict[str, Any], seed: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    families = list(config.get("families", ["homogeneous"]))
    n_values = list(config.get("n_values", [8, 10, 12, 14]))
    count = int(config.get("instances", 20))
    orders = int(config.get("orders", 1000))
    for index in range(count):
        instance = generate(
            GenerationConfig(
                family=families[index % len(families)],
                n=int(n_values[index % len(n_values)]),
                rho=float(config.get("rho", 0.25)),
                rho_wp=0.0,
                seed=seed * 100_000 + index,
            )
        )
        report = old_objective_invariance_check(instance, k_orders=orders, seed=seed + index)
        rows.append(
            {
                "part": "E4a",
                "instance_id": instance.meta["sha256_id"],
                "family": instance.meta.get("family", ""),
                "n": instance.n,
                "published_value": report.old_value,
                "published_variance": report.old_variance,
                "new_range": report.max_new - report.min_new,
                "new_variance": report.new_variance,
                "orders": report.k_orders,
            }
        )
    return rows


def _edge_case(case: int, seed: int) -> tuple[list[dict[str, Any]], int]:
    rng = random.Random(seed * 1000 + case)
    proposals: list[dict[str, Any]] = [
        {"prereq": prereq, "successor": successor, "confidence": 0.9, "rationale": "verified"}
        for prereq, successor in sorted(TRUE_EDGES)
    ]
    # A true-by-transitivity shortcut is still redundant; validation should prune it.
    proposals.append(
        {
            "prereq": "python",
            "successor": "machine-learning",
            "confidence": 0.88,
            "rationale": "shortcut",
        }
    )

    error_count = max(1, int(round(0.10 * len(proposals))))
    schema_errors = 0
    for _ in range(error_count):
        kind = rng.choice(["direction", "unknown", "malformed"])
        index = rng.randrange(len(proposals))
        if kind == "direction":
            item = proposals[index]
            proposals.append(
                {
                    "prereq": item["successor"],
                    "successor": item["prereq"],
                    "confidence": 0.8,
                    "rationale": "contradictory direction",
                }
            )
        elif kind == "unknown":
            proposals[index]["successor"] = "Quantum Basket Weaving"
            proposals[index]["confidence"] = 0.85
        else:
            proposals[index].pop("successor", None)
            schema_errors += 1

    for _ in range(max(1, int(round(0.12 * len(proposals))))):
        prereq, successor = sorted(TRUE_EDGES)[rng.randrange(len(TRUE_EDGES))]
        proposals.append(
            {
                "prereq": successor,
                "successor": prereq,
                "confidence": 0.6,
                "rationale": "low-confidence reverse candidate",
            }
        )
    return proposals, schema_errors


def _edge_rows(config: dict[str, Any], seed: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    cases = int(config.get("edge_cases", 20))
    threshold = float(config.get("edge_threshold", 0.7))

    for case in range(cases):
        raw, schema_errors = _edge_case(case, seed)
        valid: list[PrereqEdgeProposal] = []
        for item in raw:
            try:
                valid.append(PrereqEdgeProposal.model_validate(item))
            except ValueError:
                continue

        raw_graph = nx.DiGraph()
        raw_graph.add_nodes_from(SKILLS)
        raw_accepted: set[tuple[str, str]] = set()
        for proposal in valid:
            if proposal.confidence >= threshold and proposal.prereq in SKILLS and proposal.successor in SKILLS:
                raw_graph.add_edge(proposal.prereq, proposal.successor)
                raw_accepted.add((proposal.prereq, proposal.successor))
        raw_truth = raw_accepted & TRUE_EDGES
        raw_precision = len(raw_truth) / max(len(raw_accepted), 1)
        raw_recall = len(raw_truth) / len(TRUE_EDGES)

        outcome = validate_edge_proposals(
            valid, TAXONOMY, [], confidence_threshold=threshold
        )
        validated = {(edge.prereq, edge.successor) for edge in outcome.approved}
        validated_graph = nx.DiGraph()
        validated_graph.add_nodes_from(SKILLS)
        validated_graph.add_edges_from(validated)
        validated_truth = validated & TRUE_EDGES
        validated_precision = len(validated_truth) / max(len(validated), 1)
        validated_recall = len(validated_truth) / len(TRUE_EDGES)

        rows.append(
            {
                "part": "E4b",
                "case": case,
                "raw_proposals": len(raw),
                "schema_errors": schema_errors,
                "raw_accepted": len(raw_accepted),
                "raw_true_positives": len(raw_truth),
                "precision_raw": raw_precision,
                "recall_raw": raw_recall,
                "raw_has_cycle": not nx.is_directed_acyclic_graph(raw_graph),
                "approved": len(validated),
                "approved_true_positives": len(validated_truth),
                "precision_validated": validated_precision,
                "recall_validated": validated_recall,
                "validated_has_cycle": not nx.is_directed_acyclic_graph(validated_graph),
                "review_count": len(outcome.review),
                "rejected_count": len(outcome.rejected),
                "cycle_rejections": sum(
                    1 for item in outcome.rejected if item.reason.startswith("cycle")
                ),
                "transitive_rejections": sum(
                    1 for item in outcome.rejected if item.reason == "transitive_redundant"
                ),
            }
        )
    return rows


def _draw_invariance(ax, rows: list[dict[str, Any]]) -> None:  # type: ignore[no-untyped-def]
    invariance = [row for row in rows if row["part"] == "E4a"]
    values = [max(row["new_range"], 1e-9) for row in invariance]
    ax.hist(values, bins=10, color=ACCENT, alpha=0.78, edgecolor="white")
    ax.set_xscale("log")
    ax.set_xlabel("Spread of Z across orders (log scale)")
    ax.set_ylabel("Instances")
    ax.set_title("E4a · published objective is constant (variance 0)")
    style_axes(ax)


def _draw_edges(ax, rows: list[dict[str, Any]]) -> None:  # type: ignore[no-untyped-def]
    edges = [row for row in rows if row["part"] == "E4b"]
    labels = ["precision", "recall", "cycle rate"]
    raw_values = [
        float(np.mean([row["precision_raw"] for row in edges])),
        float(np.mean([row["recall_raw"] for row in edges])),
        float(np.mean([row["raw_has_cycle"] for row in edges])),
    ]
    validated_values = [
        float(np.mean([row["precision_validated"] for row in edges])),
        float(np.mean([row["recall_validated"] for row in edges])),
        float(np.mean([row["validated_has_cycle"] for row in edges])),
    ]
    positions = np.arange(len(labels))
    width = 0.36
    ax.bar(
        positions - width / 2,
        raw_values,
        width,
        label="LLM output as-is",
        color=WARM,
        alpha=0.85,
    )
    ax.bar(
        positions + width / 2,
        validated_values,
        width,
        label="deterministic validation",
        color=PALETTE[2],
        alpha=0.85,
    )
    ax.set_xticks(positions, labels)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Rate")
    ax.set_title("E4b · validated edge pipeline (offline surrogate)")
    ax.legend(frameon=False, fontsize=8)
    style_axes(ax)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.0, 4.2))
    _draw_invariance(left, rows)
    _draw_edges(right, rows)
    save(fig, path)

    for part, drawer in (("a", _draw_invariance), ("b", _draw_edges)):
        standalone, ax = plt.subplots(figsize=(5.6, 4.0))
        drawer(ax, rows)
        save(standalone, path.with_name(f"figure_e4{part}.pdf"))
