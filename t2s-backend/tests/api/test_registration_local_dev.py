"""Registration tests against the real auth service and a temporary SQLite database."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
import jwt
from pydantic import SecretStr
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app
from app.models.auth_token import AuthToken
from app.models.user import User


@pytest.fixture
def local_auth_client(tmp_path):
    database_path = tmp_path / "registration.sqlite"
    database_url = f"sqlite:///{database_path.as_posix()}"
    settings = Settings(
        _env_file=None,
        app_env="development",
        database_url=SecretStr(database_url),
        cors_allowed_origins=["http://localhost:3000"],
        trusted_hosts=["testserver"],
        jwt_secret_key=SecretStr("local-registration-test-secret-over-32-bytes"),
        rate_limit_key_secret=SecretStr("local-registration-rate-limit-secret-over-32"),
        frontend_base_url="http://localhost:3000",
    )
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    app = create_app(settings)
    try:
        with TestClient(app, raise_server_exceptions=False, client=("127.0.0.1", 50000)) as client:
            assert client.app.state.settings.rate_limit_key_secret is not None
            assert client.app.state.redis_client is not None
            yield client, engine
    finally:
        engine.dispose()


def test_local_registration_duplicate_validation_login_and_me(local_auth_client):
    client, engine = local_auth_client
    email = f"registration-{uuid4().hex}@example.com"
    password = "correct-horse-battery-42"
    payload = {"email": email, "full_name": "Local Test Student", "password": password}

    registered = client.post("/api/v1/auth/register", json=payload)
    assert registered.status_code == 201, registered.text
    assert registered.json()["email"] == email
    assert registered.json()["is_verified"] is False

    duplicate = client.post("/api/v1/auth/register", json=payload)
    assert duplicate.status_code == 409, duplicate.text
    invalid = client.post(
        "/api/v1/auth/register",
        json={"email": "invalid", "full_name": " ", "password": "short"},
    )
    assert invalid.status_code == 422, invalid.text

    sender = client.app.state.email_sender
    verification_token = sender.verification_tokens[email]
    with Session(engine) as db:
        user = db.scalar(select(User).where(User.email == email))
        assert user is not None
        assert user.password_hash != password
        token_rows = list(db.scalars(select(AuthToken).where(AuthToken.user_id == user.id)))
        assert len(token_rows) == 1
        assert token_rows[0].token_hash != verification_token

    verified = client.post("/api/v1/auth/email/verify", json={"token": verification_token})
    assert verified.status_code == 200, verified.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"Origin": "http://localhost:3000"},
    )
    assert login.status_code == 200, login.text
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert me.status_code == 200, me.text
    assert me.json()["email"] == email


def test_expired_access_token_refresh_and_invalid_refresh_session(local_auth_client):
    client, _engine = local_auth_client
    email = f"refresh-{uuid4().hex}@example.com"
    password = "correct-horse-battery-42"
    assert client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Refresh Test", "password": password},
    ).status_code == 201
    verification_token = client.app.state.email_sender.verification_tokens[email]
    assert client.post(
        "/api/v1/auth/email/verify", json={"token": verification_token}
    ).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"Origin": "http://localhost:3000"},
    )
    assert login.status_code == 200, login.text

    settings = client.app.state.settings
    claims = jwt.decode(
        login.json()["access_token"],
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"verify_exp": False},
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
    )
    claims["exp"] = 1
    expired = jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm)
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert me.status_code == 401

    csrf = login.json()["csrf_token"]
    refreshed = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": csrf},
    )
    assert refreshed.status_code == 200, refreshed.text
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refreshed.json()['access_token']}"},
    ).status_code == 200

    csrf_cookie = client.cookies.get(settings.csrf_cookie_name)
    invalid_refresh = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Origin": "http://localhost:3000",
            "X-CSRF-Token": csrf_cookie,
            "Cookie": f"{settings.refresh_cookie_name}=invalid-refresh-token; {settings.csrf_cookie_name}={csrf_cookie}",
        },
    )
    assert invalid_refresh.status_code == 401
