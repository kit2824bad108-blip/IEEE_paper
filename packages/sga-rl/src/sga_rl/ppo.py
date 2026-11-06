"""Masked PPO baseline used by experiment E3.

Training is deliberately small and CPU-only so the demo run finishes on a
laptop.  The point of the baseline is not to win; it is to measure how much
data a model-free policy needs to approach the dispatching heuristic.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import torch
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from sga_core import Instance
from stable_baselines3.common.utils import set_random_seed

from .env import SkillOrderEnv


@dataclass(frozen=True)
class TrainedPolicy:
    model: MaskablePPO
    episodes: int
    timesteps: int
    train_seconds: float


def train_ppo(
    instances: list[Instance],
    *,
    episodes: int,
    seed: int,
    max_steps: int | None = None,
) -> TrainedPolicy:
    """Train masked PPO for roughly ``episodes`` complete rollouts."""
    torch.set_num_threads(1)
    set_random_seed(seed)
    env = ActionMasker(
        SkillOrderEnv(instances, max_steps=max_steps), lambda inner: inner.action_masks()
    )
    timesteps = max(64, int(episodes) * int(instances[0].n))
    n_steps = min(128, max(16, timesteps // 4))
    model = MaskablePPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=n_steps,
        batch_size=min(32, n_steps),
        n_epochs=5,
        gamma=0.99,
        gae_lambda=0.95,
        ent_coef=0.01,
        policy_kwargs={"net_arch": [64, 64]},
        seed=seed,
        device="cpu",
        verbose=0,
    )
    started = time.perf_counter()
    model.learn(total_timesteps=timesteps, progress_bar=False)
    elapsed = time.perf_counter() - started
    return TrainedPolicy(model=model, episodes=episodes, timesteps=timesteps, train_seconds=elapsed)


def evaluate_ppo(
    trained: TrainedPolicy, instances: list[Instance]
) -> list[dict[str, float | bool]]:
    """Evaluate on explicit held-out instances."""
    env = SkillOrderEnv(instances, max_steps=instances[0].n)
    results: list[dict[str, float | bool]] = []
    for instance in instances:
        order, valid, z = env.rollout(instance, trained.model)
        results.append(
            {
                "valid": valid,
                "Z": z,
                "completed": len(order),
                "n": instance.n,
            }
        )
    return results


def mean_gap(values: list[float]) -> float:
    return float(np.mean(values)) if values else float("nan")
