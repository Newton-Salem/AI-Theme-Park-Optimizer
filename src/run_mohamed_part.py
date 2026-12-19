"""
Runs EVERYTHING that belongs to Mohamed and saves the tables the report needs.

    python src/run_mohamed_part.py

Sections
  1. Environment review facts (finding F1 etc.)
  2. Heuristic verification: admissibility / consistency on the whole state space
  3. Hill Climbing: >= 10 seeded runs, plain and with random restarts
  4. Minimax bonus: game values, Minimax vs Alpha-Beta, optimal play

Output: results/tables/*.csv, results/tables/*.txt, results/raw_runs/*.json
"""
import csv
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.environment import (
    INITIAL_STATE, TIME_LIMIT_UNITS, TIME_UNIT_MINUTES, is_goal, get_successors,
)
from src.environment.adversarial_game import describe_action
from src.heuristics import HEURISTICS
from src.algorithms.hill_climbing import run_experiments, summarize_runs, save_runs, DEFAULT_SEEDS
from src.algorithms.local_search_common import exhaustive_optimum
from src.algorithms.minimax import minimax_solve, GameAnalyzer
from tests.test_heuristics import check_heuristic, true_remaining_cost

OUT = Path("results/tables")
OUT.mkdir(parents=True, exist_ok=True)


def write_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("  saved", OUT / name)


def section_environment():
    print("\n[1] ENVIRONMENT REVIEW")
    seen, queue, goals = {INITIAL_STATE}, deque([INITIAL_STATE]), []
    while queue:
        s = queue.popleft()
        if is_goal(s):
            goals.append(s)
        for ns, _, _ in get_successors(s):
            if ns not in seen:
                seen.add(ns)
                queue.append(ns)
    print(f"  theoretical states : 10 x 32 x {TIME_LIMIT_UNITS + 1} = {10 * 32 * (TIME_LIMIT_UNITS + 1)}")
    print(f"  reachable states   : {len(seen)}")
    print(f"  goal states        : {goals}  (cost {goals[0][2]} units = budget {TIME_LIMIT_UNITS})")
    print(f"  optimal cost h*(start) = {true_remaining_cost(INITIAL_STATE)} units")
    write_csv("environment_review.csv", ["metric", "value"], [
        ["theoretical_states", 10 * 32 * (TIME_LIMIT_UNITS + 1)],
        ["reachable_states", len(seen)],
        ["goal_states", len(goals)],
        ["cost_of_every_goal_units", goals[0][2]],
        ["time_budget_units", TIME_LIMIT_UNITS],
    ])


def section_heuristics():
    print("\n[2] HEURISTIC VERIFICATION (exhaustive)")
    rows = []
    start = INITIAL_STATE
    for name, h in HEURISTICS.items():
        r = check_heuristic(name, h)
        adm = not r["admissibility_violations"]
        con = not r["consistency_violations"]
        print(f"  {name}: h(start)={h(start)}  h*(start)={true_remaining_cost(start)}  "
              f"admissible={adm} ({r['states_checked_for_admissibility']} states)  "
              f"consistent={con} ({r['transitions_checked']} transitions)")
        rows.append([name, h(start), true_remaining_cost(start), adm,
                     r["states_checked_for_admissibility"], con, r["transitions_checked"]])
    write_csv("heuristic_verification.csv",
              ["heuristic", "h_start", "h_star_start", "admissible", "states_checked",
               "consistent", "transitions_checked"], rows)


