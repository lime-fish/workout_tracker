from datetime import datetime, timedelta, timezone

import jwt
import pytest
from app.auth import create_token, hash_password, verify_password
from app.config import settings
from app.models import User

from tests.helpers import USER


def test_registration_returns_201_and_token(client):
    response = client.post("/api/auth/register", json=USER)

    assert response.status_code == 201
    assert response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"


def test_registration_rejects_duplicate_email(client, user_headers):
    # Меняем только имя, чтобы проверить конфликт почты.
    response = client.post("/api/auth/register", json={**USER, "username": "another"})
    assert response.status_code == 400


def test_registration_rejects_duplicate_username(client, user_headers):
    response = client.post(
        "/api/auth/register", json={**USER, "email": "new@example.com"}
    )
    assert response.status_code == 400


def test_registration_rejects_invalid_email(client):
    response = client.post("/api/auth/register", json={**USER, "email": "not-an-email"})
    assert response.status_code == 422


def test_registration_stores_password_as_hash(db_session, user_headers):
    user = db_session.query(User).filter_by(email=USER["email"]).one()
    assert user.password_hash != USER["password"]
    assert verify_password(USER["password"], user.password_hash)


def test_registration_response_hides_password_and_hash(client):
    response = client.post("/api/auth/register", json=USER)
    assert response.status_code == 201
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_login_returns_access_token(client, user_headers):
    credentials = {"email": USER["email"], "password": USER["password"]}
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_rejects_wrong_password(client, user_headers):
    response = client.post(
        "/api/auth/login", json={"email": USER["email"], "password": "wrong"}
    )
    assert response.status_code == 401


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/auth/login", json={"email": "unknown@example.com", "password": "wrong"}
    )
    assert response.status_code == 401


def test_profile_accepts_registration_token(client, user_headers):
    response = client.get("/api/users/me", headers=user_headers)
    assert response.status_code == 200
    profile = response.json()
    assert profile["username"] == USER["username"]
    assert profile["email"] == USER["email"]
    assert profile["id"] > 0
    assert profile["created_at"]


def test_profile_rejects_missing_token(client):
    response = client.get("/api/users/me")
    assert response.status_code == 401


def test_profile_rejects_invalid_token(client):
    response = client.get("/api/users/me", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_profile_rejects_expired_token(client, user_headers, db_session):
    user = db_session.query(User).filter_by(email=USER["email"]).one()
    # Подпись верна и пользователь существует, но время действия уже прошло.
    claims = {
        "sub": str(user.id),
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    token = jwt.encode(claims, settings.SECRET_KEY, algorithm="HS256")
    response = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


@pytest.mark.unit
def test_hash_password_uses_different_salts():
    assert hash_password("secret") != hash_password("secret")


@pytest.mark.unit
def test_verify_password_accepts_correct_password():
    password_hash = hash_password("secret")
    assert verify_password("secret", password_hash)


@pytest.mark.unit
def test_verify_password_rejects_wrong_password():
    password_hash = hash_password("secret")
    assert not verify_password("wrong", password_hash)


@pytest.mark.unit
def test_create_token_expires_in_future():
    token = create_token(42)
    claims = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    assert claims["exp"] > datetime.now(timezone.utc).timestamp()
