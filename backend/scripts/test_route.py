
import json

from app.routing.route_engine import (
    calculate_shortest_route,
)


def main():

    result = calculate_shortest_route(
        start_latitude=43.2567,
        start_longitude=76.9286,
        end_latitude=43.2600,
        end_longitude=76.9350,
    )

    print("\nRoute calculated successfully!")

    print("Algorithm:", result["algorithm"])
    print("Route type:", result["route_type"])
    print("Start node:", result["start_node"])
    print("End node:", result["end_node"])

    print(
        "Distance:",
        result["distance_meters"],
        "meters",
    )

    print(
        "Duration:",
        result["estimated_duration_minutes"],
        "minutes",
    )

    print(
        "Start snap distance:",
        result["start_snap_distance_meters"],
    )

    print(
        "End snap distance:",
        result["end_snap_distance_meters"],
    )

    print(
        "Nodes:",
        result["nodes_count"],
    )

    print(
        "Coordinates:",
        len(result["coordinates"]),
    )

    print("\nFirst 5 coordinates:")

    print(
        json.dumps(
            result["coordinates"][:5],
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
