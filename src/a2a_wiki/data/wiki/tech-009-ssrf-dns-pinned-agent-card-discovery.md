---
id: TECH-009-ssrf-dns-pinned-agent-card-discovery
type: TECH
status: current
title: "SSRF-Guarded & DNS-Pinned HTTPS Discovery for Untrusted AgentCards"
protocol_version: "A2A v1.0.1 Security"
tags: [ssrf, dns-rebinding, agent-card, security, ipaddress, tls, python]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-009-ssrf-dns-pinned-agent-card-discovery/"
source_ids: [SPEC-001-a2a-v101-agent-card-schema, SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# SSRF-Guarded & DNS-Pinned HTTPS Discovery for Untrusted `AgentCard` URLs

## Threat Model: Why `urllib.request.urlopen(url)` Is Vulnerable

When an A2A registry, gateway, or MCP inspector fetches a user-supplied `https://<host>/.well-known/agent-card.json`:
1. **Direct Internal Probing**: Attackers submit `https://169.254.169.254/` (AWS/GCP IMDS), `https://100.100.100.200/`, `https://[::ffff:127.0.0.1]/`, or `https://10.0.0.5:8080/`.
2. **DNS Rebinding**: `socket.getaddrinfo()` resolves to a public IP during pre-validation, then flips (`TTL=0`) to `127.0.0.1` when `urlopen()` performs a second DNS lookup.
3. **HTTP Redirect Escape**: `302 Found -> http://127.0.0.1:6379/` bypasses initial URL validation if redirects follow unchecked.

## Deterministic IP Validator (`ipaddress` Stdlib)

```python
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def is_public_routable_ip(raw_ip: str) -> bool:
    """Return True strictly for globally routable unicast IPs (blocking IPv4-mapped IPv6 & CGNAT)."""
    addr = ipaddress.ip_address(raw_ip)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
        or (isinstance(addr, ipaddress.IPv4Address) and addr in _CGNAT_NET)
    ):
        return False
    return addr.is_global


def resolve_and_validate_https_target(url: str) -> tuple[str, int, list[str]]:
    """Validate HTTPS scheme and ensure EVERY resolved DNS A/AAAA record is globally routable."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("A2A discovery strictly requires an https:// hostname")
    port = parsed.port or 443
    infos = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    if not infos:
        raise ValueError(f"DNS resolution returned empty set for {parsed.hostname}")

    verified_ips: list[str] = []
    for info in infos:
        ip_str = str(info[4][0])
        if not is_public_routable_ip(ip_str):
            raise PermissionError(f"SSRF guard blocked non-global IP {ip_str} for {parsed.hostname}")
        if ip_str not in verified_ips:
            verified_ips.append(ip_str)
    return parsed.hostname, port, verified_ips
```

## Socket Pinning & Redirect Rules

- Connect TCP directly to `verified_ips[0]` while passing `server_hostname=parsed.hostname` into `ssl.SSLContext.wrap_socket()` so SNI and X.509 certificate hostname verification stay intact while DNS rebinding is impossible.
- Disable automatic HTTP redirect following, or re-run `resolve_and_validate_https_target()` on every `3xx` `Location` target (capped at `<= 2` HTTPS-only hops) and cap response body reads at `256 KiB`.
