
import heapq
import itertools
import time

from src.environment import INITIAL_STATE, is_goal, get_successors
from src.heuristics import get_heuristic


def astar(initial_state=INITIAL_STATE, heuristic="h1"):
    """
    A* Search using f(n) = g(n) + h(n).

    heuristic: "h1" or "h2"
    """
    started = time.perf_counter()

    h = get_heuristic(heuristic)
    sequence = itertools.count()

    initial_h = h(initial_state)

    frontier = [
        (initial_h, 0, next(sequence), initial_state)
    ]

    best_cost = {initial_state: 0}
    parent = {initial_state: None}

    nodes_generated = 1
    nodes_expanded = 0
    max_frontier_size = 1

    while frontier:
        _, cost, _, state = heapq.heappop(frontier)

        # Ignore outdated entries
        if cost != best_cost.get(state):
            continue

        if is_goal(state):
            return _build_result(
                state,
                parent,
                cost,
                nodes_generated,
                nodes_expanded,
                max_frontier_size,
                time.perf_counter() - started,
                heuristic,
            )

        nodes_expanded += 1

        for next_state, action, step_cost in get_successors(state):
            new_cost = cost + step_cost

            if new_cost < best_cost.get(next_state, float("inf")):
                is_new_state = next_state not in best_cost

                best_cost[next_state] = new_cost
                parent[next_state] = (state, action, step_cost)

                estimated_total = new_cost + h(next_state)

                heapq.heappush(
                    frontier,
                    (
                        estimated_total,
                        new_cost,
                        next(sequence),
                        next_state,
                    ),
                )

                if is_new_state:
                    nodes_generated += 1

        max_frontier_size = max(
            max_frontier_size,
            len(frontier),
        )

    return _no_solution(
        nodes_generated,
        nodes_expanded,
        max_frontier_size,
        time.perf_counter() - started,
        heuristic,
    )


def _build_result(
    goal,
    parent,
    cost,
    generated,
    expanded,
    max_frontier,
    elapsed,
    heuristic,
):
    path = []
    actions = []

    state = goal

    while state is not None:
        path.append(state)

        link = parent[state]

        if link is None:
            break

        previous, action, _ = link

        actions.append(action)
        state = previous

    path.reverse()
    actions.reverse()

    return {
        "algorithm": "A*",
        "heuristic": heuristic,
        "path": path,
        "actions": actions,
        "path_cost": cost,
        "estimated_trip_time_minutes": cost * 15,
        "nodes_generated": generated,
        "nodes_expanded": expanded,
        "max_frontier_size": max_frontier,
        "execution_time": elapsed,
        "success": True,
    }


def _no_solution(
    generated,
    expanded,
    max_frontier,
    elapsed,
    heuristic,
):
    return {
        "algorithm": "A*",
        "heuristic": heuristic,
        "path": None,
        "actions": None,
        "path_cost": None,
        "estimated_trip_time_minutes": None,
        "nodes_generated": generated,
        "nodes_expanded": expanded,
        "max_frontier_size": max_frontier,
        "execution_time": elapsed,
        "success": False,
    }


def print_result(result):
    print(f"A* Search ({result['heuristic'].upper()})")

    if not result["success"]:
        print("No valid route exists within the time budget.")
    else:
        for index, state in enumerate(result["path"]):
            if index == 0:
                print(f"Start: {state}")
            else:
                action = result["actions"][index - 1]
                print(f"  {action[0]} {action[1]} -> {state}")

        print(f"Path cost: {result['path_cost']} units")
        print(
            "Estimated trip time:",
            result["estimated_trip_time_minutes"],
            "minutes",
        )

    print("Nodes generated:", result["nodes_generated"])
    print("Nodes expanded:", result["nodes_expanded"])
    print("Maximum frontier size:", result["max_frontier_size"])
    print(f"Running time: {result['execution_time']:.6f} seconds")


if __name__ == "__main__":
    print_result(astar(heuristic="h1"))
    print()
    print_result(astar(heuristic="h2"))
