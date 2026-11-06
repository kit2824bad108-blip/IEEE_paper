from __future__ import annotations

import numpy as np
from sga_core import Instance
from sga_rl import SkillOrderEnv


def _instance() -> Instance:
    return Instance(
        n=4,
        p=[2.0, 3.0, 1.0, 4.0],
        w=[4.0, 1.0, 5.0, 2.0],
        edges=[(0, 2), (1, 3)],
        meta={"sha256_id": "test"},
    )


class _FirstAvailable:
    def predict(self, observation, deterministic=True, action_masks=None):  # type: ignore[no-untyped-def]
        mask = np.asarray(action_masks, dtype=bool)
        return int(np.flatnonzero(mask)[0]), None


class _Invalid:
    def predict(self, observation, deterministic=True, action_masks=None):  # type: ignore[no-untyped-def]
        return 3, None


def test_reset_masks_only_prerequisites() -> None:
    env = SkillOrderEnv([_instance()])
    observation, info = env.reset(seed=1)
    assert observation.shape == env.observation_space.shape
    assert info["instance_id"] == "test"
    assert env.action_masks().tolist() == [True, True, False, False]


def test_valid_step_advances_and_unlocks() -> None:
    env = SkillOrderEnv([_instance()])
    env.reset(seed=2)
    _, reward, terminated, _, _ = env.step(0)
    assert reward < 0
    assert not terminated
    assert env.action_masks()[2]
    assert env.scheduled[0]


def test_invalid_action_terminates_with_penalty() -> None:
    env = SkillOrderEnv([_instance()])
    env.reset(seed=3)
    _, reward, terminated, _, info = env.step(2)
    assert terminated
    assert reward == -1.0
    assert info["invalid_action"] is True
    assert env.valid is False


def test_rollout_completes_in_topological_order() -> None:
    env = SkillOrderEnv([_instance()])
    order, valid, z = env.rollout(_instance(), _FirstAvailable())
    assert valid
    assert sorted(order) == [0, 1, 2, 3]
    assert order.index(0) < order.index(2)
    assert order.index(1) < order.index(3)
    assert z > 0


def test_rollout_flags_invalid_policy() -> None:
    env = SkillOrderEnv([_instance()])
    order, valid, _ = env.rollout(_instance(), _Invalid())
    assert not valid
    assert len(order) < 4
