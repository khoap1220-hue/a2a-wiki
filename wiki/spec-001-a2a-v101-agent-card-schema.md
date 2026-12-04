---
id: SPEC-001-a2a-v101-agent-card-schema
type: SPEC
status: approved
title: "A2A v1.0.1 AgentCard (/.well-known/agent-card.json) Normative Specification"
protocol_version: "A2A v1.0.1"
tags: [a2a, v1.0.1, agent-card, well-known, supported-interfaces, skills, protojson]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-001-a2a-v101-agent-card-schema/"
source_ids: [RAW-001-a2a-v03-to-v101-breaking-changes]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# A2A `v1.0.1` `AgentCard` (`/.well-known/agent-card.json`) Specification

## Well-Known Discovery URI

Compliant A2A `v1.0.1` agents MUST publish their public discovery document over HTTPS at:

```text
GET https://<domain>/.well-known/agent-card.json
Content-Type: application/json; charset=utf-8
```

> **Breaking Change vs `v0.3`:** Legacy `/.well-known/agent.json` is deprecated. Serve strict `v1.0.1` ProtoJSON at `/.well-known/agent-card.json`; if legacy clients exist, serve a separate `v0.3` projection at `/.well-known/agent.json`.

## Normative `v1.0.1` `AgentCard` JSON Structure

```json
{
  "name": "A2A Security & Settlement Verifier",
  "description": "Deterministic A2A v1.0.1 conformance, Ed25519 JWS, and x402 verification agent.",
  "version": "1.0.1",
  "documentationUrl": "https://khoaphan.dev/a2a-wiki/",
  "provider": {
    "organization": "Khoa Phan Engineering",
    "url": "https://khoaphan.dev/services/"
  },
  "supportedInterfaces": [
    {
      "url": "https://api.example.com/a2a/v1",
      "protocolBinding": "JSONRPC",
      "protocolVersion": "1.0"
    },
    {
      "url": "https://api.example.com/a2a/rest",
      "protocolBinding": "HTTP+JSON",
      "protocolVersion": "1.0"
    }
  ],
  "capabilities": {
    "streaming": true,
    "pushNotifications": false,
    "stateTransitionHistory": true
  },
  "defaultInputModes": ["application/json", "text/plain"],
  "defaultOutputModes": ["application/json", "text/markdown"],
  "skills": [
    {
      "id": "verify-agent-card",
      "name": "Verify AgentCard Conformance",
      "description": "Validate ProtoJSON S4-REJECT-005 compliance and RFC 8032 Ed25519 JWS signatures.",
      "tags": ["a2a", "ed25519", "jcs", "security"],
      "examples": ["Verify https://example.com/.well-known/agent-card.json"],
      "inputModes": ["application/json"],
      "outputModes": ["application/json"]
    }
  ],
  "signatures": [
    {
      "protected": "eyJhbGciOiJFZERTQSIsImtpZCI6ImthMi0yMDI2LTAxIiwidHlwIjoiSldTIn0",
      "signature": "base64url_nopad_64_byte_ed25519_signature"
    }
  ]
}
```

## Field-by-Field Invariants

1. **`supportedInterfaces[]` (Required, Non-Empty)**: Replaces top-level `url`, `preferredTransport`, and `additionalInterfaces` from `v0.3`. Every `AgentInterface` entry requires:
   - `url`: `https://` endpoint URL.
   - `protocolBinding`: `"JSONRPC"`, `"HTTP+JSON"`, or `"GRPC"`.
   - `protocolVersion`: `"1.0"` (or `"1.0.1"`).
2. **`documentationUrl` vs `homepage`**: Proto3 `AgentCard` defines `documentationUrl` (camelCase) and `iconUrl`. Top-level `homepage`, `license`, `repository`, or `author` DO NOT EXIST in `a2a.proto` and trigger `S4-REJECT-005` in strict unmarshallers.
3. **`skills[]` (`AgentSkill`)**: Every skill MUST define `id`, `name`, `description`, and `tags` (`string[]`). Optional `inputModes` and `outputModes` override `defaultInputModes` / `defaultOutputModes` using standard IANA MIME types.
4. **`securitySchemes` & `security`**: Follow OpenAPI 3.x / ProtoJSON `SecurityScheme` oneof (`apiKeySecurityScheme`, `httpAuthSecurityScheme`, `oauth2SecurityScheme`, `openIdConnectSecurityScheme`, `mtlsSecurityScheme`).

## Implementation Guides

- [TECH-001: FastA2A & Pydantic-AI v1.0.1 Guide](tech-001-fasta2a-pydantic-ai-v101-guide.md)
- [TECH-002: a2a-adapter LangGraph, CrewAI & MCP Bridge](tech-002-a2a-adapter-langgraph-crewai-mcp-bridge.md)
- [TECH-009: SSRF DNS-Pinned AgentCard Discovery](tech-009-ssrf-dns-pinned-agent-card-discovery.md)
