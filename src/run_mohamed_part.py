
"""
Runs EVERYTHING that belongs to Mohamed and saves the tables the report needs.

    python -m src.run_mohamed_part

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
    INITIAL_STATE,
    TIME_LIMIT_UNITS,
    TIME_UNIT_MINUTES,
    is_goal,
    get_successors,
)
from src.environment.adversarial_game import (
    describe_action,
    failure_utility,
    horizon_for,
)
from src.heuristics import HEURISTICS
from src.algorithms.hill_climbing import (
    run_experiments,
    summarize_runs,
    save_runs,
    DEFAULT_SEEDS,
)
from src.algorithms.local_search_common import exhaustive_optimum
from src.algorithms.minimax import minimax_solve, GameAnalyzer
from tests.test_heuristics import check_heuristic, true_remaining_cost

OUT = Path("results/tables")
OUT.mkdir(parents=True, exist_ok=True)


def write_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    print("  saved", OUT / name)


def section_environment():
    print("\n[1] ENVIRONMENT REVIEW")

    seen = {INITIAL_STATE}
    queue = deque([INITIAL_STATE])
    goals = []

    while queue:
        state = queue.popleft()

        if is_goal(state):
            goals.append(state)

        for next_state, _, _ in get_successors(state):
            if next_state not in seen:
                seen.add(next_state)
                queue.append(next_state)

    print(
        f"  theoretical states : "
        f"10 x 32 x {TIME_LIMIT_UNITS + 1} = "
        f"{10 * 32 * (TIME_LIMIT_UNITS + 1)}"
    )
    print(f"  reachable states   : {len(seen)}")
    print(
        f"  goal states        : {goals} "
        f"(cost {goals[0][2]} minutes = budget {TIME_LIMIT_UNITS})"
    )
    print(
        f"  optimal cost h*(start) = "
        f"{true_remaining_cost(INITIAL_STATE)} minutes"
    )

    write_csv(
        "environment_review.csv",
        ["metric", "value"],
        [
            ["theoretical_states", 10 * 32 * (TIME_LIMIT_UNITS + 1)],
            ["reachable_states", len(seen)],
            ["goal_states", len(goals)],
            ["cost_of_every_goal_minutes", goals[0][2]],
            ["time_budget_minutes", TIME_LIMIT_UNITS],
        ],
    )


def section_heuristics():
    print("\n[2] HEURISTIC VERIFICATION (exhaustive)")

    rows = []
    start = INITIAL_STATE

    for name, heuristic in HEURISTICS.items():
        result = check_heuristic(name, heuristic)

        admissible = not result["admissibility_violations"]
        consistent = not result["consistency_violations"]

        print(
            f"  {name}: "
            f"h(start)={heuristic(start)}  "
            f"h*(start)={true_remaining_cost(start)}  "
            f"admissible={admissible} "
            f"({result['states_checked_for_admissibility']} states)  "
            f"consistent={consistent} "
            f"({result['transitions_checked']} transitions)"
        )

        rows.append([
            name,
            heuristic(start),
            true_remaining_cost(start),
            admissible,
            result["states_checked_for_admissibility"],
            consistent,
            result["transitions_checked"],
        ])

    write_csv(
        "heuristic_verification.csv",
        [
            "heuristic",
            "h_start",
            "h_star_start",
            "admissible",
            "states_checked",
            "consistent",
            "transitions_checked",
        ],
        rows,
    )


def section_hill_climbing():
    print("\n[3] HILL CLIMBING (seeds %s)" % list(DEFAULT_SEEDS))

    optimum = exhaustive_optimum()

    print(
        f"  exhaustive optimum over {optimum['n_candidates']} candidates = "
        f"{optimum['best_objective']:.0f} min, "
        f"{optimum['n_valid']} of {optimum['n_candidates']} candidates are valid"
    )

    summaries = []

    configurations = (
        ("hill_climbing", {}),
        ("hill_climbing_restarts5", {"restarts": 5}),
    )

    for tag, config in configurations:
        results = run_experiments(DEFAULT_SEEDS, config)

        save_runs(results, "results", tag)

        summary = summarize_runs(results)
        summaries.append((tag, summary))

        print(
            f"  {tag:<24} "
            f"best={summary['best_minutes']:.0f} "
            f"mean={summary['mean_minutes']:.1f} "
            f"worst={summary['worst_minutes']:.0f} "
            f"std={summary['std_minutes']:.2f} "
            f"optimum-hit={summary['runs_reaching_optimum']}/{summary['n_runs']} "
            f"evals={summary['mean_evaluations']:.0f} "
            f"time={summary['mean_time_seconds'] * 1000:.2f} ms"
        )

    write_csv(
        "hill_climbing_summary.csv",
        [
            "variant",
            "n_runs",
            "success_rate",
            "best_minutes",
            "mean_minutes",
            "worst_minutes",
            "std_minutes",
            "known_optimum_minutes",
            "runs_reaching_optimum",
            "mean_trip_minutes",
            "mean_evaluations",
            "mean_iterations",
            "mean_time_seconds",
        ],
        [
            [
                tag,
                summary["n_runs"],
                summary["success_rate"],
                summary["best_minutes"],
                f"{summary['mean_minutes']:.3f}",
                summary["worst_minutes"],
                f"{summary['std_minutes']:.3f}",
                summary["known_optimum_minutes"],
                summary["runs_reaching_optimum"],
                f"{summary['mean_minutes']:.3f}",
                f"{summary['mean_evaluations']:.1f}",
                f"{summary['mean_iterations']:.2f}",
                f"{summary['mean_time_seconds']:.6f}",
            ]
            for tag, summary in summaries
        ],
    )


def section_minimax():
    print("\n[4] MINIMAX BONUS")

    rows = []

    print(
        "  game value vs number of closures the adversary may use "
        "(horizon = budget + 60 minutes)"
    )

    for closures in (0, 1, 2):
        result = minimax_solve(
            closures,
            60,
            "alphabeta",
            True,
        )

        original_budget_result = minimax_solve(
            closures,
            0,
            "alphabeta",
            True,
        )

        guaranteed = original_budget_result["finishes_within_phase1_budget"]

        meaning = (
            "guaranteed"
            if guaranteed
            else "adversary can force failure"
        )

        rows.append([
            closures,
            result["value"],
            result["value_minutes"],
            result["finishes_within_phase1_budget"],
            meaning,
        ])

        print(
            f"   closures={closures}: "
            f"value={result['value']} "
            f"({result['value_minutes']} min) | "
            f"within {TIME_LIMIT_UNITS}-min budget? {guaranteed}"
        )

    write_csv(
        "minimax_values.csv",
        [
            "closures_MIN_may_use",
            "game_value",
            "trip_minutes",
            "within_phase1_budget",
            "meaning_for_visitor_under_original_budget",
        ],
        rows,
    )

    print("  Minimax vs Alpha-Beta (closures=1, horizon = budget + 1 minute)")

    rows = []

    for algorithm, memo in (
        ("minimax", False),
        ("alphabeta", False),
        ("minimax", True),
        ("alphabeta", True),
    ):
        result = minimax_solve(1, 1, algorithm, memo)

        rows.append([
            result["algorithm"],
            memo,
            result["value"],
            result["nodes"],
            result["cutoffs"],
            result["table_hits"],
            f"{result['execution_time_seconds']:.3f}",
        ])

        print(
            f"   {result['algorithm']:<10} "
            f"memo={str(memo):<5} "
            f"value={result['value']} "
            f"nodes={result['nodes']:>8} "
            f"cutoffs={result['cutoffs']:>6} "
            f"time={result['execution_time_seconds']:.2f}s"
        )

    write_csv(
        "minimax_vs_alphabeta.csv",
        [
            "algorithm",
            "transposition_table",
            "value",
            "nodes",
            "cutoffs",
            "table_hits",
            "seconds",
        ],
        rows,
    )

    print(
        "  first decision of the visitor: "
        "ordinary planning (0 closures) vs adversarial"
    )

    rows = []
    lines = []

    for closures in (0, 1, 2):
        analyzer = GameAnalyzer(closures, 60)

        values = [
            (describe_action(action), value)
            for action, value in analyzer.action_values(analyzer.root)
        ]

        best = [
            describe_action(action)
            for action in analyzer.best_actions(analyzer.root)
        ]

        rows.append([
            closures,
            "; ".join(f"{action}={value}" for action, value in values),
            "; ".join(best),
        ])

        print(
            f"   closures={closures}: "
            f"best first move(s) = {best} | all values = {values}"
        )

        if closures > 0:
            lines.append(
                f"=== Optimal play, MIN may close {closures} path(s) "
                f"(value {analyzer.value(analyzer.root)}) ==="
            )

            for player, action, time_after, _value in analyzer.principal_variation():
                lines.append(
                    f"{player:<3} "
                    f"{describe_action(action):<28} "
                    f"time after = {time_after} minutes"
                )

            lines.append("")

    write_csv(
        "minimax_first_move.csv",
        [
            "closures",
            "value_of_each_first_move",
            "best_first_moves",
        ],
        rows,
    )

    with open(
        OUT / "minimax_principal_variation.txt",
        "w",
        encoding="utf-8",
    ) as file:
        file.write("\n".join(lines))

    print("  saved", OUT / "minimax_principal_variation.txt")


if __name__ == "__main__":
    section_environment()
    section_heuristics()
    section_hill_climbing()
    section_minimax()

    print("\nDone. See the 'results' folder.")
