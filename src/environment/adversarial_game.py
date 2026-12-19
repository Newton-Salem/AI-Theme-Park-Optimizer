"""
Minimax bonus - the "Park Disruption Game" (NEW in Phase II).

A genuine two-player, zero-sum, turn-based game played on the SAME park graph,
the SAME actions and the SAME step costs as the Phase I model.

PLAYERS
    MAX  = the visitor. Wants to finish the trip (all 5 attractions, then Exit) as FAST as possible.
    MIN  = park disruptions (maintenance / crowd control). Wants the visitor to take as LONG as possible
           (or fail completely). MIN is limited by a budget of `closures` path closures.

TURN ORDER   MAX acts -> MIN replies -> MAX acts -> ...  (a trip ends as soon as MAX reaches the goal)

GAME STATE   (location, visited_mask, time_units, closed_edges, closures_left, player_to_move)
    closed_edges = frozenset of closed park paths, each a sorted (a, b) tuple. A closed path stays
                   closed for the rest of the trip.

ACTIONS
    MAX : ("VISIT", attraction)  if standing on an unvisited required attraction (cost as Phase I)
          ("MOVE", neighbour)    along a path that is NOT closed (cost as Phase I)
          legal only if the new time <= horizon.
    MIN : ("CLOSE", (a, b))      close one open path, if closures_left > 0 AND the visitor can still
                                 reach every unvisited attraction and the Exit afterwards (MIN may make
                                 the trip longer, but may not make it impossible - this keeps the game fair)
          ("PASS",)              do nothing (always legal)

TERMINAL STATES AND UTILITY (from MAX's point of view, MAX maximises)
    goal reached (Exit + all attractions) : utility = -time_units           (finishing faster is better)
    visitor can no longer finish by the horizon : utility = FAIL_UTILITY    (= -100, worse than any finish)
    "can no longer finish" is detected with the admissible heuristic h2:  time + h2(s) > horizon.
    Closing paths only makes walks longer, so h2 (computed on the open park) is still a lower bound and
    this test never declares a winnable position lost.

HORIZON
    The Phase I budget is 14 units, and every Phase I plan already uses all 14. Any closure therefore
    pushes the visitor over the Phase I budget. To measure HOW MUCH the adversary can hurt, the game is
    played with horizon = TIME_LIMIT_UNITS + extra_slack (default +4 units = +60 minutes). The report then
    states whether the visitor can still finish within the original budget.
"""
from collections import deque

from src.environment.environment import (
    PARK_GRAPH,
    PARK_EDGES,
    REQUIRED_ATTRACTIONS,
    FULL_VISITED_MASK,
    INITIAL_STATE,
    TIME_LIMIT_UNITS,
    minutes_to_units,
    get_service_units,
)
from src.heuristics import h2_service_plus_farthest_detour

MAX_PLAYER = "MAX"
MIN_PLAYER = "MIN"
FAIL_UTILITY = -100
DEFAULT_CLOSURES = 2
DEFAULT_EXTRA_SLACK = 4


def edge_key(a, b):
    return (a, b) if a <= b else (b, a)


ALL_EDGES = [edge_key(a, b) for a, b, _ in PARK_EDGES]


class GameState(tuple):
    """(location, mask, time_units, closed_edges, closures_left, player) - hashable."""
    __slots__ = ()

    def __new__(cls, location, mask, time_units, closed, closures_left, player):
        return super().__new__(cls, (location, mask, time_units, closed, closures_left, player))

    location = property(lambda s: s[0])
    mask = property(lambda s: s[1])
    time_units = property(lambda s: s[2])
    closed = property(lambda s: s[3])
    closures_left = property(lambda s: s[4])
    player = property(lambda s: s[5])


def initial_game_state(closures=DEFAULT_CLOSURES):
    location, mask, time_units = INITIAL_STATE
    return GameState(location, mask, time_units, frozenset(), closures, MAX_PLAYER)


def horizon_for(extra_slack=DEFAULT_EXTRA_SLACK):
    return TIME_LIMIT_UNITS + extra_slack


def is_goal_state(state):
    return state.location == "Exit" and state.mask == FULL_VISITED_MASK


def _unvisited(mask):
    return [a for a, bit in REQUIRED_ATTRACTIONS.items() if not (mask >> bit) & 1]


def can_still_finish(location, mask, closed):
    """Graph reachability: every unvisited attraction and Exit reachable from location over open paths."""
    seen, queue = {location}, deque([location])
    while queue:
        node = queue.popleft()
        for neighbor in PARK_GRAPH[node]:
            if edge_key(node, neighbor) in closed or neighbor in seen:
                continue
            seen.add(neighbor)
            queue.append(neighbor)
    return "Exit" in seen and all(a in seen for a in _unvisited(mask))


def terminal_utility(state, horizon):
    """(is_terminal, utility). Utility is always from MAX's point of view."""
    if is_goal_state(state):
        return True, -state.time_units
    if state.time_units + h2_service_plus_farthest_detour(state[:3]) > horizon:
        return True, FAIL_UTILITY
    return False, None


def legal_actions(state, horizon):
    """List of legal actions of the player to move (never empty for a non-terminal state)."""
    if state.player == MAX_PLAYER:
        actions = []
        if state.location in REQUIRED_ATTRACTIONS:
            bit = 1 << REQUIRED_ATTRACTIONS[state.location]
            if not state.mask & bit:
                if state.time_units + get_service_units(state.location) <= horizon:
                    actions.append(("VISIT", state.location))
        for neighbor, minutes in PARK_GRAPH[state.location].items():
            if edge_key(state.location, neighbor) in state.closed:
                continue
            if state.time_units + minutes_to_units(minutes) <= horizon:
                actions.append(("MOVE", neighbor))
        return actions

    actions = [("PASS",)]
    if state.closures_left > 0:
        for edge in ALL_EDGES:
            if edge in state.closed:
                continue
            if can_still_finish(state.location, state.mask, state.closed | {edge}):
                actions.append(("CLOSE", edge))
    return actions


def apply_action(state, action):
    """Deterministic transition function Result(s, a)."""
    kind = action[0]
    if kind == "VISIT":
        bit = 1 << REQUIRED_ATTRACTIONS[state.location]
        return GameState(state.location, state.mask | bit,
                         state.time_units + get_service_units(state.location),
                         state.closed, state.closures_left, MIN_PLAYER)
    if kind == "MOVE":
        target = action[1]
        return GameState(target, state.mask,
                         state.time_units + minutes_to_units(PARK_GRAPH[state.location][target]),
                         state.closed, state.closures_left, MIN_PLAYER)
    if kind == "CLOSE":
        return GameState(state.location, state.mask, state.time_units,
                         state.closed | {action[1]}, state.closures_left - 1, MAX_PLAYER)
    if kind == "PASS":
        return GameState(state.location, state.mask, state.time_units,
                         state.closed, state.closures_left, MAX_PLAYER)
    raise ValueError(f"unknown action {action}")


def describe_action(action):
    if action[0] == "CLOSE":
        return f"CLOSE {action[1][0]}-{action[1][1]}"
    if len(action) == 1:
        return action[0]
    return f"{action[0]} {action[1]}"
