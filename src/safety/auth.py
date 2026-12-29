"""Server-side authentication, RBAC, tenant scoping, rate limiting, and upload safety.

Strict enforcement is gated by environment variable AQUAMIND_AUTH_ENABLED=true so
local evaluation and existing automated tests remain unblocked until production
credentials are configured.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

RBAC_ROLES = frozenset({"org_admin", "plant_manager", "operations_engineer", "readonly_analyst"})

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "org_admin": frozenset({"read", "diagnose", "review", "export", "admin", "manage_users"}),
    "plant_manager": frozenset({"read", "diagnose", "review", "export"}),
    "operations_engineer": frozenset({"read", "diagnose", "review", "export"}),
    "readonly_analyst": frozenset({"read", "export"}),
}


def is_auth_enabled() -> bool:
    """Return True only when strict auth enforcement is explicitly enabled."""
    return os.getenv("AQUAMIND_AUTH_ENABLED", "false").strip().lower() in {"1", "true", "yes"}


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = 120_000) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random per-password salt."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")
    salt_bytes = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, iterations)
    return f"pbkdf2_sha256${iterations}${base64.b64encode(salt_bytes).decode('ascii')}${base64.b64encode(digest).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2 hash in constant time."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt_bytes = base64.b64decode(parts[2])
        expected = base64.b64decode(parts[3])
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, iterations)
    return hmac.compare_digest(candidate, expected)


def issue_session_token(
    *,
    user_id: str,
    role: str,
    tenant_id: str,
    secret: str,
    ttl_seconds: int = 3600,
    now: float | None = None,
) -> str:
    """Create a compact HMAC-SHA256 signed expiring session token."""
    if role not in RBAC_ROLES:
        raise ValueError(f"Unsupported role: {role!r}")
    if not secret:
        raise ValueError("Signing secret must be non-empty.")
    issued_at = int(time.time() if now is None else now)
    payload = {
        "sub": str(user_id),
        "role": role,
        "tenant_id": str(tenant_id),
        "iat": issued_at,
        "exp": issued_at + max(60, int(ttl_seconds)),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(secret.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def verify_session_token(token: str, *, secret: str, now: float | None = None) -> dict[str, Any] | None:
    """Validate token signature and expiration; return claims dict or None."""
    if not isinstance(token, str) or "." not in token or not secret:
        return None
    b64, sig = token.rsplit(".", 1)
    expected_sig = hmac.new(secret.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    pad = "=" * (-len(b64) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(b64 + pad).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    current = time.time() if now is None else now
    if int(claims.get("exp", 0)) < current:
        return None
    if claims.get("role") not in RBAC_ROLES:
        return None
    return claims


def has_permission(role: str, permission: str) -> bool:
    """Check RBAC permission for a role."""
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def enforce_tenant_scope(claims: dict[str, Any], target_tenant_id: str) -> bool:
    """Ensure a caller cannot access resources belonging to another tenant."""
    return str(claims.get("tenant_id", "")) == str(target_tenant_id)


def safe_resolve_path(base_dir: Path, relative_name: str) -> Path:
    """Resolve a user-supplied filename inside base_dir, blocking path traversal."""
    if not relative_name or "\x00" in relative_name:
        raise ValueError("Invalid filename.")
    root = base_dir.resolve()
    candidate = (root / relative_name).resolve()
    if root not in candidate.parents and candidate != root:
        raise ValueError("Path traversal attempt rejected.")
    return candidate


class SlidingWindowRateLimiter:
    """Simple in-memory sliding-window rate limiter keyed by client/user ID."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max(1, int(max_requests))
        self.window_seconds = max(1, int(window_seconds))
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, *, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds
        bucket = self._hits[str(key)]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            return False
        bucket.append(current)
        return True
