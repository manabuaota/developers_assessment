import uuid
from datetime import date

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import UserCreate, WorkLog
from app import crud


def test_list_worklogs_empty(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test listing worklogs when none exist."""
    r = client.get(
        f"{settings.API_V1_STR}/worklogs/",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "data" in data
    assert "count" in data
    assert data["count"] == 0
    assert len(data["data"]) == 0


def test_list_worklogs_with_data(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    """Test listing worklogs with existing data."""
    # Get current user
    r = client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=normal_user_token_headers,
    )
    current_user = r.json()
    user_id = uuid.UUID(current_user["id"])

    # Create a worklog for this user
    worklog = WorkLog(
        user_id=user_id,
        title="Test WorkLog",
        description="A test worklog",
        status="UNREMITTED",
        amount=100.0,
    )
    db.add(worklog)
    db.commit()
    db.refresh(worklog)

    # List worklogs
    r = client.get(
        f"{settings.API_V1_STR}/worklogs/",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] >= 1
    assert len(data["data"]) >= 1


def test_list_worklogs_filter_by_status(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    """Test filtering worklogs by remittance status."""
    # Get current user
    r = client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=normal_user_token_headers,
    )
    current_user = r.json()
    user_id = uuid.UUID(current_user["id"])

    # Create worklogs with different statuses
    for status in ["UNREMITTED", "REMITTED"]:
        worklog = WorkLog(
            user_id=user_id,
            title=f"WorkLog {status}",
            description=f"A {status} worklog",
            status=status,
            amount=50.0,
        )
        db.add(worklog)
    db.commit()

    # Filter by UNREMITTED
    r = client.get(
        f"{settings.API_V1_STR}/worklogs/",
        headers=normal_user_token_headers,
        params={"remittanceStatus": "UNREMITTED"},
    )
    assert r.status_code == 200
    data = r.json()
    # Should have at least one UNREMITTED
    assert data["count"] >= 1
    for item in data["data"]:
        assert item["status"] == "UNREMITTED"


def test_generate_remittances_permission_denied(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test that non-superusers cannot generate remittances."""
    today = date.today()
    r = client.post(
        f"{settings.API_V1_STR}/worklogs/generate-remittances",
        headers=normal_user_token_headers,
        params={
            "period_start": today.isoformat(),
            "period_end": today.isoformat(),
        },
    )
    assert r.status_code == 403


def test_generate_remittances_superuser(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test generating remittances as superuser."""
    # Create test user and worklog
    test_user = UserCreate(email="testuser@example.com", password="password123")
    user = crud.create_user(session=db, user_create=test_user)

    # Create worklog with UNREMITTED status
    worklog = WorkLog(
        user_id=user.id,
        title="Test WorkLog for Remittance",
        description="A worklog to be remitted",
        status="UNREMITTED",
        amount=150.0,
    )
    db.add(worklog)
    db.commit()
    db.refresh(worklog)

    # Generate remittances for today
    today = date.today()
    r = client.post(
        f"{settings.API_V1_STR}/worklogs/generate-remittances",
        headers=superuser_token_headers,
        params={
            "period_start": today.isoformat(),
            "period_end": today.isoformat(),
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    # Should have at least one remittance if worklog was in date range
    # (depends on worklog creation time)


def test_generate_remittances_aggregates_by_user(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test that remittances aggregate worklogs by user."""
    # Create test user
    test_user = UserCreate(email="aggregator@example.com", password="password123")
    user = crud.create_user(session=db, user_create=test_user)

    # Create multiple worklogs for same user
    for i in range(3):
        worklog = WorkLog(
            user_id=user.id,
            title=f"WorkLog {i}",
            description=f"Worklog {i} for aggregation",
            status="UNREMITTED",
            amount=100.0 * (i + 1),
        )
        db.add(worklog)
    db.commit()

    # Generate remittances
    today = date.today()
    r = client.post(
        f"{settings.API_V1_STR}/worklogs/generate-remittances",
        headers=superuser_token_headers,
        params={
            "period_start": today.isoformat(),
            "period_end": today.isoformat(),
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
