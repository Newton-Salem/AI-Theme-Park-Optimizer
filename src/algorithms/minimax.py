
"""
Minimax and Alpha-Beta for the Park Disruption Game (Minimax bonus, Mohamed).

    minimax_solve(closures, extra_slack, algorithm="minimax" | "alphabeta", use_memo=True/False)

Both algorithms return the same game value; Alpha-Beta just visits fewer nodes.
`use_memo=True` adds a transposition table (the same game state reached through different move orders
is solved once). Alpha-Beta + table stores EXACT / LOWER / UPPER bounds, the standard safe way to
combine them. Counting convention: `nodes` = calls to the search function (every position visited).

Value convention: utility is from MAX's view:
    -125 means the visitor can guarantee a 125-minute trip.
    failure_utility(horizon) means the visitor cannot finish within the horizon.
"""
import math
import time

from src.environment.adversarial_game import (
    MAX_PLAYER,
    apply_action,
    describe_action,
    horizon_for,
    initial_game_state,
    legal_actions,
    terminal_utility,
    failure_utility,
    DEFAULT_CLOSURES,
    DEFAULT_EXTRA_SLACK,
)
from src.environment.environment import TIME_LIMIT_UNITS, TIME_UNIT_MINUTES
from src.heuristics import h2_service_plus_farthest_detour

EXACT, LOWER, UPPER = "EXACT", "LOWER", "UPPER"


class _Solver:
    def __init__(self, horizon, algorithm, use_memo):
        self.horizon = horizon
        self.algorithm = algorithm
        self.use_memo = use_memo
        self.table = {}
        self.nodes = 0
        self.cutoffs = 0
        self.hits = 0

    # ---- move ordering (only used by alpha-beta; it never changes the value) ----
    def _ordered(self, state):
        actions = legal_actions(state, self.horizon)

        if state.player == MAX_PLAYER:
            # Most promising first: smallest time + h2.
            def key(action):
                next_state = apply_action(state, action)
                return (
                    next_state.time_units
                    + h2_service_plus_farthest_detour(next_state[:3])
                )

            return sorted(actions, key=key)

        # MIN: closures near the visitor first, PASS last.
        def key(action):
            if action[0] == "PASS":
                return 1
            return 0 if state.location in action[1] else 0.5

        return sorted(actions, key=key)

    # ---- plain minimax ----
    def minimax(self, state):
        self.nodes += 1

        done, utility = terminal_utility(state, self.horizon)
        if done:
            return utility

        if self.use_memo and state in self.table:
            self.hits += 1
            return self.table[state][0]

        if state.player == MAX_PLAYER:
            value = -math.inf

            for action in legal_actions(state, self.horizon):
                value = max(
                    value,
                    self.minimax(apply_action(state, action))
                )
        else:
            value = math.inf

            for action in legal_actions(state, self.horizon):
                value = min(
                    value,
                    self.minimax(apply_action(state, action))
                )

        if self.use_memo:
            self.table[state] = (value, EXACT)

        return value

    # ---- alpha-beta (fail-soft) ----
    def alphabeta(self, state, alpha, beta):
        self.nodes += 1

        done, utility = terminal_utility(state, self.horizon)
        if done:
            return utility

        if self.use_memo and state in self.table:
            value, flag = self.table[state]

            if flag == EXACT:
                self.hits += 1
                return value

            if flag == LOWER:
                alpha = max(alpha, value)
            else:
                beta = min(beta, value)

            if alpha >= beta:
                self.hits += 1
                return value

        alpha0, beta0 = alpha, beta

        if state.player == MAX_PLAYER:
            value = -math.inf

            for action in self._ordered(state):
                value = max(
                    value,
                    self.alphabeta(
                        apply_action(state, action),
                        alpha,
                        beta
                    )
                )

                alpha = max(alpha, value)

                if alpha >= beta:
                    self.cutoffs += 1
                    break

        else:
            value = math.inf

            for action in self._ordered(state):
                value = min(
                    value,
                    self.alphabeta(
                        apply_action(state, action),
                        alpha,
                        beta
                    )
                )

                beta = min(beta, value)

                if alpha >= beta:
                    self.cutoffs += 1
                    break

        if self.use_memo:
            flag = (
                UPPER if value <= alpha0
                else LOWER if value >= beta0
                else EXACT
            )

            self.table[state] = (value, flag)

        return value


def minimax_solve(
    closures=DEFAULT_CLOSURES,
    extra_slack=DEFAULT_EXTRA_SLACK,
    algorithm="minimax",
    use_memo=True
):
    """Solve the root position. Returns a result dictionary."""

    horizon = horizon_for(extra_slack)
    fail_value = failure_utility(horizon)

    solver = _Solver(horizon, algorithm, use_memo)
    root = initial_game_state(closures)

    started = time.perf_counter()

    if algorithm == "minimax":
        value = solver.minimax(root)

    elif algorithm == "alphabeta":
        value = solver.alphabeta(root, -math.inf, math.inf)

    else:
        raise ValueError(
            "algorithm must be 'minimax' or 'alphabeta'"
        )

    elapsed = time.perf_counter() - started

    is_failure = value == fail_value

    return {
        "algorithm": (
            "Alpha-Beta"
            if algorithm == "alphabeta"
            else "Minimax"
        ),
        "closures": closures,
        "horizon_units": horizon,
        "value": value,
        "value_minutes": (
            None
            if is_failure
            else -value * TIME_UNIT_MINUTES
        ),
        "finishes_within_phase1_budget": (
            not is_failure
            and -value <= TIME_LIMIT_UNITS
        ),
        "nodes": solver.nodes,
        "cutoffs": solver.cutoffs,
        "table_hits": solver.hits,
        "table_size": len(solver.table),
        "use_memo": use_memo,
        "execution_time_seconds": elapsed,
    }


# ---------------------------------------------------------------------------
# Exact values + decisions (uses plain memoised minimax)
# ---------------------------------------------------------------------------
class GameAnalyzer:
    """Exact minimax values for any position, best actions, and principal variation."""

    def __init__(
        self,
        closures=DEFAULT_CLOSURES,
        extra_slack=DEFAULT_EXTRA_SLACK
    ):
        self.horizon = horizon_for(extra_slack)
        self.closures = closures
        self._solver = _Solver(
            self.horizon,
            "minimax",
            True
        )
        self.root = initial_game_state(closures)

    def value(self, state):
        return self._solver.minimax(state)

    def action_values(self, state):
        """Return [(action, value_of_resulting_position)] for the player to move."""
        return [
            (
                action,
                self.value(apply_action(state, action))
            )
            for action in legal_actions(state, self.horizon)
        ]

    def best_actions(self, state):
        """Return all actions that achieve the minimax value."""
        pairs = self.action_values(state)

        pick = max if state.player == MAX_PLAYER else min
        best = pick(value for _, value in pairs)

        return [
            action
            for action, value in pairs
            if value == best
        ]

    def principal_variation(self, prefer_closing=True):
        """Return optimal play as a list of
        (player, action, time_units_after, value_after).
        """
        state = self.root
        line = []

        while True:
            done, _ = terminal_utility(state, self.horizon)

            if done:
                break

            best = self.best_actions(state)

            if state.player != MAX_PLAYER and prefer_closing:
                closes = [
                    action
                    for action in best
                    if action[0] == "CLOSE"
                ]

                best = closes or best

            action = best[0]
            state = apply_action(state, action)

            line.append((
                "MAX" if state.player != MAX_PLAYER else "MIN",
                action,
                state.time_units,
                self.value(state)
            ))

        return line