def section_hill_climbing():
    print("\n[3] HILL CLIMBING (seeds %s)" % list(DEFAULT_SEEDS))
    opt = exhaustive_optimum()
    print(f"  exhaustive optimum over 120 candidates = {opt['best_objective']:.0f} min, "
          f"{opt['n_valid']} of {opt['n_candidates']} candidates are valid")
    summaries = []
    for tag, cfg in (("hill_climbing", {}), ("hill_climbing_restarts5", {"restarts": 5})):
        results = run_experiments(DEFAULT_SEEDS, cfg)
        save_runs(results, "results", tag)
        s = summarize_runs(results)
        summaries.append((tag, s))
        print(f"  {tag:<24} best={s['best_minutes']:.0f} mean={s['mean_minutes']:.1f} worst={s['worst_minutes']:.0f} "
              f"std={s['std_minutes']:.2f} optimum-hit={s['runs_reaching_optimum']}/{s['n_runs']} "
              f"evals={s['mean_evaluations']:.0f} time={s['mean_time_seconds'] * 1000:.2f} ms")
    write_csv("hill_climbing_summary.csv",
              ["variant", "n_runs", "success_rate", "best_min", "mean_min", "worst_min", "std_min",
               "known_optimum_min", "runs_reaching_optimum", "mean_units", "mean_evaluations",
               "mean_iterations", "mean_time_seconds"],
              [[t, s["n_runs"], s["success_rate"], s["best_minutes"], f"{s['mean_minutes']:.3f}",
                s["worst_minutes"], f"{s['std_minutes']:.3f}", s["known_optimum_minutes"],
                s["runs_reaching_optimum"], s["mean_units"], f"{s['mean_evaluations']:.1f}",
                f"{s['mean_iterations']:.2f}", f"{s['mean_time_seconds']:.6f}"] for t, s in summaries])


def section_minimax():
    print("\n[4] MINIMAX BONUS")
    rows = []
    print("  game value vs number of closures the adversary may use (horizon = budget + 4 units)")
    for k in (0, 1, 2):
        r = minimax_solve(k, 4, "alphabeta", True)
        r0 = minimax_solve(k, 0, "alphabeta", True)       # same game but with the ORIGINAL budget only
        rows.append([k, r["value"], r["value_minutes"], r["finishes_within_phase1_budget"],
                     "guaranteed" if r0["value"] != -100 else "adversary can force failure"])
        print(f"   closures={k}: value={r['value']} ({r['value_minutes']} min) | "
              f"within 210-min budget? {r0['value'] != -100}")
    write_csv("minimax_values.csv",
              ["closures_MIN_may_use", "game_value_units", "trip_minutes", "within_phase1_budget_14_units",
               "meaning_for_visitor_under_original_budget"], rows)

    print("  Minimax vs Alpha-Beta (closures=1, horizon = budget + 1)")
    rows = []
    for alg, memo in (("minimax", False), ("alphabeta", False), ("minimax", True), ("alphabeta", True)):
        r = minimax_solve(1, 1, alg, memo)
        rows.append([r["algorithm"], memo, r["value"], r["nodes"], r["cutoffs"], r["table_hits"],
                     f"{r['execution_time_seconds']:.3f}"])
        print(f"   {r['algorithm']:<10} memo={str(memo):<5} value={r['value']} nodes={r['nodes']:>8} "
              f"cutoffs={r['cutoffs']:>6} time={r['execution_time_seconds']:.2f}s")
    write_csv("minimax_vs_alphabeta.csv",
              ["algorithm", "transposition_table", "value", "nodes", "cutoffs", "table_hits", "seconds"], rows)

    print("  first decision of the visitor: ordinary planning (0 closures) vs adversarial")
    rows, lines = [], []
    for k in (0, 1, 2):
        g = GameAnalyzer(k, 4)
        vals = [(describe_action(a), v) for a, v in g.action_values(g.root)]
        best = [describe_action(a) for a in g.best_actions(g.root)]
        rows.append([k, "; ".join(f"{a}={v}" for a, v in vals), "; ".join(best)])
        print(f"   closures={k}: best first move(s) = {best}  | all values = {vals}")
        if k > 0:
            lines.append(f"=== Optimal play, MIN may close {k} path(s) (value {g.value(g.root)}) ===")
            for player, action, t, _v in g.principal_variation():
                lines.append(f"{player:<3} {describe_action(action):<28} time after = {t} units ({t * TIME_UNIT_MINUTES} min)")
            lines.append("")
    write_csv("minimax_first_move.csv", ["closures", "value_of_each_first_move", "best_first_moves"], rows)
    with open(OUT / "minimax_principal_variation.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  saved", OUT / "minimax_principal_variation.txt")


if __name__ == "__main__":
    section_environment()
    section_heuristics()
    section_hill_climbing()
    section_minimax()
    print("\nDone. See the 'results' folder.")
