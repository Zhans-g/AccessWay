
import json

import networkx as nx
import osmnx as ox

from app.routing.graph_loader import get_graph

from app.routing.accessibility import (
    build_accessible_graph,
)

from app.routing.obstacle_mapper import (
    apply_database_obstacles,
)


def check_graph(name, graph, start, end):

    print("\n" + "=" * 50)
    print(name)
    print("=" * 50)

    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    print("Start node:", start)
    print("Start in-degree:", graph.in_degree(start))
    print("Start out-degree:", graph.out_degree(start))

    print("End node:", end)
    print("End in-degree:", graph.in_degree(end))
    print("End out-degree:", graph.out_degree(end))

    has_path = nx.has_path(
        graph,
        start,
        end,
    )

    print("Path exists:", has_path)

    reachable = nx.descendants(graph, start)

    print(
        "Reachable nodes from start:",
        len(reachable) + 1,
    )

    if has_path:

        distance = nx.dijkstra_path_length(
            graph,
            start,
            end,
            weight="length",
        )

        print(
            "Shortest available distance:",
            round(distance, 2),
            "meters",
        )


def main():

    base_graph = get_graph()

    start = ox.distance.nearest_nodes(
        base_graph,
        X=76.9286,
        Y=43.2567,
    )

    end = ox.distance.nearest_nodes(
        base_graph,
        X=76.9350,
        Y=43.2600,
    )

    # Stage 1: original graph
    check_graph(
        "ORIGINAL GRAPH",
        base_graph,
        start,
        end,
    )

    # Stage 2: OpenStreetMap restrictions
    osm_graph = build_accessible_graph(
        base_graph
    )

    check_graph(
        "OSM ACCESSIBILITY GRAPH",
        osm_graph,
        start,
        end,
    )

    # Stage 3: PostgreSQL restrictions
    final_graph, mapping = (
        apply_database_obstacles(
            osm_graph.copy()
        )
    )

    check_graph(
        "OSM + DATABASE GRAPH",
        final_graph,
        start,
        end,
    )

    print("\n" + "=" * 50)
    print("OBSTACLE MAPPING")
    print("=" * 50)

    print(
        json.dumps(mapping, indent=2)
    )


if __name__ == "__main__":
    main()
