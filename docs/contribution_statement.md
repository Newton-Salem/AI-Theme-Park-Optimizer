# Contribution Statement

**Course:** CSAI 301 - Artificial Intelligence  
**Project:** AI Theme Park Trip Optimizer (Phase I and Phase II)  
**Team leader / submitter:** Mohamed Essam 202401171  
**Repository:** https://github.com/Newton-Salem/AI-Theme-Park-Optimizer

| Member | Student ID | Phase I role | Phase II role |
|---|---|---|---|
| Mohamed | 202401171 | Problem modeling and environment | Environment review, heuristics, Hill Climbing, Minimax bonus |
| Jana  |  | BFS and DFS | Greedy Best-First Search, Simulated Annealing |
| Habiba |  | UCS and IDS | A* Search, Genetic Algorithm |
| Ahmed |  | Visualization and graphs | Visualization of informed and local search, comparison charts |
| Sama |  | Integration, testing, documentation | Integration, experiment orchestration, comparison, report, README |

## Phase I

- **Mohamed:** defined the state space `(location, visited_mask, time_units)`, the actions, the transition function, the step costs, the goal test and the modeling assumptions; wrote `environment.py` and the problem model document.
- **Jana:** implemented BFS and DFS, with the required metrics (path, cost, generated and expanded nodes, maximum frontier, running time).
- **Habiba:** implemented UCS and IDS, with the same metrics.
- **Ahmed:** built the environment map, search path and timeline visualizations.
- **Sama:** integrated the four algorithms in `main.py`, unified the result format and metrics, and wrote the tests, README and report.

## Phase II

- **Mohamed:**
  - Reviewed the Phase I model and wrote "Changes Since Phase I". Findings: every valid trip costs exactly 14 units (the whole budget), and the state-space size in the Phase I document was wrong (4,800 theoretical states, 2,289 reachable).
  - Designed two heuristics and verified admissibility and consistency exhaustively on all states and transitions.
  - Defined the shared local-search model (candidate, decoding, objective, neighborhood), implemented Hill Climbing with 10 seeded runs and a random-restart variant, and validated it against exhaustive evaluation of all 120 candidates.
  - Bonus: designed the adversarial "Park Disruption Game" and implemented Minimax, Alpha-Beta and memoization.
- **Jana:** implemented Greedy Best-First Search (run with both heuristics) and Simulated Annealing with its cooling schedule; ran at least 10 seeded experiments and saved convergence histories.
- **Habiba:** implemented A* Search (run with both heuristics) and the Genetic Algorithm (representation, fitness, selection, crossover, mutation, population size, generations); ran at least 10 seeded experiments and saved convergence histories.
- **Ahmed:** visualized the explored states and final paths of Greedy and A*, the convergence plots of Hill Climbing, Simulated Annealing and the Genetic Algorithm, and the summary charts comparing all nine algorithms; extended the Phase I visualization pipeline.
- **Sama:** integrated all new algorithms, fixed the common result format, organized the raw runs, built the nine-algorithm comparison table, and coordinated the report, README, contribution statement and video.

## Shared work

All members contributed to the Phase I and Phase II reports (each wrote the sections about their own work), recorded their own part of each video, and reviewed the final code. Every member can explain the code and the theory of the algorithms they implemented, as required for the oral discussion.
