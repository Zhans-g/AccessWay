
from pathlib import Path

import osmnx as ox


BASE_DIR = Path(__file__).resolve().parents[1]

GRAPH_PATH = (
    BASE_DIR
    / "data"
    / "graphs"
    / "almaly_walk.graphml"
)

CENTER_POINT = (43.2567, 76.9286)

DISTANCE = 2000


def download_graph():
    GRAPH_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    ox.settings.use_cache = True
    ox.settings.cache_folder = str(
        BASE_DIR / "data" / "cache"
    )
    ox.settings.log_console = True

    extra_tags = [
        "wheelchair",
        "surface",
        "smoothness",
        "incline",
        "kerb",
        "ramp",
        "ramp:wheelchair",
        "step_count",
        "width",
        "sidewalk",
        "crossing",
        "lit",
    ]

    ox.settings.useful_tags_way = list(
        dict.fromkeys(
            ox.settings.useful_tags_way
            + extra_tags
        )
    )

    ox.settings.useful_tags_node = list(
        dict.fromkeys(
            ox.settings.useful_tags_node
            + ["kerb", "wheelchair", "crossing"]
        )
    )

    print("Downloading pedestrian network...")

    graph = ox.graph_from_point(
        CENTER_POINT,
        dist=DISTANCE,
        network_type="walk",
        simplify=True,
    )

    print("Graph downloaded successfully.")
    print(f"Nodes: {graph.number_of_nodes()}")
    print(f"Edges: {graph.number_of_edges()}")

    ox.save_graphml(
        graph,
        filepath=GRAPH_PATH,
    )

    print(f"Graph saved to: {GRAPH_PATH}")


if __name__ == "__main__":
    download_graph()
