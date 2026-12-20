
"""Integration layer for Phase I and Phase II algorithms."""

from numbers import Real

from src.environment.environment import (
    INITIAL_STATE,
    get_successors,
    get_state_time_minutes,
    is_goal,
)

from src.algorithms.local_search_common import (
    evaluate_candidate,
    decode_candidate,
)

from src.visualization.visualization import (
    draw_park_map,
    draw_detailed_path,
    draw_action_timeline,
    draw_performance_comparison,
    draw_explored_states,
    draw_convergence,
    draw_local_search_comparison,
    draw_phase_ii_performance,
    save_results_table,
)

from src.utils.metrics import (
    normalize_graph_result,
    normalize_local_run,
    aggregate_local_runs,
    save_phase_ii_summary,
)


# ============================================================
# CONFIGURATION
# ============================================================

PHASE_I_ALGORITHMS = ("BFS", "DFS", "UCS", "IDS")

HEURISTIC_ALGORITHMS = ("GREEDY", "A*")
HEURISTICS = ("H1", "H2")

LOCAL_SEARCH_ALGORITHMS = (
    "HILL CLIMBING",
    "SIMULATED ANNEALING",
    "GENETIC ALGORITHM",
)

METRIC_KEYS = (
    "nodes_generated",
    "nodes_expanded",
    "max_frontier_size",
    "execution_time",
)


# ============================================================
# COMMON VALIDATION
# ============================================================

def validate_path(path):
    """Validate a full environment-state path and calculate its cost."""

    if not isinstance(path, (list, tuple)) or not path:
        return False, "Empty path", 0

    try:
        states = [tuple(state) for state in path]
    except (TypeError, ValueError):
        return False, "Invalid state format", 0

    if any(len(state) != 3 for state in states):
        return False, "Each state must have three elements", 0

    if states[0] != INITIAL_STATE:
        return False, "Path does not start at Entrance", 0

    total_cost = 0

    for step, (previous, nxt) in enumerate(
        zip(states, states[1:]), start=1
    ):
        matching = [
            cost
            for state, action, cost in get_successors(previous)
            if state == nxt
        ]

        if not matching:
            return False, f"Invalid transition at step {step}", 0

        total_cost += matching[0]

    return True, "All transitions are valid", total_cost


def _validate_metric(name, key, value):
    """Validate optional non-negative numeric metrics."""

    if value is None:
        return

    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or value < 0
    ):
        raise ValueError(f"{name}: Invalid metric {key}")


def _validate_declared_algorithm(name, raw_result):
    """Validate the algorithm name returned by an algorithm."""

    declared_name = raw_result.get("algorithm")

    if declared_name is None:
        return

    aliases = {
        "GREEDY": {
            "GREEDY",
            "GREEDY BEST-FIRST SEARCH",
        },
    }

    expected_names = aliases.get(
        name.upper(),
        {name.upper()},
    )

    actual_name = str(declared_name).strip().upper()

    if actual_name not in expected_names:
        raise ValueError(
            f"{name}: Algorithm name mismatch "
            f"(received {declared_name})"
        )


# ============================================================
# PHASE I
# ============================================================

def prepare_result(name, raw_result):
    """Normalize and validate Phase I algorithm results."""

    name = name.upper()

    if not isinstance(raw_result, dict):
        raise ValueError(f"{name}: Expected a dictionary result")

    _validate_declared_algorithm(name, raw_result)

    path = raw_result.get("path")

    if path is None or path == []:
        if raw_result.get("actions") not in (None, []):
            raise ValueError(
                f"{name}: Actions supplied without a path"
            )

        if raw_result.get("path_cost") is not None:
            raise ValueError(
                f"{name}: Cost supplied without a path"
            )

        states = []
        status = "NO_SOLUTION"
        cost = None
        minutes = None
        actions = []

    else:
        valid, message, cost = validate_path(path)

        if not valid:
            raise ValueError(f"{name}: {message}")

        states = [tuple(state) for state in path]
        actions = []

        for previous, nxt in zip(states, states[1:]):
            matches = [
                action
                for state, action, step_cost
                in get_successors(previous)
                if state == nxt
            ]
            actions.append(matches[0])

        provided_actions = raw_result.get("actions")

        if provided_actions is not None:
            if list(provided_actions) != actions:
                raise ValueError(
                    f"{name}: Actions do not match path"
                )

        provided_cost = raw_result.get("path_cost")

        if provided_cost is not None and provided_cost != cost:
            raise ValueError(
                f"{name}: Incorrect path cost"
            )

        minutes = get_state_time_minutes(states[-1])

        provided_minutes = raw_result.get(
            "estimated_trip_time_minutes"
        )

        if provided_minutes is not None:
            if provided_minutes != minutes:
                raise ValueError(
                    f"{name}: Incorrect trip time"
                )

        status = (
            "SUCCESS" if is_goal(states[-1])
            else "INCOMPLETE"
        )

    normalized = {
        "algorithm": name,
        "status": status,
        "path": states,
        "actions": actions,
        "path_cost": cost,
        "estimated_trip_time_minutes": minutes,
        "explored": raw_result.get("explored") or [],
    }

    for key in METRIC_KEYS:
        value = raw_result.get(key)
        _validate_metric(name, key, value)
        normalized[key] = value

    if "depth_limit" in raw_result:
        normalized["depth_limit"] = raw_result["depth_limit"]

    return normalized


