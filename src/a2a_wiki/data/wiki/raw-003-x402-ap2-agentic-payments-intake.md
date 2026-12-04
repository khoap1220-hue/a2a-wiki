---
id: RAW-003-x402-ap2-agentic-payments-intake
type: RAW
status: refined
title: "x402 HTTP 402 Micropayments & AP2 Agent Payments Protocol Primary Intake"
protocol_version: "x402 v2 / AP2 v1.0"
tags: [x402, ap2, http-402, agent-payments, mandates, usdc, sbtc, minor-units]
canonical_url: "https://khoaphan.dev/a2a-wiki/raw-003-x402-ap2-agentic-payments-intake/"
source_ids: []
target_agent: ba-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `x402` HTTP 402 Micropayments & `AP2` Agent Payments Protocol Intake

## Why Two Payment Protocols Exist in the A2A Stack

Autonomous agent commerce separates **authorization provenance (`AP2`)** from **machine-speed transport settlement (`x402`)**:

1. **`x402` (HTTP `402 Payment Required` Settlement Rail)**: Enables stateless per-request or per-task stablecoin/crypto micropayments (`USDC` via EIP-3009, Solana SPL, or Stacks `sBTC`) directly inside HTTP headers (`PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`) or A2A task metadata without account registration or OAuth sessions.
2. **`AP2` (`Agent Payments Protocol` — Verifiable Mandates)**: Solves trust, liability, and human-not-present authorization across cards, bank rails, and `x402` using cryptographically signed Verifiable Digital Credentials (`IntentMandate`, `CartMandate`, `PaymentMandate`).

## Post-Cutoff Failure Patterns Observed in Generated Payment Code

| Defect Class | Broken LLM Pattern | Production Requirement | Impact |
| --- | --- | --- | --- |
| IEEE-754 Float Amounts | `"maxAmountRequired": 0.1` or `int(amount * 1e6)` | Base-10 integer minor-unit string (`"100000"` for `0.10 USDC` at 6 decimals) parsed via `Decimal` | `0.1 + 0.2 = 0.30000000000000004` signature mismatch / cent drift |
| Unverified Payer Nonce | Accepting repeated `nonce` or missing nonce check before facilitator settlement | Atomic `payer + nonce` reservation; return HTTP `409 PAYER_NONCE_UNVERIFIED` with `PAYMENT-RESPONSE` header on conflict | Double-spend / facilitator replay rejection |
| Unbounded Human-Not-Present Spend | Agent calls payment rail directly from natural-language chat | Require user-signed `AP2 IntentMandate` (`max_amount_minor`, `currency`, `expires_at`, `merchant_allowlist`) | Unauthorized spend / chargeback dispute |
| Webhook Duplicate Credit | Crediting balance on retried HTTP `POST` webhook | Check `is_payment_processed(idempotency_key)` inside `BEGIN IMMEDIATE` transaction; return `200 OK` `{duplicate: true}` | Double-crediting account ledger |

## Related Specifications

- [SPEC-008: x402 HTTP 402 Micropayments](spec-008-x402-http-402-micropayments.md)
- [SPEC-009: AP2 Agent Payments Protocol Mandates](spec-009-ap2-agent-payments-protocol-mandates.md)
