"""
Hill Climbing (steepest-ascent / best-improvement) for the Theme Park problem.
Owner: Person 1 (Mohamed).

Uses the shared model in local_search_common.py:
    solution  = permutation of the 5 required attractions
    objective = trip minutes (to MINIMISE, invalid trips heavily penalised)
    neighbours= swap / reverse / relocate

Algorithm
    1. Start from a random permutation (or `initial_solution`).
    2. Evaluate ALL neighbours and pick the best one.
    3. Move only if it is STRICTLY better (plateau moves only if sideways_moves > 0).
    4. Stop at a local optimum (no better neighbour) or after max_iterations.
    5. Optional random restarts: after a local optimum, start again from a new
       random permutation; the best solution over all restarts is returned.

Configuration (all optional)
    restarts        number of EXTRA random restarts            (default 0)
    max_iterations  hard cap on accepted moves, all restarts   (default 1000)
    sideways_moves  allowed plateau moves per restart          (default 0)

Return value follows the team contract (see docs/hill_climbing.md):
    algorithm, success, solution (candidate), path/actions (decoded trip, Phase I format),
    path_cost (units), objective_value (exact minutes), iterations, evaluations,
    generated/expanded/frontier = None (N/A for local search),
    execution_time_seconds, seed, history (best-so-far per iteration, minimise),
    configuration, restart_log.
"""
import csv
import json
import math
import random
import statistics
import time
from pathlib import Path

from src.environment.environment import TIME_UNIT_MINUTES
from src.algorithms.local_search_common import (
    candidate_objective,
    decode_candidate,
    evaluate_candidate,
    get_neighbors,
    random_candidate,
    exhaustive_optimum,
)

DEFAULT_CONFIG = {"restarts": 0, "max_iterations": 1000, "sideways_moves": 0}
DEFAULT_SEEDS = tuple(range(1, 11))          # seeds 1..10 - same list for SA and GA


def hill_climbing(initial_solution=None, objective=None, neighbor_fn=None, seed=None, config=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    objective = objective or candidate_objective
    neighbor_fn = neighbor_fn or get_neighbors
    rng = random.Random(seed)

    started = time.perf_counter()
    iterations = evaluations = 0
    best, best_value = None, math.inf
    history, restart_log = [], []

    for restart_index in range(cfg["restarts"] + 1):
        if restart_index == 0 and initial_solution is not None:
            current = tuple(initial_solution)
        else:
            current = random_candidate(rng)
        current_value = objective(current)
        evaluations += 1
        start_value = current_value
        if current_value < best_value:
            best, best_value = current, current_value
        history.append(best_value)

        visited = {current}
        sideways_left = cfg["sideways_moves"]
        steps = 0
        stop_reason = "local_optimum"

        while True:
            if iterations >= cfg["max_iterations"]:
                stop_reason = "max_iterations"
                break
            neighbors = neighbor_fn(current)
            if not neighbors:
                break
            scored = [(objective(n), n) for n in neighbors]
            evaluations += len(scored)
            neighbor_value, neighbor = min(scored, key=lambda pair: pair[0])

            if neighbor_value < current_value:
                pass                                           # strictly better -> move
            elif neighbor_value == current_value and sideways_left > 0:
                fresh = [n for v, n in scored if v == current_value and n not in visited]
                if not fresh:
                    break                                      # plateau fully explored
                neighbor = fresh[0]
                sideways_left -= 1
            else:
                break                                          # local optimum

            current, current_value = neighbor, neighbor_value
            visited.add(current)
            iterations += 1
            steps += 1
            if current_value < best_value:
                best, best_value = current, current_value
            history.append(best_value)

        restart_log.append({
            "restart": restart_index, "start_objective": start_value,
            "end_objective": current_value, "steps": steps, "stop_reason": stop_reason,
        })

    elapsed = time.perf_counter() - started
    decoded = decode_candidate(best)
    return {
        "algorithm": "Hill Climbing",
        "success": decoded["valid"],
        "solution": list(best),                 # candidate encoding (visit order)
        "path": decoded["states"],              # decoded trip, Phase I format -> works with existing visualization
        "actions": decoded["actions"],
        "path_cost": decoded["units"],          # discretised units (comparable with Phase I)
        "path_cost_minutes": decoded["units"] * TIME_UNIT_MINUTES,
        "objective_value": evaluate_candidate(best).minutes,   # exact trip minutes
        "generated": None, "expanded": None, "frontier": None,  # N/A for local search
        "iterations": iterations,
        "evaluations": evaluations,             # number of objective evaluations
        "restarts_used": cfg["restarts"],
        "execution_time_seconds": elapsed,
        "seed": seed,
        "history": history,
        "history_direction": "minimize",
        "configuration": cfg,
        "restart_log": restart_log,
    }


# ---------------------------------------------------------------------------
# Repeated experiments + statistics (>= 10 seeds, required by the assignment)
# ---------------------------------------------------------------------------
def run_experiments(seeds=DEFAULT_SEEDS, config=None):
    """One hill_climbing run per seed. Returns the list of raw result dicts."""
    return [hill_climbing(seed=s, config=config) for s in seeds]


def summarize_runs(results):
    """
    best / mean / worst of the exact trip minutes over VALID runs (minimisation:
    best = lowest, worst = highest). Failed (invalid) runs are excluded from the
    cost statistics but counted in success_rate.
    """
    valid = [r for r in results if r["success"]]
    values = [r["objective_value"] for r in valid]
    optimum = exhaustive_optimum()["best_objective"]
    return {
        "algorithm": results[0]["algorithm"],
        "configuration": results[0]["configuration"],
        "n_runs": len(results),
        "success_rate": len(valid) / len(results),
        "best_minutes": min(values) if values else None,
        "mean_minutes": statistics.mean(values) if values else None,
        "worst_minutes": max(values) if values else None,
        "std_minutes": statistics.pstdev(values) if values else None,
        "known_optimum_minutes": optimum,
        "runs_reaching_optimum": sum(1 for v in values if v == optimum),
        "mean_units": statistics.mean(r["path_cost"] for r in valid) if valid else None,
        "mean_time_seconds": statistics.mean(r["execution_time_seconds"] for r in results),
        "mean_evaluations": statistics.mean(r["evaluations"] for r in results),
        "mean_iterations": statistics.mean(r["iterations"] for r in results),
    }


def save_runs(results, out_dir="results", tag="hill_climbing"):
    """Write raw per-run CSV + JSON (JSON keeps the full history for plotting)."""
    out = Path(out_dir)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "raw_runs").mkdir(parents=True, exist_ok=True)
    csv_path = out / "tables" / f"{tag}_runs.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["algorithm", "seed", "success", "objective_minutes", "path_cost_units",
                    "iterations", "evaluations", "execution_time_seconds", "solution", "configuration"])
        for r in results:
            w.writerow([r["algorithm"], r["seed"], r["success"], r["objective_value"], r["path_cost"],
                        r["iterations"], r["evaluations"], f"{r['execution_time_seconds']:.6f}",
                        " > ".join(r["solution"]), json.dumps(r["configuration"])])
    json_path = out / "raw_runs" / f"{tag}_runs.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    return csv_path, json_path