def save_comparison_table(results):
    return save_results_table(results)


def process_algorithm_results(
    algorithm_results,
    show=False,
    draw_map=True,
):
    """Process and visualize Phase I algorithm results."""

    if not isinstance(algorithm_results, dict):
        raise ValueError(
            "Algorithm results must be a dictionary"
        )

    if draw_map:
        draw_park_map(show=show)

    processed = {}

    print("\nPHASE I ALGORITHM RESULTS")
    print("-" * 60)

    for name in PHASE_I_ALGORITHMS:
        raw = algorithm_results.get(name)

        if raw is None:
            print(f"{name}: NOT PROVIDED")
            continue

        result = prepare_result(name, raw)
        processed[name] = result

        print(
            f"{name}: {result['status']} | "
            f"Cost={result['path_cost']} | "
            f"Time={result['estimated_trip_time_minutes']} | "
            f"Expanded={result['nodes_expanded']} | "
            f"Runtime={result['execution_time']}"
        )

        if result["path"]:
            draw_detailed_path(
                result["path"],
                algorithm=name,
                show=show,
            )

            draw_action_timeline(
                result["path"],
                algorithm=name,
                show=show,
            )

            draw_explored_states(
                result,
                algorithm=name,
                show=show,
            )

    if processed:
        save_comparison_table(processed)

        draw_performance_comparison(
            processed,
            show=show,
        )

    return processed


def generate_environment_map():
    draw_park_map(show=False)


def run_all_algorithms(show=False):
    """Run the original four Phase I algorithms."""

    from src.algorithms.bfs import bfs
    from src.algorithms.dfs import dfs
    from src.algorithms.ucs import ucs
    from src.algorithms.ids import ids

    raw_results = {
        "BFS": bfs(),
        "DFS": dfs(),
        "UCS": ucs(),
        "IDS": ids(),
    }

    return process_algorithm_results(
        raw_results,
        show=show,
    )


# ============================================================
# PHASE II: HEURISTIC SEARCH
# ============================================================

def prepare_heuristic_result(
    algorithm,
    heuristic,
    raw_result,
):
    """Normalize one Greedy or A* result for H1 or H2."""

    algorithm = algorithm.strip().upper()
    heuristic = heuristic.strip().upper()

    if algorithm not in HEURISTIC_ALGORITHMS:
        raise ValueError(
            f"Unsupported heuristic-search algorithm: {algorithm}"
        )

    if heuristic not in HEURISTICS:
        raise ValueError(
            f"Unsupported heuristic: {heuristic}"
        )

    if not isinstance(raw_result, dict):
        raise ValueError(
            f"{algorithm}/{heuristic}: Expected a dictionary"
        )

    _validate_declared_algorithm(algorithm, raw_result)

    declared_heuristic = raw_result.get("heuristic")

    if declared_heuristic is not None:
        if str(declared_heuristic).strip().upper() != heuristic:
            raise ValueError(
                f"{algorithm}: Heuristic mismatch"
            )

    result = normalize_graph_result(raw_result)

    result["algorithm"] = algorithm
    result["heuristic"] = heuristic
    result["configuration"] = f"{algorithm}_{heuristic}"

    path = result["path"]

    if path:
        valid, message, actual_cost = validate_path(path)

        if not valid:
            raise ValueError(
                f"{algorithm}/{heuristic}: {message}"
            )

        states = [tuple(state) for state in path]

        if result["path_cost"] is not None:
            if result["path_cost"] != actual_cost:
                raise ValueError(
                    f"{algorithm}/{heuristic}: Incorrect path cost"
                )

        result["path"] = states
        result["path_cost"] = actual_cost
        result["estimated_trip_time_minutes"] = (
            get_state_time_minutes(states[-1])
        )

        result["status"] = (
            "SUCCESS" if is_goal(states[-1])
            else "INCOMPLETE"
        )

    else:
        result["status"] = "NO_SOLUTION"
        result["path_cost"] = None
        result["estimated_trip_time_minutes"] = None

    for key in METRIC_KEYS:
        _validate_metric(
            result["configuration"],
            key,
            result.get(key),
        )

    return result


