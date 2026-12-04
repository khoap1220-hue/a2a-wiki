---
id: TECH-008-sqlite-wal-idempotent-webhook-and-task-store
type: TECH
status: current
title: "SQLite WAL Crash-Safe Idempotent Webhook & A2A Task Deduplication Recipe"
protocol_version: "A2A v1.0.1 + x402 v2"
tags: [sqlite, wal, idempotency, webhook, push-notifications, transactions, recipe]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-008-sqlite-wal-idempotent-webhook-and-task-store/"
source_ids: [SPEC-002-a2a-v101-jsonrpc-methods-and-streaming, SPEC-008-x402-http-402-micropayments]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# SQLite `WAL` Idempotent Webhook & A2A Task Store Recipe

## Preventing Double-Credits & Duplicate Push Callbacks

Network retries on A2A push notifications (`CreateTaskPushNotificationConfig`) and payment webhooks (`Stripe`, `x402` facilitators, bank transfer listeners) deliver identical `idempotency_key` / `reference_code` events multiple times concurrently.

Checking `SELECT 1 FROM events WHERE key = ?` outside an immediate write lock creates a **TOCTOU race condition**. Use `SQLite WAL` + `BEGIN IMMEDIATE` + `UNIQUE` constraint (`sqlite-wal-idempotent-webhook`):

```python
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class IdempotentWebhookLedger:
    """Zero-dependency crash-safe SQLite WAL idempotency ledger."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_webhooks (
                    idempotency_key TEXT PRIMARY KEY,
                    source_topic TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL DEFAULT 0,
                    processed_at_unix INTEGER NOT NULL
                ) STRICT
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def process_once(
        self,
        *,
        idempotency_key: str,
        source_topic: str,
        payload: dict[str, Any],
        amount_minor: int = 0,
    ) -> dict[str, Any]:
        """Atomically record webhook; duplicates return HTTP 200 {success: True, duplicate: True}."""
        if not idempotency_key.strip():
            raise ValueError("idempotency_key must be non-empty")
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        now_ts = int(time.time())

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT payload_sha256, processed_at_unix FROM processed_webhooks WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if row is not None:
                conn.execute("COMMIT;")
                if row["payload_sha256"] != digest:
                    return {"http_status": 409, "success": False, "error": "IDEMPOTENCY_PAYLOAD_MISMATCH"}
                return {"http_status": 200, "success": True, "duplicate": True}

            conn.execute(
                """
                INSERT INTO processed_webhooks (idempotency_key, source_topic, payload_sha256, amount_minor, processed_at_unix)
                VALUES (?, ?, ?, ?, ?)
                """,
                (idempotency_key, source_topic, digest, int(amount_minor), now_ts),
            )
            conn.execute("COMMIT;")
            return {"http_status": 200, "success": True, "duplicate": False}
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()
```
