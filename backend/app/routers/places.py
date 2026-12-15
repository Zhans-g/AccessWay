from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.schemas.place import (
    AccessibilityStatus,
    NearbyPlaceResponse,
    PlaceAlternativesResponse,
    PlaceResponse,
)
from app.services.place_service import (
    get_all_places,
    get_nearby_places,
    get_place_alternatives,
    get_place_by_id,
)

router = APIRouter(
    prefix="/api/v1/places",
    tags=["Places"],
)


@router.get(
    "",
    response_model=list[PlaceResponse],
)
def list_places():
    return get_all_places()


@router.get(
    "/nearby",
    response_model=list[NearbyPlaceResponse],
)
def nearby_places(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius: float = Query(500, gt=0, le=5000),
    category: str | None = Query(None),
    accessibility_status: Annotated[AccessibilityStatus | None, Query()] = None,
):
    return get_nearby_places(
        latitude=latitude,
        longitude=longitude,
        radius=radius,
        category=category,
        accessibility_status=accessibility_status,
    )


@router.get(
    "/{place_id}",
    response_model=PlaceResponse,
)
def place_details(place_id: int):
    place = get_place_by_id(place_id)

    if place is None:
        raise HTTPException(
            status_code=404,
            detail="Place not found",
        )

    return place


@router.get(
    "/{place_id}/alternatives",
    response_model=PlaceAlternativesResponse,
)
def place_alternatives(
    place_id: int,
    radius: float = Query(500, gt=0, le=5000),
    limit: int = Query(3, ge=1, le=20),
):
    result = get_place_alternatives(
        place_id=place_id,
        radius=radius,
        limit=limit,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Place not found",
        )

    return result
