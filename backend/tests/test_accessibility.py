
import networkx as nx
import pytest

from app.routing.accessibility import (
    build_accessible_graph,
    calculate_accessibility_factor,
)


def create_test_graph():

    graph = nx.MultiDiGraph()

    # Short route with stairs
    graph.add_edge(
        "A", "B",
        length=100.0,
        highway="footway",
    )

    graph.add_edge(
        "B", "C",
        length=100.0,
        highway="steps",
    )

    # Longer alternative route
    graph.add_edge(
        "A", "D",
        length=100.0,
        highway="footway",
    )

    graph.add_edge(
        "D", "E",
        length=150.0,
        highway="footway",
    )

    graph.add_edge(
        "E", "C",
        length=100.0,
        highway="footway",
    )

    return graph


def test_normal_path():

    edge = {
        "highway": "footway",
        "surface": "asphalt",
    }

    assert calculate_accessibility_factor(
        edge
    ) == 1.0


def test_stairs_are_blocked():

    edge = {
        "highway": "steps",
    }

    assert calculate_accessibility_factor(
        edge
    ) is None


def test_wheelchair_no_is_blocked():

    edge = {
        "highway": "footway",
        "wheelchair": "no",
    }

    assert calculate_accessibility_factor(
        edge
    ) is None


def test_gravel_penalty():

    edge = {
        "highway": "footway",
        "surface": "gravel",
    }

    assert calculate_accessibility_factor(
        edge
    ) == 2.0


def test_raised_curb_penalty():

    edge = {
        "highway": "footway",
        "kerb": "raised",
    }

    assert calculate_accessibility_factor(
        edge
    ) == 3.0


def test_shortest_route():

    graph = create_test_graph()

    route = nx.dijkstra_path(
        graph,
        "A",
        "C",
        weight="length",
    )

    assert route == ["A", "B", "C"]


def test_accessible_route_avoids_stairs():

    graph = create_test_graph()

    accessible = build_accessible_graph(
        graph
    )

    route = nx.dijkstra_path(
        accessible,
        "A",
        "C",
        weight="accessibility_cost",
    )

    assert route == ["A", "D", "E", "C"]

    cost = nx.dijkstra_path_length(
        accessible,
        "A",
        "C",
        weight="accessibility_cost",
    )

    assert cost == 350.0


def test_original_graph_not_modified():

    graph = create_test_graph()

    accessible = build_accessible_graph(
        graph
    )

    assert graph.has_edge("B", "C")

    assert not accessible.has_edge("B", "C")


def test_no_accessible_route():

    graph = nx.MultiDiGraph()

    graph.add_edge(
        "A", "B",
        length=100.0,
        highway="steps",
    )

    accessible = build_accessible_graph(
        graph
    )

    with pytest.raises(nx.NetworkXNoPath):

        nx.dijkstra_path(
            accessible,
            "A",
            "B",
            weight="accessibility_cost",
        )
