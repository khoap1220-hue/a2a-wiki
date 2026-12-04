---
id: SPEC-008-x402-http-402-micropayments
type: SPEC
status: approved
title: "x402 v2 HTTP 402 Micropayment Headers, Integer Minor Units & Nonce Replay Spec"
protocol_version: "x402 v2"
tags: [x402, http-402, micropayments, minor-units, usdc, sbtc, nonce, replay-protection]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-008-x402-http-402-micropayments/"
source_ids: [RAW-003-x402-ap2-agentic-payments-intake, RAW-004-mcp-a2a-security-advisories-2025-2026]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `x402` v2 HTTP `402 Payment Required` Micropayments Specification

## Wire Flow (`402 Challenge -> Signed Retry -> Settlement Receipt`)

1. **Client / Calling Agent** sends HTTP request (or A2A `SendMessage`) to a paywalled skill endpoint without payment proof.
2. **Resource Server** responds with `HTTP 402 Payment Required` and Base64-encoded JSON header `PAYMENT-REQUIRED` (legacy v1 alias: `X-PAYMENT-REQUIRED`).
3. **Calling Agent** validates budget against its `AP2 IntentMandate`, constructs a signed authorization payload (EIP-3009 `transferWithAuthorization`, Solana SPL transfer, or Stacks `sBTC` payload), and retries with header `PAYMENT-SIGNATURE` (legacy v1 alias: `X-PAYMENT`).
4. **Resource Server / Facilitator** atomically checks `(network, payer, nonce)` replay state, settles on-chain or via facilitator, and returns `HTTP 200 OK` with `PAYMENT-RESPONSE` receipt header.

## Normative `PaymentRequired` Payload (`x402Version: 2`)

```json
{
  "x402Version": 2,
  "resource": {
    "url": "https://api.example.com/a2a/v1",
    "description": "Deep security audit skill invocation",
    "mimeType": "application/json"
  },
  "accepts": [
    {
      "scheme": "exact",
      "network": "eip155:8453",
      "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
      "amount": "250000",
      "payTo": "0x1111111111111111111111111111111111111111",
      "maxTimeoutSeconds": 60,
      "extra": {
        "name": "USD Coin",
        "version": "2",
        "decimals": 6
      }
    }
  ]
}
```

> **Compatibility Note:** `x402` v1 used `"maxAmountRequired": "250000"` and chain names like `"base"`; `x402` v2 standardizes CAIP-2 `"network": "eip155:8453"` and `"amount": "250000"`. In **both** versions, amounts MUST be **base-10 integer strings in atomic minor units** (`1 USDC = "1000000"`, `1 sBTC = "100000000"`).

## Mandatory Arithmetic & Replay Invariants

1. **Zero IEEE-754 Floats**: Never encode `"amount": 0.25` or compute fees via `int(amount * 0.975)`. Always use integer basis points:
   ```python
   net_minor = (amount_minor * (10_000 - fee_bps)) // 10_000
   ```
2. **Payer Nonce Guard (`HTTP 409 PAYER_NONCE_UNVERIFIED`)**: Before forwarding a signed payment to a settlement facilitator or executing an expensive A2A task, verify `(network, payer_address, nonce)` in an atomic store. If the nonce is already in-flight or consumed, or lacks a required server-issued challenge nonce, return `HTTP 409 Conflict` with error code `"PAYER_NONCE_UNVERIFIED"`, `"mustUseNonce"` hint in body, and structured `PAYMENT-RESPONSE` header.
3. **Time Bounds**: Enforce `validAfter <= now_unix < validBefore` with `maxTimeoutSeconds <= 300` to limit mempool withholding.
