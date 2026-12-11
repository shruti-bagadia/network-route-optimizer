"""Unit tests for the pure shortest-path algorithm (no web or database code)."""

import pytest

from app.algorithm import Route, shortest_path


def test_single_edge_returns_that_edge_as_the_route():
    edges = [("A", "B", 12.5)]

    assert shortest_path(edges, "A", "B") == Route(total_latency=12.5, path=["A", "B"])


def test_cheaper_multi_hop_route_beats_expensive_direct_edge():
    edges = [
        ("A", "C", 50.0),
        ("A", "B", 10.0),
        ("B", "C", 15.0),
    ]

    assert shortest_path(edges, "A", "C") == Route(total_latency=25.0, path=["A", "B", "C"])


def test_spec_example_route():
    edges = [
        ("ServerA", "ServerB", 12.5),
        ("ServerB", "ServerD", 10.9),
        ("ServerA", "ServerC", 5.0),
        ("ServerC", "ServerD", 20.0),
        ("ServerA", "ServerD", 30.0),
    ]

    route = shortest_path(edges, "ServerA", "ServerD")

    assert route is not None
    assert route.path == ["ServerA", "ServerB", "ServerD"]
    assert route.total_latency == pytest.approx(23.4)


def test_unreachable_destination_returns_none():
    edges = [("A", "B", 1.0), ("C", "D", 1.0)]

    assert shortest_path(edges, "A", "D") is None


def test_edges_are_directed():
    edges = [("A", "B", 1.0)]

    assert shortest_path(edges, "B", "A") is None


def test_cycle_in_graph_terminates_with_correct_route():
    edges = [
        ("A", "B", 1.0),
        ("B", "C", 1.0),
        ("C", "A", 1.0),
        ("C", "D", 1.0),
    ]

    assert shortest_path(edges, "A", "D") == Route(total_latency=3.0, path=["A", "B", "C", "D"])


def test_source_with_no_edges_returns_none():
    assert shortest_path([], "A", "B") is None


def test_total_latency_is_not_rounded():
    # Rounding is applied by the service layer, not the algorithm (D-013).
    edges = [("A", "B", 1.1), ("B", "C", 2.2)]

    route = shortest_path(edges, "A", "C")

    assert route is not None
    assert route.total_latency == 1.1 + 2.2  # 3.3000000000000003
