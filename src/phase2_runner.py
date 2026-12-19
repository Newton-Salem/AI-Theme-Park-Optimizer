"""
Phase II integration hub (Person 5 - Sama).

This module does three things and nothing else:

1. ADAPTERS   - turn the raw output of the five Phase II algorithms into the
                OFFICIAL Phase II output format (see README, "Output format"):
                  Greedy / A*   : algorithm, heuristic, status, path, actions,
                                  path_cost, nodes_generated, nodes_expanded,
                                  max_frontier_size, execution_time, explored
                  local search  : algorithm, seed, status, best_solution,
                                  best_cost, convergence_history, iterations,
                                  execution_time
   The algorithm files themselves are NOT rewritten; they keep their own
   return values and the adapters translate them.
2. EXPERIMENTS - run Greedy/A* with H1 and H2, and HC/SA/GA once per seed
                (>= 10 distinct seeds), keeping every raw run.
3. COMPARISON - build the nine-algorithm comparison table and the
                best / average / worst summary of every stochastic algorithm.

Cost units (important, see docs/changes_since_phase1.md, finding F1)
--------------------------------------------------------------------
* path_cost / best_cost_units : 15-minute units (Phase I convention). Every
  valid trip costs exactly 14 units, so units cannot separate valid trips.
* best_cost of LOCAL SEARCH is in units too (so Ahmed's integration.py accepts it
  unchanged); best_cost_minutes and convergence_history are EXACT trip MINUTES
  (queue + ride + exact walking). Minutes are the objective the three methods
  minimise and the only value that can show convergence.
"""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

from src.environment.environment import (
    INITIAL_STATE,
    PARK_GRAPH,
    TIME_UNIT_MINUTES,
    get_service_minutes,
)
from src.algorithms.local_search_common import (
    candidate_objective,
    exhaustive_optimum,
    get_neighbors,
)
from src.heuristics import get_heuristic

DEFAULT_SEEDS = tuple(range(1, 11))          # 10 distinct seeds (>= 10 required)
HEURISTIC_LABELS = ("H1", "H2")

RESULTS_DIR = Path("results")
TABLE_DIR = RESULTS_DIR / "tables"
RAW_DIR = RESULTS_DIR / "raw_runs"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def exact_trip_minutes(path, actions):
    """Exact minutes of a decoded trip (walking minutes + queue + ride)."""
    minutes = 0
    for previous, (kind, target) in zip(path, actions):
        if kind == "MOVE":
            minutes += PARK_GRAPH[previous[0]][target]
        else:                                   # VISIT
            minutes += get_service_minutes(target)
    return minutes


def _status(success):
    return "SUCCESS" if success else "NO_SOLUTION"


# ---------------------------------------------------------------------------
# 1a. Greedy / A* adapter  (official format)
# ---------------------------------------------------------------------------
def run_heuristic_search(algorithm, heuristic, initial_state=INITIAL_STATE):
    """
    Run Greedy ("GREEDY") or A* ("A*") with "H1" or "H2" and return one dict in
    the official Phase II format.
    """
    algorithm, heuristic = algorithm.upper(), heuristic.upper()
    if algorithm not in ("GREEDY", "A*") or heuristic not in HEURISTIC_LABELS:
        raise ValueError(f"Unsupported combination: {algorithm}/{heuristic}")

    # Greedy and A* call get_successors() exactly once per EXPANDED state and do
    # not return the expanded states themselves. To fill the official `explored`
    # field WITHOUT editing their files, we wrap get_successors in their module
    # namespace for the duration of the call and record its arguments.
    explored = []
    if algorithm == "GREEDY":
        import src.algorithms.greedy as module
        search = lambda: module.greedy_best_first_search(
            get_heuristic(heuristic.lower()), initial_state)
    else:
        import src.algorithms.astar as module
        search = lambda: module.astar(initial_state, heuristic.lower())

    original = module.get_successors

    def recording_get_successors(state):
        explored.append(tuple(state))
        return original(state)

    module.get_successors = recording_get_successors
    try:
        raw = search()
    finally:
        module.get_successors = original

    success = bool(raw.get("path"))
    path = [tuple(s) for s in raw["path"]] if success else []
    actions = [tuple(a) for a in raw["actions"]] if success else []
    return {
        "algorithm": algorithm,
        "heuristic": heuristic,
        "status": _status(success),
        "path": path,
        "actions": actions,
        "path_cost": raw["path_cost"],
        "estimated_trip_time_minutes": (
            raw["path_cost"] * TIME_UNIT_MINUTES if success else None),
        "exact_trip_minutes": exact_trip_minutes(path, actions) if success else None,
        "nodes_generated": raw["nodes_generated"],
        "nodes_expanded": raw["nodes_expanded"],
        "max_frontier_size": raw["max_frontier_size"],
        "execution_time": raw["execution_time"],
        "explored": explored,
    }


