
from app.schemas.obstacle import (
    ObstacleType,
    ObstacleSeverity,
)


SEVERITY_BY_TYPE: dict[
    ObstacleType,
    ObstacleSeverity,
] = {
    "stairs": "red",
    "high_curb": "red",
    "blocked_path": "red",
    "missing_ramp": "red",

    "broken_sidewalk": "yellow",
    "steep_slope": "yellow",
    "narrow_path": "yellow",
    "curb": "yellow",
    "construction": "yellow",
    "other": "yellow",

    "ramp": "green",
    "accessible_crossing": "green",
}


def determine_severity(
    obstacle_type: ObstacleType,
) -> ObstacleSeverity:

    return SEVERITY_BY_TYPE[obstacle_type]
