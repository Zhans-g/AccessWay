
from fastapi import APIRouter, HTTPException

from app.schemas.route import (
    RouteRequest,
    RoutePoints,
    RouteResponse,
    RouteComparisonResponse,
    GraphInfoResponse,
)

from app.services.route_service import (
    RoutingError,
    calculate_single_route,
    compare_routes,
    get_graph_info,
)


router = APIRouter(
    prefix="/api/v1/routes",
    tags=["Routes"],
)


@router.post(
    "/calculate",
    response_model=RouteResponse,
)
def calculate(request: RouteRequest):

    try:

        return calculate_single_route(
            request
        )

    except RoutingError as error:

        raise HTTPException(
            status_code=error.status_code,
            detail={
                "code": error.code,
                "message": error.message,
            },
        ) from error


@router.post(
    "/compare",
    response_model=RouteComparisonResponse,
)
def compare(request: RoutePoints):

    return compare_routes(request)


@router.get(
    "/graph/info",
    response_model=GraphInfoResponse,
)
def graph_info():

    return get_graph_info()