def process_heuristic_results(
    heuristic_results,
    show=False,
    draw_map=False,
):
    """Process Greedy and A* results using H1 and H2."""

    if not isinstance(heuristic_results, dict):
        raise ValueError(
            "Heuristic results must be a dictionary"
        )

    if draw_map:
        draw_park_map(show=show)

    processed = {}

    print("\nPHASE II - HEURISTIC SEARCH")
    print("-" * 60)

    for algorithm in HEURISTIC_ALGORITHMS:
        algorithm_results = heuristic_results.get(
            algorithm,
            {},
        )

        for heuristic in HEURISTICS:
            raw = algorithm_results.get(heuristic)

            if raw is None:
                print(
                    f"{algorithm}/{heuristic}: NOT PROVIDED"
                )
                continue

            result = prepare_heuristic_result(
                algorithm,
                heuristic,
                raw,
            )

            key = result["configuration"]
            processed[key] = result

            print(
                f"{key}: {result['status']} | "
                f"Cost={result['path_cost']} | "
                f"Expanded={result['nodes_expanded']} | "
                f"Runtime={result['execution_time']}"
            )

            if result["path"]:
                draw_detailed_path(
                    result["path"],
                    algorithm=key,
                    show=show,
                )

                draw_action_timeline(
                    result["path"],
                    algorithm=key,
                    show=show,
                )

                draw_explored_states(
                    result,
                    algorithm=key,
                    show=show,
                )

    return processed


# ============================================================
# PHASE II: LOCAL SEARCH
# ============================================================

def prepare_local_search_run(
    algorithm,
    raw_result,
):
    """Normalize and validate one local-search run."""

    algorithm = algorithm.strip().upper()

    if algorithm not in LOCAL_SEARCH_ALGORITHMS:
        raise ValueError(
            f"Unsupported local-search algorithm: {algorithm}"
        )

    if not isinstance(raw_result, dict):
        raise ValueError(
            f"{algorithm}: Expected a dictionary"
        )

    _validate_declared_algorithm(algorithm, raw_result)

    result = normalize_local_run(raw_result)
    result["algorithm"] = algorithm

    if result["seed"] is None:
        raise ValueError(
            f"{algorithm}: Every run must provide a seed"
        )

    solution = result["best_solution"]

    if solution:
        valid, message, actual_cost = validate_path(solution)

        if not valid:
            raise ValueError(
                f"{algorithm}: Invalid best_solution: {message}"
            )

        result["best_solution"] = [
            tuple(state) for state in solution
        ]

        if result["best_cost"] is None:
            result["best_cost"] = actual_cost

        elif result["best_cost"] != actual_cost:
            raise ValueError(
                f"{algorithm}: best_cost does not match best_solution"
            )

    # The local-search solution is a permutation of attractions.
    # Recalculate exact duration from the shared objective model.
    # Do not use get_state_time_minutes() for local-search trip duration.
    candidate = raw_result.get("solution")

    if candidate is not None:
        candidate = tuple(candidate)

        decoded = decode_candidate(candidate)
        evaluation = evaluate_candidate(candidate)

        if solution:
            decoded_path = [
                tuple(state) for state in decoded["states"]
            ]

            if decoded_path != result["best_solution"]:
                raise ValueError(
                    f"{algorithm}: Candidate and best_solution path mismatch"
                )

        result["path_cost_minutes"] = decoded["minutes"]
        result["objective_value"] = evaluation.objective

    if result["status"] == "SUCCESS":
        if result["best_cost"] is None:
            raise ValueError(
                f"{algorithm}: Successful run has no best_cost"
            )

        if not solution:
            raise ValueError(
                f"{algorithm}: Successful run has no best_solution"
            )

        if result["path_cost_minutes"] is None:
            raise ValueError(
                f"{algorithm}: Successful run has no exact trip duration"
            )

    for key in (
        "best_cost",
        "path_cost_minutes",
        "objective_value",
        "iterations",
        "execution_time",
    ):
        _validate_metric(
            algorithm,
            key,
            result.get(key),
        )

    return result


