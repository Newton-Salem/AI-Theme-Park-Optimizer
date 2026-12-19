
"""Theme park visualization and performance analysis for Phase I and Phase II."""

from pathlib import Path
import csv
import re
from collections import Counter

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch

from src.environment.environment import (
    LOCATIONS,
    PARK_EDGES,
    REQUIRED_ATTRACTIONS,
    TIME_LIMIT_MINUTES,
    TIME_LIMIT_UNITS,
    TIME_UNIT_MINUTES,
    get_successors,
    get_state_time_minutes,
)


# ============================================================
# DIRECTORIES AND CONFIGURATION
# ============================================================

GRAPH_DIR = Path("results/graphs")
TABLE_DIR = Path("results/tables")

COLORS = {
    "BFS": "#2878B5",
    "DFS": "#E28736",
    "UCS": "#2B9A66",
    "IDS": "#9663B5",
    "GREEDY_H1": "#D97706",
    "GREEDY_H2": "#F59E0B",
    "A*_H1": "#0D9488",
    "A*_H2": "#14B8A6",
    "HILL CLIMBING": "#8B5CF6",
    "SIMULATED ANNEALING": "#EC4899",
    "GENETIC ALGORITHM": "#6366F1",
    "TEST": "#D64550",
}

METRICS = {
    "path_cost": "Path cost (15-minute units)",
    "estimated_trip_time_minutes": "Estimated trip time (minutes)",
    "nodes_generated": "Nodes generated",
    "nodes_expanded": "Nodes expanded",
    "max_frontier_size": "Max frontier size",
    "execution_time": "Execution time (seconds)",
}

LOCAL_METRICS = {
    "best_cost": "Best solution cost",
    "iterations": "Iterations / Generations",
    "execution_time": "Execution time (seconds)",
}


# ============================================================
# GENERAL HELPERS
# ============================================================

def _safe_filename(name):
    """Convert an algorithm/configuration name to a safe filename."""

    value = str(name).strip().lower()
    value = re.sub(r"[^a-z0-9_-]+", "_", value)
    return value.strip("_") or "algorithm"


def _finish(fig, filename, save=True, show=True):
    """Save, optionally display, and close a figure."""

    fig.tight_layout()

    if save:
        GRAPH_DIR.mkdir(parents=True, exist_ok=True)
        output = GRAPH_DIR / filename
        fig.savefig(
            output,
            dpi=220,
            bbox_inches="tight",
        )
        print(f"Saved: {output}")

    if show:
        plt.show()

    plt.close(fig)


def _algorithm_color(name):
    """Return a stable color for a known algorithm/configuration."""

    normalized = str(name).upper()

    if normalized in COLORS:
        return COLORS[normalized]

    return COLORS.get(
        normalized.replace("/", "_"),
        "#7C8592",
    )


def _is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


# ============================================================
# THEME PARK GRAPH
# ============================================================

def create_graph():
    """Create the theme park graph."""

    graph = nx.Graph()
    graph.add_nodes_from(LOCATIONS)

    for start, end, minutes in PARK_EDGES:
        graph.add_edge(
            start,
            end,
            weight=minutes,
        )

    return graph


def get_positions():
    """Fixed positions for consistent visualization."""

    return {
        "Entrance": (-4.0, 0.4),
        "RollerCoaster": (-2.0, 2.2),
        "FerrisWheel": (-2.0, -2.2),
        "BumperCars": (0.1, 3.0),
        "HauntedHouse": (1.1, 1.6),
        "WaterRide": (1.2, -1.6),
        "DropTower": (0.0, -3.0),
        "FoodCourt": (-0.4, 0.1),
        "GiftShop": (3.0, 1.1),
        "Exit": (4.0, -1.8),
    }


def _base_graph(ax, graph, pos):
    """Draw the common park graph background."""

    nx.draw_networkx_edges(
        graph,
        pos,
        ax=ax,
        edge_color="#C7CDD3",
        width=1.5,
    )

    node_colors = [
        "#29A56A" if node == "Entrance"
        else "#D94B4B" if node == "Exit"
        else "#4A91D3" if node in REQUIRED_ATTRACTIONS
        else "#E9BD54"
        for node in graph.nodes()
    ]

    nx.draw_networkx_nodes(
        graph,
        pos,
        ax=ax,
        node_color=node_colors,
        node_size=1900,
        edgecolors="white",
        linewidths=1.8,
    )

    nx.draw_networkx_labels(
        graph,
        pos,
        ax=ax,
        font_size=8,
        font_weight="bold",
    )

    edge_labels = nx.get_edge_attributes(
        graph,
        "weight",
    )

    nx.draw_networkx_edge_labels(
        graph,
        pos,
        ax=ax,
        edge_labels=edge_labels,
        font_size=8,
        rotate=False,
        bbox={
            "facecolor": "white",
            "edgecolor": "none",
            "alpha": 0.85,
        },
    )

    ax.legend(
        handles=[
            Patch(color="#29A56A", label="Entrance"),
            Patch(color="#D94B4B", label="Exit"),
            Patch(color="#4A91D3", label="Required attraction"),
            Patch(color="#E9BD54", label="Other location"),
        ],
        loc="upper left",
        fontsize=9,
    )

    ax.set_axis_off()
    ax.margins(0.22)


