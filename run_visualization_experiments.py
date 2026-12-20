
from pathlib import Path
import json
import csv

from src.algorithms.greedy import greedy_best_first_search
from src.algorithms.astar import astar
from src.algorithms.hill_climbing import hill_climbing
from src.algorithms.simulated_anneling import simulated_annealing

from src.heuristics import (
    h1_service_lower_bound,
    h2_service_plus_farthest_detour,
)

from src.visualization.integration import (
    prepare_heuristic_result,
    process_phase_ii_results,
)

from src.visualization.visualization import (
    draw_local_search_comparison,
)


# ============================================================
# CONFIGURATION
# ============================================================

SEEDS = list(range(1, 11))

RESULTS_DIR = Path("results")
GRAPHS_DIR = RESULTS_DIR / "graphs"
TABLES_DIR = RESULTS_DIR / "tables"
RAW_DIR = RESULTS_DIR / "phase_ii_runs"

GA_SOURCE = RESULTS_DIR / "raw_runs" / "genetic_algorithm_runs.json"

for directory in (GRAPHS_DIR, TABLES_DIR, RAW_DIR):
    directory.mkdir(parents=True, exist_ok=True)


# ============================================================
# HELPER: SAVE JSON
# ============================================================

def save_json(data, path):
    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
            default=str,
        )

    print("Saved:", path)


# ============================================================
# 1. HEURISTIC SEARCH: GREEDY AND A*
# ============================================================

print("\nPHASE II - HEURISTIC SEARCH")
print("=" * 65)

heuristic_functions = {
    "H1": h1_service_lower_bound,
    "H2": h2_service_plus_farthest_detour,
}

heuristic_results = {
    "GREEDY": {},
    "A*": {},
}

for heuristic_name, heuristic_function in heuristic_functions.items():

    print(f"\nRunning GREEDY with {heuristic_name}")

    raw = greedy_best_first_search(
        heuristic=heuristic_function
    )

    prepared = prepare_heuristic_result(
        "GREEDY",
        heuristic_name,
        raw,
    )

    heuristic_results["GREEDY"][heuristic_name] = raw

    print(
        f"GREEDY {heuristic_name}: "
        f"{prepared['status']} | "
        f"Cost={prepared['path_cost']}"
    )

    print(f"\nRunning A* with {heuristic_name}")

    raw = astar(
        heuristic=heuristic_name.lower()
    )

    prepared = prepare_heuristic_result(
        "A*",
        heuristic_name,
        raw,
    )

    heuristic_results["A*"][heuristic_name] = raw

    print(
        f"A* {heuristic_name}: "
        f"{prepared['status']} | "
        f"Cost={prepared['path_cost']}"
    )


save_json(
    heuristic_results,
    RAW_DIR / "heuristic_search_runs.json",
)


# ============================================================
# 2. LOCAL SEARCH: HILL CLIMBING AND SIMULATED ANNEALING
# ============================================================

print("\nPHASE II - LOCAL SEARCH EXPERIMENTS")
print("=" * 65)

local_search_runs = {
    "HILL CLIMBING": [],
    "SIMULATED ANNEALING": [],
    "GENETIC ALGORITHM": [],
}

print("\nRunning Hill Climbing")

for seed in SEEDS:
    result = hill_climbing(seed=seed)
    local_search_runs["HILL CLIMBING"].append(result)
    print(f"Hill Climbing - Seed {seed}: completed")


print("\nRunning Simulated Annealing")

for seed in SEEDS:
    result = simulated_annealing(seed=seed)
    local_search_runs["SIMULATED ANNEALING"].append(result)
    print(f"Simulated Annealing - Seed {seed}: completed")


# ============================================================
# 3. LOAD THE EXISTING GENETIC ALGORITHM RUNS
# ============================================================

print("\nLOADING GENETIC ALGORITHM RESULTS")

if not GA_SOURCE.exists():
    raise FileNotFoundError(
        f"GA results file not found: {GA_SOURCE}"
    )

with GA_SOURCE.open("r", encoding="utf-8") as file:
    ga_runs = json.load(file)

if not isinstance(ga_runs, list) or len(ga_runs) < 10:
    raise ValueError(
        "Genetic Algorithm must provide at least 10 runs."
    )

