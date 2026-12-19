# Heuristic Design (Person 1)

State `s = (location, visited_mask, time_units)`. All costs are in 15-minute units (same as g(n)).
`U(s)` = unvisited required attractions, `S(U)` = sum of their VISIT costs, `d(x,y)` = cheapest MOVE cost from x to y.

## h1 - remaining mandatory service
`h1(s) = S(U(s))`
- **Reasonable:** every unvisited attraction needs its own VISIT action; h1 counts exactly that unavoidable work.
- **Admissible:** yes. Any path to the goal contains one VISIT per unvisited attraction, so `h*(s) >= S(U)`.
- **Consistent:** yes. MOVE keeps U, so `h1(s) = h1(s') <= c + h1(s')`. VISIT a: `h1(s) = c(a) + h1(s')` (equality).
- `h1(goal) = 0`. Weakness: ignores geography completely.

## h2 - service + farthest forced detour
`h2(s) = S(U) + max_{a in U} [ d(loc, a) + d(a, Exit) ]`, and `h2(s) = d(loc, Exit)` when `U` is empty.
- **Reasonable:** the visitor must reach every unvisited attraction and end at Exit; walking to the worst one and then to Exit
  is unavoidable. VISIT and MOVE are different actions, so service and walking are added without double counting.
- **Admissible:** yes. Any plan contains the VISIT actions (S(U)) and a walk loc -> a -> ... -> Exit for each a in U,
  whose MOVE cost is at least `d(loc,a) + d(a,Exit)` because d is the cheapest walk.
- **Consistent:** yes.
  MOVE loc -> x (cost c >= d(loc,x)): triangle inequality gives `d(loc,a) <= c + d(x,a)`, hence `M(s) <= c + M(s')`.
  VISIT a0 at loc = a0: S drops by exactly c(a0); M is unchanged because every other term `d(a0,a)+d(a,Exit) >= d(a0,Exit)`
  (triangle inequality). So `h2(s) = c + h2(s')`.
- `h2(goal) = 0`. **Dominance:** `h2 >= h1` for every state, so A* with h2 never expands more states than with h1.

## Machine verification (`tests/test_heuristics.py`)
True optimal cost-to-go `h*` was computed by dynamic programming over the full state graph (all 4,800 valid states).

| | h(start) | h*(start) | admissible (2,191 states with finite h*) | consistent (18,056 transitions) |
|---|---|---|---|---|
| h1 | 7 | 14 | yes, 0 violations | yes, 0 violations |
| h2 | 11 | 14 | yes, 0 violations | yes, 0 violations |

Because h2 is consistent, A* with either heuristic returns an optimal path (cost 14) without re-opening closed states.
Greedy Best-First uses h only; it is not guaranteed optimal, but since every goal costs 14 (finding F1) any goal it
finds has cost 14 here.

## How to use
```python
from src.heuristics import get_heuristic, h1_service_lower_bound, h2_service_plus_farthest_detour
h = get_heuristic("h2")        # or "h1", or pass the function itself
value = h(("Entrance", 0, 0))  # -> 11
```
Both take the Phase I state tuple and return an int (units).
