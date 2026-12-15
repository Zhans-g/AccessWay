import psycopg
from fastapi import FastAPI, HTTPException

from app.config import settings
from app.database import get_connection
from app.routers import (
    auth,
    confirmations,
    moderation,
    obstacles,
    places,
    routes,
    users,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=("Backend API for accessible pedestrian navigation."),
)


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(obstacles.router)
app.include_router(confirmations.router)
app.include_router(moderation.router)
app.include_router(places.router)
app.include_router(routes.router)


@app.get("/")
def root():

    return {
        "message": "Welcome to AccessWay API",
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "AccessWay Backend",
    }


@app.get("/health/database")
def database_health():

    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                    SELECT
                        current_database() AS database,
                        current_user AS db_user,
                        PostGIS_Version() AS postgis
                """)

            result = cur.fetchone()

        return {
            "status": "connected",
            "database": result["database"],
            "user": result["db_user"],
            "postgis": result["postgis"],
        }

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
