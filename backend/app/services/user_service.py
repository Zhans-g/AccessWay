from app.database import get_connection


def get_user_by_email(email: str):

    normalized_email = email.strip().lower()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT
                    id,
                    email,
                    name,
                    password_hash,
                    role,
                    created_at
                FROM users
                WHERE LOWER(TRIM(email)) = %s;
            """,
            (normalized_email,),
        )

        return cur.fetchone()


def get_user_by_id(user_id: int):

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT
                    id,
                    email,
                    name,
                    role,
                    created_at
                FROM users
                WHERE id = %s;
            """,
            (user_id,),
        )

        return cur.fetchone()


def create_user(
    email: str,
    name: str,
    hashed_password: str,
):

    normalized_email = email.strip().lower()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                INSERT INTO users (
                    email,
                    name,
                    password_hash,
                    role
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    'user'
                )
                RETURNING
                    id,
                    email,
                    name,
                    role,
                    created_at;
            """,
            (
                normalized_email,
                name,
                hashed_password,
            ),
        )

        return cur.fetchone()
