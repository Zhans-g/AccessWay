from app.database import get_connection
from app.schemas.moderation import ModerationStatusUpdate
from app.services.obstacle_service import OBSTACLE_COLUMNS

ALLOWED_TRANSITIONS = {
    "pending": {"verified", "rejected"},
    "verified": {"resolved"},
    "rejected": set(),
    "resolved": set(),
}


class ObstacleNotFoundError(Exception):
    pass


class InvalidStatusTransitionError(Exception):
    pass


def is_valid_transition(
    old_status: str,
    new_status: str,
) -> bool:
    return new_status in ALLOWED_TRANSITIONS.get(
        old_status,
        set(),
    )


def get_moderation_obstacles(
    obstacle_status: str = "pending",
    limit: int = 50,
    offset: int = 0,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT
                {OBSTACLE_COLUMNS},
                (
                    SELECT COUNT(*)
                    FROM confirmations c
                    WHERE c.obstacle_id = obstacles.id
                ) AS confirmation_count
            FROM obstacles
            WHERE status = %s
            ORDER BY created_at ASC, id ASC
            LIMIT %s OFFSET %s
            """,
            (obstacle_status, limit, offset),
        )

        return cur.fetchall()


def moderate_obstacle(
    obstacle_id: int,
    moderator_id: int,
    request: ModerationStatusUpdate,
):
    with get_connection() as conn, conn.cursor() as cur:
        # Lock the obstacle during moderation.
        cur.execute(
            """
            SELECT id, status
            FROM obstacles
            WHERE id = %s
            FOR UPDATE
            """,
            (obstacle_id,),
        )

        obstacle = cur.fetchone()

        if obstacle is None:
            raise ObstacleNotFoundError("Obstacle not found.")

        old_status = obstacle["status"]
        new_status = request.status

        if not is_valid_transition(
            old_status,
            new_status,
        ):
            raise InvalidStatusTransitionError(
                f"Cannot change obstacle status from '{old_status}' to '{new_status}'."
            )

        # Update obstacle status.
        cur.execute(
            f"""
            UPDATE obstacles
            SET
                status = %s,
                verified_at = CASE
                    WHEN %s = 'verified' THEN NOW()
                    ELSE verified_at
                END,
                updated_at = NOW()
            WHERE id = %s
            RETURNING {OBSTACLE_COLUMNS}
            """,
            (
                new_status,
                new_status,
                obstacle_id,
            ),
        )

        updated_obstacle = cur.fetchone()

        # Store moderation audit history.
        cur.execute(
            """
            INSERT INTO obstacle_moderation_history (
                obstacle_id,
                moderator_id,
                old_status,
                new_status,
                reason
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING
                id,
                obstacle_id,
                moderator_id,
                old_status,
                new_status,
                reason,
                created_at
            """,
            (
                obstacle_id,
                moderator_id,
                old_status,
                new_status,
                request.reason,
            ),
        )

        history = cur.fetchone()

        return {
            "obstacle": updated_obstacle,
            "history": history,
        }


def get_moderation_history(
    obstacle_id: int,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id
            FROM obstacles
            WHERE id = %s
            """,
            (obstacle_id,),
        )

        if cur.fetchone() is None:
            raise ObstacleNotFoundError("Obstacle not found.")

        cur.execute(
            """
            SELECT
                id,
                obstacle_id,
                moderator_id,
                old_status,
                new_status,
                reason,
                created_at
            FROM obstacle_moderation_history
            WHERE obstacle_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (obstacle_id,),
        )

        return cur.fetchall()


def get_moderation_statistics():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                COUNT(*) AS total,

                COUNT(*) FILTER (
                    WHERE status = 'pending'
                ) AS pending,

                COUNT(*) FILTER (
                    WHERE status = 'verified'
                ) AS verified,

                COUNT(*) FILTER (
                    WHERE status = 'rejected'
                ) AS rejected,

                COUNT(*) FILTER (
                    WHERE status = 'resolved'
                ) AS resolved

            FROM obstacles
            """
        )

        return cur.fetchone()
