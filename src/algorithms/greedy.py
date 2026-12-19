import heapq
import itertools
import time
from src.environment import INITIAL_STATE, is_goal, get_successors

def greedy_best_first_search(heuristic, initial_state=INITIAL_STATE):
    started = time.perf_counter()

    sequence = itertools.count()
    frontier = [(heuristic(initial_state), next(sequence), initial_state)]

    parent = {initial_state: None}
    visited = set()

    nodes_generated = 1
    nodes_expanded = 0
    max_frontier_size = 1

    while frontier:
        _, _, state = heapq.heappop(frontier)

        if state in visited:
            continue

        visited.add(state)

        if is_goal(state):
            return _build_result(
                state, parent, nodes_generated, nodes_expanded,
                max_frontier_size, time.perf_counter() - started,
            )

        nodes_expanded += 1
        for next_state, action, step_cost in get_successors(state):

            if next_state not in visited and next_state not in parent:

                parent[next_state] = (state, action, step_cost)

                heapq.heappush(
                    frontier,
                    (heuristic(next_state), next(sequence), next_state)
                )

                nodes_generated += 1

        max_frontier_size = max(max_frontier_size, len(frontier))

    return _no_solution(
        nodes_generated, nodes_expanded, max_frontier_size,
        time.perf_counter() - started,
    )


def _build_result(goal, parent, generated, expanded, max_frontier, elapsed):
    path = []
    actions = []
    total_cost = 0
    state = goal

    while state is not None:
        path.append(state)

        link = parent[state]

        if link is None:
            break

        previous, action, step_cost = link

        actions.append(action)
        total_cost += step_cost

        state = previous

    path.reverse()
    actions.reverse()

    return {
        "algorithm": "Greedy Best-First Search",
        "path": path,
        "actions": actions,
        "path_cost": total_cost,
        "estimated_trip_time_minutes": total_cost * 15,
        "nodes_generated": generated,
        "nodes_expanded": expanded,
        "max_frontier_size": max_frontier,
        "execution_time": elapsed,
    }


def _no_solution(generated, expanded, max_frontier, elapsed):
    return {
        "algorithm": "Greedy Best-First Search",
        "path": None,
        "actions": None,
        "path_cost": None,
        "estimated_trip_time_minutes": None,
        "nodes_generated": generated,
        "nodes_expanded": expanded,
        "max_frontier_size": max_frontier,
        "execution_time": elapsed,
    }


def print_result(result):
    print("Greedy Best-First Search")

    if not result["path"]:
        print("No valid route exists within the time budget.")
    else:
        for index, state in enumerate(result["path"]):
            if index == 0:
                print(f"Start: {state}")
            else:
                action = result["actions"][index - 1]
                print(f"  {action[0]} {action[1]} -> {state}")

        print(f"Path cost: {result['path_cost']} units")
        print(f"Estimated trip time: {result['estimated_trip_time_minutes']} minutes")

    print(f"Nodes generated: {result['nodes_generated']}")
    print(f"Nodes expanded: {result['nodes_expanded']}")
    print(f"Maximum frontier size: {result['max_frontier_size']}")
    print(f"Running time: {result['execution_time']:.6f} seconds")
