# Minimax Bonus: the Park Disruption Game (Person 1)

## Why this is a genuine adversarial game
Two players with opposite goals act alternately on the same park, actions and costs as Phase I.
- **MAX (visitor):** finish all 5 attractions and reach Exit as fast as possible.
- **MIN (park disruptions):** may close up to `k` walking paths (maintenance / crowd control) to slow the visitor down.
  MIN may not make the trip impossible (the visitor must still be able to reach all unvisited attractions and Exit).

## Formal definition
- **State:** `(location, visited_mask, time_units, closed_edges, closures_left, player_to_move)`.
- **Actions:** MAX: `VISIT` (as Phase I) or `MOVE` over an open path. MIN: `CLOSE (a,b)` or `PASS`.
- **Transition:** deterministic; MAX actions use the Phase I costs, MIN actions cost no time. Turn order MAX, MIN, MAX, ...
- **Terminal:** goal reached -> `utility = -time_units`; visitor cannot finish within the horizon -> `utility = -100`.
  Dead positions are detected with `time + h2(s) > horizon`; h2 stays a lower bound because closures only lengthen walks.
- **Horizon:** the Phase I budget is already fully used by every plan (finding F1), so the game horizon is budget + 4 units;
  the report states whether the visitor still finishes inside the original 14 units.
- **Algorithms:** Minimax and Alpha-Beta (`src/algorithms/minimax.py`), each with or without a transposition table.

## Results (`python src/run_mohamed_part.py`)
| Closures MIN may use | Game value | Trip time | Inside the original 210-min budget? |
|---|---|---|---|
| 0 (ordinary planning) | -14 | 210 min | yes (equals the UCS / A* optimum) |
| 1 | -15 | 225 min | no - MIN can force a failure under the original budget |
| 2 | -17 | 255 min | no |

Minimax vs Alpha-Beta (1 closure, horizon = budget + 1), identical value -15:

| Algorithm | Transposition table | Nodes | Time |
|---|---|---|---|
| Minimax | no | 1,036,794 | 2.79 s |
| Alpha-Beta | no | 20,517 | 0.10 s |
| Minimax | yes | 40,833 | 0.14 s |
| Alpha-Beta | yes | 7,372 | 0.04 s |

Decision comparison: with no adversary the visitor may start toward RollerCoaster or FerrisWheel (both -14). With one
closure only RollerCoaster keeps the value -15 (FerrisWheel -16, GiftShop -17): the adversarial analysis changes the recommended
first move. The optimal-play line (MIN closes FerrisWheel-WaterRide right after the visitor commits to RollerCoaster) is saved in
`results/tables/minimax_principal_variation.txt`.

## Limitations
Closures are permanent and chosen with full knowledge of the visitor's position (worst case). Queue-time surges were not
modelled because they are always paid eventually and would give MIN no real choice. A different adversary would give different values.
