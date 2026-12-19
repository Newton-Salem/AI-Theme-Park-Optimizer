# 🎢 AI Theme Park Trip Optimizer

An Artificial Intelligence project that uses search algorithms to explore and optimize visitor routes inside a theme park.

The project provides a modular implementation of uninformed search (Phase I) plus heuristic and local search (Phase II), allowing different search strategies to operate on the same environment and be evaluated using consistent performance metrics.

## 📌 Project Overview

The AI Theme Park Trip Optimizer is developed using Python and follows a modular architecture that separates the environment, search algorithms, visualization, and performance evaluation.

The system represents the theme park as a graph-based environment and provides a common interface for search algorithms to explore possible routes and generate solutions.

The project is organized into independent modules to make the code easier to maintain, test, extend, and integrate.

## 🧠 Implemented Search Algorithms

**Phase I** - four uninformed search algorithms (see the Phase II section below for the five new ones):

| Algorithm | Description |
|---|---|
| Breadth-First Search (BFS) | Explores states level by level using a FIFO queue. |
| Depth-First Search (DFS) | Explores one search branch as deeply as possible before backtracking. |
| Uniform Cost Search (UCS) | Expands the state with the lowest cumulative path cost. |
| Iterative Deepening Search (IDS) | Combines depth-limited DFS with progressively increasing depth limits. |

All algorithms operate on the same environment and use shared state representations, transition rules, and goal conditions to ensure consistency during evaluation.

## 📁 Project Structure

The repository follows a modular directory structure, with each component responsible for a specific part of the system.

```text
AI-Theme-Park-Optimizer/
│
├── src/
│   ├── environment/
│   │   └── environment.py
│   │
│   ├── algorithms/
│   │   ├── bfs.py
│   │   ├── dfs.py
│   │   ├── ucs.py
│   │   └── ids.py
│   │
│   ├── visualization/
│   │   └── visualization.py
│   │
│   ├── utils/
│   │   └── metrics.py
│   │
│   └── main.py
│
├── results/
│   ├── graphs/
│   └── tables/
│
├── docs/
│   ├── problem_model.md
│   ├── report.pdf
│   └── contribution_statement.md
│
├── README.md
├── requirements.txt
└── .gitignore
```

### Directory and Module Description

#### `src/environment/`

Contains the theme park environment implementation.

- **environment.py** – Defines the park structure, locations, connections, state representation, available actions, transition function, and goal conditions.

#### `src/algorithms/`

Contains the implementations of the uninformed search algorithms.

- **bfs.py** – Breadth-First Search implementation.
- **dfs.py** – Depth-First Search implementation.
- **ucs.py** – Uniform Cost Search implementation.
- **ids.py** – Iterative Deepening Search implementation.

Each algorithm uses the shared environment to explore possible states and search for valid solutions.

#### `src/visualization/`

Contains the visualization components.

- **visualization.py** – Responsible for presenting search results and visual representations of algorithm performance.

#### `src/utils/`

Contains shared utility functions.

- **metrics.py** – Handles the collection and calculation of search performance metrics, such as generated nodes, expanded nodes, frontier size, and execution time.

#### `src/main.py`

Serves as the main entry point of the application. It coordinates the execution of the implemented algorithms, collects their results, and connects the different project modules.

#### `results/`

Stores the output generated during algorithm execution and evaluation.

