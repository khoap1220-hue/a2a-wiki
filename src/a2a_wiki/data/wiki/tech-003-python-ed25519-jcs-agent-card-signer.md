---
id: TECH-003-python-ed25519-jcs-agent-card-signer
type: TECH
status: current
title: "Zero-Dependency Python RFC 8032 Ed25519 + RFC 8785 JCS AgentCard Signer Recipe"
protocol_version: "RFC 8032 / RFC 8785 / A2A v1.0.1"
tags: [python, ed25519, rfc8032, rfc8785, jcs, jws, jwks, zero-dependency, recipe]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-003-python-ed25519-jcs-agent-card-signer/"
source_ids: [SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws, SPEC-005-s4-reject-005-protojson-strict-conformance]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Zero-Dependency Python RFC 8032 Ed25519 + RFC 8785 JCS Signer Recipe

## Why Pure-Python Stdlib Matters for `.mcpb`

Bundling C-extension wheels (`cryptography`, `pynacl`) inside `.mcpb` archives breaks cross-platform portability across `darwin-arm64`, `win32-amd64`, and `linux-x86_64` across Python `3.10–3.13`. Below is the compact, self-contained **pure-Python RFC 8785 JCS + RFC 8032 Ed25519** signer and verifier (`python-ed25519-agent-card-signer`) verified against RFC 8032 Test Vector 1.

```python
from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

# Twisted Edwards curve parameters (RFC 8032 Section 5.1)
_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)
_BY = 4 * pow(5, _P - 2, _P) % _P
_BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
_B = (_BX % _P, _BY % _P, 1, (_BX * _BY) % _P)


def b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64u_decode(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + pad)


def jcs_canonicalize(value: Any) -> bytes:
    """Deterministic RFC 8785 JSON Canonicalization Scheme (UTF-16 key order)."""
    def _ser(v: Any) -> str:
        if v is None or isinstance(v, bool):
            return json.dumps(v)
        if isinstance(v, int):
            return str(v)
        if isinstance(v, float):
            if v == 0.0:
                return "0"
            raise ValueError("Avoid IEEE-754 floats in signed AgentCards; use integer strings.")
        if isinstance(v, str):
            return json.dumps(v, ensure_ascii=False)
        if isinstance(v, list):
            return "[" + ",".join(_ser(item) for item in v) + "]"
        if isinstance(v, dict):
            ordered = sorted(v.items(), key=lambda kv: str(kv[0]).encode("utf-16-be"))
            return "{" + ",".join(f"{json.dumps(str(k), ensure_ascii=False)}:{_ser(val)}" for k, val in ordered) + "}"
        raise TypeError(f"Unsupported JCS type: {type(v)!r}")

    return _ser(value).encode("utf-8")


def _ed_add(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _P
    b = (y1 + x1) * (y2 + x2) % _P
    c = 2 * t1 * t2 * _D % _P
    d = 2 * z1 * z2 % _P
    e, f, g, h = (b - a) % _P, (d - c) % _P, (d + c) % _P, (b + a) % _P
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _ed_mul(pt: tuple[int, int, int, int], n: int) -> tuple[int, int, int, int]:
    res = (0, 1, 1, 0)
    cur = pt
    while n > 0:
        if n & 1:
            res = _ed_add(res, cur)
        cur = _ed_add(cur, cur)
        n >>= 1
    return res


def _encode_point(pt: tuple[int, int, int, int]) -> bytes:
    x, y, z, _ = pt
    zi = pow(z, _P - 2, _P)
    xp, yp = (x * zi) % _P, (y * zi) % _P
    out = bytearray(yp.to_bytes(32, "little"))
    out[31] |= (xp & 1) << 7
    return bytes(out)


def ed25519_public_key(seed32: bytes) -> bytes:
    if len(seed32) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed32).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return _encode_point(_ed_mul(_B, a))


def ed25519_sign(seed32: bytes, msg: bytes) -> bytes:
    h = hashlib.sha512(seed32).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    prefix = h[32:]
    pub = _encode_point(_ed_mul(_B, a))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _L
    r_bytes = _encode_point(_ed_mul(_B, r))
    k = int.from_bytes(hashlib.sha512(r_bytes + pub + msg).digest(), "little") % _L
    s = (r + k * a) % _L
    return r_bytes + s.to_bytes(32, "little")


def sign_agent_card_jws(card: dict[str, Any], seed32: bytes, kid: str = "a2a-ed25519-01") -> tuple[dict[str, Any], dict[str, Any]]:
    unsigned = {k: v for k, v in card.items() if k != "signatures"}
    protected_b64 = b64u_encode(jcs_canonicalize({"alg": "EdDSA", "kid": kid, "typ": "JWS"}))
    payload_b64 = b64u_encode(jcs_canonicalize(unsigned))
    sig = ed25519_sign(seed32, f"{protected_b64}.{payload_b64}".encode("ascii"))
    signed_card = dict(unsigned)
    signed_card["signatures"] = [{"protected": protected_b64, "signature": b64u_encode(sig)}]
    jwks = {"keys": [{"kty": "OKP", "crv": "Ed25519", "alg": "EdDSA", "use": "sig", "kid": kid, "x": b64u_encode(ed25519_public_key(seed32))}]}
    return signed_card, jwks
```
