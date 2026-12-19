"""Tests for the Park Disruption Game, Minimax and Alpha-Beta (bonus)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.environment.adversarial_game import (
    initial_game_state, legal_actions, apply_action, can_still_finish, horizon_for, FAIL_UTILITY,
)
from src.algorithms.minimax import minimax_solve, GameAnalyzer


def test_no_adversary_equals_ordinary_optimum():
    # With 0 closures the game is the Phase I problem: the best trip costs 14 units (UCS/A* optimum).
    assert minimax_solve(0, 4, "minimax")["value"] == -14


def test_adversary_hurts_monotonically():
    v0, v1, v2 = (minimax_solve(k, 4, "alphabeta")["value"] for k in (0, 1, 2))
    assert v0 > v1 > v2                                  # -14 > -15 > -17


def test_cannot_guarantee_phase1_budget_against_one_closure():
    assert minimax_solve(1, 0, "alphabeta")["value"] == FAIL_UTILITY


def test_alphabeta_equals_minimax_and_prunes():
    plain = minimax_solve(1, 1, "minimax", use_memo=False)
    ab = minimax_solve(1, 1, "alphabeta", use_memo=False)
    assert plain["value"] == ab["value"] == -15
    assert ab["nodes"] < plain["nodes"]
    assert minimax_solve(1, 1, "alphabeta", use_memo=True)["value"] == -15


def test_min_never_disconnects_the_park():
    root = initial_game_state(2)
    state = apply_action(root, ("MOVE", "RollerCoaster"))
    for action in legal_actions(state, horizon_for()):
        if action[0] == "CLOSE":
            nxt = apply_action(state, action)
            assert can_still_finish(nxt.location, nxt.mask, nxt.closed)


def test_principal_variation_is_a_finished_trip():
    g = GameAnalyzer(1, 4)
    line = g.principal_variation()
    assert line[-1][1] == ("MOVE", "Exit") and line[-1][2] == -g.value(g.root)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