# ---------------------------------------------------------------------------
# 1b. Local-search adapter  (official format)
# ---------------------------------------------------------------------------
LOCAL_SEARCH_NAMES = ("HILL CLIMBING", "SIMULATED ANNEALING", "GENETIC ALGORITHM")


def _local_search_function(name):
    name = name.upper()
    if name == "HILL CLIMBING":
        from src.algorithms.hill_climbing import hill_climbing
        return lambda seed, config: hill_climbing(seed=seed, config=config)
    if name == "SIMULATED ANNEALING":
        from src.algorithms.simulated_anneling import simulated_annealing
        return lambda seed, config: simulated_annealing(seed=seed, config=config)
    if name == "GENETIC ALGORITHM":
        from src.algorithms.genetic_algorithm import genetic_algorithm
        return lambda seed, config: genetic_algorithm(seed=seed, config=config)
    raise ValueError(f"Unsupported local-search algorithm: {name}")


def run_local_search(algorithm, seed, config=None):
    """
    One independent, reproducible run of HC / SA / GA in the official format.

    best_solution        : full Phase I environment states of the decoded trip
    best_cost            : trip cost in 15-minute units (Phase I convention; this is
                           what Ahmed's integration.py validates against best_solution)
    best_cost_minutes    : the same trip in exact minutes = the objective the three
                           methods minimise (the only value that separates valid trips)
    convergence_history  : best-so-far OBJECTIVE in exact minutes, one value per
                           iteration (HC / SA) or generation (GA); never worsens.
                           An invalid start shows as a value >= 1000 (penalty).
    """
    algorithm = algorithm.upper()
    raw = _local_search_function(algorithm)(seed, config)

    success = bool(raw["success"])
    history = [float(v) for v in raw["history"]]
    return {
        "algorithm": algorithm,
        "seed": seed,
        "status": _status(success),
        "best_solution": [tuple(s) for s in raw["path"]] if success else [],
        "best_cost": raw["path_cost"] if success else None,
        "best_cost_minutes": float(raw["objective_value"]) if success else None,
        "convergence_history": history,
        "iterations": raw["iterations"],
        "execution_time": raw["execution_time_seconds"],
        # extra, documented fields (not required by the official format)
        "evaluations": raw["evaluations"],
        "visit_order": list(raw["solution"]),
        "actions": [tuple(a) for a in raw["actions"]] if success else [],
        "configuration": raw["configuration"],
    }


def run_local_search_experiments(seeds=DEFAULT_SEEDS, configs=None):
    """{algorithm: [one official-format run per seed]}; seeds must be distinct."""
    seeds = list(seeds)
    if len(seeds) != len(set(seeds)):
        raise ValueError("Seeds must be distinct.")
    configs = configs or {}
    return {
        name: [run_local_search(name, s, configs.get(name)) for s in seeds]
        for name in LOCAL_SEARCH_NAMES
    }


def run_heuristic_experiments():
    """{"GREEDY": {"H1": result, "H2": result}, "A*": {...}} - official format."""
    return {
        algo: {h: run_heuristic_search(algo, h) for h in HEURISTIC_LABELS}
        for algo in ("GREEDY", "A*")
    }


# ---------------------------------------------------------------------------
# 2. Aggregation: best / average / worst  (minimisation: best = lowest)
# ---------------------------------------------------------------------------
def summarize_local_runs(runs):
    """
    best / mean / worst / std of best_cost (exact minutes) over SUCCESSFUL runs.
    Failed runs (no valid trip) are excluded from the cost statistics but are
    counted in success_rate and failed_runs, so they are never hidden.
    """
    known_optimum = exhaustive_optimum()["best_objective"]
    ok = [r for r in runs if r["status"] == "SUCCESS"]
    costs = [r["best_cost_minutes"] for r in ok]
    return {
        "algorithm": runs[0]["algorithm"],
        "n_runs": len(runs),
        "seeds": [r["seed"] for r in runs],
        "successful_runs": len(ok),
        "failed_runs": len(runs) - len(ok),
        "success_rate": len(ok) / len(runs),
        "best_cost_minutes": min(costs) if costs else None,
        "mean_cost_minutes": statistics.mean(costs) if costs else None,
        "worst_cost_minutes": max(costs) if costs else None,
        "std_cost_minutes": statistics.pstdev(costs) if costs else None,
        "known_optimum_minutes": known_optimum,
        "runs_reaching_optimum": sum(1 for c in costs if c == known_optimum),
        "mean_units": statistics.mean(r["best_cost"] for r in ok) if ok else None,
        "mean_iterations": statistics.mean(r["iterations"] for r in runs),
        "mean_evaluations": statistics.mean(r["evaluations"] for r in runs),
        "mean_time_seconds": statistics.mean(r["execution_time"] for r in runs),
        "worst_time_seconds": max(r["execution_time"] for r in runs),
    }


