from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from sga_core import Instance, solve_dp
from sga_synth.__main__ import main
from sga_synth.dataset import DatasetConfig, generate_dataset


def test_dataset_answers_match_dp(tmp_path: Path) -> None:
    config = DatasetConfig(
        out_dir=tmp_path,
        count=80,
        n_min=8,
        n_max=30,
        seed=5,
        small_fraction=0.5,
        max_ground_truth=100,
    )
    manifest = generate_dataset(config)
    assert manifest["total"] == 80
    assert manifest["unique_ids"] == 80

    instances = [
        Instance.model_validate_json(line)
        for line in (tmp_path / "instances.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    by_id = {str(instance.meta["sha256_id"]): instance for instance in instances}
    answers = pd.read_parquet(tmp_path / "answers.parquet")
    assert len(answers) == manifest["ground_truth_rows"] > 0
    for _, row in answers.head(10).iterrows():
        instance = by_id[str(row["sha256_id"])]
        solution = solve_dp(instance)
        assert pytest.approx(float(row["Z"]), abs=1e-9) == solution.Z


@pytest.mark.slow
def test_ten_thousand_instances_generate_with_unique_ids(tmp_path: Path) -> None:
    manifest = generate_dataset(
        DatasetConfig(
            out_dir=tmp_path,
            count=10_000,
            n_min=19,
            n_max=60,
            seed=9,
            small_fraction=0.02,
            max_ground_truth=500,
        )
    )
    assert manifest["total"] == 10_000
    assert manifest["unique_ids"] == 10_000
    assert manifest["ground_truth_rows"] > 0


def test_cli_single_instance(capsys) -> None:  # type: ignore[no-untyped-def]
    assert main(["--family", "chains", "--n", "16", "--rho-wp", "-0.8", "--seed", "7"]) == 0
    captured = capsys.readouterr()
    instance = Instance.model_validate_json(captured.out)
    assert instance.n == 16
    assert instance.meta["family"] == "chains"


def test_cli_dataset(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert main(["dataset", "--out", str(tmp_path), "--count", "12", "--n-max", "20"]) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert manifest["total"] == 12
    assert (tmp_path / "instances.jsonl").exists()
    assert (tmp_path / "answers.parquet").exists()
