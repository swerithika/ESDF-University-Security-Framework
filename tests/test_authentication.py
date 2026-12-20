import pytest
import jwt

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from fastapi import HTTPException

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base
from app.models.user import User

from app.auth.dependencies import get_db, require_admin
from app.auth.security import hash_password, SECRET_KEY, ALGORITHM


# --------------------------------------------------
# TEST DATABASE
# --------------------------------------------------

@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    User.__table__.create(bind=engine)

    yield engine

    User.__table__.drop(bind=engine)
    engine.dispose()


@pytest.fixture
def db(test_engine):
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(test_engine):
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# --------------------------------------------------
# TEST USER CREATION
# --------------------------------------------------

def create_test_user(
    db,
    username="teststudent",
    password="Student@123",
    role="student",
    is_active=True
):
    user = User(
        username=username,
        email=f"{username}@example.com",
        hashed_password=hash_password(password),
        role=role,
        is_active=is_active
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


# --------------------------------------------------
# LOGIN TESTS
# --------------------------------------------------

def test_login_success(client, db):
    user = create_test_user(db)

    response = client.post(
        "/auth/login",
        json={
            "username": user.username,
            "password": "Student@123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Login successful"
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "teststudent"
    assert data["user"]["role"] == "student"
    assert data["access_token"]


def test_login_invalid_password(client, db):
    create_test_user(db)

    response = client.post(
        "/auth/login",
        json={
            "username": "teststudent",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_login_invalid_username(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "unknownuser",
            "password": "Student@123"
        }
    )

    assert response.status_code == 401


def test_inactive_user_cannot_login(client, db):
    create_test_user(
        db,
        username="inactiveuser",
        is_active=False
    )

    response = client.post(
        "/auth/login",
        json={
            "username": "inactiveuser",
            "password": "Student@123"
        }
    )

    assert response.status_code == 403


# --------------------------------------------------
# JWT TOKEN TESTS
# --------------------------------------------------

def test_valid_token_accesses_profile(client, db):
    user = create_test_user(db)

    login_response = client.post(
        "/auth/login",
        json={
            "username": user.username,
            "password": "Student@123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["username"] == user.username
    assert response.json()["role"] == "student"
    assert response.json()["is_active"] is True


def test_profile_rejects_missing_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"}
    )

    assert response.status_code == 401


def test_profile_rejects_expired_token(client, db):
    user = create_test_user(db)

    expired_payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
    }

    expired_token = jwt.encode(
        expired_payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401


def test_inactive_user_cannot_access_profile(client, db):
    user = create_test_user(
        db,
        username="inactiveprofile",
        is_active=False
    )

    from app.auth.security import create_access_token

    token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


# --------------------------------------------------
# ADMIN AUTHORIZATION TEST
# --------------------------------------------------

def test_non_admin_cannot_pass_admin_check(db):
    user = create_test_user(
        db,
        username="regularstudent",
        role="student"
    )

    with pytest.raises(HTTPException) as error:
        require_admin(user)

    assert error.value.status_code == 403


def test_admin_can_pass_admin_check(db):
    admin = create_test_user(
        db,
        username="testadmin",
        role="admin"
    )

    result = require_admin(admin)

    assert result.id == admin.id
    assert result.role == "admin"