# ---------------------------------------------------------------------------
# 3. Nine-algorithm comparison table
# ---------------------------------------------------------------------------
# Theory (finite state space, closed set / depth limits as implemented):
#   complete : finds a goal whenever one exists
#   optimal  : GUARANTEED lowest cost under the stated cost model
THEORY = {
    "BFS": ("Yes", "No - minimises depth (number of actions), not cost; actions cost 1-2 units"),
    "DFS": ("Yes", "No"),
    "UCS": ("Yes", "Yes - uniform-cost expansion order, all step costs > 0"),
    "IDS": ("Yes", "No - minimises depth, not cost"),
    "GREEDY": ("Yes", "No - ignores g(n)"),
    "A*": ("Yes", "Yes - h1 and h2 are admissible and consistent (docs/heuristics.md)"),
    "HILL CLIMBING": ("No", "No - can stop in a local optimum"),
    "SIMULATED ANNEALING": ("No", "No - only converges in probability for a slow enough schedule"),
    "GENETIC ALGORITHM": ("No", "No - stochastic, no guarantee"),
}


def _local_memory_proxy(name, runs):
    """
    Peak number of candidate solutions held at once (the local-search analogue
    of max_frontier_size; it is NOT the same quantity - see README):
      HC  : current + all neighbours scored in one step
      SA  : current + proposed neighbour + best-so-far = 3
      GA  : current population + next population = 2 * population_size
    """
    if name == "HILL CLIMBING":
        return 1 + max(len(get_neighbors(tuple(r["visit_order"]))) for r in runs)
    if name == "SIMULATED ANNEALING":
        return 3
    return 2 * runs[0]["configuration"]["population_size"]


def build_comparison_rows(phase1_results, heuristic_results, local_runs, local_summaries):
    """
    One row per configuration: 4 Phase I + Greedy(H1,H2) + A*(H1,H2) + HC + SA + GA.
    N/A (blank) is used where a metric does not exist for that family.
    """
    optimum_minutes = exhaustive_optimum()["best_objective"]
    rows = []

    def graph_row(name, variant, r, category):
        success = bool(r.get("path"))
        path = r.get("path") or []
        actions = r.get("actions") or []
        exact = exact_trip_minutes(path, actions) if success else None
        complete, optimal = THEORY[name]
        return {
            "algorithm": name, "variant": variant, "category": category,
            "status": _status(success),
            "runs": 1, "success_rate": 1.0 if success else 0.0,
            "cost_units": r.get("path_cost"),
            "cost_minutes_exact": exact,
            "best_cost_minutes": "", "mean_cost_minutes": "", "worst_cost_minutes": "",
            "std_cost_minutes": "",
            "execution_time_s": r.get("execution_time"),
            "memory_proxy": r.get("max_frontier_size"),
            "memory_proxy_meaning": "max_frontier_size (nodes)",
            "nodes_generated": r.get("nodes_generated"),
            "nodes_expanded": r.get("nodes_expanded"),
            "iterations": "", "evaluations": "",
            "complete": complete, "optimal_guaranteed": optimal,
            "gap_to_best_known_minutes": (exact - optimum_minutes) if success else "",
            "optimal_observed": (
                "Optimal in units (14 = only possible valid cost); "
                f"{exact - optimum_minutes:+g} min vs best-known {optimum_minutes:g} min"
            ) if success else "N/A",
        }

    for name in ("BFS", "DFS", "UCS", "IDS"):
        if name in phase1_results:
            rows.append(graph_row(name, "-", phase1_results[name], "UNINFORMED"))

    for algo in ("GREEDY", "A*"):
        for h in HEURISTIC_LABELS:
            r = heuristic_results.get(algo, {}).get(h)
            if r is not None:
                rows.append(graph_row(algo, h, r, "INFORMED"))

    for name in LOCAL_SEARCH_NAMES:
        runs, s = local_runs[name], local_summaries[name]
        complete, optimal = THEORY[name]
        rows.append({
            "algorithm": name, "variant": f"{s['n_runs']} seeds", "category": "LOCAL",
            "status": "SUCCESS" if s["successful_runs"] else "NO_SOLUTION",
            "runs": s["n_runs"], "success_rate": s["success_rate"],
            "cost_units": s["mean_units"],
            "cost_minutes_exact": s["mean_cost_minutes"],
            "best_cost_minutes": s["best_cost_minutes"],
            "mean_cost_minutes": s["mean_cost_minutes"],
            "worst_cost_minutes": s["worst_cost_minutes"],
            "std_cost_minutes": s["std_cost_minutes"],
            "execution_time_s": s["mean_time_seconds"],
            "memory_proxy": _local_memory_proxy(name, runs),
            "memory_proxy_meaning": "peak candidates held (not comparable 1:1 with frontier nodes)",
            "nodes_generated": "", "nodes_expanded": "",
            "iterations": s["mean_iterations"], "evaluations": s["mean_evaluations"],
            "complete": complete, "optimal_guaranteed": optimal,
            "gap_to_best_known_minutes": (
                s["mean_cost_minutes"] - optimum_minutes) if s["successful_runs"] else "",
            "optimal_observed": (
                f"{s['runs_reaching_optimum']}/{s['successful_runs']} runs reach "
                f"{optimum_minutes:g} min") if s["successful_runs"] else "N/A",
        })
    return rows


