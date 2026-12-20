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
    random_candidate,
    random_neighbor,
)


DEFAULT_CONFIG = {
    "initial_temperature": 100.0,
    "cooling_rate": 0.95,
    "min_temperature": 0.01,
    "max_iterations": 1000,
}

DEFAULT_SEEDS = tuple(range(1, 11))

def simulated_annealing(
    initial_solution=None,
    objective=None,
    neighbor_fn=None,
    seed=None,
    config=None
):
    start_time = time.perf_counter()

    rng = random.Random(seed)

    settings = DEFAULT_CONFIG.copy()

    if config is not None:
        settings.update(config)

    temperature = settings["initial_temperature"]
    cooling_rate = settings["cooling_rate"]
    min_temperature = settings["min_temperature"]
    max_iterations = settings["max_iterations"]

    if temperature <= 0 or min_temperature < 0:
        raise ValueError("Temperature values must be positive.")

    if not 0 < cooling_rate < 1:
        raise ValueError("Cooling rate must be between 0 and 1.")

    if max_iterations < 0:
        raise ValueError("Maximum iterations cannot be negative.")

    if initial_solution is None:
        current = random_candidate(rng)
    else:
        current = tuple(initial_solution)

    if objective is None:
        objective = candidate_objective

    if neighbor_fn is None:
        neighbor_fn = random_neighbor

    current_value = objective(current)

    best = current
    best_value = current_value

    history = [best_value]

    iterations = 0
    evaluations = 1
    accepted_moves = 0
    worse_moves_accepted = 0

    while temperature > min_temperature and iterations < max_iterations:

        next_solution = neighbor_fn(current, rng)
        next_value = objective(next_solution)

        evaluations += 1

        difference = next_value - current_value

        if difference < 0:
            accept = True
        else:
            probability = math.exp(-difference / temperature)
            accept = rng.random() < probability

        if accept:
            current = next_solution
            current_value = next_value
            accepted_moves += 1

            if difference > 0:
                worse_moves_accepted += 1

        if current_value < best_value:
            best = current
            best_value = current_value

        history.append(best_value)

        temperature *= cooling_rate
        iterations += 1

    decoded = decode_candidate(best)

    return {
        "algorithm": "Simulated Annealing",
        "success": decoded["valid"],
        "solution": list(best),
        "path": decoded["states"],
        "actions": decoded["actions"],
        "path_cost": decoded["minutes"],
        "path_cost_minutes": decoded["minutes"],
        "objective_value": best_value,
        "generated": None,
        "expanded": None,
        "frontier": None,
        "iterations": iterations,
        "evaluations": evaluations,
        "accepted_moves": accepted_moves,
        "worse_moves_accepted": worse_moves_accepted,
        "execution_time_seconds": time.perf_counter() - start_time,
        "seed": seed,
        "history": history,
        "history_direction": "minimize",
        "configuration": settings,
        "final_temperature": temperature,
    }


def run_experiments(seeds=DEFAULT_SEEDS, config=None):
    results = []

    for seed in seeds:
        result = simulated_annealing(seed=seed, config=config)
        results.append(result)

    return results

def summarize_runs(results):
    successful = [r for r in results if r["success"]]

    if not successful:
        return {
            "total_runs": len(results),
            "successful_runs": 0,
            "success_rate": 0,
        }

    costs = [r["path_cost_minutes"] for r in successful]
    times = [r["execution_time_seconds"] for r in successful]

    return {
        "total_runs": len(results),
        "successful_runs": len(successful),
        "success_rate": len(successful) / len(results) * 100,
        "best_cost_minutes": min(costs),
        "average_cost_minutes": statistics.mean(costs),
        "average_execution_time": statistics.mean(times),
    }


def save_runs(results, out_dir="results", tag="simulated_annealing"):
    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)

    json_file = folder / f"{tag}.json"
    csv_file = folder / f"{tag}.csv"

    with open(json_file, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, default=str)

    if results:
        with open(csv_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "seed",
                    "success",
                    "path_cost",
                    "path_cost_minutes",
                    "objective_value",
                    "iterations",
                    "evaluations",
                    "accepted_moves",
                    "worse_moves_accepted",
                    "execution_time_seconds",
                ],
            )

            writer.writeheader()

            for result in results:
                writer.writerow({
                    key: result[key]
                    for key in writer.fieldnames
                })

    return str(json_file), str(csv_file)


def print_result(result):
    print("\nSimulated Annealing")

    print("Success:", result["success"])
    print("Solution:", result["solution"])
    print("Path cost:", result["path_cost"], "minutes")
    print("Trip time:", result["path_cost_minutes"], "minutes")
    print("Objective value:", result["objective_value"])
    print("Iterations:", result["iterations"])
    print("Evaluations:", result["evaluations"])
    print("Accepted moves:", result["accepted_moves"])
    print("Worse moves accepted:", result["worse_moves_accepted"])
    print("Execution time:", round(result["execution_time_seconds"], 6))

if __name__ == "__main__":
    result = simulated_annealing(seed=1)
    print_result(result)

    print("\nRunning experiments")

    results = run_experiments()
    summary = summarize_runs(results)

    print(summary)

    files = save_runs(results)
    print("Saved files:", files)
