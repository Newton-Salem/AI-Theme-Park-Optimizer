"""Facts about the Phase I environment that the report relies on (review findings F1-F3)."""
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.environment import (
    INITIAL_STATE, TIME_LIMIT_UNITS, TIME_LIMIT_MINUTES, TIME_UNIT_MINUTES,
    LOCATIONS, FULL_VISITED_MASK, PARK_EDGES, REQUIRED_ATTRACTIONS,
    is_goal, get_successors, minutes_to_units, get_service_units,
)


def explore():
    seen, queue, goals = {INITIAL_STATE}, deque([INITIAL_STATE]), []
    while queue:
        s = queue.popleft()
        if is_goal(s):
            goals.append(s)
        for ns, _a, _c in get_successors(s):
            if ns not in seen:
                seen.add(ns)
                queue.append(ns)
    return seen, goals


def test_budget_constants_agree():
    assert TIME_LIMIT_MINUTES == 210 and TIME_LIMIT_UNITS == 14
    assert TIME_LIMIT_UNITS * TIME_UNIT_MINUTES == TIME_LIMIT_MINUTES


def test_state_space_size():
    theoretical = len(LOCATIONS) * (FULL_VISITED_MASK + 1) * (TIME_LIMIT_UNITS + 1)
    assert theoretical == 4800                      # not 4160 (Phase I document used 13 time values)
    reachable, _ = explore()
    assert len(reachable) == 2289


def test_every_move_costs_one_unit_and_service_totals_seven():
    assert all(minutes_to_units(w) == 1 for _, _, w in PARK_EDGES)
    assert sum(get_service_units(a) for a in REQUIRED_ATTRACTIONS) == 7


def test_finding_F1_all_solutions_cost_exactly_the_budget():
    _, goals = explore()
    assert goals == [("Exit", FULL_VISITED_MASK, TIME_LIMIT_UNITS)]   # one goal state, cost 14 = budget


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
