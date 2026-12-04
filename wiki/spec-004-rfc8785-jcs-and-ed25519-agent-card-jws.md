---
id: SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws
type: SPEC
status: approved
title: "RFC 8785 JCS Canonicalization & RFC 8032 Ed25519 AgentCard JWS Specification"
protocol_version: "RFC 8785 / RFC 8032 / A2A v1.0.1"
tags: [ed25519, rfc8785, rfc8032, jcs, jws, jwks, agent-card, cryptography]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-004-rfc8785-jcs-and-ed25519-agent-card-jws/"
source_ids: [RAW-001-a2a-v03-to-v101-breaking-changes, RAW-004-mcp-a2a-security-advisories-2025-2026]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# RFC 8785 JCS & RFC 8032 Ed25519 `AgentCard` JWS Specification

## Why `json.dumps(sort_keys=True)` Is Not Enough Alone

A2A `v1.0.1` `AgentCardSignature` signs the **RFC 8785 JSON Canonicalization Scheme (JCS)** byte representation of the `AgentCard` (with the `"signatures"` key removed prior to canonicalization). Cross-language verifiers in Go, Rust, TypeScript, and Python diverge unless all four RFC 8785 rules hold:

1. **No Whitespace**: Exact `separators=(",", ":")` with UTF-8 encoding (`ensure_ascii=False`).
2. **UTF-16 Code Unit Key Ordering**: Object keys sorted lexicographically by UTF-16 code units (`key.encode("utf-16-be")`), NOT locale collation (note: for BMP ASCII keys this matches code-point order, while astral plane characters `> U+FFFF` sort by surrogate pair order).
3. **ECMAScript Number Serialization**: `-0.0` serializes as `0`; integral floats or scientific notation follow IEEE-754 shortest round-trip rules. Avoid floats entirely in `AgentCard` documents!
4. **Payload Exclusion**: Strip `"signatures"` from a shallow copy of the `AgentCard` dictionary before computing JCS bytes.

## Deterministic Signing Input (`EdDSA` / `Ed25519`)

Given JCS-canonicalized card bytes `jcs_bytes` and protected JWS header:

```json
{"alg":"EdDSA","kid":"a2a-2026-ed25519-01","typ":"JWS"}
```

1. `protected_b64 = base64url_nopad(utf8(jcs(header)))`
2. `payload_b64 = base64url_nopad(jcs_bytes)`
3. `signing_input = ascii(f"{protected_b64}.{payload_b64}")`
4. `sig_bytes = Ed25519_Sign(private_seed_32b, signing_input)` (64 bytes per RFC 8032)
5. Embed `{"protected": protected_b64, "signature": base64url_nopad(sig_bytes)}` in `card["signatures"]`.

## Companion `/.well-known/jwks.json` Format

Public keys MUST be served over HTTPS at `/.well-known/jwks.json` using RFC 8037 OKP JWK parameters:

```json
{
  "keys": [
    {
      "kty": "OKP",
      "crv": "Ed25519",
      "alg": "EdDSA",
      "use": "sig",
      "kid": "a2a-2026-ed25519-01",
      "x": "11qYAYKxCrfVS_7TyWQHOg7hcvPapiMlrwIaaPcHURo"
    }
  ]
}
```

## Verification Hard Gates

- Reject `"alg": "none"`, `"HS256"`, or missing `"kid"` immediately.
- Enforce `len(raw_public_key) == 32` and `len(raw_signature) == 64`, plus RFC 8032 scalar range check `S < L` to prevent signature malleability.
- Reference implementation: [TECH-003: Pure-Python Ed25519 + JCS AgentCard Signer](tech-003-python-ed25519-jcs-agent-card-signer.md).
