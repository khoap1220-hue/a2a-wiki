---
id: SPEC-003-a2a-protojson-enums-and-part-unions
type: SPEC
status: approved
title: "A2A v1.0.1 ProtoJSON SCREAMING_SNAKE_CASE Enums & Flattened Part Unions"
protocol_version: "A2A v1.0.1"
tags: [a2a, v1.0.1, protojson, enums, role-user, task-state, parts]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-003-a2a-protojson-enums-and-part-unions/"
source_ids: [RAW-001-a2a-v03-to-v101-breaking-changes]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# A2A `v1.0.1` ProtoJSON Enums & Flattened `Part` Unions

## 1. Normative `Role` Enum

In `a2a.proto`, `Role` is a Protobuf enum serialized with `ROLE_` prefix:

| `v1.0.1` String (Valid) | `v0.3` Hallucination (Invalid) | Protobuf Integer |
| --- | --- | --- |
| `"ROLE_USER"` | `"user"` | `1` |
| `"ROLE_AGENT"` | `"agent"` / `"assistant"` | `2` |

Never send `"role": "user"` or `"role": "assistant"` in an A2A `v1.0.1` `Message`.

## 2. Normative `TaskState` Enum

All 9 operational `TaskState` values use `TASK_STATE_` prefix:

| `v1.0.1` Enum | Terminal? | Semantics |
| --- | --- | --- |
| `"TASK_STATE_SUBMITTED"` | No | Queued and acknowledged; execution has not begun |
| `"TASK_STATE_WORKING"` | No | Actively computing or awaiting sub-calls |
| `"TASK_STATE_INPUT_REQUIRED"` | Interrupted | Paused waiting for caller follow-up (e.g., `x402` payment signature or clarification) |
| `"TASK_STATE_AUTH_REQUIRED"` | Interrupted | Paused waiting for out-of-band OAuth2 / credential step |
| `"TASK_STATE_COMPLETED"` | **Yes** | Finished successfully; output attached in `artifacts[]` |
| `"TASK_STATE_FAILED"` | **Yes** | Execution failed unrecoverably |
| `"TASK_STATE_CANCELED"` | **Yes** | Canceled via `CancelTask` |
| `"TASK_STATE_REJECTED"` | **Yes** | Refused by policy, guardrails, or invalid mandate |

## 3. Flattened `Part` Oneof (No `"kind"` or `"type"` Discriminator!)

In A2A `v0.3`, `Part` used TypeScript-style tagged unions (`{"kind": "text", "text": "..."}` or `{"kind": "file", "file": {"bytes": "..."}}`).
In **A2A `v1.0.1`**, `Part` is a single Protobuf message with a `oneof content` (`text`, `raw`, `url`, `data`) plus shared metadata fields (`metadata`, `filename`, `mediaType`):

```json
{
  "parts": [
    {
      "text": "Plain text or Markdown instruction"
    },
    {
      "url": "https://storage.example.com/reports/audit-2026.pdf",
      "filename": "audit-2026.pdf",
      "mediaType": "application/pdf"
    },
    {
      "raw": "SGVsbG8gQTJBIFIxLjAuMSBCaW5hcnkgUGF5bG9hZA==",
      "filename": "sample.bin",
      "mediaType": "application/octet-stream"
    },
    {
      "data": {
        "invoiceId": "inv-8821",
        "amountMinor": "500000"
      },
      "mediaType": "application/json"
    }
  ]
}
```

### Critical Validation Rule

- **Exactly one** of `"text"`, `"raw"` (standard Base64 bytes), `"url"`, or `"data"` MUST be present on each `Part`.
- Including `"kind"` or `"type"` inside a `Part` object violates `a2a.proto` and triggers `S4-REJECT-005` on strict ProtoJSON servers!
