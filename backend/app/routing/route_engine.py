
import networkx as nx
import osmnx as ox

from app.routing.graph_loader import get_graph

from app.routing.accessibility import (
    build_accessible_graph,
)

from app.routing.obstacle_mapper import (
    apply_database_obstacles,
)


def extract_route_geometry(
    graph,
    route,
    weight,
):

    coordinates = []
    total_distance = 0.0
    total_cost = 0.0

    for u, v in zip(
        route[:-1],
        route[1:],
    ):

        edges = graph.get_edge_data(u, v)

        edge = min(
            edges.values(),
            key=lambda item: item[weight],
        )

        total_distance += float(
            edge["length"]
        )

        total_cost += float(
            edge[weight]
        )

        geometry = edge.get("geometry")

        if geometry is not None:

            points = list(geometry.coords)

            start_x = graph.nodes[u]["x"]
            start_y = graph.nodes[u]["y"]

            first_distance = (
                (points[0][0] - start_x) ** 2
                + (points[0][1] - start_y) ** 2
            )

            last_distance = (
                (points[-1][0] - start_x) ** 2
                + (points[-1][1] - start_y) ** 2
            )

            if last_distance < first_distance:
                points.reverse()

        else:

            points = [
                (
                    graph.nodes[u]["x"],
                    graph.nodes[u]["y"],
                ),
                (
                    graph.nodes[v]["x"],
                    graph.nodes[v]["y"],
                ),
            ]

        for longitude, latitude in points:

            point = {
                "latitude": float(latitude),
                "longitude": float(longitude),
            }

            if (
                not coordinates
                or coordinates[-1] != point
            ):
                coordinates.append(point)

    if not coordinates:

        node = graph.nodes[route[0]]

        coordinates.append({
            "latitude": float(node["y"]),
            "longitude": float(node["x"]),
        })

    return (
        coordinates,
        total_distance,
        total_cost,
    )


def calculate_route(
    start_latitude: float,
    start_longitude: float,
    end_latitude: float,
    end_longitude: float,
    route_type: str = "shortest",
):

    if route_type not in {
        "shortest",
        "accessible",
    }:
        raise ValueError("Invalid route type")

    base_graph = get_graph()

    start_node, start_snap_distance = (
        ox.distance.nearest_nodes(
            base_graph,
            X=start_longitude,
            Y=start_latitude,
            return_dist=True,
        )
    )

    end_node, end_snap_distance = (
        ox.distance.nearest_nodes(
            base_graph,
            X=end_longitude,
            Y=end_latitude,
            return_dist=True,
        )
    )

    if start_snap_distance > 100:
        raise ValueError(
            "Start point is too far from network"
        )

    if end_snap_distance > 100:
        raise ValueError(
            "Destination is too far from network"
        )

    obstacle_mapping = []

    if route_type == "accessible":

        graph = build_accessible_graph(
            base_graph
        )

        graph, obstacle_mapping = (
            apply_database_obstacles(graph)
        )

        weight = "accessibility_cost"

    else:

        graph = base_graph

        weight = "length"

    route = nx.dijkstra_path(
        graph,
        source=start_node,
        target=end_node,
        weight=weight,
    )

    (
        coordinates,
        total_distance,
        total_cost,
    ) = extract_route_geometry(
        graph,
        route,
        weight,
    )

    walking_speed_mps = 3000 / 3600

    duration_seconds = (
        total_distance / walking_speed_mps
    )

    return {
        "algorithm": "dijkstra",
        "route_type": route_type,
        "start_node": int(start_node),
        "end_node": int(end_node),
        "distance_meters": round(
            total_distance, 2
        ),
        "route_cost": round(
            total_cost, 2
        ),
        "estimated_duration_minutes": round(
            duration_seconds / 60, 2
        ),
        "start_snap_distance_meters": round(
            float(start_snap_distance), 2
        ),
        "end_snap_distance_meters": round(
            float(end_snap_distance), 2
        ),
        "nodes_count": len(route),
        "coordinates": coordinates,
        "obstacle_mapping": obstacle_mapping,
        "accessibility_guaranteed": False,
    }


def calculate_shortest_route(
    start_latitude: float,
    start_longitude: float,
    end_latitude: float,
    end_longitude: float,
):

    return calculate_route(
        start_latitude=start_latitude,
        start_longitude=start_longitude,
        end_latitude=end_latitude,
        end_longitude=end_longitude,
        route_type="shortest",
    )
