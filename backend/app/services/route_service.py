
import networkx as nx

from app.routing.graph_loader import get_graph

from app.routing.route_engine import (
    calculate_route,
)

from app.schemas.route import (
    RouteRequest,
    RoutePoints,
)


class RoutingError(Exception):

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 422,
    ):

        self.code = code
        self.message = message
        self.status_code = status_code

        super().__init__(message)


def calculate_single_route(
    request: RouteRequest,
):

    try:

        return calculate_route(
            **request.model_dump()
        )

    except nx.NetworkXNoPath as error:

        if request.route_type == "accessible":

            raise RoutingError(
                code="NO_ACCESSIBLE_ROUTE",
                message=(
                    "No route satisfying the known "
                    "accessibility restrictions "
                    "was found."
                ),
                status_code=404,
            ) from error

        raise RoutingError(
            code="NO_ROUTE",
            message=(
                "No route found between "
                "the selected locations."
            ),
            status_code=404,
        ) from error

    except nx.NodeNotFound as error:

        raise RoutingError(
            code="NODE_NOT_FOUND",
            message=(
                "Selected location is not "
                "connected to the routing graph."
            ),
        ) from error

    except ValueError as error:

        raise RoutingError(
            code="INVALID_ROUTE_POINTS",
            message=str(error),
        ) from error


def compare_routes(points: RoutePoints):

    result = {
        "shortest": None,
        "accessible": None,
        "shortest_error": None,
        "accessible_error": None,
        "distance_difference_meters": None,
        "duration_difference_minutes": None,
        "same_geometry": None,
    }

    for route_type in [
        "shortest",
        "accessible",
    ]:

        request = RouteRequest(
            **points.model_dump(),
            route_type=route_type,
        )

        try:

            result[route_type] = (
                calculate_single_route(request)
            )

        except RoutingError as error:

            result[f"{route_type}_error"] = {
                "code": error.code,
                "message": error.message,
            }

    shortest = result["shortest"]

    accessible = result["accessible"]

    if shortest and accessible:

        result[
            "distance_difference_meters"
        ] = round(
            accessible["distance_meters"]
            - shortest["distance_meters"],
            2,
        )

        result[
            "duration_difference_minutes"
        ] = round(
            accessible[
                "estimated_duration_minutes"
            ]
            - shortest[
                "estimated_duration_minutes"
            ],
            2,
        )

        result["same_geometry"] = (
            shortest["coordinates"]
            == accessible["coordinates"]
        )

    return result


def get_graph_info():

    graph = get_graph()

    return {
        "graph_type": type(graph).__name__,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "crs": str(graph.graph["crs"]),
        "source": "OpenStreetMap",
        "network_type": "walk",
    }
