---
id: TECH-007-ap2-x402-bound-mandate-checkout-flow
type: TECH
status: current
title: "AP2 Mandate + x402 Settlement Bound Checkout Flow Over A2A v1.0.1"
protocol_version: "AP2 v1.0 + x402 v2 + A2A v1.0.1"
tags: [ap2, x402, a2a, checkout, intent-mandate, cart-mandate, input-required]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-007-ap2-x402-bound-mandate-checkout-flow/"
source_ids: [SPEC-008-x402-http-402-micropayments, SPEC-009-ap2-agent-payments-protocol-mandates]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `AP2` + `x402` Bound Mandate Checkout Flow Over A2A `v1.0.1`

## Four-Step State Machine Over A2A `SendMessage`

When a Buyer Agent invokes a Merchant Agent over A2A `v1.0.1`:

1. **Step 1 (`SendMessage` + `IntentMandate`)**: Buyer sends `ROLE_USER` `DataPart` carrying the user-signed `AP2 IntentMandate` (`perTransactionMaxMinor: "1000000"`, `currency: "USDC"`).
2. **Step 2 (`TASK_STATE_INPUT_REQUIRED` + `CartMandate` + `x402` Challenge)**: Merchant computes line items, signs `CartMandate` (`cartHash` = SHA-256 of JCS cart items, `totalMinor: "250000"`), embeds `cartHash` inside the `x402` `extra.ap2CartHash` challenge, and pauses the A2A task in `TASK_STATE_INPUT_REQUIRED`.
3. **Step 3 (`SendMessage` Resume + `PaymentMandate` + `PAYMENT-SIGNATURE`)**: Buyer verifies `int(CartMandate.totalMinor) <= int(IntentMandate.perTransactionMaxMinor)` and merchant allowlist, attaches `PaymentMandate` + EIP-3009 / sBTC signature bound to `cartHash`, and resumes the same `taskId` / `contextId`.
4. **Step 4 (`TASK_STATE_COMPLETED` + Settlement Receipt)**: Merchant verifies nonce + facilitator settlement, transitions task to `TASK_STATE_COMPLETED`, and emits the receipt artifact.

## Mandate Budget & Digest Validator

```python
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


def verify_ap2_cart_against_intent(
    intent_mandate: dict[str, Any],
    cart_mandate: dict[str, Any],
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Deterministically validate AP2 CartMandate bounds against IntentMandate constraints."""
    now = now_utc or datetime.now(timezone.utc)
    constraints = intent_mandate.get("constraints") or {}
    expires_raw = str(constraints.get("expiresAt", ""))
    expires_dt = datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
    if now >= expires_dt:
        return {"approved": False, "reason": "INTENT_MANDATE_EXPIRED"}

    if cart_mandate.get("currency") != constraints.get("currency"):
        return {"approved": False, "reason": "CURRENCY_MISMATCH"}

    allowed = set(constraints.get("allowedMerchants") or [])
    if allowed and cart_mandate.get("merchantDid") not in allowed:
        return {"approved": False, "reason": "MERCHANT_NOT_IN_ALLOWLIST"}

    cart_total = int(str(cart_mandate["totalMinor"]))
    tx_cap = int(str(constraints["perTransactionMaxMinor"]))
    overall_cap = int(str(constraints["maxAmountMinor"]))
    if cart_total <= 0 or cart_total > tx_cap or cart_total > overall_cap:
        return {"approved": False, "reason": "AMOUNT_EXCEEDS_INTENT_MANDATE"}

    canonical_items = json.dumps(cart_mandate.get("items", []), sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected_hash = hashlib.sha256(canonical_items).hexdigest()
    if cart_mandate.get("cartHash") != expected_hash:
        return {"approved": False, "reason": "CART_HASH_TAMPERED"}

    return {"approved": True, "cart_total_minor": cart_total, "cart_hash": expected_hash}
```
