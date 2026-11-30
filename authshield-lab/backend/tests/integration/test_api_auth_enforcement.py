"""Regression tests for API authentication enforcement.

The user/session/audit routers used to be mounted without any identity check:
their docstrings said ``(admin)`` but an anonymous caller could enumerate and
mutate accounts, sessions and audit records. Logout also trusted a client-
supplied ``X-User-ID`` header and defaulted to revoking every session.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.authentication.api.routes import configure_dependencies
from app.authentication.events.event_publisher import AuthenticationEventPublisher
from app.authentication.repositories.authentication_repository_impl import (
    InMemorySessionRepository,
    InMemoryUserRepository,
)
from app.authentication.services.authentication_service import AuthenticationService
from app.authentication.services.login_service import LoginService
from app.authentication.services.logout_service import LogoutService
from app.authentication.services.password_policy_service import PasswordPolicyService
from app.authentication.services.password_verification_service import (
    PasswordVerificationService,
)
from app.authentication.services.registration_service import RegistrationService
from app.authentication.services.session_service import SessionService
from app.main import app

PASSWORD = "Str0ng!Passw0rd#2026"


@pytest.fixture
def env():
    user_repo = InMemoryUserRepository()
    publisher = AuthenticationEventPublisher()
    session_service = SessionService(InMemorySessionRepository(), publisher)
    hasher = PasswordVerificationService()
    policy = PasswordPolicyService()
    auth_service = AuthenticationService(
        LoginService(user_repo, hasher, session_service, publisher),
        LogoutService(session_service, publisher),
        session_service,
    )
    configure_dependencies(
        auth_service,
        RegistrationService(user_repo, hasher, policy, publisher),
        policy,
    )
    client = TestClient(app)
    yield client, auth_service, session_service
    configure_dependencies(None, None, None)


def _register_and_login(client: TestClient, username: str = "alice") -> str:
    payload = {
        "username": username,
        "password": PASSWORD,
        "confirm_password": PASSWORD,
        "display_name": username.title(),
        "email": f"{username}@example.com",
        "privacy_policy_accepted": True,
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": PASSWORD}
    )
    assert response.status_code == 200
    return response.json()["data"]["session_id"]


class TestProtectedRouters:
    @pytest.mark.parametrize(
        "path",
        [
            "/api/v1/users/me",
            "/api/v1/users",
            "/api/v1/sessions",
            "/api/v1/audit",
        ],
    )
    def test_anonymous_requests_are_rejected(self, env, path):
        client, _, _ = env
        response = client.get(path)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"

    def test_admin_router_rejects_a_non_admin_session(self, env):
        client, _, _ = env
        session_id = _register_and_login(client)
        response = client.get(
            "/api/v1/sessions", headers={"Authorization": f"Bearer {session_id}"}
        )
        assert response.status_code == 403

    def test_valid_session_is_recognized(self, env):
        client, _, _ = env
        session_id = _register_and_login(client)
        # The admin check runs before the endpoint's database dependency, so a
        # non-admin session gets 403 (not 401) without needing a live database.
        response = client.get(
            "/api/v1/sessions", headers={"Authorization": f"Bearer {session_id}"}
        )
        assert response.status_code == 403


class TestLogout:
    def test_anonymous_logout_is_rejected(self, env):
        client, _, _ = env
        assert client.post("/api/v1/auth/logout", json={}).status_code == 401

    def test_client_user_id_header_is_not_an_identity(self, env):
        client, _, _ = env
        session_id = _register_and_login(client)
        response = client.post(
            "/api/v1/auth/logout",
            headers={"X-User-ID": "some-other-user"},
            json={},
        )
        assert response.status_code == 401
        # The legitimate bearer session still works.
        assert (
            client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {session_id}"},
                json={},
            ).status_code
            == 200
        )

    @pytest.mark.asyncio
    async def test_logout_defaults_to_current_session_only(self, env):
        client, _, session_service = env
        session_id = _register_and_login(client)
        other_id = await session_service.create_session(
            "alice", auth_method="password"
        )

        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {session_id}"},
            json={},
        )
        assert response.status_code == 200
        assert await session_service.validate_session(session_id) is False
        assert await session_service.validate_session(other_id) is True

    @pytest.mark.asyncio
    async def test_cannot_terminate_another_users_session(self, env):
        client, _, session_service = env
        bob_id = _register_and_login(client, "bobby")
        alice_session = await session_service.create_session("alice-other")

        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {bob_id}"},
            json={"session_id": alice_session},
        )
        assert response.status_code == 403
        assert await session_service.validate_session(alice_session) is True
