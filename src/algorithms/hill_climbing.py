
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
"""

import csv
import json
import math
import random
import statistics
import time
from pathlib import Path

from src.algorithms.local_search_common import (
    candidate_objective,
    decode_candidate,
    evaluate_candidate,
    get_neighbors,
    random_candidate,
    exhaustive_optimum,
)


DEFAULT_CONFIG = {
    "restarts": 0,
    "max_iterations": 1000,
    "sideways_moves": 0,
}

DEFAULT_SEEDS = tuple(range(1, 11))


def hill_climbing(
    initial_solution=None,
    objective=None,
    neighbor_fn=None,
    seed=None,
    config=None,
):
    cfg = {**DEFAULT_CONFIG, **(config or {})}

    objective = objective or candidate_objective
    neighbor_fn = neighbor_fn or get_neighbors

    rng = random.Random(seed)

    started = time.perf_counter()

    iterations = 0
    evaluations = 0

    best = None
    best_value = math.inf

    history = []
    restart_log = []

    for restart_index in range(cfg["restarts"] + 1):

        if restart_index == 0 and initial_solution is not None:
            current = tuple(initial_solution)
        else:
            current = random_candidate(rng)

        current_value = objective(current)
        evaluations += 1

        start_value = current_value

        if current_value < best_value:
            best = current
            best_value = current_value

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

            scored = [
                (objective(neighbor), neighbor)
                for neighbor in neighbors
            ]

            evaluations += len(scored)

            neighbor_value, neighbor = min(
                scored,
                key=lambda pair: pair[0],
            )

            if neighbor_value < current_value:
                pass

            elif neighbor_value == current_value and sideways_left > 0:

                fresh = [
                    candidate
                    for value, candidate in scored
                    if value == current_value and candidate not in visited
                ]

                if not fresh:
                    break

                neighbor = fresh[0]
                sideways_left -= 1

            else:
                break

            current = neighbor
            current_value = neighbor_value

            visited.add(current)

            iterations += 1
            steps += 1

            if current_value < best_value:
                best = current
                best_value = current_value

            history.append(best_value)

        restart_log.append({
            "restart": restart_index,
            "start_objective": start_value,
            "end_objective": current_value,
            "steps": steps,
            "stop_reason": stop_reason,
        })

    elapsed = time.perf_counter() - started

    decoded = decode_candidate(best)
    evaluation = evaluate_candidate(best)

    return {
        "algorithm": "Hill Climbing",
        "success": decoded["valid"],

        "solution": list(best),

        "path": decoded["states"],
        "actions": decoded["actions"],

        # Phase I comparable cost
        "path_cost": decoded["minutes"],

        # Exact actual trip duration in minutes
        "path_cost_minutes": decoded["minutes"],

        # Shared objective function
        "objective_value": evaluation.objective,

        "generated": None,
        "expanded": None,
        "frontier": None,

        "iterations": iterations,
        "evaluations": evaluations,

        "restarts_used": cfg["restarts"],

        "execution_time_seconds": elapsed,

        "seed": seed,

        "history": history,
        "history_direction": "minimize",

        "configuration": cfg,
        "restart_log": restart_log,
    }


# ---------------------------------------------------------------------------
# Repeated experiments + statistics
# ---------------------------------------------------------------------------

def run_experiments(seeds=DEFAULT_SEEDS, config=None):
    """One Hill Climbing run per seed."""

    return [
        hill_climbing(seed=seed, config=config)
        for seed in seeds
    ]


def summarize_runs(results):
    """
    Calculate best / mean / worst exact trip minutes over valid runs.
    Failed runs are excluded from cost statistics but counted in success_rate.
    """

    valid = [
        result
        for result in results
        if result["success"]
    ]

    values = [
        result["objective_value"]
        for result in valid
    ]

    optimum = exhaustive_optimum()["best_objective"]

    return {
        "algorithm": results[0]["algorithm"],
        "configuration": results[0]["configuration"],

        "n_runs": len(results),

        "success_rate": (
            len(valid) / len(results)
            if results else 0
        ),

        "best_minutes": min(values) if values else None,

        "mean_minutes": (
            statistics.mean(values)
            if values else None
        ),

        "worst_minutes": max(values) if values else None,

        "std_minutes": (
            statistics.pstdev(values)
            if values else None
        ),

        "known_optimum_minutes": optimum,

        "runs_reaching_optimum": sum(
            1 for value in values
            if value == optimum
        ),

        "mean_minutes": (
            statistics.mean(
                result["path_cost"]
                for result in valid
            )
            if valid else None
        ),

        "mean_time_seconds": (
            statistics.mean(
                result["execution_time_seconds"]
                for result in results
            )
            if results else None
        ),

        "mean_evaluations": (
            statistics.mean(
                result["evaluations"]
                for result in results
            )
            if results else None
        ),

        "mean_iterations": (
            statistics.mean(
                result["iterations"]
                for result in results
            )
            if results else None
        ),
    }


def save_runs(results, out_dir="results", tag="hill_climbing"):
    """Write raw per-run CSV + JSON. JSON keeps full history for plotting."""

    out = Path(out_dir)

    (out / "tables").mkdir(
        parents=True,
        exist_ok=True,
    )

    (out / "raw_runs").mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = out / "tables" / f"{tag}_runs.csv"

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "algorithm",
            "seed",
            "success",
            "objective_minutes",
            "path_cost_minutes",
            "iterations",
            "evaluations",
            "execution_time_seconds",
            "solution",
            "configuration",
        ])

        for result in results:

            writer.writerow([
                result["algorithm"],
                result["seed"],
                result["success"],
                result["objective_value"],
                result["path_cost"],
                result["iterations"],
                result["evaluations"],
                f"{result['execution_time_seconds']:.6f}",
                " > ".join(result["solution"]),
                json.dumps(result["configuration"]),
            ])

    json_path = out / "raw_runs" / f"{tag}_runs.json"

    with open(
        json_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
        )

    return csv_path, json_path
