# Local-search model and Hill Climbing (Person 1)

## Shared model (`src/algorithms/local_search_common.py`) - SA and GA must use it too
- **Candidate:** a permutation (tuple) of the 5 required attractions = visit order. 5! = 120 candidates.
- **Decoding:** walk the best route (min units, ties by exact minutes) to each attraction, VISIT it, finally walk to Exit.
  Every candidate decodes to legal MOVE/VISIT actions with the Phase I costs.
- **Valid:** decoded units <= 14. Only **7 of the 120** candidates are valid (objective 125, 126, 127, 133, 134 minutes).
- **Objective (minimise):** valid -> exact trip minutes; invalid -> `1000 + 15*(units over budget) + minutes`.
  Invalid can never beat valid. `path_cost` (units) is reported separately (always 14 for valid trips).
- **Neighbourhood:** swap two positions, reverse a segment, relocate one attraction (25 distinct neighbours of a candidate).
- **Helpers for Jana/Habiba:** `random_candidate(rng)`, `random_neighbor(order, rng)`, `get_neighbors(order)`,
  `candidate_objective(order)`, `evaluate_candidate(order)`, `decode_candidate(order)`, `exhaustive_optimum()`.
- **Ground truth:** `exhaustive_optimum()` evaluates all 120 candidates -> optimum = **125 min**, unique candidate
  `RollerCoaster > BumperCars > HauntedHouse > WaterRide > FerrisWheel`. Use it to report whether a stochastic run found the global optimum.

## Hill Climbing (`src/algorithms/hill_climbing.py`)
Steepest-ascent: evaluate all neighbours, move to the best one only if strictly better; stop at a local optimum.
Plateau: no sideways moves by default (`sideways_moves=0`; there are no equal-valued neighbours here anyway).
Optional random restarts after each local optimum; the best solution over all restarts is returned.

| Parameter | Default | Justification |
|---|---|---|
| `restarts` | 0 (plain) and 5 (variant) | Plain HC shows the local-optimum failure mode; 5 restarts reach the optimum in 10/10 seeds. |
| `max_iterations` | 1000 | Safety cap; the search space has 120 candidates so it is never reached. |
| `sideways_moves` | 0 | No plateaus in this landscape. |
| seeds | 1..10 | Same list proposed for SA and GA. |

Results (seeds 1-10, minutes, lower is better; known optimum 125):

| Variant | best | mean | worst | std | optimum reached | mean evaluations |
|---|---|---|---|---|---|---|
| Hill Climbing (plain) | 125 | 125.6 | 126 | 0.49 | 4/10 | 64 |
| Hill Climbing (5 restarts) | 125 | 125.0 | 125 | 0.00 | 10/10 | 404 |

Honest remark for the report: the space has only 120 candidates, so exhaustive search (120 evaluations) is cheaper than
HC with restarts (about 404 evaluations). Local search is still required by the assignment and is used here as a method
comparison; optimality is **not guaranteed** for HC (it can stop in a local optimum, as the plain runs show).

## Result contract (HC)
`algorithm, success, solution (visit order), path + actions (decoded Phase I-format trip, so the existing visualization works),
path_cost (units), path_cost_minutes, objective_value (exact minutes), iterations, evaluations,
generated/expanded/frontier = None (N/A), execution_time_seconds (time.perf_counter), seed,
history (best-so-far per iteration, history_direction = "minimize"), configuration, restart_log`.

## Handoffs
- **Sama:** use `run_experiments`, `summarize_runs`, `save_runs` (CSV + JSON). Local-search "memory" proxy: evaluations / candidates stored.
- **Ahmed:** convergence data is `result["history"]` in `results/raw_runs/hill_climbing_runs.json` (lower is better; the first value is the initial candidate, invalid starts show values above 1000).
- **Jana / Habiba:** import the shared model; do not redefine the objective.
