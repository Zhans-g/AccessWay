
from functools import lru_cache
from pathlib import Path

import networkx as nx
import osmnx as ox


BASE_DIR = Path(__file__).resolve().parents[2]

GRAPH_PATH = (
    BASE_DIR
    / "data"
    / "graphs"
    / "almaly_walk.graphml"
)


@lru_cache(maxsize=1)
def get_graph() -> nx.MultiDiGraph:

    if not GRAPH_PATH.exists():
        raise FileNotFoundError(
            f"Graph file not found: {GRAPH_PATH}"
        )

    print("Loading pedestrian graph...")

    graph = ox.load_graphml(
        filepath=GRAPH_PATH
    )

    print("Graph loaded successfully.")
    print(f"Nodes: {graph.number_of_nodes()}")
    print(f"Edges: {graph.number_of_edges()}")

    return graph
