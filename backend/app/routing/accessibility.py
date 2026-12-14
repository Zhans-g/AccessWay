
import networkx as nx


def tag_values(value):
    if value is None:
        return set()

    if isinstance(value, (list, tuple, set)):
        return {
            str(item).lower()
            for item in value
        }

    return {str(value).lower()}


def calculate_accessibility_factor(edge):

    highway = tag_values(
        edge.get("highway")
    )

    wheelchair = tag_values(
        edge.get("wheelchair")
    )

    surface = tag_values(
        edge.get("surface")
    )

    smoothness = tag_values(
        edge.get("smoothness")
    )

    kerb = tag_values(
        edge.get("kerb")
    )

    factor = 1.0

    # Explicitly inaccessible paths
    if "no" in wheelchair:
        return None

    # Conservatively exclude stairs
    if "steps" in highway:
        return None

    # Extremely poor surface
    if smoothness.intersection({
        "very_bad",
        "horrible",
        "very_horrible",
        "impassable",
    }):
        return None

    # Limited wheelchair accessibility
    if "limited" in wheelchair:
        factor = max(factor, 3.0)

    # Difficult surfaces
    if surface.intersection({
        "gravel",
        "sand",
        "ground",
        "dirt",
        "mud",
        "cobblestone",
        "unpaved",
    }):
        factor = max(factor, 2.0)

    if smoothness.intersection({
        "bad",
        "intermediate",
    }):
        factor = max(factor, 2.0)

    # Raised curb
    if "raised" in kerb:
        factor = max(factor, 3.0)

    return factor


def build_accessible_graph(
    graph: nx.MultiDiGraph,
) -> nx.MultiDiGraph:

    accessible_graph = graph.copy()

    blocked_edges = []

    penalized_count = 0

    for u, v, key, edge in (
        accessible_graph.edges(
            keys=True,
            data=True,
        )
    ):

        factor = (
            calculate_accessibility_factor(edge)
        )

        if factor is None:
            blocked_edges.append((u, v, key))
            continue

        length = float(edge["length"])

        edge["accessibility_factor"] = factor

        edge["accessibility_cost"] = (
            length * factor
        )

        if factor > 1:
            penalized_count += 1

    accessible_graph.remove_edges_from(
        blocked_edges
    )

    print(
        "OSM blocked edges:",
        len(blocked_edges),
    )

    print(
        "OSM penalized edges:",
        penalized_count,
    )

    return accessible_graph
