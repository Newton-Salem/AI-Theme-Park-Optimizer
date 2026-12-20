"""
Two heuristics for the Theme Park Trip Optimizer (Phase II, Person 1).

State  : s = (location, visited_mask, elapsed_minutes)
Cost   : every action cost is in exact minutes, exactly like g(n) in UCS / A*.
Goal   : location == "Exit" and visited_mask == FULL_VISITED_MASK.

Notation used in the proofs below
---------------------------------
U(s)     set of required attractions NOT yet visited in s
S(U)     sum of VISIT costs (in minutes) of the attractions in U
d(x, y)  cheapest MOVE cost (in minutes) from x to y   (distances.minute_distance)
c(s,s')  cost of the transition (s -> s')

Both heuristics ignore elapsed time on purpose: the time limit only REMOVES
successors, it never makes a remaining plan cheaper, so ignoring it keeps h
a lower bound. (See docs/heuristics.md for the complete write-up.)
"""
from src.environment.environment import (
    REQUIRED_ATTRACTIONS,
    get_service_minutes,
)
from src.environment.distances import minute_distance

# VISIT cost (minutes) of every required attraction, computed once.
SERVICE_MINUTES = {name: get_service_minutes(name) for name in REQUIRED_ATTRACTIONS}


def unvisited_attractions(visited_mask):
    """Names of the required attractions whose bit is 0 in visited_mask."""
    return [
        name for name, bit in REQUIRED_ATTRACTIONS.items()
        if not (visited_mask >> bit) & 1
    ]


# ---------------------------------------------------------------------------
# Heuristic 1 - remaining mandatory service time ("what is still left to ride")
# ---------------------------------------------------------------------------
def h1_service_lower_bound(state):
    """
    h1(s) = S(U(s)) = sum of the VISIT costs of all attractions not yet visited.

    Why it is reasonable : every unvisited attraction MUST receive its own VISIT
                           action before the goal, and that action costs exactly
                           SERVICE_MINUTES[a]. h1 counts only that unavoidable work.
    Admissible           : YES. Any path to the goal contains one VISIT action per
                           unvisited attraction, so h*(s) >= S(U). It never counts
                           walking, so it cannot over-estimate.
    Consistent           : YES.
        - MOVE: U unchanged -> h1(s) = h1(s') <= c + h1(s')   (c >= 1 > 0)
        - VISIT a: h1(s) = S(U) = c(a) + S(U \\ {a}) = c + h1(s')   (equality)
    h1(goal) = 0         : YES (no unvisited attraction).
    Weakness             : completely blind to geography, so it cannot tell a
                           state that is next to the Exit from one that is far away.
    """
    _, visited_mask, _ = state
    return sum(SERVICE_MINUTES[a] for a in unvisited_attractions(visited_mask))


# ---------------------------------------------------------------------------
# Heuristic 2 - service time + farthest forced detour ("how far is the worst one")
# ---------------------------------------------------------------------------
def h2_service_plus_farthest_detour(state):
    """
    h2(s) = S(U) + M(s)   where
        M(s) = max over a in U of [ d(loc, a) + d(a, Exit) ]   if U is not empty
        M(s) = d(loc, Exit)                                    if U is empty

    Why it is reasonable : the visitor has to walk to EVERY unvisited attraction
                           and finish at Exit. Walking to the single worst one
                           and then to Exit is a walk that cannot be avoided.
                           Service cost (VISIT actions) and walking cost (MOVE
                           actions) are different actions, so they are added
                           without double counting.
    Admissible           : YES. Any plan must contain the VISIT actions (cost S(U))
                           and a walk loc -> a -> ... -> Exit for every a in U
                           whose MOVE cost is at least d(loc,a) + d(a,Exit),
                           because d is the cheapest possible walk.
    Consistent           : YES.
        - MOVE loc -> x with cost c >= d(loc, x): by the triangle inequality
          d(loc,a) <= c + d(x,a), so d(loc,a) + d(a,Exit) <= c + d(x,a) + d(a,Exit)
          for every a. Taking the max over a (U unchanged) gives M(s) <= c + M(s').
          The same argument works for U empty with d(loc,Exit) <= c + d(x,Exit).
        - VISIT a0 at loc = a0 with cost c(a0): S drops by exactly c(a0), and
          M does not change: the a0 term is d(a0,Exit), and every other term
          d(a0,a) + d(a,Exit) >= d(a0,Exit) (triangle inequality), so removing a0
          from U leaves the maximum unchanged (and if a0 was the last one,
          M' = d(a0,Exit) = M). Hence h2(s) = c + h2(s').
    h2(goal) = 0         : YES (U empty and loc == Exit -> d(Exit,Exit) = 0).
    Dominance            : h2(s) >= h1(s) for every s, so A* with h2 never expands
                           more states than A* with h1 (same tie-breaking).
    """
    location, visited_mask, _ = state
    remaining = unvisited_attractions(visited_mask)
    service = sum(SERVICE_MINUTES[a] for a in remaining)

    if not remaining:
        return minute_distance(location, "Exit")

    farthest = max(
        minute_distance(location, a) + minute_distance(a, "Exit") for a in remaining
    )
    return service + farthest


HEURISTICS = {
    "h1": h1_service_lower_bound,
    "h2": h2_service_plus_farthest_detour,
}


def get_heuristic(name):
    """Look up a heuristic by name ('h1' or 'h2'); accepts the function itself too."""
    if callable(name):
        return name
    return HEURISTICS[name]