local_search_runs["GENETIC ALGORITHM"] = ga_runs

print("Loaded GA runs:", len(ga_runs))
print("GA seeds:", [run.get("seed") for run in ga_runs])


# ============================================================
# 4. SAVE ALL RAW LOCAL SEARCH RESULTS
# ============================================================

for algorithm, runs in local_search_runs.items():

    filename = (
        algorithm.lower()
        .replace(" ", "_")
        + ".json"
    )

    save_json(
        runs,
        RAW_DIR / filename,
    )


# ============================================================
# 5. PROCESS THE COMPLETE PHASE II PIPELINE
# ============================================================

print("\nPROCESSING COMPLETE PHASE II RESULTS")
print("=" * 65)

phase_ii_results = process_phase_ii_results(
    heuristic_results=heuristic_results,
    local_search_runs=local_search_runs,
    show=False,
    draw_map=False,
    save=True,
    minimum_runs=10,
)

graph_results = phase_ii_results["graph_results"]
processed_runs = phase_ii_results["local_runs"]
summaries = phase_ii_results["local_summaries"]


# ============================================================
# 6. SAVE NORMALIZED LOCAL SEARCH CSV
# ============================================================

runs_csv = TABLES_DIR / "local_search_runs.csv"

with runs_csv.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as file:

    fieldnames = [
        "algorithm",
        "seed",
        "status",
        "best_cost",
        "path_cost_minutes",
        "objective_value",
        "iterations",
        "execution_time",
        "history_points",
        "path_states",
    ]

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    for algorithm, runs in processed_runs.items():

        for run in runs:
            writer.writerow({
                "algorithm": algorithm,
                "seed": run["seed"],
                "status": run["status"],
                "best_cost": run["best_cost"],
                "path_cost_minutes": run["path_cost_minutes"],
                "objective_value": run["objective_value"],
                "iterations": run["iterations"],
                "execution_time": run["execution_time"],
                "history_points": len(
                    run["convergence_history"]
                ),
                "path_states": len(
                    run["best_solution"]
                ),
            })

print("\nSaved:", runs_csv)


# ============================================================
# 7. LOCAL SEARCH COMPARISON GRAPH
# ============================================================

print("\nGENERATING LOCAL SEARCH COMPARISON")

figure = draw_local_search_comparison(
    summaries,
    save=True,
    show=False,
)

if figure is not None:
    import matplotlib.pyplot as plt
    plt.close(figure)


# ============================================================
# 8. FINAL REPORT
# ============================================================

print("\n" + "=" * 70)
print("PHASE II - COMPLETE EXPERIMENT REPORT")
print("=" * 70)

print("\nHEURISTIC SEARCH RESULTS")

for name, result in graph_results.items():
    print(
        f"{name}: {result['status']} | "
        f"Cost={result['path_cost']} | "
        f"Expanded={result['nodes_expanded']} | "
        f"Runtime={result['execution_time']}"
    )


print("\nLOCAL SEARCH RESULTS")

for algorithm, summary in summaries.items():

    stats = summary["best_cost_stats"]
    trip_stats = summary["path_cost_minutes_stats"]

    print("\nAlgorithm:", algorithm)
    print("Total runs:", summary["total_runs"])
    print("Successful runs:", summary["successful_runs"])
    print(f"Success rate: {summary['success_rate']:.1%}")

    print("Best cost:", stats["min"])
    print("Average cost:", stats["mean"])
    print("Worst cost:", stats["max"])

    print(
        "Mean trip duration (minutes):",
        trip_stats["mean"],
    )

    print(
        "Best trip duration (minutes):",
        trip_stats["min"],
    )

    print(
        "Average execution time:",
        summary["execution_time_stats"]["mean"],
        "seconds",
    )


# ============================================================
# 9. OUTPUT FILES
# ============================================================

print("\n" + "=" * 70)
print("GENERATED OUTPUTS")
print("=" * 70)

print("\nGraphs:")
for path in sorted(GRAPHS_DIR.glob("*.png")):
    print("-", path)

print("\nTables:")
for path in sorted(TABLES_DIR.glob("*.csv")):
    print("-", path)

print("\nRaw experiment data:")
for path in sorted(RAW_DIR.glob("*.json")):
    print("-", path)

print("\nPhase II pipeline completed successfully.")
