# 🎢 AI Theme Park Trip Optimizer

An Artificial Intelligence project that models a theme park as a state-space search problem and applies multiple AI search and optimization algorithms to find and evaluate visitor routes.

The project is developed in Python using a modular architecture. It includes uninformed search, heuristic search, local search, performance evaluation, algorithm visualization, and an adversarial decision-making bonus feature using Minimax and Alpha-Beta Pruning.

---

## 📌 Project Overview

The **AI Theme Park Trip Optimizer** aims to find effective visitor routes through a theme park while considering the environment's constraints, available attractions, transition rules, and trip budget.

The theme park is represented as a graph-based environment. Each algorithm explores the same problem model using a shared state representation, transition function, and goal conditions.

The project is divided into two main phases:

- **Phase I – Uninformed Search:** Implementation and comparison of classical search algorithms.
- **Phase II – Heuristic Search, Local Search, and Full Comparison:** Implementation of informed and optimization-based algorithms, experimental evaluation, and visualization.

An additional **Minimax and Alpha-Beta Pruning feature** is implemented as a course bonus.

## 🎯 Project Objectives

- Model a theme park as a state-space search problem.
- Implement different AI search strategies.
- Design and evaluate heuristic functions.
- Apply local search and optimization techniques.
- Compare algorithms using consistent performance metrics.
- Visualize search paths, algorithm performance, and convergence.
- Explore adversarial decision-making using Minimax and Alpha-Beta Pruning.

---

# 🧠 Implemented Algorithms

## Phase I – Uninformed Search

The first phase implements four uninformed search algorithms.

| Algorithm | Description |
|---|---|
| Breadth-First Search (BFS) | Explores states level by level using a FIFO queue. |
| Depth-First Search (DFS) | Explores one search branch deeply before backtracking. |
| Uniform Cost Search (UCS) | Expands the state with the lowest cumulative path cost. |
| Iterative Deepening Search (IDS) | Combines depth-limited DFS with progressively increasing depth limits. |

All four algorithms operate on the same environment and use shared state representations and transition rules to ensure a consistent comparison.

## Phase II – Informed (Heuristic) Search

The second phase introduces heuristic-based search to guide the exploration toward promising states.

### Implemented Algorithms

- **Greedy Best-First Search**
- **A* Search using Heuristic H1**
- **A* Search using Heuristic H2**

### Heuristic Design

Two different heuristic functions, H1 and H2, are defined for the theme park problem.

The heuristics are evaluated based on:

- Their estimated remaining cost.
- Admissibility.
- Consistency.

An exhaustive verification process is used to compare heuristic estimates against optimal remaining costs across reachable states and transitions.

### Heuristic Verification Results

| Heuristic | Admissible | Consistent |
|---|---|---|
| H1 | Yes | Yes |
| H2 | Yes | Yes |

Both heuristics passed the implemented exhaustive verification tests.

## Phase II – Local Search

Three local search algorithms are implemented to explore and improve candidate theme park solutions.

| Algorithm | Description |
|---|---|
| Hill Climbing | Iteratively improves a candidate solution by exploring neighboring solutions. |
| Simulated Annealing | Uses a cooling schedule and probabilistic acceptance to explore the solution space and reduce the risk of local optima. |
| Genetic Algorithm | Evolves a population of candidate solutions using selection, crossover, and mutation. |

### Experimental Setup

To evaluate the stochastic algorithms fairly:

- Each algorithm is executed at least 10 times.
- Different random seeds are used for reproducibility.
- Best, average, and worst results are recorded.
- Solution quality and execution performance are measured.
- Convergence graphs are generated to illustrate the optimization process.

The experiments also include an exhaustive evaluation of the candidate solutions used to establish the best achievable objective value within the tested candidate set.

---

# 🎮 Bonus Feature – Minimax and Alpha-Beta Pruning

The project includes an adversarial decision-making scenario using **Minimax**, which contributes a **3% course bonus** according to the project description.

### Bonus Scenario

A visitor attempts to plan a route through the theme park while an adversary can close selected attractions.

The system evaluates possible decisions under different attraction-closure scenarios and determines the best available visitor decisions.

