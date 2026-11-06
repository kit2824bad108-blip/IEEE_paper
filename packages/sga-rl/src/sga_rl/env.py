"""A small Gymnasium environment for the precedence-constrained ordering task.

The agent picks one available skill at a time.  The observation exposes the
scheduled mask, which tasks are currently available, and normalised task
features, so an invalid action is always detectable from the state.  An invalid
action ends the episode with a penalty; evaluation reports that rate explicitly.
"""

from __future__ import annotations

import random
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces
from sga_core import Instance, solution_from_order, validate_instance


class SkillOrderEnv(gym.Env[np.ndarray, int]):
    """Seeded instance sampler with a step-wise weighted-completion reward."""

    metadata: dict[str, list[str]] = {"render_modes": []}

    def __init__(self, instances: list[Instance], max_steps: int | None = None) -> None:
        super().__init__()
        if not instances:
            raise ValueError("at least one instance is required")
        for instance in instances:
            validate_instance(instance)
        self.instances = instances
        n = instances[0].n
        if any(instance.n != n for instance in instances):
            raise ValueError("all instances must share the same n")
        self.n = n
        self.max_steps = max_steps or n
        self.action_space = spaces.Discrete(n)
        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(n * 7 + 2,), dtype=np.float32
        )
        self._rng = random.Random(0)
        self.instance = instances[0]
        self._reset_state()

    def _reset_state(self) -> None:
        self.scheduled = np.zeros(self.n, dtype=bool)
        self.order: list[int] = []
        self.elapsed = 0.0
        self.done = False
        self.valid = True
        self.return_z = 0.0

    def _predecessors(self) -> list[set[int]]:
        predecessors: list[set[int]] = [set() for _ in range(self.n)]
        for prereq, successor in self.instance.edges:
            predecessors[successor].add(prereq)
        return predecessors

    def _available(self) -> list[int]:
        return [
            task
            for task in range(self.n)
            if not self.scheduled[task]
            and all(self.scheduled[prereq] for prereq in self._predecessors()[task])
        ]

    def action_masks(self) -> np.ndarray:
        """Boolean mask of currently legal actions, used by MaskablePPO."""
        mask = np.zeros(self.n, dtype=bool)
        mask[self._available()] = True
        return mask

    def _observation(self) -> np.ndarray:
        predecessors = self._predecessors()
        available = set(self._available())
        horizon = max(float(sum(self.instance.p)), 1e-9)
        weight_total = max(float(sum(self.instance.w)), 1e-9)
        cost_total = max(float(sum(self.instance.costs)), 1e-9)
        max_p = max(self.instance.p) or 1.0
        max_w = max(self.instance.w) or 1.0
        features: list[float] = []
        for task in range(self.n):
            remaining = sum(1 for prereq in predecessors[task] if not self.scheduled[prereq])
            features.extend(
                [
                    float(self.scheduled[task]),
                    float(task in available),
                    self.instance.p[task] / max_p,
                    self.instance.w[task] / max_w,
                    self.instance.costs[task] / cost_total,
                    remaining / max(len(predecessors[task]), 1),
                    task / max(self.n - 1, 1),
                ]
            )
        features.extend(
            [
                min(1.0, self.elapsed / horizon),
                float(len(self.order)) / self.n,
            ]
        )
        del weight_total
        return np.asarray(features, dtype=np.float32)

    def _complete(self) -> list[int]:
        """Finish a partial order with successor-aware WSPT, for scoring only."""
        order = list(self.order)
        scheduled = set(order)
        predecessors = self._predecessors()
        while len(order) < self.n:
            candidates = [
                task
                for task in range(self.n)
                if task not in scheduled
                and all(prereq in scheduled for prereq in predecessors[task])
            ]
            if not candidates:
                break
            task = max(
                candidates,
                key=lambda item: (
                    self.instance.w[item] / max(self.instance.p[item], 1e-9),
                    -item,
                ),
            )
            order.append(task)
            scheduled.add(task)
        return order

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        if seed is not None:
            self._rng = random.Random(seed)
        self.instance = self.instances[self._rng.randrange(len(self.instances))]
        self._reset_state()
        return self._observation(), {"instance_id": self.instance.meta.get("sha256_id")}

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        if self.done:
            raise RuntimeError("step called on a finished episode")
        task = int(action)
        scale = max(
            float(sum(self.instance.w)) * float(sum(self.instance.p)),
            1e-9,
        )
        if task < 0 or task >= self.n or self.scheduled[task] or task not in self._available():
            self.done = True
            self.valid = False
            order = self._complete()
            self.return_z = solution_from_order(self.instance, order).Z
            return (
                self._observation(),
                -1.0,
                True,
                False,
                {"invalid_action": True, "z": self.return_z},
            )

        self.scheduled[task] = True
        self.order.append(task)
        self.elapsed += self.instance.p[task]
        reward = -(self.instance.w[task] * self.elapsed) / scale

        terminated = len(self.order) == self.n or len(self.order) >= self.max_steps
        truncated = False
        info: dict[str, Any] = {"invalid_action": False, "z": None}
        if terminated:
            self.done = True
            self.return_z = solution_from_order(self.instance, self.order).Z
            info["z"] = self.return_z
        return self._observation(), float(reward), terminated, truncated, info

    def rollout(self, instance: Instance, policy) -> tuple[list[int], bool, float]:  # type: ignore[no-untyped-def]
        """Roll out a deterministic policy on one explicit instance."""
        self.instance = instance
        self._reset_state()
        observation = self._observation()
        done = False
        while not done:
            action, _ = policy.predict(
                observation,
                deterministic=True,
                action_masks=self.action_masks(),
            )
            observation, _, terminated, truncated, info = self.step(int(action))
            done = terminated or truncated
            if info.get("invalid_action"):
                return self.order, False, self.return_z
        return self.order, True, self.return_z

    def greedy_order(self, policy) -> tuple[list[int], bool]:  # type: ignore[no-untyped-def]
        """Roll out a deterministic policy on a sampled instance."""
        observation, _ = self.reset(seed=self._rng.randrange(2**31 - 1))
        done = False
        while not done:
            action, _ = policy.predict(
                observation,
                deterministic=True,
                action_masks=self.action_masks(),
            )
            observation, _, terminated, truncated, info = self.step(int(action))
            done = terminated or truncated
            if info.get("invalid_action"):
                return self.order, False
        return self.order, True
