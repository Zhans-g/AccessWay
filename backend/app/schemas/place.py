from datetime import datetime
from typing import Literal

from pydantic import BaseModel

AccessibilityStatus = Literal[
    "accessible",
    "partial",
    "inaccessible",
    "unknown",
]


class PlaceResponse(BaseModel):
    id: int
    name: str
    category: str
    latitude: float
    longitude: float
    accessibility_status: AccessibilityStatus
    entrance_notes: str | None = None
    created_at: datetime


class NearbyPlaceResponse(PlaceResponse):
    distance_meters: float


class PlaceAlternativesResponse(BaseModel):
    destination: PlaceResponse
    alternatives: list[NearbyPlaceResponse]
