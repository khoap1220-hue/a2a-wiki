---
id: SPEC-005-s4-reject-005-protojson-strict-conformance
type: SPEC
status: approved
title: "S4-REJECT-005 Strict ProtoJSON Unmarshalling & Unknown-Field Rejection Spec"
protocol_version: "A2A v1.0.1"
tags: [s4-reject-005, protojson, agent-card, conformance, strict-parsing, jcs]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-005-s4-reject-005-protojson-strict-conformance/"
source_ids: [RAW-001-a2a-v03-to-v101-breaking-changes, RAW-004-mcp-a2a-security-advisories-2025-2026]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `S4-REJECT-005` Strict ProtoJSON Unmarshalling Specification

## Root Cause of `S4-REJECT-005`

In A2A `v1.0.1` security and conformance test suites, gate **`S4-REJECT-005`** tests two coupled invariants:

1. **Strict Proto3 JSON Parsing (`DiscardUnknown: false` / `ignore_unknown_fields=False`)**: Compliant SDKs (`google.golang.org/protobuf/encoding/protojson`, Python `google.protobuf.json_format.Parse`) reject any JSON property not defined on `a2a.v1.AgentCard`, `a2a.v1.SendMessageRequest`, or `a2a.v1.Part`.
2. **Cross-SDK Signature Stripping**: If an author puts custom root keys (`homepage`, `license`, `repository`, `author`) into `agent-card.json` and signs the raw JSON, a permissive intermediate proxy that parses into `pb.AgentCard` and re-serializes drops those unknown fields—**invalidating the Ed25519 JWS signature downstream!**

## Forbidden vs Allowed `AgentCard` Root Keys

| Frequently Hallucinated Key | Status in `a2a.v1.AgentCard` | Compliant `v1.0.1` Replacement |
| --- | --- | --- |
| `"homepage"` | **FORBIDDEN (`S4-REJECT-005`)** | `"documentationUrl"` or `"provider": {"url": "..."}` |
| `"license"` | **FORBIDDEN (`S4-REJECT-005`)** | Put inside `capabilities.extensions[]` if needed |
| `"repository"` | **FORBIDDEN (`S4-REJECT-005`)** | `"documentationUrl"` |
| `"author"` | **FORBIDDEN (`S4-REJECT-005`)** | `"provider": {"organization": "...", "url": "..."}` |
| `"url"` (at root) | **FORBIDDEN (`S4-REJECT-005`)** | `"supportedInterfaces": [{"url": "...", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}]` |
| `"protocolVersion"` (at root) | **FORBIDDEN (`S4-REJECT-005`)** | Inside each `supportedInterfaces[]` object |
| `"preferredTransport"` | **FORBIDDEN (`S4-REJECT-005`)** | Order `supportedInterfaces[]` with preferred binding first (`index 0`) |

## Allowed `a2a.v1.AgentCard` Root Whitelist

Only these 13 camelCase keys belong at the root of a strict `v1.0.1` `agent-card.json`:

```json
[
  "name",
  "description",
  "supportedInterfaces",
  "provider",
  "version",
  "documentationUrl",
  "capabilities",
  "securitySchemes",
  "securityRequirements",
  "defaultInputModes",
  "defaultOutputModes",
  "skills",
  "signatures",
  "iconUrl"
]
```

*(Note: `iconUrl` makes 14 total fields defined in `a2a.proto` `message AgentCard`.)*

## Where Custom Metadata Safely Lives

Need to attach `x402` pricing or `AP2` mandate support? Declare an `AgentExtension` inside `capabilities.extensions[]`:

```json
{
  "capabilities": {
    "streaming": true,
    "extensions": [
      {
        "uri": "https://github.com/google-agentic-commerce/ap2/v1",
        "description": "Supports AP2 CartMandate and x402 USDC settlement.",
        "required": false,
        "params": {
          "supportedNetworks": ["eip155:8453"],
          "currency": "USDC"
        }
      }
    ]
  }
}
```

Because `AgentExtension.params` is typed as `google.protobuf.Struct`, arbitrary JSON inside `params` survives strict ProtoJSON unmarshalling and JCS re-serialization intact!
