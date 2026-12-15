import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

from app.database import get_connection
from app.services.confirmation_service import (
    ConfirmationNotFoundError,
    DuplicateConfirmationError,
    InvalidObstacleStatusError,
    ObstacleNotFoundError,
    SelfConfirmationError,
    create_confirmation,
    delete_confirmation,
    get_confirmation_summary,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="Database integration tests are disabled.",
)


# --------------------------------------------------
# Database fixtures
# --------------------------------------------------


@pytest.fixture
def test_users():
    user_ids = []
    unique_id = uuid4().hex

    try:
        with get_connection() as conn, conn.cursor() as cur:
            for index in range(3):
                cur.execute(
                    """
                    INSERT INTO users (
                        email,
                        name,
                        role
                    )
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (
                        f"integration-{unique_id}-{index}@example.com",
                        f"Integration User {index}",
                        "user",
                    ),
                )

                user_ids.append(cur.fetchone()["id"])

        yield {
            "author": user_ids[0],
            "user_a": user_ids[1],
            "user_b": user_ids[2],
        }

    finally:
        if user_ids:
            with get_connection() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM users
                    WHERE id = ANY(%s)
                    """,
                    (user_ids,),
                )


@pytest.fixture
def test_obstacle(test_users):
    obstacle_id = None

    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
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
                    %s,
                    %s
                )
                RETURNING id
                """,
                (
                    76.9301,
                    43.2561,
                    "broken_sidewalk",
                    "yellow",
                    f"Integration test {uuid4().hex}",
                    "pending",
                    test_users["author"],
                ),
            )

            obstacle_id = cur.fetchone()["id"]

        yield obstacle_id

    finally:
        if obstacle_id is not None:
            with get_connection() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM obstacles
                    WHERE id = %s
                    """,
                    (obstacle_id,),
                )


def update_obstacle_status(obstacle_id, new_status):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE obstacles
            SET status = %s
            WHERE id = %s
            """,
            (new_status, obstacle_id),
        )


# --------------------------------------------------
# Basic database operations
# --------------------------------------------------


def test_create_confirmation_in_database(
    test_obstacle,
    test_users,
):
    result = create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    assert result["obstacle_id"] == test_obstacle
    assert result["user_id"] == test_users["user_a"]
    assert result["id"] > 0
    assert result["created_at"] is not None

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, obstacle_id, user_id
            FROM confirmations
            WHERE id = %s
            """,
            (result["id"],),
        )

        record = cur.fetchone()

    assert record is not None
    assert record["obstacle_id"] == test_obstacle
    assert record["user_id"] == test_users["user_a"]


def test_confirmation_count(
    test_obstacle,
    test_users,
):
    initial = get_confirmation_summary(test_obstacle)

    assert initial["confirmation_count"] == 0

    create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    updated = get_confirmation_summary(test_obstacle)

    assert updated["confirmation_count"] == 1


def test_duplicate_confirmation(
    test_obstacle,
    test_users,
):
    user_id = test_users["user_a"]

    create_confirmation(test_obstacle, user_id)

    with pytest.raises(DuplicateConfirmationError):
        create_confirmation(test_obstacle, user_id)

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 1


def test_self_confirmation_is_forbidden(
    test_obstacle,
    test_users,
):
    with pytest.raises(SelfConfirmationError):
        create_confirmation(
            test_obstacle,
            test_users["author"],
        )

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 0


def test_multiple_users_can_confirm(
    test_obstacle,
    test_users,
):
    create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    create_confirmation(
        test_obstacle,
        test_users["user_b"],
    )

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 2


# --------------------------------------------------
# Deletion and ownership
# --------------------------------------------------


def test_delete_confirmation(
    test_obstacle,
    test_users,
):
    user_id = test_users["user_a"]

    create_confirmation(test_obstacle, user_id)

    delete_confirmation(test_obstacle, user_id)

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 0


def test_user_cannot_delete_another_users_confirmation(
    test_obstacle,
    test_users,
):
    create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    with pytest.raises(ConfirmationNotFoundError):
        delete_confirmation(
            test_obstacle,
            test_users["user_b"],
        )

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 1


def test_delete_nonexistent_confirmation(
    test_obstacle,
    test_users,
):
    with pytest.raises(ConfirmationNotFoundError):
        delete_confirmation(
            test_obstacle,
            test_users["user_a"],
        )


def test_confirm_nonexistent_obstacle(test_users):
    with pytest.raises(ObstacleNotFoundError):
        create_confirmation(
            -1,
            test_users["user_a"],
        )


# --------------------------------------------------
# Obstacle status validation
# --------------------------------------------------


def test_verified_obstacle_can_be_confirmed(
    test_obstacle,
    test_users,
):
    update_obstacle_status(
        test_obstacle,
        "verified",
    )

    result = create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    assert result["obstacle_id"] == test_obstacle

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 1


@pytest.mark.parametrize(
    "obstacle_status",
    ["rejected", "resolved"],
)
def test_invalid_obstacle_status(
    test_obstacle,
    test_users,
    obstacle_status,
):
    update_obstacle_status(
        test_obstacle,
        obstacle_status,
    )

    with pytest.raises(InvalidObstacleStatusError):
        create_confirmation(
            test_obstacle,
            test_users["user_a"],
        )

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 0


# --------------------------------------------------
# Concurrency tests
# --------------------------------------------------


def test_concurrent_duplicate_confirmations(
    test_obstacle,
    test_users,
):
    barrier = Barrier(2)
    user_id = test_users["user_a"]

    def worker():
        barrier.wait(timeout=10)

        try:
            create_confirmation(
                test_obstacle,
                user_id,
            )

            return "created"

        except DuplicateConfirmationError:
            return "duplicate"

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(worker)
        second = executor.submit(worker)

        results = [
            first.result(timeout=30),
            second.result(timeout=30),
        ]

    assert sorted(results) == [
        "created",
        "duplicate",
    ]

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 1


def test_concurrent_confirmations_from_different_users(
    test_obstacle,
    test_users,
):
    barrier = Barrier(2)

    def worker(user_id):
        barrier.wait(timeout=10)

        return create_confirmation(
            test_obstacle,
            user_id,
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(
            worker,
            test_users["user_a"],
        )

        second = executor.submit(
            worker,
            test_users["user_b"],
        )

        results = [
            first.result(timeout=30),
            second.result(timeout=30),
        ]

    assert {result["user_id"] for result in results} == {
        test_users["user_a"],
        test_users["user_b"],
    }

    summary = get_confirmation_summary(test_obstacle)

    assert summary["confirmation_count"] == 2


# --------------------------------------------------
# Foreign key cascade
# --------------------------------------------------


def test_obstacle_deletion_cascades_confirmations(
    test_obstacle,
    test_users,
):
    create_confirmation(
        test_obstacle,
        test_users["user_a"],
    )

    create_confirmation(
        test_obstacle,
        test_users["user_b"],
    )

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM obstacles
            WHERE id = %s
            """,
            (test_obstacle,),
        )

        cur.execute(
            """
            SELECT COUNT(*) AS total
            FROM confirmations
            WHERE obstacle_id = %s
            """,
            (test_obstacle,),
        )

        result = cur.fetchone()

    assert result["total"] == 0
