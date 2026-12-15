import os
from contextlib import contextmanager
from uuid import uuid4

import psycopg
import pytest

from app.database import get_connection
from app.schemas.moderation import ModerationStatusUpdate
from app.services import moderation_service
from app.services.moderation_service import (
    InvalidStatusTransitionError,
    ObstacleNotFoundError,
    get_moderation_history,
    get_moderation_obstacles,
    get_moderation_statistics,
    moderate_obstacle,
)
from app.services.obstacle_service import get_verified_obstacles

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="Database integration tests are disabled.",
)


@pytest.fixture
def db_connection(monkeypatch):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    current_database() AS database,
                    current_user AS username
            """)

            result = cur.fetchone()

            assert result["database"] == "accessway"
            assert result["username"] == "accessway_app"

        @contextmanager
        def test_connection():
            with conn.transaction():
                yield conn

        monkeypatch.setattr(
            moderation_service,
            "get_connection",
            test_connection,
        )

        yield conn

    finally:
        conn.rollback()
        conn.close()


@pytest.fixture
def test_data(db_connection):
    unique_id = uuid4().hex

    with db_connection.cursor() as cur:
        cur.execute(
            """
            INSERT INTO users (email, name, role)
            VALUES (%s, %s, 'user')
            RETURNING id
            """,
            (
                f"moderation-author-{unique_id}@example.com",
                "Integration Author",
            ),
        )

        author_id = cur.fetchone()["id"]

        cur.execute(
            """
            INSERT INTO users (email, name, role)
            VALUES (%s, %s, 'moderator')
            RETURNING id
            """,
            (
                f"moderation-admin-{unique_id}@example.com",
                "Integration Moderator",
            ),
        )

        moderator_id = cur.fetchone()["id"]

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
                'broken_sidewalk',
                'yellow',
                %s,
                'pending',
                %s
            )
            RETURNING id
            """,
            (
                76.9301,
                43.2561,
                f"Moderation integration {unique_id}",
                author_id,
            ),
        )

        obstacle_id = cur.fetchone()["id"]

    return {
        "author_id": author_id,
        "moderator_id": moderator_id,
        "obstacle_id": obstacle_id,
    }


def change_status(test_data, new_status):
    return moderate_obstacle(
        obstacle_id=test_data["obstacle_id"],
        moderator_id=test_data["moderator_id"],
        request=ModerationStatusUpdate(
            status=new_status,
            reason="Integration test inspection.",
        ),
    )


