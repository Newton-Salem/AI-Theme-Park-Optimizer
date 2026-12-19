import heapq
import itertools
import time
from src.environment.environment import INITIAL_STATE, is_goal, get_successors

def greedy_best_first_search(heuristic, initial_state=INITIAL_STATE):
    start_time = time.perf_counter()

    counter = itertools.count()
    frontier = [(heuristic(initial_state), next(counter), initial_state)]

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
            return build_result(
                state,
                parent,
                nodes_generated,
                nodes_expanded,
                max_frontier_size,
                time.perf_counter() - start_time
            )

        nodes_expanded += 1

        for next_state, action, step_cost in get_successors(state):
            if next_state not in visited and next_state not in parent:
                parent[next_state] = (state, action, step_cost)

                heapq.heappush(
                    frontier,
                    (heuristic(next_state), next(counter), next_state)
                )

                nodes_generated += 1

        max_frontier_size = max(max_frontier_size, len(frontier))

    return no_solution(
        nodes_generated,
        nodes_expanded,
        max_frontier_size,
        time.perf_counter() - start_time
    )


def build_result(goal, parent, generated, expanded, max_frontier, elapsed):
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
        "execution_time": elapsed
    }


def no_solution(generated, expanded, max_frontier, elapsed):
    return {
        "algorithm": "Greedy Best-First Search",
        "path": None,
        "actions": None,
        "path_cost": None,
        "estimated_trip_time_minutes": None,
        "nodes_generated": generated,
        "nodes_expanded": expanded,
        "max_frontier_size": max_frontier,
        "execution_time": elapsed
    }


def print_result(result):
    print("\nGreedy Best-First Search")

    if result["path"] is None:
        print("No valid route found.")
    else:
        for i, state in enumerate(result["path"]):
            if i == 0:
                print("Start:", state)
            else:
                action = result["actions"][i - 1]
                print(action[0], action[1], "->", state)

        print("Path cost:", result["path_cost"], "units")
        print("Trip time:", result["estimated_trip_time_minutes"], "minutes")

    print("Nodes generated:", result["nodes_generated"])
    print("Nodes expanded:", result["nodes_expanded"])
    print("Maximum frontier size:", result["max_frontier_size"])
    print("Execution time:", round(result["execution_time"], 6), "seconds")


if __name__ == "__main__":
    from src.heuristics import (
        h1_service_lower_bound,
        h2_service_plus_farthest_detour
    )

    print("Testing H1")
    result1 = greedy_best_first_search(h1_service_lower_bound)
    print_result(result1)

    print("\nTesting H2")
    result2 = greedy_best_first_search(h2_service_plus_farthest_detour)
    print_result(result2)
