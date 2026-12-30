"""Checking addresses before trusting them."""

import re
from typing import Any, Optional


def is_secure_url(url: Optional[str]) -> bool:
    """https, or http to this computer (development and tests): nothing on the way can read or change it."""
    import ipaddress
    from urllib.parse import urlsplit
    try:
        parts = urlsplit(str(url or "").strip())
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return False
    if not host:
        return False
    if parts.scheme == "https":
        return True
    if parts.scheme != "http":
        return False
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


_DEFAULT_PORTS = {"http": 80, "https": 443}
_HOST_NAME = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$")


def check_origin(value: Any, where: str = "api.cors_origins") -> str:
    """One web origin as a browser sends it: http(s)://host[:port], nothing more.

    Returns it in the browser's spelling (lower case, no default port, no
    trailing slash), so it can be compared with the Origin header as it is.
    "*" is refused: it would let every web site call the API.
    """
    import ipaddress
    from urllib.parse import urlsplit
    text = str(value).strip()
    if text == "*":
        raise ValueError(f"{where}: \"*\" would let every web site call the API; "
                         "list the origins of the web apps instead, e.g. \"https://app.example.com\"")
    hint = f"{where}: {text!r} is not an origin; use scheme://host[:port], e.g. \"https://app.example.com\""
    try:
        parts = urlsplit(text)
        port = parts.port
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        raise ValueError(hint) from None
    if (parts.scheme.lower() not in _DEFAULT_PORTS or not host or parts.username is not None
            or parts.password is not None or parts.path not in ("", "/") or parts.query or parts.fragment
            or "?" in text or "#" in text):
        raise ValueError(hint)
    scheme = parts.scheme.lower()
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if not _HOST_NAME.match(host):
            raise ValueError(hint) from None
        name = host
    else:
        name = f"[{ip.compressed}]" if ip.version == 6 else ip.compressed
    if port is None and parts.netloc.endswith(":"):
        raise ValueError(hint)
    return f"{scheme}://{name}" + ("" if port in (None, _DEFAULT_PORTS[scheme]) else f":{port}")


# a password that is not in its usual place: ?password=... in an address, or password=... in a list of settings
_SECRET = re.compile(r"""((?:^|[?&;\s])\w*(?:password|passwd|pwd|secret|token)\w*\s*=\s*)('[^']*'|"[^"]*"|[^&;\s]*)""", re.IGNORECASE)
# scheme://user:password@host. The password runs to the last @, since it can itself have / ? # and @ in it
_USER = re.compile(r"^(\s*[a-z][a-z0-9+.-]*://[^:/?#@]*):(.*)@", re.IGNORECASE | re.DOTALL)


def without_password(url: Optional[str]) -> Optional[str]:
    """The address with its password replaced by ***, for showing it (scheme://user:***@host/...). When it is not
    certain what is the password, more is hidden rather than less."""
    if not url:
        return url
    return _SECRET.sub(r"\1***", _USER.sub(r"\1:***@", url))
