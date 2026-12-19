# 3-minute video script (about 420 spoken words)

**0:00-0:20 Problem (Mohamed).** A visitor must ride five attractions and reach the Exit within 210 minutes. State = (location, visited mask,
time in 15-minute units). Only one goal state exists; every valid trip costs 14 units.

**0:20-0:50 Heuristics (Mohamed).** H1 = remaining ride time. H2 = H1 + farthest forced detour. Both admissible and consistent, so A* stays optimal.

**0:50-1:20 Informed search (Jana / Habiba).** Show `a__h1_explored.png` vs `a__h2_explored.png`: A* expands 1166 nodes with H1 and 139 with H2.
Greedy: 24 vs 14 expansions, no optimality guarantee.

**1:20-2:00 Local search (Jana / Habiba / Mohamed).** Candidate = visit order of 5 attractions, objective = exact minutes. Show the three
convergence plots. Ten seeds each: HC 125.6 mean (stuck at 126 in 6 runs), SA 125.0 (10/10 optimal), GA 125.2 (8/10).

**2:00-2:35 Comparison (Sama / Ahmed).** Show `all_algorithms_summary.png`. Four panels, never mixed: cost, time, memory, effort.
Graph search optimises rounded units, so it returns 127-134 minutes; local search reaches the true 125-minute optimum.

**2:35-3:00 Takeaways (all).** Informed search cuts work by 8x; guarantees only hold in the model's cost units; SA was the most reliable;
the Minimax bonus shows one closing path raises the trip to 225 min; everything runs with `python src/main.py`.
