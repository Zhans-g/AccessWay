
import osmnx as ox

from pyproj import Transformer
from shapely.geometry import LineString

from app.routing.graph_loader import get_graph
from app.services.obstacle_service import (
    get_verified_obstacles,
)

from functools import lru_cache


MAX_SNAP_DISTANCE = 20.0


@lru_cache(maxsize=1)
def get_projected_graph():

    graph = get_graph()

    return ox.project_graph(graph)


def edge_geometry(graph, u, v, key):

    edge = graph[u][v][key]

    geometry = edge.get("geometry")

    if geometry is not None:
        return geometry

    return LineString([
        (
            graph.nodes[u]["x"],
            graph.nodes[u]["y"],
        ),
        (
            graph.nodes[v]["x"],
            graph.nodes[v]["y"],
        ),
    ])


def find_affected_edges(graph, u, v, key):

    affected = {(u, v, key)}

    original_geometry = edge_geometry(
        graph, u, v, key
    )

    reverse_edges = graph.get_edge_data(
        v, u, default={}
    )

    for reverse_key in reverse_edges:

        reverse_geometry = edge_geometry(
            graph, v, u, reverse_key
        )

        if original_geometry.equals(
            reverse_geometry
        ):
            affected.add(
                (v, u, reverse_key)
            )

    return affected


def apply_database_obstacles(graph):

    obstacles = get_verified_obstacles()

    if not obstacles:
        return graph, []

    projected = get_projected_graph()

    transformer = Transformer.from_crs(
        "EPSG:4326",
        projected.graph["crs"],
        always_xy=True,
    )

    longitudes = [
        item["longitude"]
        for item in obstacles
    ]

    latitudes = [
        item["latitude"]
        for item in obstacles
    ]

    xs, ys = transformer.transform(
        longitudes,
        latitudes,
    )

    nearest_edges, distances = (
        ox.distance.nearest_edges(
            projected,
            X=xs,
            Y=ys,
            return_dist=True,
        )
    )

    mapping_results = []

    for obstacle, edge_id, distance in zip(
        obstacles,
        nearest_edges,
        distances,
    ):

        u, v, key = edge_id

        result = {
            "obstacle_id": obstacle["id"],
            "type": obstacle["type"],
            "severity": obstacle["severity"],
            "snap_distance_meters": round(
                float(distance), 2
            ),
            "affected_edges": 0,
        }

        if distance > MAX_SNAP_DISTANCE:

            result["action"] = "skipped"

            mapping_results.append(result)

            continue

        affected_edges = find_affected_edges(
            projected, u, v, key
        )

        severity = obstacle["severity"]

        if severity == "red":

            result["action"] = "blocked"

            for a, b, k in affected_edges:

                if graph.has_edge(a, b, k):

                    graph.remove_edge(a, b, k)

                    result["affected_edges"] += 1

        elif severity == "yellow":

            result["action"] = "penalized"

            for a, b, k in affected_edges:

                if not graph.has_edge(a, b, k):
                    continue

                edge = graph[a][b][k]

                factor = max(
                    edge.get(
                        "accessibility_factor", 1.0
                    ),
                    3.0,
                )

                edge["accessibility_factor"] = (
                    factor
                )

                edge["accessibility_cost"] = (
                    float(edge["length"]) * factor
                )

                result["affected_edges"] += 1

        else:

            result["action"] = "informational"

        mapping_results.append(result)

    return graph, mapping_results