def draw_park_map(save=True, show=True):
    """Draw the complete theme park environment."""

    graph = create_graph()
    fig, ax = plt.subplots(figsize=(15, 9))

    _base_graph(
        ax,
        graph,
        get_positions(),
    )

    ax.set_title(
        f"Theme park network | "
        f"{TIME_LIMIT_MINUTES} min stated limit | "
        f"{TIME_LIMIT_UNITS * TIME_UNIT_MINUTES} min usable budget",
        fontsize=15,
        pad=20,
    )

    ax.text(
        0.5,
        0.02,
        "Edge labels = original walking time in minutes; "
        "search costs are rounded up separately to 15-minute units.",
        transform=ax.transAxes,
        ha="center",
        fontsize=9,
    )

    _finish(
        fig,
        "theme_park_map.png",
        save,
        show,
    )


# ============================================================
# PATH PROCESSING
# ============================================================

def extract_locations(path):
    """Extract location names from strings or full environment states."""

    result = []

    for item in path:
        if isinstance(item, str):
            name = item

        elif isinstance(item, (tuple, list)) and len(item) == 3:
            name = item[0]

        else:
            raise ValueError(
                "Path entries must be location strings or 3-item states"
            )

        if name not in LOCATIONS:
            raise ValueError(
                f"Unknown location: {name}"
            )

        result.append(name)

    return result


def get_path_actions(path):
    """Infer and validate actions from a full environment-state path."""

    if not path:
        return []

    states = [tuple(state) for state in path]

    if any(len(state) != 3 for state in states):
        raise ValueError(
            "Full environment states are needed for actions"
        )

    actions = []

    for index, (previous, current) in enumerate(
        zip(states, states[1:]),
        start=1,
    ):
        matched = [
            (action, cost)
            for nxt, action, cost in get_successors(previous)
            if nxt == current
        ]

        if not matched:
            raise ValueError(
                f"Invalid environment transition at step {index}"
            )

        action, cost = matched[0]

        actions.append({
            "step": index,
            "type": action[0],
            "location": action[1],
            "cost": cost,
            "time": get_state_time_minutes(current),
            "action": action,
        })

    return actions


def _path_is_full_state(path):
    return bool(path) and all(
        isinstance(state, (tuple, list)) and len(state) == 3
        for state in path
    )


# ============================================================
# ROUTE VISUALIZATION
# ============================================================

def draw_detailed_path(
    path,
    algorithm="BFS",
    save=True,
    show=True,
):
    """Draw a directed route over the theme park graph."""

    if not path:
        raise ValueError("No path to visualize")

    locations = extract_locations(path)
    full_states = _path_is_full_state(path)

    actions = (
        get_path_actions(path)
        if full_states
        else []
    )

    graph = create_graph()
    pos = get_positions()
    color = _algorithm_color(algorithm)

    fig, ax = plt.subplots(figsize=(16, 10))

    _base_graph(
        ax,
        graph,
        pos,
    )

    move_steps = []

    for index, (start, end) in enumerate(
        zip(locations, locations[1:]),
        start=1,
    ):
        if start == end:
            continue

        if not graph.has_edge(start, end):
            raise ValueError(
                f"Invalid edge: {start} -> {end}"
            )

        move_steps.append(
            (index, start, end)
        )

    repetitions = Counter(
        tuple(sorted((start, end)))
        for _, start, end in move_steps
    )

    seen = Counter()

    for step, start, end in move_steps:
        pair = tuple(sorted((start, end)))
        seen[pair] += 1

        occurrence = seen[pair]

        if repetitions[pair] == 1:
            radius = 0.0
        else:
            radius = (
                (0.13 + 0.13 * (occurrence - 1))
                * (1 if occurrence % 2 else -1)
            )

        x1, y1 = pos[start]
        x2, y2 = pos[end]

        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.7,
                "mutation_scale": 18,
                "shrinkA": 31,
                "shrinkB": 31,
                "connectionstyle": f"arc3,rad={radius}",
            },
        )

    ax.set_title(
        f"{algorithm} route | {len(move_steps)} moves",
        fontsize=17,
        pad=18,
    )

    if full_states:
        visited = [
            action["location"]
            for action in actions
            if action["type"] == "VISIT"
        ]

        final_time = get_state_time_minutes(
            tuple(path[-1])
        )

        ax.text(
            0.99,
            0.03,
            f"Visits: {', '.join(visited) or 'none'}\n"
            f"Final estimated time: {final_time} min",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=9,
            bbox={
                "facecolor": "white",
                "edgecolor": "#dddddd",
                "alpha": 0.95,
            },
        )

    ax.text(
        0.01,
        0.02,
        "Arrows show direction. "
        "For exact order/repeated edges, see Action Timeline.",
        transform=ax.transAxes,
        fontsize=9,
        bbox={
            "facecolor": "white",
            "edgecolor": "none",
            "alpha": 0.8,
        },
    )

    _finish(
        fig,
        f"{_safe_filename(algorithm)}_detailed_path.png",
        save,
        show,
    )


