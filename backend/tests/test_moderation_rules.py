import pytest

from app.services.moderation_service import is_valid_transition


@pytest.mark.parametrize(
    "old_status,new_status,expected",
    [
        ("pending", "pending", False),
        ("pending", "verified", True),
        ("pending", "rejected", True),
        ("pending", "resolved", False),
        ("verified", "pending", False),
        ("verified", "verified", False),
        ("verified", "rejected", False),
        ("verified", "resolved", True),
        ("rejected", "pending", False),
        ("rejected", "verified", False),
        ("rejected", "rejected", False),
        ("rejected", "resolved", False),
        ("resolved", "pending", False),
        ("resolved", "verified", False),
        ("resolved", "rejected", False),
        ("resolved", "resolved", False),
    ],
)
def test_obstacle_status_transition(
    old_status,
    new_status,
    expected,
):
    assert (
        is_valid_transition(
            old_status,
            new_status,
        )
        is expected
    )


@pytest.mark.parametrize(
    "old_status,new_status",
    [
        ("unknown", "verified"),
        ("pending", "unknown"),
        ("unknown", "unknown"),
    ],
)
def test_unknown_status_is_not_allowed(
    old_status,
    new_status,
):
    assert (
        is_valid_transition(
            old_status,
            new_status,
        )
        is False
    )
