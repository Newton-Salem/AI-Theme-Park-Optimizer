"""
Validation of Phase II results (Person 5 - Sama).

Checks every result against the OFFICIAL output format and against the
environment rules, so a broken algorithm output is caught before it reaches the
plots, tables or the report. Raises ValueError with a precise message.
"""
from __future__ import annotations

from src.environment.environment import INITIAL_STATE, TIME_LIMIT_UNITS, is_goal
from src.visualization.integration import validate_path

HEURISTIC_KEYS = (
    "algorithm", "heuristic", "status", "path", "actions", "path_cost",
    "nodes_generated", "nodes_expanded", "max_frontier_size",
    "execution_time", "explored",
)
LOCAL_KEYS = (
    "algorithm", "seed", "status", "best_solution", "best_cost",
    "convergence_history", "iterations", "execution_time",
)


def _fail(label, message):
    raise ValueError(f"{label}: {message}")


def validate_heuristic_result(result):
    label = f"{result.get('algorithm')}/{result.get('heuristic')}"
    missing = [k for k in HEURISTIC_KEYS if k not in result]
    if missing:
        _fail(label, f"missing official keys {missing}")
    if result["status"] not in ("SUCCESS", "NO_SOLUTION"):
        _fail(label, f"status must be SUCCESS or NO_SOLUTION, got {result['status']}")
    if result["status"] == "NO_SOLUTION":
        return
    path = result["path"]
    ok, message, cost = validate_path(path)
    if not ok:
        _fail(label, message)
    if tuple(path[0]) != INITIAL_STATE:
        _fail(label, "path does not start at the initial state")
    if not is_goal(tuple(path[-1])):
        _fail(label, "last state is not the goal")
    if path[-1][2] > TIME_LIMIT_UNITS:
        _fail(label, "time budget exceeded")
    if len(result["actions"]) != len(path) - 1:
        _fail(label, "actions and path lengths do not match")
    if cost != result["path_cost"]:
        _fail(label, f"path_cost {result['path_cost']} != recomputed cost {cost}")
    if result["nodes_expanded"] > result["nodes_generated"]:
        _fail(label, "nodes_expanded cannot exceed nodes_generated")
    if not result["explored"]:
        _fail(label, "explored list is empty (needed for the explored-state figure)")
    if len(result["explored"]) != result["nodes_expanded"]:
        _fail(label, "explored must contain exactly the expanded states")


def validate_local_run(run):
    label = f"{run.get('algorithm')}/seed {run.get('seed')}"
    missing = [k for k in LOCAL_KEYS if k not in run]
    if missing:
        _fail(label, f"missing official keys {missing}")
    if run["status"] not in ("SUCCESS", "NO_SOLUTION"):
        _fail(label, f"bad status {run['status']}")
    history = run["convergence_history"]
    if not history:
        _fail(label, "empty convergence_history")
    if any(b > a for a, b in zip(history, history[1:])):
        _fail(label, "convergence_history must be best-so-far (never increase)")
    if run["status"] != "SUCCESS":
        return
    ok, message, units = validate_path(run["best_solution"])
    if not ok:
        _fail(label, message)
    if not is_goal(tuple(run["best_solution"][-1])):
        _fail(label, "best_solution does not end in the goal state")
    if run["best_cost"] != units:
        _fail(label, f"best_cost {run['best_cost']} (units) != recomputed {units}")
    if history[-1] != run["best_cost_minutes"]:
        _fail(label, "last convergence value must equal best_cost_minutes")


def validate_phase2_results(heuristic_results, local_runs, minimum_runs=10):
    """Validate everything; also checks distinct seeds and reproducibility."""
    for per_heuristic in heuristic_results.values():
        for result in per_heuristic.values():
            validate_heuristic_result(result)

    for name, runs in local_runs.items():
        if len(runs) < minimum_runs:
            _fail(name, f"needs at least {minimum_runs} runs, got {len(runs)}")
        seeds = [r["seed"] for r in runs]
        if len(set(seeds)) != len(seeds):
            _fail(name, "duplicate seeds")
        for run in runs:
            validate_local_run(run)

    # Reproducibility: the same seed must give the same answer.
    from src.phase2_runner import run_local_search
    for name, runs in local_runs.items():
        first = runs[0]
        again = run_local_search(name, first["seed"], first["configuration"])
        if (again["best_cost_minutes"] != first["best_cost_minutes"]
                or again["convergence_history"] != first["convergence_history"]):
            _fail(name, f"seed {first['seed']} is not reproducible")
