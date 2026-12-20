
import csv
import json
import random
import statistics
import time
from pathlib import Path

from src.algorithms.local_search_common import (
    evaluate_candidate,
    decode_candidate,
    random_candidate,
    exhaustive_optimum,
)


DEFAULT_CONFIG = {
    "population_size": 50,
    "generations": 200,
    "crossover_rate": 0.9,
    "mutation_rate": 0.15,
    "elite_size": 2,
    "tournament_size": 3,
}

DEFAULT_SEEDS = tuple(range(1, 11))


def validate_config(config):
    """Validate GA configuration."""

    if config["population_size"] < 2:
        raise ValueError("Population size must be at least 2.")

    if config["generations"] < 0:
        raise ValueError("Generations cannot be negative.")

    if not 0 <= config["crossover_rate"] <= 1:
        raise ValueError("Crossover rate must be between 0 and 1.")

    if not 0 <= config["mutation_rate"] <= 1:
        raise ValueError("Mutation rate must be between 0 and 1.")

    if not 0 <= config["elite_size"] < config["population_size"]:
        raise ValueError("Elite size must be smaller than population size.")

    if not 2 <= config["tournament_size"] <= config["population_size"]:
        raise ValueError("Invalid tournament size.")


def fitness(solution):
    """Lower objective means a better individual."""
    return evaluate_candidate(tuple(solution)).objective


def tournament_selection(population, rng, tournament_size, score_func=fitness):
    """Select the best individual from a random tournament."""
    competitors = rng.sample(population, tournament_size)
    return min(competitors, key=score_func)


def order_crossover(parent1, parent2, rng):
    """Order Crossover (OX), preserving a valid permutation."""
    size = len(parent1)

    left, right = sorted(rng.sample(range(size), 2))

    child = [None] * size
    child[left:right + 1] = parent1[left:right + 1]

    remaining = [
        gene for gene in parent2
        if gene not in child
    ]

    positions = [
        index for index in range(size)
        if child[index] is None
    ]

    for index, gene in zip(positions, remaining):
        child[index] = gene

    return tuple(child)


def swap_mutation(solution, rng):
    """Swap two attraction positions."""
    child = list(solution)

    i, j = rng.sample(range(len(child)), 2)
    child[i], child[j] = child[j], child[i]

    return tuple(child)


def genetic_algorithm(seed=None, config=None):
    """Run one Genetic Algorithm experiment."""
    settings = {**DEFAULT_CONFIG, **(config or {})}
    validate_config(settings)

    rng = random.Random(seed)
    started = time.perf_counter()

    population = [
        random_candidate(rng)
        for _ in range(settings["population_size"])
    ]

    # Cache fitness values to avoid evaluating the same solution repeatedly.
    fitness_cache = {}

    def score(solution):
        key = tuple(solution)

        if key not in fitness_cache:
            fitness_cache[key] = fitness(key)

        return fitness_cache[key]

    history = []

    best_solution = None
    best_value = float("inf")

    for generation in range(settings["generations"] + 1):

        # Rank the population using cached fitness values.
        ranked = sorted(population, key=score)

        generation_best = score(ranked[0])

        if generation_best < best_value:
            best_solution = ranked[0]
            best_value = generation_best

        # Store the best objective found so far.
        history.append(best_value)

        if generation == settings["generations"]:
            break

        # Elitism: keep the best individuals.
        next_population = ranked[:settings["elite_size"]]

        while len(next_population) < settings["population_size"]:

            parent1 = tournament_selection(
                population,
                rng,
                settings["tournament_size"],
                score,
            )

            parent2 = tournament_selection(
                population,
                rng,
                settings["tournament_size"],
                score,
            )

            # Crossover.
            if rng.random() < settings["crossover_rate"]:
                child = order_crossover(parent1, parent2, rng)
            else:
                child = parent1

            # Mutation.
            if rng.random() < settings["mutation_rate"]:
                child = swap_mutation(child, rng)

            next_population.append(child)

        population = next_population

    elapsed = time.perf_counter() - started

    decoded = decode_candidate(best_solution)
    evaluation = evaluate_candidate(tuple(best_solution))

    # Number of unique candidates evaluated during this run.
    evaluations = len(fitness_cache)

    return {
        "algorithm": "Genetic Algorithm",
        "success": decoded["valid"],
        "solution": list(best_solution),
        "path": decoded["states"],
        "actions": decoded["actions"],

        # Exact-minute trip cost.
        "path_cost": decoded["minutes"],

        # Exact actual trip duration in minutes.
        "path_cost_minutes": decoded["minutes"],

        # Shared objective function.
        "objective_value": evaluation.objective,

        "generated": None,
        "expanded": None,
        "frontier": None,

        "iterations": settings["generations"],
        "evaluations": evaluations,
        "execution_time_seconds": elapsed,
        "seed": seed,
        "history": history,
        "history_direction": "minimize",
        "configuration": settings,
    }


