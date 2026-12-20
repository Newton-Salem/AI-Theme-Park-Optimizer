
"""Tests for the Park Disruption Game, Minimax and Alpha-Beta (bonus)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.adversarial_game import (
    initial_game_state,
    legal_actions,
    apply_action,
    can_still_finish,
    horizon_for,
    failure_utility,
    terminal_utility,
)
from src.algorithms.minimax import minimax_solve, GameAnalyzer


def test_no_adversary_equals_ordinary_optimum():
    result = minimax_solve(0, 60, "minimax")
    assert result["value"] < 0
    assert -result["value"] <= 210


def test_adversary_hurts_monotonically():
    v0, v1, v2 = (
        minimax_solve(k, 60, "alphabeta")["value"]
        for k in (0, 1, 2)
    )
    assert v0 >= v1 >= v2


def test_failure_utility_is_worse_than_any_success():
    horizon = horizon_for(60)
    fail_value = failure_utility(horizon)

    assert fail_value == -(horizon + 1)

    # Any successful finish within the horizon has utility >= -horizon.
    assert fail_value < -horizon


def test_one_closure_still_allows_success_within_horizon():
    horizon = horizon_for(0)
    result = minimax_solve(1, 0, "alphabeta")

    assert result["value"] > failure_utility(horizon)
    assert result["value_minutes"] == 130
    assert result["finishes_within_phase1_budget"] is True


def test_alphabeta_returns_success_under_tight_horizon():
    horizon = horizon_for(0)
    result = minimax_solve(1, 0, "alphabeta", use_memo=True)

    assert result["value"] > failure_utility(horizon)
    assert result["value_minutes"] == 130
    assert result["finishes_within_phase1_budget"] is True
    assert result["nodes"] > 0

def test_min_never_disconnects_the_park():
    root = initial_game_state(2)
    state = apply_action(root, ("MOVE", "RollerCoaster"))

    for action in legal_actions(state, horizon_for()):
        if action[0] == "CLOSE":
            nxt = apply_action(state, action)

            assert can_still_finish(
                nxt.location,
                nxt.mask,
                nxt.closed
            )


def test_principal_variation_api_returns_a_list():
    analyzer = GameAnalyzer(0, 0)
    assert isinstance(analyzer.principal_variation(), list)


def test_terminal_failure_uses_dynamic_utility():
    horizon = horizon_for(0)
    state = initial_game_state(1)

    # Build a state that is already beyond the horizon.
    from src.environment.adversarial_game import GameState, MAX_PLAYER

    late_state = GameState(
        state.location,
        state.mask,
        horizon + 1,
        state.closed,
        state.closures_left,
        MAX_PLAYER
    )

    done, value = terminal_utility(late_state, horizon)

    assert done is True
    assert value == failure_utility(horizon)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
