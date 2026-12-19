# Changes Since Phase I (model review)

The Phase I model (state = `(location, visited_mask, time_units)`, MOVE / VISIT actions, 15-minute rounding,
goal test, step costs) is **kept unchanged**, so every Phase I result (BFS, DFS, UCS, IDS) stays valid.

## Code changes

| ID | File | Change | Effect on Phase I results |
|----|------|--------|---------------------------|
| C1 | `src/environment/environment.py` | `TIME_LIMIT_MINUTES` changed from 220 to **210**. Phase I obtained 14 units only through `220 // 15`. | None (still 14 units = 210 min). The constant now says what it means. |
| C2 | `src/environment/environment.py` | Added read-only helpers `get_service_minutes`, `get_service_units`, `get_move_minutes`, `get_move_units`. | None. |
| C3 | `src/environment/distances.py` (new) | All-pairs shortest paths in units and in (units, exact minutes). | None. |
| C4 | `src/environment/__init__.py` | Exports the new helpers. | None. |

## Review findings

**F1 - Every valid solution costs exactly 14 units (the whole budget).**
Every MOVE costs 1 unit (all edges are 3-9 min and are rounded up to 15 min). The five VISIT actions cost
2+1+1+1+2 = 7 units. A valid trip needs at least 7 MOVE actions: the only attraction next to Exit is
WaterRide, FerrisWheel's only attraction neighbour is WaterRide, so 6 moves are impossible. 7 + 7 = 14 = budget.
Verified by exhaustive search: the reachable state space has exactly **one goal state**, `("Exit", 31, 14)`.
Consequences: (a) all complete algorithms return cost 14, so "optimal cost" cannot separate them; they differ only in
nodes / frontier / time; (b) a local-search objective based on units alone is flat, so the local-search objective uses
the **exact trip minutes** (queue + ride + exact walking minutes) while `path_cost` (units) is still reported.

**F2 - Numeric inconsistencies in the Phase I problem-model document (code was correct).**
- The document says the budget is 180 min in some sections and 210 min in others. The code uses 210 min = 14 units.
  With 180 min (12 units) the problem would have **no** solution because the optimum needs 14 units.
- The document lists T in {0..12} (13 values) and gives |S| = 10 x 32 x 13 = 4160. With T in {0..14} the theoretical
  size is **10 x 32 x 15 = 4,800** (still inside the required 1,000-10,000). Counting the states actually reachable by
  BFS gives **2,289**.
- The document writes `CostUnits = d / 15`; the code (correctly) uses `ceil(d / 15)`.

**F3 - Rounding hides travel-time differences.** Because every edge costs 1 unit, a 3-minute and a 9-minute edge are
equal for all graph-search algorithms. This is a documented limitation of the Phase I discretisation, not a bug.
It is why the local-search objective uses exact minutes.

## Not changed on purpose
The 210-minute budget is **not** raised. Raising it would make the problem less degenerate, but it would invalidate all Phase I
measurements. If the team ever wants that, it must be a team decision and Phase I must be re-run.
