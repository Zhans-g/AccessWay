
from app.database import get_connection

from app.schemas.obstacle import ObstacleCreate

from app.services.obstacle_rules import (
    determine_severity,
)


DUPLICATE_RADIUS_METERS = 15.0


OBSTACLE_COLUMNS = """
    id,
    type,
    severity,
    ST_Y(location::geometry) AS latitude,
    ST_X(location::geometry) AS longitude,
    description,
    photo_url,
    status,
    created_by,
    created_at,
    updated_at,
    verified_at
"""


class DuplicateObstacleError(Exception):

    def __init__(self, obstacle_id: int):

        self.obstacle_id = obstacle_id

        super().__init__(
            "A similar obstacle already exists nearby."
        )


def get_all_obstacles():

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(f"""
                SELECT {OBSTACLE_COLUMNS}
                FROM obstacles
                ORDER BY id;
            """)

            return cur.fetchall()


def get_obstacle_by_id(obstacle_id: int):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(f"""
                SELECT {OBSTACLE_COLUMNS}
                FROM obstacles
                WHERE id = %s;
            """, (obstacle_id,))

            return cur.fetchone()


def get_nearby_obstacles(
    latitude: float,
    longitude: float,
    radius: float,
):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                WITH user_location AS (
                    SELECT ST_SetSRID(
                        ST_MakePoint(%s, %s),
                        4326
                    )::geography AS point
                )
                SELECT
                    o.id,
                    o.type,
                    o.severity,
                    ST_Y(o.location::geometry)
                        AS latitude,
                    ST_X(o.location::geometry)
                        AS longitude,
                    o.description,
                    o.photo_url,
                    o.status,
                    o.created_by,
                    o.created_at,
                    o.updated_at,
                    o.verified_at,
                    ROUND(
                        ST_Distance(
                            o.location,
                            u.point
                        )::numeric,
                        2
                    ) AS distance_meters
                FROM obstacles o
                CROSS JOIN user_location u
                WHERE ST_DWithin(
                    o.location,
                    u.point,
                    %s
                )
                ORDER BY distance_meters;
            """, (longitude, latitude, radius))

            return cur.fetchall()


def get_verified_obstacles():

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    id,
                    type,
                    severity,
                    ST_Y(location::geometry)
                        AS latitude,
                    ST_X(location::geometry)
                        AS longitude,
                    description,
                    status
                FROM obstacles
                WHERE status = 'verified'
                ORDER BY id;
            """)

            return cur.fetchall()


def create_obstacle(
    obstacle: ObstacleCreate,
    created_by: int | None = None,
):

    severity = determine_severity(
        obstacle.type
    )

    with get_connection() as conn:
        with conn.cursor() as cur:

            # Serialize obstacle creation to avoid
            # concurrent duplicate inserts.
            cur.execute("""
                SELECT pg_advisory_xact_lock(74001);
            """)

            # Search for possible duplicates.
            cur.execute("""
                WITH new_location AS (
                    SELECT ST_SetSRID(
                        ST_MakePoint(%s, %s),
                        4326
                    )::geography AS point
                )
                SELECT o.id
                FROM obstacles o
                CROSS JOIN new_location n
                WHERE o.type = %s
                AND o.status IN (
                    'pending',
                    'verified'
                )
                AND ST_DWithin(
                    o.location,
                    n.point,
                    %s
                )
                ORDER BY ST_Distance(
                    o.location,
                    n.point
                )
                LIMIT 1;
            """, (
                obstacle.longitude,
                obstacle.latitude,
                obstacle.type,
                DUPLICATE_RADIUS_METERS,
            ))

            duplicate = cur.fetchone()

            if duplicate is not None:

                raise DuplicateObstacleError(
                    duplicate["id"]
                )

            # Insert a new pending obstacle.
            cur.execute(f"""
                INSERT INTO obstacles (
                    location,
                    type,
                    severity,
                    description,
                    status,
                    created_by
                )
                VALUES (
                    ST_SetSRID(
                        ST_MakePoint(%s, %s),
                        4326
                    )::geography,
                    %s,
                    %s,
                    %s,
                    'pending',
                    %s
                )
                RETURNING {OBSTACLE_COLUMNS};
            """, (
                obstacle.longitude,
                obstacle.latitude,
                obstacle.type,
                severity,
                obstacle.description,
                created_by,
            ))

            return cur.fetchone()
