"""JWT + bcrypt + API-key helpers. No external services required."""
from __future__ import annotations

import hashlib
import hmac
import html
import ipaddress
import re
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import bcrypt
import jwt

from .config import settings

ACCESS_EXPIRE = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

# Only HS256 is accepted — never trust a client-supplied or env-supplied alg.
ALLOWED_JWT_ALGORITHMS = ["HS256"]
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except Exception:
        return False


def create_access_token(sub: str, role: str = "analyst") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + ACCESS_EXPIRE).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET, algorithms=ALLOWED_JWT_ALGORITHMS,
                      options={"require": ["exp", "iat", "sub"]})


def new_refresh_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hash_to_store)."""
    raw = secrets.token_urlsafe(48)
    digest = hashlib.sha256((settings.API_KEY_SALT + raw).encode()).hexdigest()
    return raw, digest


def hash_token(raw: str) -> str:
    return hashlib.sha256((settings.API_KEY_SALT + raw).encode()).hexdigest()


def new_api_key() -> tuple[str, str, str]:
    """Return (full_key, key_hash_to_store, prefix). Format: nex_<prefix>_<secret>."""
    prefix = secrets.token_hex(4)
    secret = secrets.token_urlsafe(32)
    full = f"nex_{prefix}_{secret}"
    key_hash = hashlib.sha256((settings.API_KEY_SALT + full).encode()).hexdigest()
    return full, key_hash, prefix


def verify_api_key(candidate: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_token(candidate), stored_hash)


def is_locked(attempts: list[float], window_s: int = 900, max_fails: int = 5) -> bool:
    cutoff = time.time() - window_s
    recent = [t for t in attempts if t > cutoff]
    return len(recent) >= max_fails


def sanitize_html(text: str, max_len: int = 2000) -> str:
    """Strip tags then HTML-escape for safe rendering. Never return raw HTML."""
    no_tags = re.sub(r"<[^>]*>", " ", text or "")
    collapsed = re.sub(r"\s+", " ", no_tags).strip()[:max_len]
    return html.escape(collapsed, quote=True)


def sanitize_csv_cell(value: object) -> str:
    """Prevent CSV formula injection: prefix =, +, -, @, tab/CR with apostrophe."""
    s = "" if value is None else str(value)
    s = s.replace("\r", " ").replace("\n", " ")
    if s[:1] in ("=", "+", "-", "@", "\t"):
        return "'" + s
    return s


def validate_email(email: str) -> str:
    e = (email or "").strip().lower()[:254]
    if not _EMAIL_RE.match(e):
        raise ValueError("Invalid email address.")
    return e


def is_private_host(host: str) -> bool:
    h = (host or "").strip().lower().rstrip(".")
    if h in ("localhost",):
        return True
    try:
        return ipaddress.ip_address(h).is_private or ipaddress.ip_address(h).is_loopback \
            or ipaddress.ip_address(h).is_link_local or ipaddress.ip_address(h).is_reserved \
            or ipaddress.ip_address(h).is_multicast or ipaddress.ip_address(h).is_unspecified
    except ValueError:
        pass
    # Hostnames resolving to private nets are checked at fetch time; block
    # obvious metadata/cloud endpoints by name here.
    if h in ("metadata.google.internal", "metadata.google", "instance-data", "169.254.169.254"):
        return True
    return h == "169.254.169.254"


def validate_fetch_url(url: str, *, allow_http: bool = True) -> str:
    """SSRF guard for server-side fetches. Raises ValueError when unsafe."""
    u = (url or "").strip()
    if len(u) > 2048:
        raise ValueError("URL too long.")
    try:
        parts = urlparse(u)
    except Exception:
        raise ValueError("Malformed URL.")
    if parts.scheme not in ("https", "http"):
        raise ValueError("Only http(s) URLs are allowed.")
    if parts.scheme == "http" and not allow_http:
        raise ValueError("Only https URLs are allowed here.")
    if not parts.hostname:
        raise ValueError("URL must include a hostname.")
    if "@" in (parts.netloc or ""):
        raise ValueError("Userinfo in URL is not allowed.")  # blocks user@host bypass
    if is_private_host(parts.hostname):
        raise ValueError("Target host is not allowed (private/loopback/link-local).")
    # Resolve hostname -> IP and re-check (TOCTOU best-effort, fail closed).
    import socket
    try:
        for _fam, _typ, _proto, _canon, sockaddr in socket.getaddrinfo(parts.hostname, None):
            ip = sockaddr[0]
            try:
                o = ipaddress.ip_address(ip)
            except ValueError:
                raise ValueError("Could not resolve target host safely.")
            if o.is_private or o.is_loopback or o.is_link_local or o.is_reserved \
                    or o.is_multicast or o.is_unspecified:
                raise ValueError("Target resolves to a private address.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("Could not resolve target host; refusing fetch.")
    return u


def validate_webhook_url(url: str | None) -> str | None:
    if not url:
        return None
    return validate_fetch_url(url, allow_http=False)
