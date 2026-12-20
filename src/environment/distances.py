"""Shortest walking distances and routes, measured in exact minutes."""
import heapq
from src.environment.environment import LOCATIONS, PARK_GRAPH

def _dijkstra(source):
    best = {source: 0}
    parent = {source: None}
    heap = [(0, source)]
    while heap:
        cost, node = heapq.heappop(heap)
        if cost != best[node]:
            continue
        for neighbor, minutes in PARK_GRAPH[node].items():
            new_cost = cost + minutes
            if neighbor not in best or new_cost < best[neighbor]:
                best[neighbor] = new_cost
                parent[neighbor] = node
                heapq.heappush(heap, (new_cost, neighbor))
    return best, parent

def _build_tables():
    distances, routes = {}, {}
    for source in LOCATIONS:
        best, parent = _dijkstra(source)
        distances[source] = dict(best)
        for target in LOCATIONS:
            path, node = [], target
            while node is not None:
                path.append(node)
                node = parent[node]
            minutes = best[target]
            routes[(source, target)] = (minutes, minutes, list(reversed(path)))
    return distances, routes

MINUTE_DIST, _ROUTES = _build_tables()

def minute_distance(a, b):
    return MINUTE_DIST[a][b]

# Backwards-compatible alias; its value is now exact minutes.
unit_distance = minute_distance

def shortest_route(a, b):
    """Return (exact walking minutes, exact minutes, [a, ..., b])."""
    return _ROUTES[(a, b)]
