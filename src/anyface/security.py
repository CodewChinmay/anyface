from __future__ import annotations

import hmac
import ipaddress
import os
import sys
from collections.abc import Iterable
from urllib.parse import urlsplit

LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}
DEFAULT_TOKEN_ENV = "ANYFACE_TOKEN"  # noqa: S105
MIN_TOKEN_LENGTH = 16


def is_local(host: str) -> bool:
    if host.lower() in LOCAL_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def trusted_hosts(bind_host: str, allowed: Iterable[str] = ()) -> set[str] | None:
    names = {name.lower() for name in allowed}
    if names or is_local(bind_host):
        return LOCAL_NAMES | names | {bind_host.lower()}
    return None


def host_name(header_value: str) -> str:
    try:
        return urlsplit(f"//{header_value}").hostname or ""
    except ValueError:
        return ""


def is_trusted_host(header_value: str | None, allowed: set[str] | None) -> bool:
    if allowed is None:
        return True
    return host_name(header_value or "") in allowed


def is_same_origin(origin: str | None, host_header: str | None, fetch_site: str | None = None) -> bool:
    if fetch_site:
        return fetch_site in ("same-origin", "none")
    if not origin:
        return True
    return origin.partition("://")[2].lower() == (host_header or "").lower()


def is_https(origin: str | None) -> bool:
    return (origin or "").lower().startswith("https://")


def read_token(env_name: str) -> str:
    token = os.environ.get(env_name, "").strip()
    if not token:
        raise SystemExit(f"anyface: --token-env needs the {env_name} environment variable to hold a token.")
    if len(token) < MIN_TOKEN_LENGTH:
        raise SystemExit(
            f"anyface: the token in {env_name} must be at least {MIN_TOKEN_LENGTH} characters. "
            'Make one with: python -c "import secrets; print(secrets.token_urlsafe())"'
        )
    return token


def tokens_match(given: str | None, expected: str | None) -> bool:
    if given is None or not expected:
        return False
    return hmac.compare_digest(given.encode("utf-8", "replace"), expected.encode("utf-8", "replace"))


def bearer_token(header_value: str | None) -> str | None:
    scheme, _, value = (header_value or "").partition(" ")
    return value.strip() if scheme.lower() == "bearer" else None


def warn_if_public(host: str, what: str, protected: bool = False) -> None:
    if is_local(host):
        return
    if protected:
        print(f"anyface: the {what} is listening on {host} and asks for the token.", file=sys.stderr)
        return
    print(
        f"anyface: warning: the {what} is listening on {host}, so anyone who can reach this machine "
        "can run your functions. Add --token-env to require a token, or only do this on a network you trust.",
        file=sys.stderr,
    )
