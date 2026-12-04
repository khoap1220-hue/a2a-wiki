---
id: SPEC-002-a2a-v101-jsonrpc-methods-and-streaming
type: SPEC
status: approved
title: "A2A v1.0.1 JSON-RPC 2.0 PascalCase Methods & SSE Streaming Specification"
protocol_version: "A2A v1.0.1"
tags: [a2a, v1.0.1, json-rpc, sendmessage, streaming, sse, gettask, canceltask]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-002-a2a-v101-jsonrpc-methods-and-streaming/"
source_ids: [RAW-001-a2a-v03-to-v101-breaking-changes]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# A2A `v1.0.1` JSON-RPC 2.0 Methods & SSE Streaming Specification

## Method Naming Rule: Strict `PascalCase`

A2A `v1.0.1` aligns JSON-RPC method names 1:1 with `service A2AService` RPC identifiers in `a2a.proto`. **All slash-delimited `v0.3` method names (`message/send`, `tasks/get`, etc.) are removed.**

| v1.0.1 `method` (Normative) | Removed `v0.3` Alias | HTTP+JSON REST Equivalent | Purpose |
| --- | --- | --- | --- |
| `SendMessage` | `message/send`, `tasks/send` | `POST /v1/message:send` | Send a synchronous/async turn; returns `Task` or `Message` |
| `SendStreamingMessage` | `message/stream`, `tasks/sendSubscribe` | `POST /v1/message:stream` | Open SSE stream of `StreamResponse` events |
| `GetTask` | `tasks/get` | `GET /v1/tasks/{id}` | Fetch current `Task` state, artifacts, and history |
| `ListTasks` | *(new in v1.0)* | `GET /v1/tasks` | Cursor-paginated task query by `contextId` / `status` |
| `CancelTask` | `tasks/cancel` | `POST /v1/tasks/{id}:cancel` | Request cooperative cancellation of an active task |
| `SubscribeToTask` | `tasks/resubscribe` | `POST /v1/tasks/{id}:subscribe` | Re-attach SSE stream to an in-flight `Task` |
| `GetExtendedAgentCard` | `agent/authenticatedExtendedCard` | `GET /v1/card` | Retrieve authenticated tenant-scoped `AgentCard` |

## Canonical `SendMessage` Request Envelope (`v1.0.1`)

```json
{
  "jsonrpc": "2.0",
  "id": "req-019392a4-8c10-7000-8000-000000000001",
  "method": "SendMessage",
  "params": {
    "message": {
      "messageId": "msg-20261204-0001",
      "contextId": "ctx-audit-session-42",
      "role": "ROLE_USER",
      "parts": [
        {
          "text": "Audit this AgentCard for S4-REJECT-005 compliance."
        },
        {
          "data": {
            "strictMode": true,
            "targetProtocol": "1.0.1"
          },
          "mediaType": "application/json"
        }
      ]
    },
    "configuration": {
      "acceptedOutputModes": ["application/json", "text/markdown"],
      "historyLength": 10,
      "returnImmediately": false
    }
  }
}
```

## Canonical `StreamResponse` SSE Framing (`SendStreamingMessage`)

When `SendStreamingMessage` or `SubscribeToTask` is invoked, the HTTP response uses `Content-Type: text/event-stream`. Each `data:` line is a JSON-RPC 2.0 response whose `result` is a ProtoJSON `StreamResponse` oneof containing exactly one of `task`, `message`, `statusUpdate`, or `artifactUpdate`:

```json
{
  "jsonrpc": "2.0",
  "id": "req-stream-01",
  "result": {
    "statusUpdate": {
      "taskId": "task-9001",
      "contextId": "ctx-audit-session-42",
      "status": {
        "state": "TASK_STATE_WORKING",
        "timestamp": "2026-12-04T15:30:00Z"
      }
    }
  }
}
```

> **Note:** In `v1.0.1`, `final: boolean` was removed from `TaskStatusUpdateEvent`; stream termination is signaled automatically when `status.state` reaches a terminal enum (`TASK_STATE_COMPLETED`, `TASK_STATE_FAILED`, `TASK_STATE_CANCELED`, `TASK_STATE_REJECTED`).

## Standard A2A JSON-RPC Error Codes

| Code | Constant | Meaning |
| --- | --- | --- |
| `-32001` | `TaskNotFoundError` | `taskId` does not exist or caller lacks tenant visibility |
| `-32002` | `TaskNotCancelableError` | Task is already in a terminal `TASK_STATE_*` |
| `-32003` | `PushNotificationNotSupportedError` | `capabilities.pushNotifications` is `false` |
| `-32004` | `UnsupportedOperationError` | Requested feature or binding not supported |
| `-32005` | `ContentTypeNotSupportedError` | MIME type incompatible with `defaultInputModes` / `acceptedOutputModes` |
| `-32006` | `InvalidAgentResponseError` | Upstream peer returned malformed A2A payload |
| `-32007` | `ExtendedAgentCardNotConfiguredError` | Agent does not expose an authenticated extended card |
