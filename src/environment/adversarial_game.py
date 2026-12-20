
"""
Minimax bonus - the "Park Disruption Game".

A genuine two-player, zero-sum, turn-based game played on the SAME park graph,
the SAME actions and the SAME step costs as the Phase I model.

PLAYERS
    MAX  = the visitor. Wants to finish the trip (all 5 attractions, then Exit) as FAST as possible.
    MIN  = park disruptions (maintenance / crowd control). Wants the visitor to take as LONG as possible
           (or fail completely). MIN is limited by a budget of `closures` path closures.

TURN ORDER   MAX acts -> MIN replies -> MAX acts -> ...
             (a trip ends as soon as MAX reaches the goal)

GAME STATE
    (location, visited_mask, time_units, closed_edges, closures_left, player_to_move)

ACTIONS
    MAX : ("VISIT", attraction)
          ("MOVE", neighbour)
          Legal only if the new time <= horizon.

    MIN : ("CLOSE", (a, b))
          Close one open path, if closures_left > 0 AND the visitor can still
          reach every unvisited attraction and the Exit afterwards.

          ("PASS",)
          Do nothing (always legal).

TERMINAL STATES AND UTILITY
    Goal reached:
        utility = -time_units

    Visitor can no longer finish by the horizon:
        utility = failure_utility(horizon)

    Failure utility is strictly worse than every successful finish within
    the same horizon.

HORIZON
    The Phase I budget is 210 minutes.
    The game uses horizon = TIME_LIMIT_UNITS + extra_slack.
    The default extra slack is 60 minutes.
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

DEFAULT_CLOSURES = 2
DEFAULT_EXTRA_SLACK = 60


def failure_utility(horizon):
    """
    Return a utility strictly worse than every successful finish within
    the given horizon.

    Successful utilities are -time_units, where time_units <= horizon.
    Therefore, -(horizon + 1) is always worse than any valid success.
    """
    return -(horizon + 1)


def edge_key(a, b):
    return (a, b) if a <= b else (b, a)


ALL_EDGES = [edge_key(a, b) for a, b, _ in PARK_EDGES]


class GameState(tuple):
    """(location, mask, time_units, closed_edges, closures_left, player) - hashable."""
    __slots__ = ()

    def __new__(cls, location, mask, time_units, closed, closures_left, player):
        return super().__new__(
            cls,
            (location, mask, time_units, closed, closures_left, player)
        )

    location = property(lambda s: s[0])
    mask = property(lambda s: s[1])
    time_units = property(lambda s: s[2])
    closed = property(lambda s: s[3])
    closures_left = property(lambda s: s[4])
    player = property(lambda s: s[5])


def initial_game_state(closures=DEFAULT_CLOSURES):
    location, mask, time_units = INITIAL_STATE
    return GameState(
        location,
        mask,
        time_units,
        frozenset(),
        closures,
        MAX_PLAYER
    )


def horizon_for(extra_slack=DEFAULT_EXTRA_SLACK):
    return TIME_LIMIT_UNITS + extra_slack


def is_goal_state(state):
    return state.location == "Exit" and state.mask == FULL_VISITED_MASK


def _unvisited(mask):
    return [
        attraction
        for attraction, bit in REQUIRED_ATTRACTIONS.items()
        if not (mask >> bit) & 1
    ]


def can_still_finish(location, mask, closed):
    """
    Graph reachability:
    every unvisited attraction and Exit must be reachable from location
    over open paths.
    """
    seen = {location}
    queue = deque([location])

    while queue:
        node = queue.popleft()

        for neighbor in PARK_GRAPH[node]:
            if edge_key(node, neighbor) in closed or neighbor in seen:
                continue

            seen.add(neighbor)
            queue.append(neighbor)

    return (
        "Exit" in seen
        and all(attraction in seen for attraction in _unvisited(mask))
    )


def terminal_utility(state, horizon):
    """Return (is_terminal, utility), from MAX's point of view."""

    # Reaching the goal is always a successful terminal state.
    if is_goal_state(state):
        return True, -state.time_units

    # The admissible heuristic proves that finishing is impossible
    # within the remaining horizon.
    if (
        state.time_units
        + h2_service_plus_farthest_detour(state[:3])
        > horizon
    ):
        return True, failure_utility(horizon)

    return False, None


def legal_actions(state, horizon):
    """
    List legal actions for the player to move.
    Actions should not be empty for a non-terminal state.
    """

    if state.player == MAX_PLAYER:
        actions = []

        # Visit the current attraction if it has not been visited.
        if state.location in REQUIRED_ATTRACTIONS:
            bit = 1 << REQUIRED_ATTRACTIONS[state.location]

            if not state.mask & bit:
                if (
                    state.time_units + get_service_units(state.location)
                    <= horizon
                ):
                    actions.append(("VISIT", state.location))

        # Move through open paths only.
        for neighbor, minutes in PARK_GRAPH[state.location].items():
            if edge_key(state.location, neighbor) in state.closed:
                continue

            if (
                state.time_units + minutes_to_units(minutes)
                <= horizon
            ):
                actions.append(("MOVE", neighbor))

        return actions

    # MIN can always choose to pass.
    actions = [("PASS",)]

    if state.closures_left > 0:
        for edge in ALL_EDGES:
            if edge in state.closed:
                continue

            # MIN may close a path only if the visitor can still
            # reach every unvisited attraction and the Exit.
            if can_still_finish(
                state.location,
                state.mask,
                state.closed | {edge}
            ):
                actions.append(("CLOSE", edge))

    return actions


def apply_action(state, action):
    """Deterministic transition function Result(s, a)."""

    kind = action[0]

    if kind == "VISIT":
        bit = 1 << REQUIRED_ATTRACTIONS[state.location]

        return GameState(
            state.location,
            state.mask | bit,
            state.time_units + get_service_units(state.location),
            state.closed,
            state.closures_left,
            MIN_PLAYER
        )

    if kind == "MOVE":
        target = action[1]

        return GameState(
            target,
            state.mask,
            state.time_units
            + minutes_to_units(PARK_GRAPH[state.location][target]),
            state.closed,
            state.closures_left,
            MIN_PLAYER
        )

    if kind == "CLOSE":
        return GameState(
            state.location,
            state.mask,
            state.time_units,
            state.closed | {action[1]},
            state.closures_left - 1,
            MAX_PLAYER
        )

    if kind == "PASS":
        return GameState(
            state.location,
            state.mask,
            state.time_units,
            state.closed,
            state.closures_left,
            MAX_PLAYER
        )

    raise ValueError(f"unknown action {action}")


def describe_action(action):
    if action[0] == "CLOSE":
        return f"CLOSE {action[1][0]}-{action[1][1]}"

    if len(action) == 1:
        return action[0]

    return f"{action[0]} {action[1]}"
