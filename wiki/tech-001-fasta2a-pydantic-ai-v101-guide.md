---
id: TECH-001-fasta2a-pydantic-ai-v101-guide
type: TECH
status: current
title: "FastA2A & Pydantic-AI ASGI Implementation Guide for Strict A2A v1.0.1"
protocol_version: "FastA2A / A2A v1.0.1"
tags: [fasta2a, pydantic-ai, python, asgi, starlette, task-worker, v1.0.1]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-001-fasta2a-pydantic-ai-v101-guide/"
source_ids: [SPEC-001-a2a-v101-agent-card-schema, SPEC-002-a2a-v101-jsonrpc-methods-and-streaming, SPEC-003-a2a-protojson-enums-and-part-unions]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `FastA2A` & `Pydantic-AI` ASGI Implementation Guide (`A2A v1.0.1`)

## Architecture Overview

`FastA2A` (from the Pydantic team) exposes any Python async agent or Pydantic-AI `Agent` over Starlette/ASGI using three decoupled components:
1. **`Storage`**: Persists `Task` state transitions (`TASK_STATE_SUBMITTED` -> `TASK_STATE_WORKING` -> `TASK_STATE_COMPLETED`) and `contextId` conversation history.
2. **`Broker`**: Queues task execution runs between HTTP request handlers and background `Worker` coroutines.
3. **Strict `v1.0.1` Middleware**: Serves `/.well-known/agent-card.json` with `supportedInterfaces[]` and normalizes legacy `v0.3` callers if dual-stack support is enabled.

## Reference ASGI Server Pattern (`v1.0.1` Compliant)

```python
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any


def build_v101_agent_card(base_url: str) -> dict[str, Any]:
    """Return an S4-REJECT-005 compliant A2A v1.0.1 AgentCard."""
    return {
        "name": "FastA2A Code Audit Worker",
        "description": "Asynchronous Python A2A v1.0.1 code analysis worker.",
        "version": "1.0.1",
        "documentationUrl": "https://khoaphan.dev/a2a-wiki/",
        "supportedInterfaces": [
            {
                "url": f"{base_url.rstrip('/')}/a2a/v1",
                "protocolBinding": "JSONRPC",
                "protocolVersion": "1.0",
            }
        ],
        "capabilities": {
            "streaming": True,
            "pushNotifications": False,
            "stateTransitionHistory": True,
        },
        "defaultInputModes": ["application/json", "text/plain"],
        "defaultOutputModes": ["application/json", "text/markdown"],
        "skills": [
            {
                "id": "audit-python-patch",
                "name": "Audit Python Patch",
                "description": "Inspect a unified diff for deterministic AST and protocol invariants.",
                "tags": ["python", "ast", "a2a"],
            }
        ],
    }


def handle_a2a_v101_rpc(request_body: dict[str, Any]) -> dict[str, Any]:
    """Minimal zero-dependency A2A v1.0.1 SendMessage handler."""
    rpc_id = request_body.get("id")
    method = request_body.get("method")
    if method != "SendMessage":
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "error": {"code": -32601, "message": f"Unsupported v1.0.1 method: {method}"},
        }

    params = request_body.get("params") or {}
    msg = params.get("message") or {}
    if msg.get("role") != "ROLE_USER":
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "error": {"code": -32602, "message": "Expected ProtoJSON role=='ROLE_USER'"},
        }

    texts = [p["text"] for p in msg.get("parts", []) if isinstance(p, dict) and "text" in p]
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    task_id = f"task-{uuid.uuid4()}"
    context_id = msg.get("contextId") or f"ctx-{uuid.uuid4()}"

    return {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "result": {
            "task": {
                "id": task_id,
                "contextId": context_id,
                "status": {
                    "state": "TASK_STATE_COMPLETED",
                    "timestamp": now_iso,
                },
                "artifacts": [
                    {
                        "artifactId": f"art-{uuid.uuid4()}",
                        "name": "audit-summary",
                        "parts": [
                            {"text": f"Processed {len(texts)} user part(s) under A2A v1.0.1."}
                        ],
                    }
                ],
            }
        },
    }
```

## Migration Gotcha When Upgrading `fasta2a` `0.2.x` -> `1.0+`

Older `fasta2a` releases mounted `/.well-known/agent.json` and expected `"method": "message/send"` with `"kind": "text"` parts. Always add a regression test asserting `GET /.well-known/agent-card.json` returns `200 OK` with `"supportedInterfaces"` and zero forbidden root keys (`homepage`, `license`).
