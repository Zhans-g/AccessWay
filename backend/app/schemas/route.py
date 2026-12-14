
from typing import Literal

from pydantic import BaseModel, Field


RouteType = Literal[
    "shortest",
    "accessible",
]


class RoutePoints(BaseModel):

    start_latitude: float = Field(
        ..., ge=-90, le=90
    )

    start_longitude: float = Field(
        ..., ge=-180, le=180
    )

    end_latitude: float = Field(
        ..., ge=-90, le=90
    )

    end_longitude: float = Field(
        ..., ge=-180, le=180
    )


class RouteRequest(RoutePoints):

    route_type: RouteType = "accessible"


class Coordinate(BaseModel):

    latitude: float
    longitude: float


class ObstacleMappingResponse(BaseModel):

    obstacle_id: int
    type: str
    severity: str
    snap_distance_meters: float
    affected_edges: int
    action: str


class RouteResponse(BaseModel):

    algorithm: str
    route_type: RouteType

    start_node: int
    end_node: int

    distance_meters: float
    route_cost: float

    estimated_duration_minutes: float

    start_snap_distance_meters: float
    end_snap_distance_meters: float

    nodes_count: int

    coordinates: list[Coordinate]

    obstacle_mapping: list[
        ObstacleMappingResponse
    ]

    accessibility_guaranteed: bool


class RouteError(BaseModel):

    code: str
    message: str


class RouteComparisonResponse(BaseModel):

    shortest: RouteResponse | None = None

    accessible: RouteResponse | None = None

    shortest_error: RouteError | None = None

    accessible_error: RouteError | None = None

    distance_difference_meters: float | None = None

    duration_difference_minutes: float | None = None

    same_geometry: bool | None = None


class GraphInfoResponse(BaseModel):

    graph_type: str
    nodes: int
    edges: int
    crs: str
    source: str
    network_type: str
