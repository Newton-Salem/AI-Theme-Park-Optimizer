
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "results" / "tables"
OUTPUT = TABLES / "full_algorithm_comparison.csv"


def read_csv(filename):
    path = TABLES / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def get_value(row, key, default="Not recorded"):
    result = row.get(key, "")
    return result if result not in ("", None) else default


def main():
    rows = []

    # Phase I: Uninformed Search
    phase1 = read_csv("algorithm_comparison.csv")

    for item in phase1:
        rows.append({
            "algorithm": item["algorithm"],
            "configuration": "Default",
            "category": "Uninformed Search",
            "runs": 1,
            "successful_runs": int(item["status"] == "SUCCESS"),
            "success_rate": 1.0 if item["status"] == "SUCCESS" else 0.0,
            "path_cost_minutes": get_value(item, "path_cost"),
            "trip_time_minutes": get_value(
                item, "estimated_trip_time_minutes"
            ),
            "nodes_generated": get_value(item, "nodes_generated"),
            "nodes_expanded": get_value(item, "nodes_expanded"),
            "max_frontier_size": get_value(item, "max_frontier_size"),
            "execution_time_seconds": get_value(item, "execution_time"),
            "memory_usage": "Not measured",
            "optimality": "See algorithm properties and assumptions",
            "completeness": "See algorithm properties and assumptions",
            "source": "algorithm_comparison.csv",
        })

    # Phase II: Greedy and A*
    phase2 = read_csv("phase_ii_performance_summary.csv")

    for item in phase2:
        algorithm = item["algorithm"].upper()

        if algorithm not in ("GREEDY", "A*"):
            continue

        rows.append({
            "algorithm": algorithm,
            "configuration": get_value(item, "heuristic"),
            "category": "Informed Search",
            "runs": get_value(item, "total_runs"),
            "successful_runs": get_value(item, "successful_runs"),
            "success_rate": get_value(item, "success_rate"),
            "path_cost_minutes": get_value(item, "path_cost"),
            "trip_time_minutes": get_value(
                item, "estimated_trip_time_minutes"
            ),
            "nodes_generated": get_value(item, "nodes_generated"),
            "nodes_expanded": get_value(item, "nodes_expanded"),
            "max_frontier_size": get_value(item, "max_frontier_size"),
            "execution_time_seconds": get_value(item, "execution_time"),
            "memory_usage": "Not measured",
            "optimality": (
                "No general optimality guarantee"
                if algorithm == "GREEDY"
                else "Optimal under suitable admissibility and search conditions"
            ),
            "completeness": "Depends on graph and search implementation",
            "source": "phase_ii_performance_summary.csv",
        })

    # Phase II: Local Search
    for item in phase2:
        algorithm = item["algorithm"].upper()

        if algorithm not in (
            "HILL CLIMBING",
            "SIMULATED ANNEALING",
            "GENETIC ALGORITHM",
        ):
            continue

        rows.append({
            "algorithm": algorithm,
            "configuration": "Repeated stochastic experiments",
            "category": "Local Search",
            "runs": get_value(item, "total_runs"),
            "successful_runs": get_value(item, "successful_runs"),
            "success_rate": get_value(item, "success_rate"),
            "path_cost_minutes": get_value(item, "best_cost_mean"),
            "trip_time_minutes": get_value(
                item, "path_cost_minutes_mean"
            ),
            "nodes_generated": "Not recorded",
            "nodes_expanded": "Not recorded",
            "max_frontier_size": "Not applicable",
            "execution_time_seconds": get_value(
                item, "execution_time_mean"
            ),
            "memory_usage": "Not measured",
            "optimality": "No general guarantee",
            "completeness": "No general guarantee",
            "source": "phase_ii_performance_summary.csv",
        })

    columns = [
        "algorithm",
        "configuration",
        "category",
        "runs",
        "successful_runs",
        "success_rate",
        "path_cost_minutes",
        "trip_time_minutes",
        "nodes_generated",
        "nodes_expanded",
        "max_frontier_size",
        "execution_time_seconds",
        "memory_usage",
        "optimality",
        "completeness",
        "source",
    ]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print("Full comparison generated successfully.")
    print(f"Output: {OUTPUT}")
    print(f"Configurations: {len(rows)}")
    print("All path costs and trip durations use exact minutes.")
    print("Memory usage was not measured.")


if __name__ == "__main__":
    main()