# ---------------------------------------------------------------------------
# 4. Saving (raw per-run records are always kept, not only averages)
# ---------------------------------------------------------------------------
def _write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def save_phase2_outputs(heuristic_results, local_runs, local_summaries, comparison_rows):
    """Write the raw JSON, per-run CSV, summary CSV and comparison CSV."""
    saved = {}

    # raw JSON (full states, histories, configurations)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    saved["local_json"] = RAW_DIR / "local_search_runs.json"
    saved["local_json"].write_text(json.dumps(local_runs, indent=1, default=list), encoding="utf-8")
    saved["heuristic_json"] = RAW_DIR / "heuristic_search_runs.json"
    saved["heuristic_json"].write_text(
        json.dumps(heuristic_results, indent=1, default=list), encoding="utf-8")

    # one row per seed/run
    run_rows = []
    for name in LOCAL_SEARCH_NAMES:
        for r in local_runs[name]:
            run_rows.append({
                "algorithm": name, "seed": r["seed"], "status": r["status"],
                "best_cost_minutes": r["best_cost_minutes"], "best_cost_units": r["best_cost"],
                "iterations": r["iterations"], "evaluations": r["evaluations"],
                "execution_time_s": f"{r['execution_time']:.6f}",
                "visit_order": " > ".join(r["visit_order"]),
                "first_history_value": r["convergence_history"][0],
                "final_history_value": r["convergence_history"][-1],
                "configuration": json.dumps(r["configuration"], sort_keys=True),
            })
    saved["runs_csv"] = _write_csv(TABLE_DIR / "local_search_runs.csv", run_rows)

    # best / average / worst
    summary_rows = []
    for name in LOCAL_SEARCH_NAMES:
        row = dict(local_summaries[name])
        row["seeds"] = " ".join(str(s) for s in row["seeds"])
        summary_rows.append(row)
    saved["summary_csv"] = _write_csv(TABLE_DIR / "local_search_summary.csv", summary_rows)

    saved["comparison_csv"] = _write_csv(
        TABLE_DIR / "all_algorithms_comparison.csv", comparison_rows)
    return saved


# ---------------------------------------------------------------------------
# 5. Optional Minimax bonus (+3%) - Mohamed's Park Disruption Game
# ---------------------------------------------------------------------------
def run_minimax_bonus(max_closures=2):
    """
    Run Mohamed's Alpha-Beta solver for 0..max_closures closures and return one
    row per setting. This only CALLS src/algorithms/minimax.py (unchanged).
    """
    from src.algorithms.minimax import minimax_solve

    rows = []
    for k in range(max_closures + 1):
        r = minimax_solve(closures=k, algorithm="alphabeta", use_memo=True)
        rows.append({
            "closures_MIN_may_use": k,
            "algorithm": r["algorithm"],
            "game_value_units": r["value"],
            "trip_minutes": r["value_minutes"],
            "finishes_within_phase1_budget": r["finishes_within_phase1_budget"],
            "nodes": r["nodes"], "cutoffs": r["cutoffs"],
            "execution_time_s": r["execution_time_seconds"],
        })
    _write_csv(TABLE_DIR / "minimax_bonus_summary.csv", rows)
    return rows