def draw_solution_path(
    path,
    algorithm="BFS",
    save=True,
    show=True,
):
    """Backward-compatible solution path function."""

    return draw_detailed_path(
        path,
        algorithm,
        save,
        show,
    )


# ============================================================
# ACTION TIMELINE
# ============================================================

def draw_action_timeline(
    path,
    algorithm="BFS",
    save=True,
    show=True,
):
    """Draw the sequence of visit and move actions."""

    actions = get_path_actions(path)

    if not actions:
        raise ValueError("Path has no actions")

    labels = [
        f"{action['step']:02d}. "
        f"{action['type']} {action['location']}"
        for action in actions
    ]

    durations = [
        action["cost"] * TIME_UNIT_MINUTES
        for action in actions
    ]

    colors = [
        "#2B9A66" if action["type"] == "VISIT"
        else _algorithm_color(algorithm)
        for action in actions
    ]

    fig, ax = plt.subplots(
        figsize=(12, max(6, len(actions) * 0.46 + 2))
    )

    positions = list(range(len(actions)))

    bars = ax.barh(
        positions,
        durations,
        color=colors,
        height=0.66,
    )

    ax.set_yticks(
        positions,
        labels=labels,
    )

    ax.invert_yaxis()

    ax.set_xlabel(
        "Charged time per action (minutes, "
        "rounded up to 15-minute units)"
    )

    ax.set_title(
        f"{algorithm} action sequence",
        fontsize=16,
    )

    ax.grid(
        axis="x",
        alpha=0.2,
    )

    ax.set_axisbelow(True)
    ax.set_xlim(0, max(durations) * 1.55)

    for bar, duration in zip(bars, durations):
        ax.text(
            duration + 0.25,
            bar.get_y() + bar.get_height() / 2,
            f"{duration} min",
            va="center",
            fontsize=9,
        )

    ax.legend(
        handles=[
            Patch(color="#2B9A66", label="VISIT"),
            Patch(
                color=_algorithm_color(algorithm),
                label="MOVE",
            ),
        ],
        loc="lower right",
    )

    _finish(
        fig,
        f"{_safe_filename(algorithm)}_timeline.png",
        save,
        show,
    )


# ============================================================
# EXPLORED STATES
# ============================================================

