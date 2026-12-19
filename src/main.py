import argparse
import sys
import importlib
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # draw to files only, avoids window problems

# Make "src" importable even if started as: python src/main.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.environment import TIME_UNIT_MINUTES
from src.visualization.integration import (
    generate_environment_map,
    process_algorithm_results,
)
from src.utils.metrics import print_metrics_comparison

# name -> (module, function). Each function takes no arguments.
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
    with open(out_dir / "solution_paths.txt", "w", encoding="utf-8") as f:
        for name, r in results.items():
            f.write(f"=== {name} ===\n")
            if not r.get("path"):
                f.write("No solution found\n\n")
                continue
            cost = r["path_cost"]
            f.write(f"Path cost: {cost} units = {cost * TIME_UNIT_MINUTES} min\n")
            actions = r.get("actions") or []
            for i, (state, action) in enumerate(zip(r["path"][1:], actions), 1):
                f.write(f"{i:>2}. {action[0]:<5} {action[1]:<14} -> {state}\n")
            f.write("\n")
    print("Saved:", out_dir / "solution_paths.txt")


def run_phase1():
    """Phase I: BFS, DFS, UCS, IDS (unchanged behaviour)."""
    print("AI THEME PARK OPTIMIZER - PHASE I")
    generate_environment_map()
    results = run_all()
    if not results:
        print("No Phase I algorithm ran. Read the messages above.")
        return {}
    process_algorithm_results(results, show=False, draw_map=False)
    try:
        print_metrics_comparison(list(results.values()))
    except (ValueError, TypeError, KeyError) as error:
        print("Could not print comparison table:", error)
    save_solution_paths(results)
    return results


def run_phase2(phase1_results, n_seeds, bonus=True):
    """Phase II: Greedy/A* (H1, H2), HC, SA, GA, comparison, graphs, tables."""
    from src import phase2_runner as p2
    from src.visualization.integration import process_phase_ii_results
    from src.utils.validation import validate_phase2_results

    print("\nAI THEME PARK OPTIMIZER - PHASE II")
    seeds = list(range(1, n_seeds + 1))
    heuristic_results = p2.run_heuristic_experiments()
    local_runs = p2.run_local_search_experiments(seeds)

    # Fail loudly if any result breaks the output format / environment rules.
    validate_phase2_results(heuristic_results, local_runs, minimum_runs=min(10, n_seeds))

    processed = process_phase_ii_results(
        heuristic_results, local_runs,
        show=False, draw_map=False, minimum_runs=min(10, n_seeds),
    )

    summaries = {name: p2.summarize_local_runs(runs) for name, runs in local_runs.items()}
    rows = p2.build_comparison_rows(phase1_results, heuristic_results, local_runs, summaries)
    saved = p2.save_phase2_outputs(heuristic_results, local_runs, summaries, rows)

    from src.visualization.all_algorithms_chart import draw_all_algorithms_summary
    draw_all_algorithms_summary(rows)

    print("\nSaved Phase II files:")
    for path in list(saved.values()) + [processed.get("summary_csv")]:
        if path:
            print("  ", path)
    print_phase2_report(rows, summaries)
    if bonus:
        print_minimax_bonus(p2.run_minimax_bonus())
    return rows


def print_phase2_report(rows, summaries):
    print("\nLOCAL SEARCH - best / mean / worst trip minutes over successful runs")
    for s in summaries.values():
        if s["successful_runs"]:
            print(f"  {s['algorithm']:<20} runs={s['n_runs']:>2} "
                  f"success={s['success_rate']:.0%} best={s['best_cost_minutes']:g} "
                  f"mean={s['mean_cost_minutes']:.1f} worst={s['worst_cost_minutes']:g} "
                  f"optimum hits={s['runs_reaching_optimum']}/{s['successful_runs']}")
        else:
            print(f"  {s['algorithm']:<20} no successful run in {s['n_runs']} seeds")


def print_minimax_bonus(rows):
    print("\nMINIMAX BONUS (+3%, optional) - Park Disruption Game, Alpha-Beta")
    for r in rows:
        mins = "cannot finish" if r["trip_minutes"] is None else f"{r['trip_minutes']:g} min"
        print(f"  MIN may close {r['closures_MIN_may_use']} path(s): value={r['game_value_units']} -> {mins}, "
              f"inside Phase I budget: {r['finishes_within_phase1_budget']}, nodes={r['nodes']}")


def main():
    parser = argparse.ArgumentParser(description="AI Theme Park Trip Optimizer")
    parser.add_argument("--phase1-only", action="store_true", help="run BFS/DFS/UCS/IDS only")
    parser.add_argument("--phase2-only", action="store_true",
                        help="skip the Phase I figures (Phase I algorithms are still run for the comparison table)")
    parser.add_argument("--no-bonus", action="store_true", help="skip the optional Minimax bonus run")
    parser.add_argument("--seeds", type=int, default=10,
                        help="number of seeds per local-search algorithm (default 10, minimum 10 for the assignment)")
    args = parser.parse_args()

    if args.phase2_only:
        phase1 = {}
        for name, (module_name, func_name) in ALGORITHMS.items():
            phase1[name] = getattr(importlib.import_module(module_name), func_name)()
    else:
        phase1 = run_phase1()
    if not args.phase1_only:
        run_phase2(phase1, args.seeds, bonus=not args.no_bonus)
    print("\nDone. Open the 'results' folder.")


if __name__ == "__main__":
    main()