### Implemented Features

- Minimax decision-making.
- Alpha-Beta Pruning.
- Memoization.
- Evaluation under different numbers of attraction closures.
- Comparison of Minimax and Alpha-Beta performance.
- Visitor first-move analysis.
- Principal Variation output.

### Minimax vs Alpha-Beta Experimental Results

The following results were obtained from the tested configuration:

| Algorithm | Nodes Explored | Execution Time |
|---|---:|---:|
| Minimax | 1,036,794 | 3.53 s |
| Alpha-Beta | 20,517 | 0.13 s |
| Minimax with Memoization | 40,833 | 0.19 s |
| Alpha-Beta with Memoization | 7,372 | 0.05 s |

Both Minimax and Alpha-Beta returned the same game value of **-15** in the tested configuration.

Alpha-Beta Pruning significantly reduced the number of explored nodes while preserving the same decision result.

The bonus experiment demonstrates how adversarial search and pruning techniques can improve decision-making efficiency.

---

# 📊 Performance Evaluation

All algorithms are evaluated using performance measurements appropriate to their search strategy.

The evaluation considers:

| Metric | Description |
|---|---|
| Solution Path | The sequence of actions leading to the goal. |
| Path Cost | The accumulated cost of the selected route. |
| Estimated Trip Duration | The estimated time required to complete the trip. |
| Nodes Generated | The number of successor states generated. |
| Nodes Expanded | The number of states whose successors are explored. |
| Maximum Frontier Size | The maximum number of states stored in the frontier. |
| Execution Time | The actual time taken by an algorithm to complete its execution. |
| Solution Quality | The quality of the resulting candidate solution. |
| Optimality | Whether the algorithm guarantees or finds an optimal solution under the tested conditions. |
| Completeness | Whether the algorithm is guaranteed to find a solution when one exists, under its applicable assumptions. |

### Full Algorithm Comparison

The project compares all nine required search and optimization algorithms:

1. BFS
2. DFS
3. UCS
4. IDS
5. Greedy Best-First Search
6. A* Search
7. Hill Climbing
8. Simulated Annealing
9. Genetic Algorithm

The comparison considers execution time, memory usage, solution cost, optimality, and completeness.

For stochastic algorithms, results from repeated runs are used to report best, average, and worst performance.

---

# 📈 Visualization and Results

The project generates visualizations to make algorithm behavior and experimental results easier to understand.

### Generated Visualizations

- Theme park environment map.
- Search paths and detailed route visualizations.
- Timeline visualizations.
- Greedy Best-First and A* search visualizations.
- Hill Climbing convergence graph.
- Simulated Annealing convergence graph.
- Genetic Algorithm convergence graph.
- Local search comparison chart.
- Overall algorithm performance comparison chart.

### Experimental Results

The generated results include:

- Algorithm comparison tables.
- Phase II performance summaries.
- Local search experiment results.
- Individual stochastic algorithm run records.
- Raw experimental data.
- Convergence and performance graphs.

These outputs support the analysis of algorithm behavior and the comparison between different search strategies.

---

# 📁 Project Structure