def draw_explored_states(
    result,
    algorithm="BFS",
    save=True,
    show=True,
):
    """
    Draw expanded-state counts per location.

    Supports full states:
        (location, visited_mask, time_units)

    Also supports location strings.
    """

    explored = result.get("explored")

    if not explored:
        print(
            f"{algorithm}: no 'explored' list returned, "
            "skipping explored plot"
        )
        return

    graph = create_graph()
    pos = get_positions()

    counts = {
        location: 0
        for location in LOCATIONS
    }

    for state in explored:
        if isinstance(state, str):
            location = state

        elif isinstance(state, (tuple, list)) and len(state) == 3:
            location = state[0]

        else:
            raise ValueError(
                "Explored entries must be location names or "
                "3-item environment states"
            )

        if location not in counts:
            raise ValueError(
                f"Unknown explored location: {location}"
            )

        counts[location] += 1

    fig, ax = plt.subplots(figsize=(16, 10))

    nx.draw_networkx_edges(
        graph,
        pos,
        ax=ax,
        edge_color="#cbd5e1",
        width=1.5,
    )

    nodes = nx.draw_networkx_nodes(
        graph,
        pos,
        ax=ax,
        node_color=[
            counts[node]
            for node in graph.nodes()
        ],
        cmap=plt.cm.YlOrRd,
        node_size=2600,
        edgecolors="black",
        linewidths=1.5,
    )

    nx.draw_networkx_labels(
        graph,
        pos,
        ax=ax,
        labels={
            node: f"{node}\n({counts[node]})"
            for node in graph.nodes()
        },
        font_size=8,
        font_weight="bold",
        bbox={
            "facecolor": "white",
            "alpha": 0.7,
            "edgecolor": "none",
        },
    )

    path = result.get("path") or []

    if path:
        locations = extract_locations(path)

        edges = [
            (start, end)
            for start, end in zip(
                locations,
                locations[1:],
            )
            if start != end
        ]

        nx.draw_networkx_edges(
            graph,
            pos,
            ax=ax,
            edgelist=edges,
            edge_color="#2563eb",
            width=4,
        )

    fig.colorbar(
        nodes,
        ax=ax,
        shrink=0.7,
        label="Number of expanded states at this location",
    )

    ax.set_title(
        f"{algorithm} - Explored States and Final Path (blue)",
        fontsize=18,
        fontweight="bold",
        pad=20,
    )

    ax.axis("off")

    _finish(
        fig,
        f"{_safe_filename(algorithm)}_explored.png",
        save,
        show,
    )


# ============================================================
# GRAPH SEARCH PERFORMANCE COMPARISON
# ============================================================

def draw_performance_comparison(
    results,
    save=True,
    show=True,
):
    """
    Compare graph-search algorithms/configurations.

    Missing or inapplicable metrics are not plotted as zero.
    """

    if not results:
        raise ValueError("No results provided")

    names = list(results)

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(18, 11),
    )

    for ax, (key, title) in zip(
        axes.flat,
        METRICS.items(),
    ):
        values = [
            results[name].get(key)
            for name in names
        ]

        existing = [
            (index, float(value))
            for index, value in enumerate(values)
            if _is_number(value) and value >= 0
        ]

        if existing:
            bars = ax.bar(
                [
                    names[index]
                    for index, _ in existing
                ],
                [
                    value
                    for _, value in existing
                ],
                color=[
                    _algorithm_color(names[index])
                    for index, _ in existing
                ],
            )

            for bar, (_, value) in zip(
                bars,
                existing,
            ):
                ax.annotate(
                    f"{value:.6g}",
                    (
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height(),
                    ),
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )

            ax.margins(y=0.2)
            ax.grid(
                axis="y",
                alpha=0.2,
            )
            ax.set_axisbelow(True)

            ax.tick_params(
                axis="x",
                labelrotation=25,
            )

        else:
            ax.text(
                0.5,
                0.5,
                "N/A - no solution/data",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=11,
            )

        unavailable = [
            names[index]
            for index, value in enumerate(values)
            if value is None
        ]

        if unavailable and existing:
            ax.text(
                0.02,
                0.98,
                "N/A: " + ", ".join(unavailable),
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize=8,
                color="#555555",
            )

        ax.set_title(title, fontsize=11)
        ax.set_ylabel(title, fontsize=9)

    fig.suptitle(
        "Graph Search Performance Comparison",
        fontsize=18,
    )

    _finish(
        fig,
        "performance_comparison.png",
        save,
        show,
    )


# ============================================================
# LOCAL SEARCH CONVERGENCE
# ============================================================

def draw_convergence(
    runs,
    algorithm="Local Search",
    save=True,
    show=True,
):
    """
    Draw best-so-far convergence curves for repeated runs.

    Each run must contain:
        seed
        convergence_history

    The function plots individual runs and their mean curve.
    """

    if not runs:
        raise ValueError(
            "No local-search runs provided"
        )

    valid_runs = []

    for run in runs:
        history = run.get("convergence_history") or []

        history = [
            float(value)
            for value in history
            if _is_number(value)
        ]

        if history:
            valid_runs.append({
                "seed": run.get("seed", "unknown"),
                "history": history,
            })

    if not valid_runs:
        raise ValueError(
            "No valid convergence histories found"
        )

    fig, ax = plt.subplots(figsize=(12, 7))

    color = _algorithm_color(algorithm)

    for run in valid_runs:
        history = run["history"]

        ax.plot(
            range(1, len(history) + 1),
            history,
            alpha=0.35,
            linewidth=1.2,
            label=f"Seed {run['seed']}",
        )

    # Compare runs up to the shortest common history length.
    # This avoids inventing values beyond a run's recorded history.
    common_length = min(
        len(run["history"])
        for run in valid_runs
    )

    mean_history = [
        sum(
            run["history"][index]
            for run in valid_runs
        ) / len(valid_runs)
        for index in range(common_length)
    ]

    ax.plot(
        range(1, common_length + 1),
        mean_history,
        color=color,
        linewidth=3,
        label="Mean convergence",
    )

    ax.set_title(
        f"{algorithm} - Convergence over {len(valid_runs)} runs",
        fontsize=16,
    )

    ax.set_xlabel("Iteration / Generation")
    ax.set_ylabel("Best-so-far solution cost")

    ax.grid(alpha=0.25)
    ax.legend(
        fontsize=8,
        loc="best",
    )

    _finish(
        fig,
        f"{_safe_filename(algorithm)}_convergence.png",
        save,
        show,
    )


