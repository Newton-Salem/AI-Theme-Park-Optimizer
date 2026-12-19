# Phase II status and remaining steps (updated by Sama)

## Already in the repository and passing
- [x] Two heuristics with admissibility/consistency proofs (`docs/heuristics.md`, tests)
- [x] Greedy and A*, H1 and H2; Hill Climbing, Simulated Annealing, Genetic Algorithm on one shared representation
- [x] Official output format (adapters), validation, 10 distinct seeds, reproducibility check
- [x] Nine-algorithm comparison table, best/average/worst summary, all figures, all-algorithms summary chart
- [x] Minimax bonus (+3%) wired into `python src/main.py`
- [x] Unified entry point `python src/main.py`, 37 tests

## Files Sama owns / added (nothing else was edited)
`src/main.py`, `src/phase2_runner.py`, `src/utils/validation.py`, `src/visualization/all_algorithms_chart.py` (new file),
`tests/test_phase2_integration.py`, `README.md`, `requirements.txt`, `docs/{phase2_comparison,video_script,phase2_checklist,contribution_statement}.md`.
Greedy, A*, `metrics.py`, `integration.py`, all other algorithms, heuristics and the environment are **unchanged**.

## Two things to tell teammates (no code change is required from them)
1. **Ahmed:** local-search `best_cost` is in 15-minute units (your validator requires that), so `local_search_comparison.png`
   shows 14 for every method. The informative cost (exact minutes, `best_cost_minutes`) is in the tables and in
   `all_algorithms_summary.png`. If he wants minutes in his chart, it is a small change in his `draw_local_search_comparison` input.
2. **Jana / Habiba:** `explored` is filled by the runner (it records the states passed to `get_successors`), so their files stay as they are.
   If they later return `explored` themselves, nothing breaks.

## Still open (needs people)
1. Team review (~30 min): everyone confirms the output format and the units-vs-minutes note.
2. Parameter justification: Jana (SA: T0=100, alpha=0.95, 1000 iterations) and Habiba (GA: population 50, 200 generations, ...) - one paragraph each.
3. Report `docs/report.pdf`: Sama coordinates, each owner writes about one page on their algorithm; reuse `docs/` and the figures.
4. Contribution statement: each member edits their own lines.
5. Video (3 min): record from `docs/video_script.md`.
6. Minimax bonus: Mohamed confirms with the instructor that the adversarial model counts.
7. Final check from a clean clone: `pip install -r requirements.txt && python src/main.py && python -m pytest -q tests`.
