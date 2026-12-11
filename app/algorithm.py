"""Shortest-path search over a directed graph with positive edge weights.

Dijkstra's algorithm with a binary heap: O((V + E) log V).
Pure function with no web or database dependencies (see docs/decisions.md D-004).
"""

import heapq
from collections import defaultdict
from collections.abc import Iterable
from typing import NamedTuple

Edge = tuple[str, str, float]


class Route(NamedTuple):
    total_latency: float
    path: list[str]


def shortest_path(edges: Iterable[Edge], source: str, destination: str) -> Route | None:
    """Return the lowest-latency route from source to destination, or None if unreachable.

    Edges are directed (source -> destination). Latencies must be positive.
    The total is returned at full precision; rounding is the caller's concern.
    """
    graph: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for edge_source, edge_destination, latency in edges:
        graph[edge_source].append((edge_destination, latency))

    best: dict[str, float] = {source: 0.0}
    previous: dict[str, str] = {}
    visited: set[str] = set()
    queue: list[tuple[float, str]] = [(0.0, source)]

    while queue:
        cost, node = heapq.heappop(queue)
        if node in visited:
            continue
        visited.add(node)

        if node == destination:
            return Route(total_latency=cost, path=_build_path(previous, source, destination))

        for neighbour, latency in graph[node]:
            new_cost = cost + latency
            if neighbour not in visited and new_cost < best.get(neighbour, float("inf")):
                best[neighbour] = new_cost
                previous[neighbour] = node
                heapq.heappush(queue, (new_cost, neighbour))

    return None


def _build_path(previous: dict[str, str], source: str, destination: str) -> list[str]:
    path = [destination]
    while path[-1] != source:
        path.append(previous[path[-1]])
    path.reverse()
    return path
