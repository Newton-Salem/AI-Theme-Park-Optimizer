"""
Shortest-path tables for the park graph (NEW in Phase II).

Two things are precomputed once, at import time (the graph has only 10 nodes):

* UNIT distance  : cheapest way to walk from A to B measured in the SAME units
                   as the search cost g(n) (each edge costs minutes_to_units(w)).
                   Used by the heuristics, so it can never over-estimate a MOVE cost.
* BEST ROUTE     : the route A -> B that minimises (units, exact minutes)
                   lexicographically. Used to decode local-search candidates:
                   first stay inside the Phase I cost model, then break ties by
                   real walking minutes.
"""
import heapq

from src.environment.environment import LOCATIONS, PARK_GRAPH, minutes_to_units


def _dijkstra(source):
    """Dijkstra with tuple costs (units, minutes). Returns (best_cost, parent)."""
    best = {source: (0, 0)}
    parent = {source: None}
    heap = [((0, 0), source)]
    while heap:
        cost, node = heapq.heappop(heap)
        if cost > best[node]:
            continue
        for neighbor, minutes in PARK_GRAPH[node].items():
            new_cost = (cost[0] + minutes_to_units(minutes), cost[1] + minutes)
            if neighbor not in best or new_cost < best[neighbor]:
                best[neighbor] = new_cost
                parent[neighbor] = node
                heapq.heappush(heap, (new_cost, neighbor))
    return best, parent


def _build_tables():
    unit_dist, routes = {}, {}
    for source in LOCATIONS:
        best, parent = _dijkstra(source)
        unit_dist[source] = {}
        for target in LOCATIONS:
            units, minutes = best[target]
            unit_dist[source][target] = units
            path, node = [], target
            while node is not None:
                path.append(node)
                node = parent[node]
            routes[(source, target)] = (units, minutes, list(reversed(path)))
    return unit_dist, routes


UNIT_DIST, _ROUTES = _build_tables()


def unit_distance(a, b):
    """Minimum MOVE cost (in 15-minute units) from location a to location b."""
    return UNIT_DIST[a][b]


def shortest_route(a, b):
    """(units, exact_minutes, [a, ..., b]) of the best route from a to b."""
    return _ROUTES[(a, b)]
