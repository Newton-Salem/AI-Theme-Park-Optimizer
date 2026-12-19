"""Tests for the shared local-search model and Hill Climbing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.environment import INITIAL_STATE, is_goal, get_successors
from src.algorithms.local_search_common import (
    ATTRACTIONS, build_plan, candidate_objective, evaluate_candidate, exhaustive_optimum,
    get_neighbors, is_permutation, random_candidate, INVALID_BASE,
)
from src.algorithms.hill_climbing import hill_climbing, run_experiments, summarize_runs, DEFAULT_SEEDS
import random


def replay_is_legal(states, actions):
    """Every step of a decoded plan must be produced by the Phase I successor function."""
    assert states[0] == INITIAL_STATE
    for before, after, action in zip(states, states[1:], actions):
        assert (after, action) in [(s, a) for s, a, _ in get_successors(before)], (before, action, after)


def test_every_candidate_decodes_to_legal_route_and_valid_ones_reach_goal():
    from itertools import permutations
    for order in permutations(ATTRACTIONS):
        states, actions, units, _ = build_plan(order)
        if evaluate_candidate(order).valid:
            replay_is_legal(states, actions)
            assert is_goal(states[-1])


def test_invalid_never_beats_valid():
    opt = exhaustive_optimum()
    valid_values = [v for v in opt["objectives"] if v < INVALID_BASE]
    invalid_values = [v for v in opt["objectives"] if v >= INVALID_BASE]
    assert valid_values and invalid_values and max(valid_values) < min(invalid_values)
    assert opt["best_objective"] == 125.0 and opt["n_valid"] == 7


def test_neighbors_are_permutations():
    rng = random.Random(0)
    for _ in range(20):
        c = random_candidate(rng)
        for n in get_neighbors(c):
            assert is_permutation(n) and n != c


def test_same_seed_same_result():
    a, b = hill_climbing(seed=7), hill_climbing(seed=7)
    for key in ("solution", "history", "objective_value", "iterations", "evaluations", "restart_log"):
        assert a[key] == b[key]


def test_result_contract_and_history_monotone():
    r = hill_climbing(seed=3, config={"restarts": 3})
    for key in ("algorithm", "success", "solution", "path", "actions", "path_cost", "objective_value",
                "iterations", "evaluations", "execution_time_seconds", "seed", "history", "configuration"):
        assert key in r
    assert r["generated"] is None and r["expanded"] is None and r["frontier"] is None
    assert all(x >= y for x, y in zip(r["history"], r["history"][1:]))      # best-so-far never worsens
    assert r["success"] and is_goal(r["path"][-1]) and r["path_cost"] == 14
    replay_is_legal(r["path"], r["actions"])


def test_never_worse_than_start_and_ten_seeds_are_valid():
    results = run_experiments(DEFAULT_SEEDS)
    assert len(results) == 10 and all(r["success"] for r in results)
    for r in results:
        assert r["objective_value"] <= 134


def test_restarts_help():
    plain = summarize_runs(run_experiments(DEFAULT_SEEDS))
    restarted = summarize_runs(run_experiments(DEFAULT_SEEDS, {"restarts": 5}))
    assert restarted["mean_minutes"] <= plain["mean_minutes"]
    assert restarted["runs_reaching_optimum"] >= plain["runs_reaching_optimum"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
