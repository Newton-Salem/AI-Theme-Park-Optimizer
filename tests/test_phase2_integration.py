"""Integration tests for Phase II (Person 5): output format, validity, reproducibility."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src import phase2_runner as p2
from src.environment.environment import INITIAL_STATE, is_goal
from src.utils.validation import (
    HEURISTIC_KEYS, LOCAL_KEYS, validate_heuristic_result,
    validate_local_run, validate_phase2_results,
)
from src.visualization.integration import validate_path


@pytest.fixture(scope="module")
def heuristic_results():
    return p2.run_heuristic_experiments()


@pytest.fixture(scope="module")
def local_runs():
    return p2.run_local_search_experiments(range(1, 11))


def test_heuristic_results_follow_official_format(heuristic_results):
    for algo, per_h in heuristic_results.items():
        assert set(per_h) == {"H1", "H2"}
        for h, r in per_h.items():
            assert all(k in r for k in HEURISTIC_KEYS)
            assert r["algorithm"] == algo and r["heuristic"] == h
            assert r["status"] == "SUCCESS"
            validate_heuristic_result(r)


def test_heuristic_paths_are_legal_and_reach_goal(heuristic_results):
    for per_h in heuristic_results.values():
        for r in per_h.values():
            ok, _, cost = validate_path(r["path"])
            assert ok and cost == r["path_cost"] == 14
            assert r["path"][0] == INITIAL_STATE and is_goal(r["path"][-1])


def test_astar_expands_no_more_with_h2_than_h1(heuristic_results):
    a = heuristic_results["A*"]
    assert a["H2"]["nodes_expanded"] <= a["H1"]["nodes_expanded"]
    assert a["H1"]["path_cost"] == a["H2"]["path_cost"]   # both optimal


def test_local_runs_follow_official_format(local_runs):
    assert set(local_runs) == set(p2.LOCAL_SEARCH_NAMES)
    for runs in local_runs.values():
        assert len(runs) >= 10
        assert len({r["seed"] for r in runs}) == len(runs)       # distinct seeds
        for r in runs:
            assert all(k in r for k in LOCAL_KEYS)
            validate_local_run(r)


def test_convergence_history_is_best_so_far(local_runs):
    for runs in local_runs.values():
        for r in runs:
            h = r["convergence_history"]
            assert all(b <= a for a, b in zip(h, h[1:]))
            assert h[-1] == r["best_cost_minutes"]


def test_local_search_never_beats_known_optimum(local_runs):
    from src.algorithms.local_search_common import exhaustive_optimum
    optimum = exhaustive_optimum()["best_objective"]
    for runs in local_runs.values():
        for r in runs:
            assert r["best_cost_minutes"] >= optimum


def test_same_seed_is_reproducible():
    for name in p2.LOCAL_SEARCH_NAMES:
        a, b = p2.run_local_search(name, 7), p2.run_local_search(name, 7)
        assert a["best_cost_minutes"] == b["best_cost_minutes"]
        assert a["convergence_history"] == b["convergence_history"]
        assert a["visit_order"] == b["visit_order"]


def test_duplicate_seeds_are_rejected():
    with pytest.raises(ValueError):
        p2.run_local_search_experiments([1, 1, 2])


def test_summary_best_mean_worst_are_ordered(local_runs):
    for runs in local_runs.values():
        s = p2.summarize_local_runs(runs)
        assert s["best_cost_minutes"] <= s["mean_cost_minutes"] <= s["worst_cost_minutes"]
        assert s["successful_runs"] + s["failed_runs"] == s["n_runs"]


def test_failed_runs_are_counted_not_hidden(local_runs):
    runs = [dict(r) for r in local_runs["HILL CLIMBING"]]
    runs[0].update(status="NO_SOLUTION", best_cost=None, best_cost_minutes=None, best_solution=[])
    s = p2.summarize_local_runs(runs)
    assert s["failed_runs"] == 1 and s["n_runs"] == 10 and s["success_rate"] == 0.9


def test_bad_results_are_rejected(heuristic_results, local_runs):
    broken = dict(heuristic_results["A*"]["H1"]); broken["path_cost"] = 99
    with pytest.raises(ValueError):
        validate_heuristic_result(broken)
    bad = dict(local_runs["SIMULATED ANNEALING"][0]); bad["convergence_history"] = [100.0, 120.0]
    with pytest.raises(ValueError):
        validate_local_run(bad)


def test_full_validation_and_comparison_table(heuristic_results, local_runs):
    validate_phase2_results(heuristic_results, local_runs)
    summaries = {n: p2.summarize_local_runs(r) for n, r in local_runs.items()}
    from src.algorithms.bfs import bfs
    from src.algorithms.dfs import dfs
    from src.algorithms.ucs import ucs
    from src.algorithms.ids import ids
    phase1 = {"BFS": bfs(), "DFS": dfs(), "UCS": ucs(), "IDS": ids()}
    rows = p2.build_comparison_rows(phase1, heuristic_results, local_runs, summaries)
    assert len(rows) == 11                       # 4 + 2*2 + 3 configurations = nine algorithms
    assert {r["algorithm"] for r in rows} == {
        "BFS", "DFS", "UCS", "IDS", "GREEDY", "A*",
        "HILL CLIMBING", "SIMULATED ANNEALING", "GENETIC ALGORITHM"}


def test_process_phase_ii_pipeline_accepts_our_output(heuristic_results, local_runs, tmp_path, monkeypatch):
    import matplotlib; matplotlib.use("Agg")
    monkeypatch.chdir(tmp_path)
    from src.visualization.integration import process_phase_ii_results
    out = process_phase_ii_results(heuristic_results, local_runs, show=False, draw_map=False)
    assert set(out["local_summaries"]) == set(p2.LOCAL_SEARCH_NAMES)


def test_explored_matches_expanded_and_originals_untouched(heuristic_results):
    import src.algorithms.greedy as g, src.algorithms.astar as a
    from src.environment.environment import get_successors
    assert g.get_successors is get_successors and a.get_successors is get_successors   # patch was restored
    for per_h in heuristic_results.values():
        for r in per_h.values():
            assert len(r["explored"]) == r["nodes_expanded"]


def test_minimax_bonus_runs():
    rows = p2.run_minimax_bonus(max_closures=1)
    assert [r["game_value_units"] for r in rows] == [-14, -15]
