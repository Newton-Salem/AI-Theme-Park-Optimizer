"""
SHARED local-search model (NEW in Phase II) - one candidate representation,
one objective and one neighbourhood for Hill Climbing, Simulated Annealing and
the Genetic Algorithm, so the three methods are compared fairly.

CANDIDATE (solution)
    A permutation (tuple) of the five required attractions = the order in which
    they are visited, e.g. ("RollerCoaster", "BumperCars", ...).

DECODING (candidate -> real trip)
    Start at INITIAL_STATE. For every attraction in the order: walk the best route
    to it (minimum discretised units, ties broken by exact minutes), then perform
    the VISIT action. Finally walk the best route to "Exit".
    The decoded trip therefore always uses legal MOVE / VISIT actions and the same
    step costs as Phase I. Every candidate decodes to a legal route; it is VALID
    only if it also fits the time budget (units <= TIME_LIMIT_UNITS).

OBJECTIVE (minimise)
    valid   : objective = exact trip minutes (queue + ride + exact walking minutes)
    invalid : objective = INVALID_BASE + 15 * (units over budget) + exact minutes
    INVALID_BASE (1000) is larger than any valid trip (<= 210 min), so an invalid
    candidate can never beat a valid one.

    WHY exact minutes and not units? In the Phase I model every valid trip costs
    exactly 14 units (see docs/changes_since_phase1.md, finding F1), so the unit
    cost cannot tell two valid candidates apart. Exact minutes can. The
    Phase-I-comparable cost (units) is still reported as `path_cost`.

NEIGHBOURHOOD
    swap two positions, reverse a segment, move one attraction to another position
    (duplicates removed). Every neighbour is again a permutation, so it is always
    decodable.
"""
import itertools
import random
from collections import namedtuple
from functools import lru_cache

from src.environment.environment import (
    INITIAL_STATE,
    REQUIRED_ATTRACTIONS,
    TIME_LIMIT_UNITS,
    TIME_UNIT_MINUTES,
    QUEUE_TIMES,
    RIDE_DURATIONS,
    PARK_GRAPH,
    minutes_to_units,
    is_goal,
)
from src.environment.distances import shortest_route

ATTRACTIONS = tuple(REQUIRED_ATTRACTIONS)   # canonical order, 5 names
INVALID_BASE = 1000.0

Evaluation = namedtuple("Evaluation", "valid units minutes objective")


def is_permutation(order):
    """True if `order` contains every required attraction exactly once."""
    return len(order) == len(ATTRACTIONS) and set(order) == set(ATTRACTIONS)


def build_plan(order):
    """
    Decode a candidate into (states, actions, units, minutes).
    States/actions use exactly the Phase I formats: state = (location, mask, units),
    action = ("MOVE", location) or ("VISIT", location).
    The plan is built even if it exceeds the budget so overshoot can be measured.
    """
    order = tuple(order)
    location, mask, time_units = INITIAL_STATE
    states, actions, minutes = [INITIAL_STATE], [], 0

    for target in order + ("Exit",):
        route = shortest_route(location, target)[2]
        for next_location in route[1:]:
            walk = PARK_GRAPH[location][next_location]
            time_units += minutes_to_units(walk)
            minutes += walk
            location = next_location
            states.append((location, mask, time_units))
            actions.append(("MOVE", next_location))
        if target != "Exit":
            service = QUEUE_TIMES[target] + RIDE_DURATIONS[target]
            mask |= 1 << REQUIRED_ATTRACTIONS[target]
            time_units += minutes_to_units(service)
            minutes += service
            states.append((location, mask, time_units))
            actions.append(("VISIT", target))
    return states, actions, time_units, minutes


@lru_cache(maxsize=None)
def evaluate_candidate(order):
    """Evaluation(valid, units, minutes, objective) of a candidate (tuple)."""
    _, _, units, minutes = build_plan(order)
    valid = units <= TIME_LIMIT_UNITS
    if valid:
        objective = float(minutes)
    else:
        objective = INVALID_BASE + TIME_UNIT_MINUTES * (units - TIME_LIMIT_UNITS) + minutes
    return Evaluation(valid, units, minutes, objective)


def candidate_objective(order):
    """Scalar objective to MINIMISE (see module docstring)."""
    return evaluate_candidate(tuple(order)).objective


def decode_candidate(order):
    """Full decoded trip + evaluation, ready to be placed in a result dict."""
    states, actions, units, minutes = build_plan(order)
    ev = evaluate_candidate(tuple(order))
    goal_reached = ev.valid and is_goal(states[-1])
    return {
        "states": states,
        "actions": actions,
        "units": units,
        "minutes": minutes,
        "valid": ev.valid and goal_reached,
        "objective": ev.objective,
    }


def random_candidate(rng):
    """Uniformly random permutation using the supplied random.Random instance."""
    order = list(ATTRACTIONS)
    rng.shuffle(order)
    return tuple(order)


def get_neighbors(order):
    """All distinct neighbours by swap, segment reversal and relocation (deterministic order)."""
    order = tuple(order)
    n = len(order)
    seen, neighbors = {order}, []

    def add(candidate):
        candidate = tuple(candidate)
        if candidate not in seen:
            seen.add(candidate)
            neighbors.append(candidate)

    for i in range(n - 1):                      # swap positions i and j
        for j in range(i + 1, n):
            c = list(order)
            c[i], c[j] = c[j], c[i]
            add(c)
    for i in range(n - 1):                      # reverse segment i..j
        for j in range(i + 1, n):
            c = list(order)
            c[i:j + 1] = reversed(c[i:j + 1])
            add(c)
    for i in range(n):                          # relocate element i to position j
        for j in range(n):
            if i != j:
                c = list(order)
                c.insert(j, c.pop(i))
                add(c)
    return neighbors


def random_neighbor(order, rng):
    """One random neighbour (handy for Simulated Annealing)."""
    return rng.choice(get_neighbors(order))


def exhaustive_optimum():
    """
    Ground truth for validation: evaluate all 5! = 120 candidates.
    Returns dict(best_objective, best_candidates, n_candidates, n_valid, objectives).
    """
    scored = [(candidate_objective(p), p) for p in itertools.permutations(ATTRACTIONS)]
    best = min(score for score, _ in scored)
    return {
        "best_objective": best,
        "best_candidates": [p for score, p in scored if score == best],
        "n_candidates": len(scored),
        "n_valid": sum(1 for _, p in scored if evaluate_candidate(p).valid),
        "objectives": sorted(score for score, _ in scored),
    }
