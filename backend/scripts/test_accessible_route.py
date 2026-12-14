
import json

import networkx as nx

from app.routing.route_engine import (
    calculate_route,
)


def main():

    points = {
        "start_latitude": 43.2567,
        "start_longitude": 76.9286,
        "end_latitude": 43.2600,
        "end_longitude": 76.9350,
    }

    results = {}

    for route_type in [
        "shortest",
        "accessible",
    ]:

        print("\n" + "=" * 50)
        print(route_type.upper(), "ROUTE")
        print("=" * 50)

        try:

            result = calculate_route(
                **points,
                route_type=route_type,
            )

        except nx.NetworkXNoPath:

            print("No route found")
            continue

        results[route_type] = result

        print(
            "Distance:",
            result["distance_meters"],
            "meters",
        )

        print(
            "Cost:",
            result["route_cost"],
        )

        print(
            "Duration:",
            result[
                "estimated_duration_minutes"
            ],
            "minutes",
        )

        print(
            "Nodes:",
            result["nodes_count"],
        )

        print(
            "Coordinates:",
            len(result["coordinates"]),
        )

        if route_type == "accessible":

            print("\nObstacle mapping:")

            print(json.dumps(
                result["obstacle_mapping"],
                indent=2,
            ))

    if (
        "shortest" in results
        and "accessible" in results
    ):

        shortest = results["shortest"]
        accessible = results["accessible"]

        difference = (
            accessible["distance_meters"]
            - shortest["distance_meters"]
        )

        print("\n" + "=" * 50)
        print("COMPARISON")
        print("=" * 50)

        print(
            "Shortest route:",
            shortest["distance_meters"],
            "meters",
        )

        print(
            "Accessible route:",
            accessible["distance_meters"],
            "meters",
        )

        print(
            "Distance difference:",
            round(difference, 2),
            "meters",
        )

        print(
            "Same geometry:",
            shortest["coordinates"]
            == accessible["coordinates"],
        )


if __name__ == "__main__":
    main()