def process_local_search_results(
    local_search_runs,
    minimum_runs=10,
):
    """Normalize and aggregate repeated local-search runs."""

    if not isinstance(local_search_runs, dict):
        raise ValueError(
            "Local-search runs must be a dictionary"
        )

    if minimum_runs < 1:
        raise ValueError(
            "minimum_runs must be at least 1"
        )

    processed_runs = {}
    summaries = {}

    print("\nPHASE II - LOCAL SEARCH")
    print("-" * 60)

    for algorithm in LOCAL_SEARCH_ALGORITHMS:
        raw_runs = local_search_runs.get(algorithm)

        if raw_runs is None:
            print(f"{algorithm}: NOT PROVIDED")
            continue

        if not isinstance(raw_runs, (list, tuple)):
            raise ValueError(
                f"{algorithm}: Runs must be a list or tuple"
            )

        if len(raw_runs) < minimum_runs:
            raise ValueError(
                f"{algorithm}: Expected at least {minimum_runs} runs, "
                f"received {len(raw_runs)}"
            )

        normalized_runs = [
            prepare_local_search_run(algorithm, run)
            for run in raw_runs
        ]

        seeds = [
            run["seed"]
            for run in normalized_runs
        ]

        if len(seeds) != len(set(seeds)):
            raise ValueError(
                f"{algorithm}: Duplicate seeds detected"
            )

        summary = aggregate_local_runs(
            normalized_runs,
            algorithm=algorithm,
        )

        processed_runs[algorithm] = normalized_runs
        summaries[algorithm] = summary

        cost_stats = summary["best_cost_stats"]
        trip_stats = summary["path_cost_minutes_stats"]

        print(
            f"{algorithm}: "
            f"Runs={summary['total_runs']} | "
            f"Successful={summary['successful_runs']} | "
            f"Success Rate={summary['success_rate']:.1%} | "
            f"Mean Best Cost={cost_stats['mean']} | "
            f"Mean Trip Duration={trip_stats['mean']} minutes | "
            f"Best Cost={cost_stats['min']}"
        )

    return {
        "runs": processed_runs,
        "summaries": summaries,
    }


# ============================================================
# PHASE II: COMPLETE PIPELINE
# ============================================================

def process_phase_ii_results(
    heuristic_results,
    local_search_runs,
    show=False,
    draw_map=True,
    save=True,
    minimum_runs=10,
):
    """
    Process all Phase II results and generate visualizations.

    The algorithms must be executed separately. This function
    receives their actual output dictionaries.
    """

    if draw_map:
        draw_park_map(show=show)

    graph_results = process_heuristic_results(
        heuristic_results,
        show=show,
        draw_map=False,
    )

    local_results = process_local_search_results(
        local_search_runs,
        minimum_runs=minimum_runs,
    )

    local_runs = local_results["runs"]
    local_summaries = local_results["summaries"]

    # One convergence graph per local-search algorithm.
    for algorithm, runs in local_runs.items():
        draw_convergence(
            runs,
            algorithm=algorithm,
            show=show,
            save=save,
        )

    # Separate comparison of graph-search and local-search metrics.
    draw_phase_ii_performance(
        graph_results=graph_results,
        local_summaries=local_summaries,
        show=show,
        save=save,
    )

    output_path = None

    if save:
        output_path = save_phase_ii_summary(
            graph_results=graph_results.values(),
            local_summaries=local_summaries.values(),
        )

        print(
            f"\nPhase II summary saved: {output_path}"
        )

    return {
        "graph_results": graph_results,
        "local_runs": local_runs,
        "local_summaries": local_summaries,
        "summary_csv": output_path,
    }


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_all_algorithms(show=False)