def run_experiments(seeds=DEFAULT_SEEDS, config=None):
    """Run GA with multiple independent random seeds."""
    return [
        genetic_algorithm(seed=seed, config=config)
        for seed in seeds
    ]


def summarize_runs(results):
    """Calculate statistics for successful experiments."""
    successful = [r for r in results if r["success"]]
    values = [r["objective_value"] for r in successful]

    optimum = exhaustive_optimum()["best_objective"]

    return {
        "algorithm": "Genetic Algorithm",
        "configuration": results[0]["configuration"] if results else None,
        "total_runs": len(results),
        "successful_runs": len(successful),
        "success_rate": (
            len(successful) / len(results) * 100
            if results else 0
        ),
        "best_minutes": min(values) if values else None,
        "average_minutes": statistics.mean(values) if values else None,
        "worst_minutes": max(values) if values else None,
        "std_minutes": statistics.pstdev(values) if values else None,
        "known_optimum_minutes": optimum,
        "runs_reaching_optimum": sum(v == optimum for v in values),
        "average_execution_time": (
            statistics.mean(r["execution_time_seconds"] for r in results)
            if results else None
        ),
        "average_evaluations": (
            statistics.mean(r["evaluations"] for r in results)
            if results else None
        ),
    }


def save_runs(results, out_dir="results", tag="genetic_algorithm"):
    """Save raw experiment data and a summary."""
    folder = Path(out_dir)
    tables = folder / "tables"
    raw_runs = folder / "raw_runs"

    tables.mkdir(parents=True, exist_ok=True)
    raw_runs.mkdir(parents=True, exist_ok=True)

    csv_path = tables / f"{tag}_runs.csv"
    json_path = raw_runs / f"{tag}_runs.json"
    summary_path = folder / f"{tag}_summary.json"

    fields = [
        "seed",
        "success",
        "objective_value",
        "path_cost",
        "path_cost_minutes",
        "iterations",
        "evaluations",
        "execution_time_seconds",
        "solution",
        "configuration",
    ]

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for result in results:
            writer.writerow({
                **{
                    key: result[key]
                    for key in fields
                    if key in result
                },
                "solution": " > ".join(result["solution"]),
                "configuration": json.dumps(result["configuration"]),
            })

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    summary = summarize_runs(results)

    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    return str(csv_path), str(json_path), str(summary_path)


def print_result(result):
    print("\nGenetic Algorithm")
    print("Seed:", result["seed"])
    print("Success:", result["success"])
    print("Solution:", result["solution"])
    print("Path cost:", result["path_cost"], "minutes")
    print("Trip time:", result["path_cost_minutes"], "minutes")
    print("Objective value:", result["objective_value"])
    print("Generations:", result["iterations"])
    print("Unique fitness evaluations:", result["evaluations"])
    print(
        "Execution time:",
        round(result["execution_time_seconds"], 6),
        "seconds",
    )


if __name__ == "__main__":
    result = genetic_algorithm(seed=1)
    print_result(result)

    print("\nRunning 10 experiments...")
    results = run_experiments()

    summary = summarize_runs(results)
    print("\nSummary:")
    print(json.dumps(summary, indent=2))

    files = save_runs(results)
    print("\nSaved files:", files)
