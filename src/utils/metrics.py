"""Result normalization and performance metrics for Phase I and Phase II."""

from __future__ import annotations

import csv
import math
import statistics
from pathlib import Path
from typing import Any, Iterable


TABLE_DIR = Path("results/tables")

GRAPH_SEARCH_METRICS = (
    "path_cost",
    "estimated_trip_time_minutes",
    "nodes_generated",
    "nodes_expanded",
    "max_frontier_size",
    "execution_time",
)

LOCAL_SEARCH_METRICS = (
    "best_cost",
    "iterations",
    "execution_time",
)

SUCCESS_STATUSES = {"SUCCESS", "SOLVED", "COMPLETED"}


def _is_number(value: Any) -> bool:
    """Return True for finite numeric values, excluding booleans."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _number_or_none(value: Any) -> float | int | None:
    """Convert valid numeric values; preserve missing/invalid values as None."""
    return value if _is_number(value) else None


def _normalize_status(result: dict) -> str:
    """Normalize status without assuming that a non-empty path is a solution."""
    status = result.get("status")

    if status is not None:
        normalized = str(status).strip().upper()
        return normalized or "UNKNOWN"

    # Backward compatibility for Phase I results without an explicit status.
    if result.get("path"):
        return "SUCCESS"

    return "NO_SOLUTION"


def normalize_graph_result(result: dict) -> dict:
    """
    Normalize a graph-search result.

    Expected algorithms include BFS, DFS, UCS, IDS, Greedy, and A*.
    Greedy/A* results should identify their heuristic using `heuristic`.
    """
    if not isinstance(result, dict):
        raise TypeError("Graph-search result must be a dictionary.")

    normalized = {
        "algorithm": str(result.get("algorithm", "UNKNOWN")),
        "heuristic": result.get("heuristic"),
        "status": _normalize_status(result),
        "path": result.get("path") or [],
        "actions": result.get("actions") or [],
        "explored": result.get("explored") or [],
    }

    for key in GRAPH_SEARCH_METRICS:
        normalized[key] = _number_or_none(result.get(key))

    # Path costs are exact minutes in the unified model.
    if normalized["estimated_trip_time_minutes"] is None:
        path_cost = normalized["path_cost"]
        if path_cost is not None:
            normalized["estimated_trip_time_minutes"] = path_cost

    return normalized


def normalize_local_run(result: dict) -> dict:
    """
    Normalize one independent local-search run.

    Supports the shared schema and raw Hill Climbing / Simulated Annealing
    outputs. The path cost is kept in exact minutes; convergence history
    retains the algorithm's best-so-far objective values.
    """
    if not isinstance(result, dict):
        raise TypeError("Local-search result must be a dictionary.")

    history = result.get("convergence_history")

    if history is None:
        history = result.get("history")

    if history is None:
        history = []

    if not isinstance(history, (list, tuple)):
        raise TypeError(
            "convergence_history/history must be a list or tuple."
        )

    clean_history = [
        value
        for value in (_number_or_none(item) for item in history)
        if value is not None
    ]

    best_cost = result.get("best_cost")

    if best_cost is None:
        best_cost = result.get("path_cost")

    best_cost = _number_or_none(best_cost)

    # Backward compatibility for older normalized records.
    if best_cost is None and clean_history and not result.get("path"):
        best_cost = clean_history[-1]

    iterations = _number_or_none(result.get("iterations"))

    if iterations is None:
        iterations = len(clean_history)

    # Explicit status takes priority over the raw success field.
    if result.get("status") is not None:
        status = _normalize_status(result)
    elif "success" in result:
        status = (
            "SUCCESS"
            if result["success"] is True
            else "NO_SOLUTION"
        )
    else:
        status = _normalize_status(result)

    best_solution = result.get("best_solution")

    if best_solution is None:
        best_solution = result.get("path")

    if best_solution is None:
        best_solution = []

    execution_time = result.get("execution_time")

    if execution_time is None:
        execution_time = result.get("execution_time_seconds")

    return {
        "algorithm": str(result.get("algorithm", "UNKNOWN")),
        "seed": result.get("seed"),
        "status": status,
        "best_solution": best_solution,
        "best_cost": best_cost,
        "path_cost_minutes": _number_or_none(
            result.get("path_cost_minutes")
        ),
        "objective_value": _number_or_none(
            result.get("objective_value")
        ),
        "convergence_history": clean_history,
        "iterations": iterations,
        "execution_time": _number_or_none(execution_time),
    }


def aggregate_local_runs(
    runs: Iterable[dict],
    algorithm: str | None = None,
) -> dict:
    """
    Aggregate repeated runs of one local-search algorithm.

    Reports success rate and descriptive statistics over successful runs.
    Failed runs remain included in the total-run count.
    """
    normalized_runs = [
        normalize_local_run(run)
        for run in runs
    ]

    if not normalized_runs:
        raise ValueError("At least one local-search run is required.")

    names = {run["algorithm"] for run in normalized_runs}

    if algorithm is None:
        if len(names) != 1:
            raise ValueError(
                "Runs contain multiple algorithms; provide `algorithm` "
                "or aggregate each algorithm separately."
            )
        algorithm = next(iter(names))

    successful = [
        run for run in normalized_runs
        if run["status"] in SUCCESS_STATUSES
        and run["best_cost"] is not None
    ]

    costs = [run["best_cost"] for run in successful]

    trip_minutes = [
        run["path_cost_minutes"]
        for run in successful
        if run["path_cost_minutes"] is not None
    ]

    objective_values = [
        run["objective_value"]
        for run in successful
        if run["objective_value"] is not None
    ]

    times = [
        run["execution_time"]
        for run in normalized_runs
        if run["execution_time"] is not None
    ]

    iteration_counts = [
        run["iterations"]
        for run in normalized_runs
        if run["iterations"] is not None
    ]

    def describe(values: list[float]) -> dict:
        if not values:
            return {
                "mean": None,
                "median": None,
                "std": None,
                "min": None,
                "max": None,
            }

        return {
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "std": statistics.pstdev(values),
            "min": min(values),
            "max": max(values),
        }

    best_run = (
        min(successful, key=lambda run: run["best_cost"])
        if successful
        else None
    )

    return {
        "algorithm": algorithm,
        "runs": normalized_runs,
        "total_runs": len(normalized_runs),
        "successful_runs": len(successful),
        "failed_runs": len(normalized_runs) - len(successful),
        "success_rate": len(successful) / len(normalized_runs),
        "best_cost_stats": describe(costs),
        "path_cost_minutes_stats": describe(trip_minutes),
        "objective_value_stats": describe(objective_values),
        "execution_time_stats": describe(times),
        "iterations_stats": describe(iteration_counts),
        "best_run": best_run,
    }


def extract_metrics(result: dict) -> dict:
    """
    Backward-compatible Phase I metric extraction.

    `solution_found` is based on status, not merely on whether a path exists.
    """
    normalized = normalize_graph_result(result)

    return {
        "algorithm": normalized["algorithm"],
        "solution_found": normalized["status"] in SUCCESS_STATUSES,
        "path_cost": normalized["path_cost"],
        "estimated_trip_time_minutes": normalized[
            "estimated_trip_time_minutes"
        ],
        "nodes_generated": normalized["nodes_generated"],
        "nodes_expanded": normalized["nodes_expanded"],
        "max_frontier_size": normalized["max_frontier_size"],
        "execution_time": normalized["execution_time"],
    }


def save_phase_ii_summary(
    graph_results: Iterable[dict] = (),
    local_summaries: Iterable[dict] = (),
    filename: str = "phase_ii_performance_summary.csv",
) -> Path:
    """
    Save one comparable summary row per graph-search configuration
    and one row per aggregated local-search algorithm.

    Not-applicable metrics are written as blank CSV cells.
    """
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = TABLE_DIR / filename

    fields = [
        "algorithm",
        "heuristic",
        "category",
        "status",
        "total_runs",
        "successful_runs",
        "success_rate",
        "path_cost",
        "estimated_trip_time_minutes",
        "nodes_generated",
        "nodes_expanded",
        "max_frontier_size",
        "best_cost_mean",
        "best_cost_median",
        "best_cost_std",
        "best_cost_min",
        "best_cost_max",
        "path_cost_minutes_mean",
        "path_cost_minutes_median",
        "path_cost_minutes_std",
        "path_cost_minutes_min",
        "path_cost_minutes_max",
        "objective_value_mean",
        "iterations_mean",
        "execution_time",
        "execution_time_mean",
        "execution_time_std",
    ]

    rows = []

    for raw_result in graph_results:
        result = normalize_graph_result(raw_result)
        success = result["status"] in SUCCESS_STATUSES

        rows.append({
            "algorithm": result["algorithm"],
            "heuristic": result["heuristic"],
            "category": "GRAPH_SEARCH",
            "status": result["status"],
            "total_runs": 1,
            "successful_runs": int(success),
            "success_rate": float(success),
            "path_cost": result["path_cost"],
            "estimated_trip_time_minutes": result[
                "estimated_trip_time_minutes"
            ],
            "nodes_generated": result["nodes_generated"],
            "nodes_expanded": result["nodes_expanded"],
            "max_frontier_size": result["max_frontier_size"],
            "execution_time": result["execution_time"],
        })

    for summary in local_summaries:
        cost_stats = summary.get("best_cost_stats", {})
        time_stats = summary.get("execution_time_stats", {})
        iteration_stats = summary.get("iterations_stats", {})
        trip_stats = summary.get("path_cost_minutes_stats", {})
        objective_stats = summary.get("objective_value_stats", {})

        rows.append({
            "algorithm": summary.get("algorithm"),
            "heuristic": None,
            "category": "LOCAL_SEARCH",
            "status": (
                "SUCCESS"
                if summary.get("successful_runs", 0) > 0
                else "NO_SOLUTION"
            ),
            "total_runs": summary.get("total_runs"),
            "successful_runs": summary.get("successful_runs"),
            "success_rate": summary.get("success_rate"),
            "best_cost_mean": cost_stats.get("mean"),
            "best_cost_median": cost_stats.get("median"),
            "best_cost_std": cost_stats.get("std"),
            "best_cost_min": cost_stats.get("min"),
            "best_cost_max": cost_stats.get("max"),
            "path_cost_minutes_mean": trip_stats.get("mean"),
            "path_cost_minutes_median": trip_stats.get("median"),
            "path_cost_minutes_std": trip_stats.get("std"),
            "path_cost_minutes_min": trip_stats.get("min"),
            "path_cost_minutes_max": trip_stats.get("max"),
            "objective_value_mean": objective_stats.get("mean"),
            "iterations_mean": iteration_stats.get("mean"),
            "execution_time_mean": time_stats.get("mean"),
            "execution_time_std": time_stats.get("std"),
        })

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    return output_path


def print_metrics_comparison(results):
    """Print a Phase I comparison using the shared metrics normalizer."""

    metrics = [extract_metrics(result) for result in results]

    headers = [
        "Algorithm", "Solution", "Path Cost", "Trip Time",
        "Generated", "Expanded", "Max Frontier", "Execution Time"
    ]

    print("\n" + "=" * 115)
    print("SEARCH ALGORITHMS PERFORMANCE COMPARISON")
    print("=" * 115)

    print(
        f"{headers[0]:<12}{headers[1]:<12}"
        f"{headers[2]:<12}{headers[3]:<12}"
        f"{headers[4]:<12}{headers[5]:<12}"
        f"{headers[6]:<16}{headers[7]:<15}"
    )

    print("-" * 115)

    for item in metrics:
        execution_time = item.get("execution_time")

        time_text = (
            f"{execution_time:.6f}s"
            if isinstance(execution_time, (int, float))
            else "N/A"
        )

        print(
            f"{item['algorithm']:<12}"
            f"{str(item['solution_found']):<12}"
            f"{str(item['path_cost']):<12}"
            f"{str(item['estimated_trip_time_minutes']):<12}"
            f"{str(item['nodes_generated']):<12}"
            f"{str(item['nodes_expanded']):<12}"
            f"{str(item['max_frontier_size']):<16}"
            f"{time_text}"
        )

    print("=" * 115)

    return metrics