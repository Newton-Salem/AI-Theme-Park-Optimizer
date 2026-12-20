
import sys
import importlib
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

# Make "src" importable when started from the project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.visualization.integration import (
    generate_environment_map,
    process_algorithm_results,
)
from src.utils.metrics import print_metrics_comparison


ALGORITHMS = {
    "BFS": ("src.algorithms.bfs", "bfs"),
    "DFS": ("src.algorithms.dfs", "dfs"),
    "UCS": ("src.algorithms.ucs", "ucs"),
    "IDS": ("src.algorithms.ids", "ids"),
}


def run_all():
    results = {}

    for name, (module_name, func_name) in ALGORITHMS.items():
        try:
            func = getattr(importlib.import_module(module_name), func_name)
        except (ImportError, AttributeError) as error:
            print(f"[SKIP] {name}: cannot load ({error})")
            continue

        try:
            result = func()
        except Exception:
            print(f"[FAIL] {name}: crashed while running")
            traceback.print_exc()
            continue

        if not isinstance(result, dict):
            print(f"[FAIL] {name}: must return a dictionary")
            continue

        results[name] = result
        print(f"[OK]   {name} finished")

    return results


def save_solution_paths(results):
    out_dir = Path("results/tables")
    out_dir.mkdir(parents=True, exist_ok=True)

    output_file = out_dir / "solution_paths.txt"

    with open(output_file, "w", encoding="utf-8") as f:
        for name, result in results.items():
            f.write(f"=== {name} ===\n")

            if not result.get("path"):
                f.write("No solution found\n\n")
                continue

            cost = result["path_cost"]
            f.write(f"Path cost: {cost} minutes\n")

            actions = result.get("actions") or []

            for i, (state, action) in enumerate(
                zip(result["path"][1:], actions), 1
            ):
                f.write(
                    f"{i:>2}. {action[0]:<5} "
                    f"{action[1]:<14} -> {state}\n"
                )

            f.write("\n")

    print("Saved:", output_file)


def main():
    print("AI THEME PARK OPTIMIZER - PHASE I")

    print("\nGenerating environment map...")
    generate_environment_map()

    print("\nRunning search algorithms...")
    results = run_all()

    if not results:
        print("No algorithm results were generated.")
        return

    print("\nProcessing algorithm results...")
    process_algorithm_results(
        results,
        show=False,
        draw_map=False
    )

    try:
        print_metrics_comparison(list(results.values()))
    except (ValueError, TypeError, KeyError) as error:
        print("Could not print comparison table:", error)

    save_solution_paths(results)

    print("\nPhase I completed successfully.")
    print("Check the results/graphs and results/tables folders.")


if __name__ == "__main__":
    main()
