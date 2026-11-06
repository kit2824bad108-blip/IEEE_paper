"""Shared figure styling. All figures are written at 300 DPI."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

ACCENT = "#2f8874"
WARM = "#c97b4a"
INK = "#0b1c2c"
MUTED = "#7c8b88"
PALETTE = [ACCENT, WARM, "#4c78a8", "#8f6bb3", "#b58b2a"]


def style_axes(ax) -> None:  # type: ignore[no-untyped-def]
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#d5ddda")
    ax.spines["bottom"].set_color("#d5ddda")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.grid(True, color="#e6ecea", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.title.set_color(INK)


def save(fig, path: Path) -> None:  # type: ignore[no-untyped-def]
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
