"""Smoke test: the experiment harness runs and writes a valid CSV."""
import csv

from warehouse import experiments as run_experiments


def test_sweep_writes_valid_csv(mp, tmp_path):
    out = tmp_path / "metrics.csv"
    rows = run_experiments.run_sweep(
        maps=[mp("small")], fleets=[6], seeds=1, algorithm="bfs",
        max_steps=100, out_path=str(out), planners=("ours",),
    )
    assert len(rows) == 1
    assert out.exists()

    data = list(csv.DictReader(open(out)))
    assert len(data) == 1
    for col in ["planner", "map", "robots", "seed", "mean_wait",
                "deadlocks", "completed"]:
        assert col in data[0], f"missing column {col}"


def test_sweep_both_planners(mp, tmp_path):
    out = tmp_path / "both.csv"
    rows = run_experiments.run_sweep(
        maps=[mp("small")], fleets=[6], seeds=1, algorithm="bfs",
        max_steps=100, out_path=str(out), planners=("ours", "pibt"),
    )
    planners = {r["planner"] for r in rows}
    assert planners == {"ours", "pibt"}
