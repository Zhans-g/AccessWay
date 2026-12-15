from app.database import get_connection


def get_all_places():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""
                SELECT
                    id,
                    name,
                    category,
                    ST_Y(location::geometry) AS latitude,
                    ST_X(location::geometry) AS longitude,
                    accessibility_status,
                    entrance_notes,
                    created_at
                FROM places
                ORDER BY id;
            """)

        return cur.fetchall()


def get_place_by_id(place_id: int):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT
                    id,
                    name,
                    category,
                    ST_Y(location::geometry) AS latitude,
                    ST_X(location::geometry) AS longitude,
                    accessibility_status,
                    entrance_notes,
                    created_at
                FROM places
                WHERE id = %s;
            """,
            (place_id,),
        )

        return cur.fetchone()


def get_nearby_places(
    latitude: float,
    longitude: float,
    radius: float,
    category: str | None = None,
    accessibility_status: str | None = None,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                WITH user_location AS (
                    SELECT ST_SetSRID(
                        ST_MakePoint(%s, %s),
                        4326
                    )::geography AS point
                )
                SELECT
                    p.id,
                    p.name,
                    p.category,
                    ST_Y(p.location::geometry) AS latitude,
                    ST_X(p.location::geometry) AS longitude,
                    p.accessibility_status,
                    p.entrance_notes,
                    p.created_at,
                    ROUND(
                        ST_Distance(
                            p.location,
                            u.point
                        )::numeric,
                        2
                    ) AS distance_meters
                FROM places p
                CROSS JOIN user_location u
                WHERE ST_DWithin(
                    p.location,
                    u.point,
                    %s
                )
                AND (
                    %s::text IS NULL
                    OR p.category::text = %s
                )
                AND (
                    %s::text IS NULL
                    OR p.accessibility_status::text = %s
                )
                ORDER BY distance_meters, p.id;
            """,
            (
                longitude,
                latitude,
                radius,
                category,
                category,
                accessibility_status,
                accessibility_status,
            ),
        )

        return cur.fetchall()


def get_place_alternatives(
    place_id: int,
    radius: float = 500,
    limit: int = 3,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT
                    id,
                    name,
                    category,
                    ST_Y(location::geometry) AS latitude,
                    ST_X(location::geometry) AS longitude,
                    accessibility_status,
                    entrance_notes,
                    created_at
                FROM places
                WHERE id = %s;
            """,
            (place_id,),
        )

        destination = cur.fetchone()

        if destination is None:
            return None

        cur.execute(
            """
                SELECT
                    p.id,
                    p.name,
                    p.category,
                    ST_Y(p.location::geometry) AS latitude,
                    ST_X(p.location::geometry) AS longitude,
                    p.accessibility_status,
                    p.entrance_notes,
                    p.created_at,
                    ROUND(
                        ST_Distance(
                            p.location,
                            d.location
                        )::numeric,
                        2
                    ) AS distance_meters
                FROM places p
                JOIN places d ON d.id = %s
                WHERE p.id != d.id
                    AND p.category = d.category
                    AND p.accessibility_status = 'accessible'
                    AND ST_DWithin(
                        p.location,
                        d.location,
                        %s
                    )
                ORDER BY distance_meters, p.id
                LIMIT %s;
            """,
            (place_id, radius, limit),
        )

        alternatives = cur.fetchall()

        return {
            "destination": destination,
            "alternatives": alternatives,
        }
