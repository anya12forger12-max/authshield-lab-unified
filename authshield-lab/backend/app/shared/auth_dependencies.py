"""Authentication dependencies for protected API routers.

The v1 API previously mounted user, session and audit routers with no identity
check at all: their docstrings said ``(admin)`` but nothing enforced it. These
dependencies close that gap by validating the bearer session issued by
``POST /api/v1/auth/login``.

Use as a router-level dependency::

    router = APIRouter(prefix="/users", dependencies=[Depends(require_session)])

or as an endpoint dependency when the identity is needed::

    principal: dict = Depends(require_session)
"""

from __future__ import annotations

from typing import Any

from fastapi import Depends, Header, HTTPException, status

_UNAUTHORIZED = "Could not validate credentials"
_ADMIN_ROLES = frozenset({"admin", "administrator"})


def _extract_session_id(
    authorization: str | None,
    x_session_id: str | None,
) -> str | None:
    """Read a session token from the standard bearer header or the legacy header."""
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return x_session_id or None


def _auth_service() -> Any:
    # Imported lazily: the authentication router imports shared modules, so a
    # module-level import here would create a circular dependency.
    from ..authentication.api.routes import _get_auth_service

    return _get_auth_service()


def _user_repository() -> Any:
    from ..authentication.api.routes import _get_user_repository

    return _get_user_repository()


async def require_session(
    authorization: str | None = Header(None, alias="Authorization"),
    x_session_id: str | None = Header(None, alias="X-Session-ID"),
) -> dict[str, Any]:
    """Require a valid, active login session.

    Returns the authenticated principal (``user_id``, ``role``, ``session_id``).
    A missing, malformed, expired or revoked token gets a 401 with a bearer
    challenge; it never falls back to a client-supplied identity header.
    """
    session_id = _extract_session_id(authorization, x_session_id)
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    service = _auth_service()
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured.",
        )

    result = await service.validate_session(session_id)
    if not result.is_success:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = await service.get_session_user_id(session_id)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await _user_repository().get_by_id(user_id)
    role = str((user or {}).get("role", "student")).lower()
    return {"user_id": user_id, "role": role, "session_id": session_id}


async def require_admin(
    principal: dict[str, Any] = Depends(require_session),
) -> dict[str, Any]:
    """Require an authenticated session whose account has an admin role."""
    if principal["role"] not in _ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges are required.",
        )
    return principal
