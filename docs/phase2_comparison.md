# Phase II - Nine-algorithm comparison and analysis

All numbers come from `python src/main.py` (tables in `results/tables/`). Runtimes are wall-clock on one machine and vary a few
percent between runs; rankings, not absolute times, are what the report should state. Local-search rows use seeds 1-10.

## 1. Results (exact trip minutes: best known = 125)

| Algorithm | Cost units | Exact minutes | Nodes expanded / evaluations | Memory proxy | Complete | Guaranteed optimal |
|---|---|---|---|---|---|---|
| BFS | 14 | 127 | 1808 expanded | 359 frontier | Yes | No (minimises depth) |
| DFS | 14 | 134 | 2041 expanded | 42 frontier | Yes | No |
| UCS | 14 | 134 | 2053 expanded | 438 frontier | Yes | Yes (in units) |
| IDS | 14 | 127 | 4673 expanded | 13 frontier | Yes | No |
| Greedy + H1 | 14 | 127 | 24 expanded | 45 frontier | Yes | No |
| Greedy + H2 | 14 | 127 | 14 expanded | 42 frontier | Yes | No |
| A* + H1 | 14 | 133 | 1166 expanded | 325 frontier | Yes | Yes (in units) |
| A* + H2 | 14 | 134 | 139 expanded | 261 frontier | Yes | Yes (in units) |
| Hill Climbing | 14 | best 125 / mean 125.6 / worst 126 | 63.5 evaluations | 26 candidates | No | No |
| Simulated Annealing | 14 | best 125 / mean 125.0 / worst 125 | 181 evaluations | 3 candidates | No | No |
| Genetic Algorithm | 14 | best 125 / mean 125.2 / worst 126 | 75.2 evaluations (unique) | 100 candidates | No | No |

Local-search stability over 10 seeds: HC reached 125 in 4/10 runs, SA in 10/10, GA in 8/10; all 30 runs produced a valid trip.

## 2. Answers to the required questions

**Lowest valid cost.** In the Phase I unit model every method returns 14 units; the only possible valid cost, because the state space
has a single goal state (`("Exit", 31, 14)`). So "optimal" in units is shared by all nine algorithms, and only UCS and A* *guarantee* it.
In exact minutes the best trip is 125, found by all three local-search methods (best run) but **not** by any graph-search method
(127-134), because graph search minimises rounded units and is blind to the exact minutes. 125 is the true optimum of the
permutation model (all 120 orders checked), not just the best observed.

**Fastest.** Hill Climbing and Greedy are fastest (about 10^-4 s), then A* with H2, then SA; BFS/DFS/UCS/IDS and A* with H1 are in the
millisecond range and the Genetic Algorithm is slowest (tens of ms, 200 generations x 50 individuals).

**Memory.** Under the proxies: IDS (13) and SA (3) use least; UCS (438) and BFS (359) most. Frontier nodes and candidates are different
objects, so compare within a family first.

**Complete.** BFS, DFS, UCS, IDS, Greedy and A* are complete on this finite space (time strictly increases, so there are no infinite paths,
and each uses a visited / best-cost table). HC, SA and GA are not complete: they can end without a valid trip (none did here, but that is
an observation, not a guarantee).

**Effect of h1 vs h2.** h2 >= h1 everywhere (docs/heuristics.md). For A*: 1166 -> 139 expanded nodes (about 8x fewer), generated 1479 -> 400,
frontier 325 -> 261, runtime about 5x lower. For Greedy: 24 -> 14 expanded. Cost in units is identical (14). Exact minutes differ
(A* H1 133, A* H2 134) only because ties among cost-14 paths are broken arbitrarily.

**Stability.** SA was the most stable (std 0.0 min), GA next (std 0.4), plain HC the least (std 0.49, stuck in a local optimum 6/10 times at 126).

## 3. Strengths and failure modes

* BFS / IDS - simple and complete; BFS has a large frontier, IDS has the smallest memory but re-expands states (4673 expansions).
* DFS - small frontier, but returns whatever path it meets first (134 min).
* UCS - guaranteed optimal in units; expands about as many nodes as BFS.
* Greedy - almost free (14-24 expansions) and finds a valid trip here, but has no optimality guarantee and could return a poor path.
* A* - optimal in units and far cheaper with h2; guarantee holds only in the 15-minute-unit model, which is why it misses 125 minutes.
* HC - fastest local search; fails by local optima (126 min in 6/10 seeds) unless restarted (docs/hill_climbing.md: 5 restarts reach 125 in 10/10).
* SA - best reliability here: the geometric schedule (T0=100, alpha=0.95) lets it escape the 126-minute optimum.
* GA - robust but slowest; population and generations are generous for a 120-candidate space.

## 4. Honest limitations to state in the report

1. The Phase I discretisation makes every valid trip cost 14 units; local search therefore minimises exact minutes, a different objective from
   the graph-search one. This is documented in `docs/changes_since_phase1.md` (F1, F3).
2. The local-search space has 120 candidates (7 valid), so SA/GA/HC are being tested on a tiny space; exhaustive search would be cheaper.
   The comparison shows behaviour, not a scaling claim.
3. `evaluations` of GA counts unique candidates (cached), SA / HC count every call; treat it as a rough effort measure.
4. Runtimes of sub-millisecond runs are noisy.
