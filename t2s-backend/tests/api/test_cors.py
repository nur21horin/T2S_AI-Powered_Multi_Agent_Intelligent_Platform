"""Credentialed browser CORS behavior for successful, preflight, and auth errors."""
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.exceptions import UnauthorizedError

WEB_ORIGIN = "http://localhost:3000"


def test_cors_headers_are_present_on_successful_response(client):
    response = client.get("/api/v1/health", headers={"Origin": WEB_ORIGIN})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_preflight_allows_cookie_refresh_headers(client):
    response = client.options(
        "/api/v1/auth/refresh",
        headers={
            "Origin": WEB_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-csrf-token",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "x-csrf-token" in response.headers["access-control-allow-headers"].lower()


def test_cors_headers_are_present_on_authentication_failure(client):
    def reject_authentication():
        raise UnauthorizedError("Authentication required.")

    client.app.dependency_overrides[get_current_user] = reject_authentication
    try:
        response = client.get("/api/v1/auth/me", headers={"Origin": WEB_ORIGIN})
    finally:
        client.app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_headers_wrap_trusted_host_error(client):
    with TestClient(
        client.app,
        base_url="http://untrusted.test",
        raise_server_exceptions=False,
    ) as untrusted_client:
        response = untrusted_client.get("/api/v1/health", headers={"Origin": WEB_ORIGIN})

    assert response.status_code == 400
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN


def test_cors_headers_are_present_on_unhandled_server_error(client):
    @client.app.get("/_test/unhandled-cors-error")
    def unhandled_error():
        raise RuntimeError("test server error")

    response = client.get("/_test/unhandled-cors-error", headers={"Origin": WEB_ORIGIN})

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"