def read_obstacle(conn, obstacle_id):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT status, verified_at, updated_at
            FROM obstacles
            WHERE id = %s
            """,
            (obstacle_id,),
        )

        return cur.fetchone()


def test_approve_obstacle(db_connection, test_data):
    result = change_status(test_data, "verified")

    assert result["obstacle"]["status"] == "verified"
    assert result["obstacle"]["verified_at"] is not None

    stored = read_obstacle(
        db_connection,
        test_data["obstacle_id"],
    )

    assert stored["status"] == "verified"
    assert stored["verified_at"] is not None


def test_reject_obstacle(db_connection, test_data):
    result = change_status(test_data, "rejected")

    assert result["obstacle"]["status"] == "rejected"
    assert result["obstacle"]["verified_at"] is None

    stored = read_obstacle(
        db_connection,
        test_data["obstacle_id"],
    )

    assert stored["status"] == "rejected"


def test_resolve_verified_obstacle(test_data):
    approved = change_status(test_data, "verified")

    resolved = change_status(test_data, "resolved")

    assert resolved["obstacle"]["status"] == "resolved"

    assert resolved["obstacle"]["verified_at"] == (approved["obstacle"]["verified_at"])


def test_moderation_history_created(test_data):
    result = change_status(test_data, "verified")

    history = get_moderation_history(test_data["obstacle_id"])

    assert len(history) == 1

    entry = history[0]

    assert entry["id"] == result["history"]["id"]
    assert entry["obstacle_id"] == test_data["obstacle_id"]
    assert entry["moderator_id"] == test_data["moderator_id"]
    assert entry["old_status"] == "pending"
    assert entry["new_status"] == "verified"
    assert entry["reason"] == "Integration test inspection."
    assert entry["created_at"] is not None


def test_multiple_history_entries(test_data):
    change_status(test_data, "verified")
    change_status(test_data, "resolved")

    history = get_moderation_history(test_data["obstacle_id"])

    assert len(history) == 2
    assert history[0]["new_status"] == "resolved"
    assert history[1]["new_status"] == "verified"


def test_pending_obstacle_cannot_be_resolved(
    db_connection,
    test_data,
):
    with pytest.raises(InvalidStatusTransitionError):
        change_status(test_data, "resolved")

    stored = read_obstacle(
        db_connection,
        test_data["obstacle_id"],
    )

    assert stored["status"] == "pending"

    assert get_moderation_history(test_data["obstacle_id"]) == []


def test_duplicate_approval_is_rejected(test_data):
    change_status(test_data, "verified")

    with pytest.raises(InvalidStatusTransitionError):
        change_status(test_data, "verified")

    history = get_moderation_history(test_data["obstacle_id"])

    assert len(history) == 1


@pytest.mark.parametrize(
    "target_status",
    ["verified", "resolved"],
)
def test_rejected_obstacle_is_terminal(
    test_data,
    target_status,
):
    change_status(test_data, "rejected")

    with pytest.raises(InvalidStatusTransitionError):
        change_status(test_data, target_status)


def test_nonexistent_obstacle(test_data):
    with pytest.raises(ObstacleNotFoundError):
        moderate_obstacle(
            obstacle_id=-1,
            moderator_id=test_data["moderator_id"],
            request=ModerationStatusUpdate(
                status="verified",
                reason="Integration test.",
            ),
        )


def test_empty_history(test_data):
    assert get_moderation_history(test_data["obstacle_id"]) == []


def test_moderation_queue(test_data):
    obstacles = get_moderation_obstacles(
        obstacle_status="pending",
        limit=100,
        offset=0,
    )

    matching = [
        obstacle for obstacle in obstacles if obstacle["id"] == test_data["obstacle_id"]
    ]

    assert len(matching) == 1
    assert matching[0]["confirmation_count"] == 0


def test_queue_changes_after_approval(test_data):
    change_status(test_data, "verified")

    pending = get_moderation_obstacles(
        obstacle_status="pending",
        limit=100,
    )

    verified = get_moderation_obstacles(
        obstacle_status="verified",
        limit=100,
    )

    assert test_data["obstacle_id"] not in {obstacle["id"] for obstacle in pending}

    assert test_data["obstacle_id"] in {obstacle["id"] for obstacle in verified}


def test_moderation_statistics(test_data):
    before = get_moderation_statistics()

    change_status(test_data, "verified")

    after = get_moderation_statistics()

    assert after["total"] == before["total"]
    assert after["pending"] == before["pending"] - 1
    assert after["verified"] == before["verified"] + 1


def test_atomic_rollback_on_history_failure(
    db_connection,
    test_data,
):
    # An invalid moderator ID violates the foreign key.
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        moderate_obstacle(
            obstacle_id=test_data["obstacle_id"],
            moderator_id=-1,
            request=ModerationStatusUpdate(
                status="verified",
                reason="Atomic rollback test.",
            ),
        )

    stored = read_obstacle(
        db_connection,
        test_data["obstacle_id"],
    )

    assert stored["status"] == "pending"
    assert stored["verified_at"] is None

    assert get_moderation_history(test_data["obstacle_id"]) == []


@pytest.mark.parametrize(
    "operation",
    ["UPDATE", "DELETE"],
)
def test_audit_history_is_protected(
    db_connection,
    test_data,
    operation,
):
    result = change_status(test_data, "verified")

    history_id = result["history"]["id"]

    statements = {
        "UPDATE": """
            UPDATE obstacle_moderation_history
            SET reason = 'Modified'
            WHERE id = %s
        """,
        "DELETE": """
            DELETE FROM obstacle_moderation_history
            WHERE id = %s
        """,
    }

    with (
        pytest.raises(psycopg.errors.InsufficientPrivilege),
        db_connection.transaction(),
        db_connection.cursor() as cur,
    ):
        cur.execute(
            statements[operation],
            (history_id,),
        )

    history = get_moderation_history(test_data["obstacle_id"])

    assert len(history) == 1
    assert history[0]["reason"] == ("Integration test inspection.")


def test_routing_obstacle_visibility(
    db_connection,
    test_data,
    monkeypatch,
):
    @contextmanager
    def test_connection():
        with db_connection.transaction():
            yield db_connection

    monkeypatch.setattr(
        "app.services.obstacle_service.get_connection",
        test_connection,
    )

    obstacle_id = test_data["obstacle_id"]

    def verified_ids():
        return {obstacle["id"] for obstacle in get_verified_obstacles()}

    assert obstacle_id not in verified_ids()

    change_status(test_data, "verified")

    assert obstacle_id in verified_ids()

    change_status(test_data, "resolved")

    assert obstacle_id not in verified_ids()