The repository is organized into modular components separating the environment, algorithms, visualization, utilities, and experimental results.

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
│   │   ├── ids.py
│   │   ├── greedy.py
│   │   ├── astar.py
│   │   ├── hill_climbing.py
│   │   ├── simulated_anneling.py
│   │   └── genetic_algorithm.py
│   │
│   ├── visualization/
│   │   ├── visualization.py
│   │   └── integration.py
│   │
│   ├── utils/
│   │   └── metrics.py
│   │
│   ├── run_mohamed_part.py
│   └── main.py
│
├── results/
│   ├── graphs/
│   ├── tables/
│   └── phase_ii_runs/
│
├── docs/
│   ├── problem_model.md
│   ├── report.pdf
│   └── contribution_statement.md
│
├── run_visualization_experiments.py
├── README.md
├── requirements.txt
└── .gitignore
```

**Note:** The structure above describes the main project components. Some filenames may differ depending on the final repository version.

---

# ⚙️ Technologies and Tools

| Technology | Usage |
|---|---|
| Python | Main programming language |
| Git | Version control |
| GitHub | Source code management and collaboration |
| Visual Studio Code | Development environment |
| Matplotlib | Data visualization and performance graphs |
| CSV | Storing experimental results |
| Graph Representation | Modeling the theme park environment |
| AI Search Algorithms | Route exploration and optimization |

---

# 🚀 Getting Started

## 1. Clone the Repository

```bash
git clone https://github.com/Newton-Salem/AI-Theme-Park-Optimizer.git
```

## 2. Navigate to the Project Directory

```bash
cd AI-Theme-Park-Optimizer
```

## 3. Install Dependencies

Make sure Python is installed, then execute:

```bash
pip install -r requirements.txt
```

## 4. Run the Main Application

From the repository root:

```bash
python -m src.main
```

## 5. Run Phase II Experiments

Execute the Phase II visualization and experimental pipeline:

```bash
python run_visualization_experiments.py
```

This pipeline runs the informed and local search experiments, records performance measurements, and generates the corresponding graphs and tables.

## 6. Run the Bonus Experiments

Execute the Minimax, Alpha-Beta, and additional analysis pipeline:

```bash
python -m src.run_mohamed_part
```

The bonus execution generates environment analysis, heuristic verification, Hill Climbing experiments, and Minimax comparisons.

---

# 📂 Generated Output Files

The project stores generated results inside the `results/` directory.

Important output files include:

| File | Description |
|---|---|
| `algorithm_comparison.csv` | Algorithm comparison results. |
| `phase_ii_performance_summary.csv` | Phase II performance summary. |
| `local_search_runs.csv` | Individual local search experiment results. |
| `genetic_algorithm_runs.csv` | Genetic Algorithm run records. |
| `hill_climbing_summary.csv` | Hill Climbing experimental summary. |
| `heuristic_verification.csv` | Heuristic admissibility and consistency results. |
| `environment_review.csv` | Environment and state-space analysis. |
| `minimax_values.csv` | Minimax results under different closure scenarios. |
| `minimax_vs_alphabeta.csv` | Minimax and Alpha-Beta performance comparison. |
| `minimax_first_move.csv` | Best visitor first-move analysis. |
| `minimax_principal_variation.txt` | Principal Variation output. |

Additional graphs and raw experiment files are stored in the corresponding results subdirectories.

---

# 👥 Team Contributions

The project is developed collaboratively, with responsibilities distributed among team members.

| Team Member | Responsibility |
|---|---|
| Mohamed | Problem Modeling and Environment Implementation |
| Jana | BFS and DFS Implementation |
| Habiba | UCS and IDS Implementation |
| Ahmed | Visualization and Performance Graphs |
| Person 5 | Integration, Testing, and Documentation |

The team contribution statement provides further details about individual responsibilities and contributions across the project phases.

---

# 📄 Documentation and Deliverables

The project documentation and deliverables include:

- **Problem Model:** Formal problem formulation, state representation, environment design, transition model, and constraints.
- **Technical Report:** Heuristic design, local search configuration, experimental results, comparisons, and analysis.
- **README:** Project overview, algorithms, setup instructions, and execution details.
- **Contribution Statement:** Individual team responsibilities.
- **Experimental Results:** CSV tables, raw data, and generated graphs.
- **Video Demonstration:** A three-minute demonstration of heuristic search, local search, and the final algorithm comparison.

---

# 🔮 Future Development

Potential future improvements include:

- More advanced heuristic functions.
- Larger and more complex theme park environments.
- Additional adversarial decision-making scenarios.
- Enhanced search-tree visualization.
- More extensive optimization experiments.
- Interactive route-planning interfaces.

---

# 🎓 Course Information

- **Course:** Artificial Intelligence (CSAI 301)
- **Project:** AI Theme Park Trip Optimizer
- **Phase I:** Uninformed Search
- **Phase II:** Heuristic Search, Local Search, and Full Comparison
- **Bonus Feature:** Minimax and Alpha-Beta Pruning

---

**AI Theme Park Trip Optimizer – Applying Artificial Intelligence to Intelligent Route Planning and Optimization.**