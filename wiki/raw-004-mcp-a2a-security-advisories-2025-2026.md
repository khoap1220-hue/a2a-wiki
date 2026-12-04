---
id: RAW-004-mcp-a2a-security-advisories-2025-2026
type: RAW
status: refined
title: "MCP & A2A Ecosystem Security Advisories, CVEs & Threat Intake (2025-2026)"
protocol_version: "A2A v1.0.1 + MCP 2026"
tags: [security, cve, ssrf, tool-poisoning, jws, rfc8785, lockfile-sca]
canonical_url: "https://khoaphan.dev/a2a-wiki/raw-004-mcp-a2a-security-advisories-2025-2026/"
source_ids: []
target_agent: ba-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# MCP & A2A Security Advisories, CVEs & Threat Intake (`2025–2026`)

## Primary Vulnerability Classes Across MCP & A2A Deployments

Real-world advisories from 2025–2026 exposed critical trust-boundary flaws when connecting LLMs to external MCP servers and remote A2A agents:

| Advisory / Class | Affected Component / Pattern | Root Cause | Required Mitigation |
| --- | --- | --- | --- |
| `CVE-2025-6514` (CVSS 9.6) | `mcp-remote` (`0.0.5` – `0.1.15`) | Untrusted `authorization_endpoint` passed to OS command launcher | Upgrade `mcp-remote >= 0.1.16`; strict `https://` URL validation, never invoke shell |
| `CVE-2025-49596` (CVSS 9.4) | `@modelcontextprotocol/inspector` (`< 0.14.1`) | Unauthenticated localhost proxy + DNS rebinding -> stdio RCE | Bind localhost with mandatory session token & `Origin` verification (`>= 0.14.1`) |
| `CVE-2025-53109` / `CVE-2025-53110` | Reference Filesystem MCP Server | Prefix path check bypassed via symlinks & sibling directory names | `Path.resolve()` + `os.path.commonpath()` realpath containment check |
| Tool Poisoning & Rug-Pull Drift | Dynamic remote MCP `tools/list` | Hidden prompt-injection directives inside `description` / schema defaults mutated after approval | SHA-256 pin `tools/list` schemas & strip invisible Unicode control characters |
| AgentCard SSRF & DNS Rebinding | A2A `/.well-known/agent-card.json` discovery | Fetching user-supplied agent URLs without IP pinning | Resolve DNS once, block loopback/RFC1918/link-local/`169.254.169.254`/CGNAT `100.64.0.0/10`, pin socket IP |
| JWS `alg: "none"` / Key Confusion | A2A `AgentCard.signatures[]` | Accepting unsigned or HS256-forged JWS headers | Enforce `alg == "EdDSA"`, `crv == "Ed25519"`, RFC 8785 JCS canonicalization |

## Architectural Takeaway

MCP tools execute **inside or adjacent to the host context** (requiring read-only annotations, path sandboxing, and schema hash pinning), whereas A2A agents are **opaque remote principals** (requiring DNS-pinned HTTPS, Ed25519 JWS identity verification, and explicit `AP2` / `x402` spend bounds).

## Related Specifications

- [SPEC-004: RFC 8785 JCS & Ed25519 AgentCard JWS](spec-004-rfc8785-jcs-and-ed25519-agent-card-jws.md)
- [SPEC-005: S4-REJECT-005 Strict ProtoJSON Conformance](spec-005-s4-reject-005-protojson-strict-conformance.md)
- [SPEC-008: x402 HTTP 402 Micropayments](spec-008-x402-http-402-micropayments.md)
- [SPEC-010: MCP 2026 vs A2A v1.0.1 Security & CVE Matrix](spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix.md)
