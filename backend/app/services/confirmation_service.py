from app.database import get_connection

CONFIRMABLE_STATUSES = {"pending", "verified"}


class ObstacleNotFoundError(Exception):
    pass


class SelfConfirmationError(Exception):
    pass


class DuplicateConfirmationError(Exception):
    pass


class InvalidObstacleStatusError(Exception):
    pass


class ConfirmationNotFoundError(Exception):
    pass


def create_confirmation(
    obstacle_id: int,
    user_id: int,
):
    with get_connection() as conn, conn.cursor() as cur:
        # Lock the obstacle during confirmation
        cur.execute(
            """
            SELECT id, created_by, status
            FROM obstacles
            WHERE id = %s
            FOR UPDATE
            """,
            (obstacle_id,),
        )

        obstacle = cur.fetchone()

        if obstacle is None:
            raise ObstacleNotFoundError("Obstacle not found.")

        if obstacle["created_by"] == user_id:
            raise SelfConfirmationError("You cannot confirm your own obstacle.")

        if obstacle["status"] not in CONFIRMABLE_STATUSES:
            raise InvalidObstacleStatusError("This obstacle cannot be confirmed.")

        cur.execute(
            """
            INSERT INTO confirmations (
                obstacle_id,
                user_id
            )
            VALUES (%s, %s)
            ON CONFLICT (obstacle_id, user_id)
            DO NOTHING
            RETURNING
                id,
                obstacle_id,
                user_id,
                created_at
            """,
            (obstacle_id, user_id),
        )

        confirmation = cur.fetchone()

        if confirmation is None:
            raise DuplicateConfirmationError(
                "You have already confirmed this obstacle."
            )

        return confirmation


def get_confirmation_summary(
    obstacle_id: int,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                o.id AS obstacle_id,
                COUNT(c.id) AS confirmation_count
            FROM obstacles o
            LEFT JOIN confirmations c
                ON o.id = c.obstacle_id
            WHERE o.id = %s
            GROUP BY o.id
            """,
            (obstacle_id,),
        )

        result = cur.fetchone()

        if result is None:
            raise ObstacleNotFoundError("Obstacle not found.")

        return result


def delete_confirmation(
    obstacle_id: int,
    user_id: int,
):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id
            FROM obstacles
            WHERE id = %s
            FOR UPDATE
            """,
            (obstacle_id,),
        )

        if cur.fetchone() is None:
            raise ObstacleNotFoundError("Obstacle not found.")

        cur.execute(
            """
            DELETE FROM confirmations
            WHERE obstacle_id = %s
              AND user_id = %s
            RETURNING id
            """,
            (obstacle_id, user_id),
        )

        if cur.fetchone() is None:
            raise ConfirmationNotFoundError("Confirmation not found.")
