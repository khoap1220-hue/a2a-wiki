---
id: RAW-001-a2a-v03-to-v101-breaking-changes
type: RAW
status: refined
title: "A2A v0.3 to v1.0.1 Upstream Breaking Wire Changelog & Field Capture"
protocol_version: "A2A v1.0.1"
tags: [a2a, v1.0.1, v0.3, changelog, breaking-changes, protojson, agent-card]
canonical_url: "https://khoaphan.dev/a2a-wiki/raw-001-a2a-v03-to-v101-breaking-changes/"
source_ids: []
target_agent: ba-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# A2A `v0.3` to `v1.0.1` Upstream Breaking Wire Changelog

## Context & LLM Training-Cutoff Problem

Most frontier and open-weights LLMs trained prior to late 2026 default to **A2A `v0.2` / `v0.3` draft schemas** (`/.well-known/agent.json`, slash-delimited JSON-RPC method names like `message/send`, and discriminated `{"type": "text"}` part objects). Under **Linux Foundation / Google Agent2Agent (`A2A`) `v1.0.0` and `v1.0.1`**, the canonical definition moved to `proto/a2a.proto` with strict **Proto3 JSON (`ProtoJSON`)** serialization. Payloads generated from pre-`v1.0` memory fail immediately against compliant Go, Python, Java, and Rust A2A gateways.

## Captured Wire-Level Diffs (`v0.3` -> `v1.0.1`)

| Surface | Legacy A2A `v0.3` | Normative A2A `v1.0.1` | Failure Mode When Hallucinated |
| --- | --- | --- | --- |
| Discovery Endpoint | `GET /.well-known/agent.json` | `GET /.well-known/agent-card.json` | `HTTP 404 Not Found` on strict v1.0.1 servers |
| Transport Declaration | Top-level `"url"` + `"preferredTransport"` | `"supportedInterfaces": [{"url": "...", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}]` | `S4-REJECT-005` unknown root field rejection |
| JSON-RPC Send Method | `"method": "message/send"` or `"tasks/send"` | `"method": "SendMessage"` | JSON-RPC `-32601 Method not found` |
| JSON-RPC Stream Method | `"method": "message/stream"` or `"tasks/sendSubscribe"` | `"method": "SendStreamingMessage"` | JSON-RPC `-32601 Method not found` |
| Task Lifecycle Methods | `tasks/get`, `tasks/cancel`, `tasks/resubscribe` | `GetTask`, `ListTasks`, `CancelTask`, `SubscribeToTask` | JSON-RPC `-32601 Method not found` |
| Role Enum | `"role": "user"` / `"role": "agent"` | `"role": "ROLE_USER"` / `"role": "ROLE_AGENT"` | ProtoJSON enum parse error |
| TaskState Enum | `"state": "working"` / `"completed"` / `"input-required"` | `"state": "TASK_STATE_WORKING"` / `"TASK_STATE_COMPLETED"` / `"TASK_STATE_INPUT_REQUIRED"` | ProtoJSON enum parse error |
| Message `Part` Union | `{"kind": "text", "text": "hi"}` or `{"type": "text", ...}` | Flattened oneof: `{"text": "hi"}`, `{"raw": "..."}`, `{"url": "..."}`, `{"data": {...}}` | `S4-REJECT-005` unknown field `kind` / `type` |
| Card Integrity | Unsigned JSON | `signatures[]` (`alg: "EdDSA"`, RFC 8785 JCS) + `/.well-known/jwks.json` | Unverified identity / registry downgrade |

## Key Invariants Captured for Downstream Specs

1. **ProtoJSON Strictness (`ignore_unknown_fields=False`)**: Production A2A `v1.0.1` gateways unmarshal `AgentCard` and `SendMessageRequest` directly into generated Protobuf messages. Any non-proto metadata (`homepage`, `license`, `repository`, `author`) at root causes `ParseError` (`S4-REJECT-005`).
2. **Dual-Serving Transition**: During ecosystem migration, production servers serve strict `v1.0.1` at `/.well-known/agent-card.json` and an optional read-only `v0.3` compatibility projection at `/.well-known/agent.json`.
3. **Transport Binding Values**: Canonical `protocolBinding` identifiers in `supportedInterfaces[]` are `"JSONRPC"`, `"HTTP+JSON"`, and `"GRPC"`.

## Related Specifications

- [SPEC-001: A2A v1.0.1 AgentCard Schema](spec-001-a2a-v101-agent-card-schema.md)
- [SPEC-002: A2A v1.0.1 JSON-RPC Methods & Streaming](spec-002-a2a-v101-jsonrpc-methods-and-streaming.md)
- [SPEC-003: ProtoJSON Enums & Part Unions](spec-003-a2a-protojson-enums-and-part-unions.md)
- [SPEC-005: S4-REJECT-005 Strict ProtoJSON Conformance](spec-005-s4-reject-005-protojson-strict-conformance.md)