def draw_all_local_convergence(
    local_search_runs,
    save=True,
    show=True,
):
    """Generate a separate convergence plot for each local-search algorithm."""

    generated = []

    for algorithm, runs in local_search_runs.items():
        if not runs:
            continue

        draw_convergence(
            runs,
            algorithm=algorithm,
            save=save,
            show=show,
        )

        generated.append(algorithm)

    return generated


# ============================================================
# LOCAL SEARCH STATISTICS
# ============================================================

def draw_local_search_comparison(
    summaries,
    save=True,
    show=True,
):
    """
    Compare aggregated local-search statistics.

    Expected input is the output of aggregate_local_runs().
    """

    if not summaries:
        raise ValueError(
            "No local-search summaries provided"
        )

    names = list(summaries)

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(15, 10),
    )

    metric_specs = [
        (
            "best_cost_stats",
            "mean",
            "Mean best solution cost",
        ),
        (
            "best_cost_stats",
            "min",
            "Best solution cost",
        ),
        (
            "execution_time_stats",
            "mean",
            "Mean execution time (seconds)",
        ),
        (
            "iterations_stats",
            "mean",
            "Mean iterations / generations",
        ),
    ]

    for ax, (stats_key, value_key, title) in zip(
        axes.flat,
        metric_specs,
    ):
        values = []

        for name in names:
            stats = summaries[name].get(stats_key, {})
            values.append(stats.get(value_key))

        available = [
            (index, value)
            for index, value in enumerate(values)
            if _is_number(value)
        ]

        if available:
            bars = ax.bar(
                [
                    names[index]
                    for index, _ in available
                ],
                [
                    value
                    for _, value in available
                ],
                color=[
                    _algorithm_color(names[index])
                    for index, _ in available
                ],
            )

            for bar, (_, value) in zip(
                bars,
                available,
            ):
                ax.annotate(
                    f"{value:.5g}",
                    (
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height(),
                    ),
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

            ax.tick_params(
                axis="x",
                labelrotation=20,
            )

            ax.margins(y=0.2)
            ax.grid(
                axis="y",
                alpha=0.2,
            )
            ax.set_axisbelow(True)

        else:
            ax.text(
                0.5,
                0.5,
                "No data available",
                transform=ax.transAxes,
                ha="center",
                va="center",
            )

        ax.set_title(title)

    fig.suptitle(
        "Local Search Performance Comparison",
        fontsize=17,
    )

    _finish(
        fig,
        "local_search_comparison.png",
        save,
        show,
    )


# ============================================================
# COMBINED PHASE II COMPARISON
# ============================================================

def draw_phase_ii_performance(
    graph_results,
    local_summaries,
    save=True,
    show=True,
):
    """
    Create separate graph-search and local-search comparison figures.

    Graph-search frontier metrics are not mixed with local-search
    iteration or population metrics.
    """

    if graph_results:
        draw_performance_comparison(
            graph_results,
            save=save,
            show=show,
        )

    if local_summaries:
        draw_local_search_comparison(
            local_summaries,
            save=save,
            show=show,
        )


# ============================================================
# CSV EXPORT - PHASE I
# ============================================================

def save_results_table(results):
    """Save Phase I graph-search results to CSV."""

    if not results:
        raise ValueError(
            "No results provided"
        )

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    fields = [
        "algorithm",
        "status",
        *METRICS.keys(),
    ]

    filename = TABLE_DIR / "algorithm_comparison.csv"

    with filename.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()

        for name, item in results.items():
            row = {
                "algorithm": name,
                "status": item.get(
                    "status",
                    "SUCCESS" if item.get("path")
                    else "NO_SOLUTION",
                ),
            }

            for key in METRICS:
                row[key] = item.get(key)

            writer.writerow(row)

    print(f"Saved: {filename}")

    return filename


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    draw_park_map(show=False)
    print("Theme park map generated.")
