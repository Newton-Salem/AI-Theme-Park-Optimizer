"""
Exhaustive verification of the two heuristics on the WHOLE finite state space
(all reachable exact-minute states, not only the reachable ones).

Run:  python tests/test_heuristics.py        (or: pytest tests/test_heuristics.py)

What is checked
  1. h(goal) = 0 for every goal state.
  2. Admissibility : h(s) <= h*(s), where h*(s) is the TRUE optimal remaining cost
                     computed by dynamic programming over the state graph
                     (states with h* = infinity, i.e. no way to finish in time, are
                     skipped because every h is trivially admissible there).
  3. Consistency   : h(s) <= c(s,s') + h(s') for EVERY legal transition of every state.
  4. Dominance     : h2(s) >= h1(s) for every state.
"""
import sys
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.environment import (
    LOCATIONS, FULL_VISITED_MASK, TIME_LIMIT_UNITS, is_goal, get_successors,
)
from src.heuristics import HEURISTICS, h1_service_lower_bound, h2_service_plus_farthest_detour

INF = float("inf")


def all_states():
    from collections import deque
    start = ("Entrance", 0, 0)
    seen, queue = {start}, deque([start])
    while queue:
        state = queue.popleft()
        for nxt, _action, _cost in get_successors(state):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return list(seen)


@lru_cache(maxsize=None)
def true_remaining_cost(state):
    """h*(s): optimal cost-to-go. Time strictly increases, so plain recursion terminates."""
    if is_goal(state):
        return 0
    best = INF
    for next_state, _action, cost in get_successors(state):
        best = min(best, cost + true_remaining_cost(next_state))
    return best


def check_heuristic(name, h):
    states = all_states()
    goal_ok = all(h(s) == 0 for s in states if is_goal(s))
    admissible_violations, checked = [], 0
    for s in states:
        h_star = true_remaining_cost(s)
        if h_star == INF:
            continue
        checked += 1
        if h(s) > h_star:
            admissible_violations.append((s, h(s), h_star))
    consistency_violations, transitions = [], 0
    for s in states:
        for next_state, action, cost in get_successors(s):
            transitions += 1
            if h(s) > cost + h(next_state):
                consistency_violations.append((s, action, h(s), cost, h(next_state)))
    return {
        "name": name,
        "goal_zero": goal_ok,
        "states_checked_for_admissibility": checked,
        "admissibility_violations": admissible_violations,
        "transitions_checked": transitions,
        "consistency_violations": consistency_violations,
    }


def test_goal_value_zero():
    for name, h in HEURISTICS.items():
        assert check_heuristic(name, h)["goal_zero"], name


def test_admissible():
    for name, h in HEURISTICS.items():
        assert not check_heuristic(name, h)["admissibility_violations"], name


def test_consistent():
    for name, h in HEURISTICS.items():
        assert not check_heuristic(name, h)["consistency_violations"], name


def test_h2_dominates_h1():
    for s in all_states():
        assert h2_service_plus_farthest_detour(s) >= h1_service_lower_bound(s)


def test_start_state_values():
    start = ("Entrance", 0, 0)
    assert h1_service_lower_bound(start) == 85
    assert h2_service_plus_farthest_detour(start) >= 85
    assert true_remaining_cost(start) <= 210


if __name__ == "__main__":
    for name, h in HEURISTICS.items():
        r = check_heuristic(name, h)
        print(f"{name}: goal h=0: {r['goal_zero']} | admissible on {r['states_checked_for_admissibility']} states: "
              f"{not r['admissibility_violations']} | consistent on {r['transitions_checked']} transitions: "
              f"{not r['consistency_violations']}")
    test_h2_dominates_h1()
    test_start_state_values()
    print("h2 >= h1 on all states: True")
    print("h*(start) =", true_remaining_cost(("Entrance", 0, 0)))
