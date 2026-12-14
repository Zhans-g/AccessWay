
import networkx as nx

from app.routing.route_engine import calculate_route


TEST_CASES = [
    {
        "name": "Original route",
        "start_latitude": 43.2567,
        "start_longitude": 76.9286,
        "end_latitude": 43.2600,
        "end_longitude": 76.9350,
    },
    {
        "name": "Route from Pharmacy B",
        "start_latitude": 43.2570,
        "start_longitude": 76.9300,
        "end_latitude": 43.2600,
        "end_longitude": 76.9350,
    },
    {
        "name": "Route from Pharmacy C",
        "start_latitude": 43.2575,
        "start_longitude": 76.9310,
        "end_latitude": 43.2600,
        "end_longitude": 76.9350,
    },
    {
        "name": "Alternative route 1",
        "start_latitude": 43.2540,
        "start_longitude": 76.9250,
        "end_latitude": 43.2600,
        "end_longitude": 76.9350,
    },
    {
        "name": "Alternative route 2",
        "start_latitude": 43.2530,
        "start_longitude": 76.9300,
        "end_latitude": 43.2630,
        "end_longitude": 76.9300,
    },
]


def main():

    for test in TEST_CASES:

        print("\n" + "=" * 60)
        print(test["name"])
        print("=" * 60)

        points = {
            key: value
            for key, value in test.items()
            if key != "name"
        }

        results = {}

        for route_type in [
            "shortest",
            "accessible",
        ]:

            try:

                result = calculate_route(
                    **points,
                    route_type=route_type,
                )

                results[route_type] = result

                print(f"\n{route_type.upper()}")
                print(
                    "Distance:",
                    result["distance_meters"],
                    "m",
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
                    "min",
                )

            except nx.NetworkXNoPath:

                print(
                    f"\n{route_type.upper()}: "
                    "No route found"
                )

            except ValueError as error:

                print(
                    f"\n{route_type.upper()}:",
                    str(error),
                )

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

            print("\nCOMPARISON")

            print(
                "Distance difference:",
                round(difference, 2),
                "m",
            )

            print(
                "Same geometry:",
                shortest["coordinates"]
                == accessible["coordinates"],
            )


if __name__ == "__main__":
    main()