- **graphs/** – Contains performance graphs and visual comparisons.
- **tables/** – Contains structured performance results and comparison tables.

#### `docs/`

Contains the project's technical documentation and supporting reports.

- **problem_model.md** – Documents the formal problem formulation and environment specification.
- **report.pdf** – Contains the project report and evaluation results.
- **contribution_statement.md** – Documents the distribution of tasks and individual contributions.

## ⚙️ Technologies & Tools

- **Programming Language:** Python
- **Version Control:** Git & GitHub
- **Development Environment:** Visual Studio Code
- **Core Concepts:** Graph Representation, State-Space Search, Uninformed Search, Performance Analysis, and Algorithm Visualization.

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Newton-Salem/AI-Theme-Park-Optimizer.git
```

### 2. Navigate to the Project Directory

```bash
cd AI-Theme-Park-Optimizer
```

### 3. Install Dependencies

Make sure Python is installed, then run:

```bash
pip install -r requirements.txt
```

### 4. Run the Project

Execute the main application from the repository root:

```bash
python -m src.main
```

## 📊 Performance Evaluation

The implemented algorithms are evaluated using a shared set of performance metrics to provide a fair comparison between different search strategies.

The evaluation includes:

- **Solution Path:** The sequence of actions leading to the goal.
- **Path Cost:** The total accumulated search cost.
- **Estimated Trip Time:** The estimated time required to complete the trip.
- **Nodes Generated:** The number of successor states generated.
- **Nodes Expanded:** The number of states whose successors are explored.
- **Maximum Frontier Size:** The maximum number of states stored in the frontier.
- **Execution Time:** The actual time taken by each algorithm to complete its search.

The collected results are used to generate comparison tables and performance graphs.

## 👥 Team Contributions

The project is developed collaboratively, with responsibilities divided among team members.

| Team Member | Responsibility |
|---|---|
| Mohamed | Problem Modeling and Environment Implementation |
| Jana | BFS and DFS Implementation |
| Habiba | UCS and IDS Implementation |
| Ahmed | Visualization and Performance Graphs |
| Person 5 | Integration, Testing, and Documentation |

## 🔮 Future Development

The project is designed with extensibility in mind. Its modular architecture provides a foundation for introducing additional search techniques and optimization strategies.

Potential future extensions include:

- Informed Search Algorithms (Greedy Best-First Search and A*).
- Local Search Algorithms (Hill Climbing and Simulated Annealing).
- Genetic Algorithms.
- Advanced route optimization strategies.
- Additional visualization and performance analysis tools.

## 📄 Documentation

For more technical details about the environment design, state representation, transition model, constraints, and search problem formulation, refer to:

- `docs/problem_model.md`
- `docs/report.pdf`

---

**Course:** Artificial Intelligence (CSAI 301)  
**Project:** AI Theme Park Trip Optimizer  
**Phase:** Phase I – Uninformed Search

---


---

## Phase II - Heuristic Search, Local Search and Full Comparison

Phase II keeps the Phase I environment unchanged and adds five algorithms, so **nine algorithms** are compared:

| Family | Algorithms | Files |
|---|---|---|
| Uninformed (Phase I) | BFS, DFS, UCS, IDS | `src/algorithms/{bfs,dfs,ucs,ids}.py` |
| Informed | Greedy Best-First, A* - each with **H1** and **H2** | `greedy.py`, `astar.py`, `src/heuristics/heuristics.py` |
| Local search | Hill Climbing, Simulated Annealing, Genetic Algorithm | `hill_climbing.py`, `simulated_anneling.py`, `genetic_algorithm.py`, `local_search_common.py` |

### Run everything (one command, from the repository root)

```bash
pip install -r requirements.txt
python src/main.py                 # Phase I + Phase II, all figures and tables
python src/main.py --phase2-only   # skip the Phase I figures
python src/main.py --phase1-only   # Phase I only
python src/main.py --seeds 30      # more seeds per local-search algorithm (default 10, minimum 10)
python src/main.py --no-bonus      # skip the optional Minimax bonus run
python -m pytest -q tests          # 37 tests: environment, heuristics, HC, minimax, Phase II integration
```

Runs are reproducible: every local-search run is seeded (default seeds 1-10, all distinct).

### Official Phase II output format

**Greedy and A\*** (`src/phase2_runner.run_heuristic_search`) return
`algorithm` ("GREEDY" / "A*"), `heuristic` ("H1" / "H2"), `status` ("SUCCESS" / "NO_SOLUTION"), `path` (full Phase I
states `(location, visited_mask, time_units)`), `actions`, `path_cost` (15-minute units), `nodes_generated`,
`nodes_expanded`, `max_frontier_size`, `execution_time` (seconds, `time.perf_counter()`), `explored` (expanded states, in order).

**Hill Climbing, Simulated Annealing, Genetic Algorithm** (`src/phase2_runner.run_local_search`) return
`algorithm`, `seed`, `status`, `best_solution` (full Phase I states of the decoded trip), `best_cost` (15-minute units,
Phase I convention), `convergence_history` (best-so-far objective in exact minutes), `iterations`, `execution_time`.
Extra documented fields: `best_cost_minutes`, `evaluations`, `visit_order`, `actions`, `configuration`.

Every result is checked by `src/utils/validation.py` (legal transitions, goal reached, cost recomputed, best-so-far
history, distinct seeds, reproducibility) before any figure or table is produced.

### Metric definitions (read before comparing numbers)

* **Cost units.** `path_cost` / `best_cost_units` are 15-minute units. Every valid trip costs exactly 14 units
  (`docs/changes_since_phase1.md`, F1), so units cannot rank valid trips.
* **Exact minutes.** `best_cost_minutes` and `convergence_history` of the local-search methods are *exact trip minutes*
  (queue + ride + exact walking); `best_cost` stays in units so the shared pipeline accepts it. The comparison table also gives `cost_minutes_exact` for every graph-search path.
  The best known trip is **125 minutes** (exhaustive check of all 120 visit orders).
* **Memory proxy.** Graph search: `max_frontier_size` (peak nodes). Local search: peak candidates held at once
  (HC: current + all scored neighbours, SA: 3, GA: 2 x population). These are *not* the same quantity; the table states the meaning per row.
* **Search effort.** Graph search: generated / expanded nodes. Local search: iterations (HC steps, SA steps, GA generations) and objective
  evaluations. Local-search fields are never filled into frontier columns; non-applicable cells are blank.
* **Best / average / worst** of a stochastic algorithm = lowest / mean / highest `best_cost_minutes` over *successful* runs.
  Failed runs are excluded from those statistics but counted in `success_rate` and `failed_runs`.

### Generated files

| File | Content |
|---|---|
| `results/tables/all_algorithms_comparison.csv` | the nine-algorithm comparison (time, memory proxy, cost, optimality, completeness) |
| `results/tables/local_search_runs.csv` | one row per algorithm and seed |
| `results/tables/local_search_summary.csv` | best / mean / worst / std per local-search algorithm |
| `results/tables/phase_ii_performance_summary.csv` | Ahmed's visualization summary |
| `results/tables/minimax_bonus_summary.csv` | Minimax / Alpha-Beta bonus results (0, 1, 2 closures) |
| `results/raw_runs/*.json` | complete raw runs (states, histories, configurations) |
| `results/graphs/greedy_h*_*.png`, `a__h*_*.png` | final path, timeline and explored states for Greedy / A* with H1 and H2 |
| `results/graphs/{hill_climbing,simulated_annealing,genetic_algorithm}_convergence.png` | convergence plots |
| `results/graphs/all_algorithms_summary.png` | four-panel summary of all nine algorithms |

### Documentation

`docs/heuristics.md` (H1/H2, admissibility, consistency), `docs/hill_climbing.md` (shared local-search model),
`docs/changes_since_phase1.md`, `docs/phase2_comparison.md` (analysis), `docs/minimax_bonus.md` (optional bonus),
`docs/video_script.md` (3-minute video), `docs/phase2_checklist.md` (who must still do what).

### Minimax bonus (optional, +3%)

The assignment note says that applying Minimax to the chosen problem counts as a **3% bonus** on top of the 50 points.
The team's bonus is the *Park Disruption Game* (`src/environment/adversarial_game.py`, `src/algorithms/minimax.py`,
`docs/minimax_bonus.md`): MAX is the visitor, MIN is the park, which may close up to *k* walking paths. `python src/main.py`
runs it with Alpha-Beta for k = 0, 1, 2 and saves `results/tables/minimax_bonus_summary.csv`:

| Closures MIN may use | Game value | Trip time | Inside the 210-minute Phase I budget |
|---|---|---|---|
| 0 | -14 | 210 min | yes (equals the UCS / A* optimum) |
| 1 | -15 | 225 min | no |
| 2 | -17 | 255 min | no |

Minimax / Alpha-Beta comparison and the decision analysis are in `docs/minimax_bonus.md`. The bonus is separate from, and
does not replace, any required Phase II task.
