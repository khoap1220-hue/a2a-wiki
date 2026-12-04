---
id: TECH-006-x402-minor-unit-and-nonce-guard
type: TECH
status: current
title: "x402 Exact Integer Minor-Unit Arithmetic & HTTP 409 Payer-Nonce Guard Recipe"
protocol_version: "x402 v2"
tags: [x402, minor-units, decimal, nonce-guard, http-409, replay-protection, recipe]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-006-x402-minor-unit-and-nonce-guard/"
source_ids: [SPEC-008-x402-http-402-micropayments]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `x402` Exact Minor-Unit Arithmetic & HTTP `409` Payer-Nonce Guard

## Production Recipe (`x402-minor-unit-guard`)

Never pass `float` values into `x402` headers or fee calculations. Use exact `Decimal` parsing with `ROUND_UNNECESSARY` validation, integer basis-point arithmetic, and an isolated payer-nonce guard returning `HTTP 409 PAYER_NONCE_UNVERIFIED`:

```python
from __future__ import annotations

import base64
import json
import threading
import time
from decimal import Decimal, InvalidOperation
from typing import Any


def parse_human_to_minor_units(human_amount: str, decimals: int = 6) -> int:
    """Convert a decimal string ('0.25') to exact integer minor units (250000) with zero float drift."""
    if isinstance(human_amount, float) or not isinstance(human_amount, str):
        raise TypeError("Pass exact decimal string (e.g. '0.25'), never IEEE-754 float.")
    try:
        dec = Decimal(human_amount.strip())
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal amount: {human_amount!r}") from exc
    if dec <= 0:
        raise ValueError("x402 amount must be strictly positive")
    scale = Decimal(10) ** decimals
    scaled = dec * scale
    if scaled != scaled.to_integral_exact():
        raise ValueError(f"Amount {human_amount!r} exceeds {decimals} atomic decimals")
    return int(scaled)


def compute_net_settlement_minor(gross_minor: int, fee_bps: int, slippage_bps: int = 0) -> int:
    """Exact integer basis-point deduction (0 <= fee_bps <= 10000, slippage_bps >= 0)."""
    if not isinstance(gross_minor, int) or gross_minor <= 0:
        raise ValueError("gross_minor must be a positive int")
    if fee_bps < 0 or fee_bps > 10_000 or slippage_bps < 0 or slippage_bps > 10_000:
        raise ValueError("Invalid basis points")
    after_fee = (gross_minor * (10_000 - fee_bps)) // 10_000
    return (after_fee * (10_000 - slippage_bps)) // 10_000


class PayerNonceGuard:
    """Thread-safe atomic guard blocking duplicate or unchallenged x402 payer nonces."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._consumed: dict[tuple[str, str, str], int] = {}

    def verify_and_reserve(
        self,
        *,
        network: str,
        payer: str,
        nonce: str,
        expected_nonce: str | None = None,
        now_unix: int | None = None,
    ) -> dict[str, Any]:
        now = int(time.time()) if now_unix is None else now_unix
        if not nonce or (expected_nonce is not None and nonce != expected_nonce):
            return self._conflict_response(expected_nonce or "challenge-nonce-required")

        key = (network.lower(), payer.lower(), nonce)
        with self._lock:
            if key in self._consumed:
                return self._conflict_response(expected_nonce or f"fresh-nonce-after-{now}")
            self._consumed[key] = now
        return {"http_status": 200, "verified": True, "key": key}

    @staticmethod
    def _conflict_response(must_use_nonce: str) -> dict[str, Any]:
        body = {
            "error": "PAYER_NONCE_UNVERIFIED",
            "mustUseNonce": must_use_nonce,
            "retryable": True,
        }
        header_val = base64.b64encode(json.dumps(body, separators=(",", ":")).encode("utf-8")).decode("ascii")
        return {
            "http_status": 409,
            "verified": False,
            "headers": {"PAYMENT-RESPONSE": header_val},
            "body": body,
        }
```
