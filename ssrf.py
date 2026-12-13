"""Outbound fetch guard. The only user-influenced outbound request in the app goes through here."""
import asyncio
import ipaddress
import re
import socket
from urllib.parse import urlparse

import httpx


class UnsafeURL(ValueError):
    pass


MAX_BYTES = 500_000


def _check_ip(ip: str) -> None:
    a = ipaddress.ip_address(ip.split("%")[0])
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    # is_global is False for private, loopback, link-local (169.254.169.254 metadata), CGNAT, reserved...
    if not a.is_global or a.is_multicast:
        raise UnsafeURL("URL points to a disallowed address")


async def validate(url: str) -> None:
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password or p.port not in (None, 443):
        raise UnsafeURL("Only plain https URLs on port 443 are allowed")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise UnsafeURL("Host could not be resolved")
    for info in infos:  # every resolved address must be public
        _check_ip(info[4][0])


async def fetch_text(url: str) -> str:
    await validate(url)
    # Redirects are NOT followed (a redirect could point at an internal host); proxies from env are ignored.
    async with httpx.AsyncClient(follow_redirects=False, timeout=8, trust_env=False) as c:
        async with c.stream("GET", url, headers={"User-Agent": "ChatApp/1.0", "Accept": "text/html,text/plain"}) as r:
            if r.status_code != 200:
                raise UnsafeURL(f"URL returned status {r.status_code}")
            if not r.headers.get("content-type", "").startswith(("text/html", "text/plain")):
                raise UnsafeURL("Only HTML or plain text pages are supported")
            buf = b""
            async for chunk in r.aiter_bytes():
                buf += chunk
                if len(buf) > MAX_BYTES:
                    break
    text = buf.decode("utf-8", "ignore")
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:8000]
# Residual risk: DNS rebinding between validate() and connect. Also block private egress at the network layer
# (security group / firewall) for the API container.
