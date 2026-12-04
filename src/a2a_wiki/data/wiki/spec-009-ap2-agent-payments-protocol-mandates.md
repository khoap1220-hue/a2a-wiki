---
id: SPEC-009-ap2-agent-payments-protocol-mandates
type: SPEC
status: approved
title: "AP2 (Agent Payments Protocol) IntentMandate, CartMandate & PaymentMandate Spec"
protocol_version: "AP2 v1.0"
tags: [ap2, agent-payments, intent-mandate, cart-mandate, payment-mandate, vdc, a2a]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-009-ap2-agent-payments-protocol-mandates/"
source_ids: [RAW-003-x402-ap2-agentic-payments-intake]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# AP2 (`Agent Payments Protocol`) Verifiable Mandates Specification

## Core Problem Solved by AP2

Traditional checkout assumes a human clicks "Pay" in a trusted browser session. When an AI agent transacts autonomously (`human-not-present`) or prepares a basket (`human-present`), merchants, issuers, and payment rails need deterministic cryptographic proof of **user intent**, **merchant cart integrity**, and **agent involvement**.

AP2 solves this via three chained **Verifiable Digital Credentials (`VDCs`)** carried over A2A `DataPart` payloads (`capabilities.extensions` URI `https://github.com/google-agentic-commerce/ap2/v1`):

| Mandate VDC | Signer | When Issued | Cryptographic Guarantee |
| --- | --- | --- | --- |
| `IntentMandate` | User (Device Passkey / Hardware Key) | Before autonomous search or delegated task | Bounds `maxAmountMinor`, `currency`, `allowedMerchants`, `skuCategories`, and `expiresAt` |
| `CartMandate` | Merchant + User (or Agent under `IntentMandate`) | Once exact items, tax, and shipping are quoted | Locks exact line items, minor-unit total, `cartHash` (RFC 8785 JCS SHA-256), and fulfillment terms |
| `PaymentMandate` | Payment Credential Provider / Agent | Submitted to issuer, PSP, or `x402` facilitator | Signals AI-agent presence (`modality: "human_present" | "human_not_present"`) + binds `cartHash` |

## Canonical `IntentMandate` Payload (`human_not_present`)

```json
{
  "ap2Version": "1.0",
  "mandateType": "IntentMandate",
  "mandateId": "intent-019392b0-4400-7000-9a11-000000000099",
  "modality": "human_not_present",
  "payerDid": "did:web:khoaphan.dev",
  "agentId": "https://api.example.com/.well-known/agent-card.json",
  "constraints": {
    "currency": "USDC",
    "decimals": 6,
    "maxAmountMinor": "5000000",
    "perTransactionMaxMinor": "1000000",
    "allowedMerchants": ["did:web:audit-provider.example.com"],
    "expiresAt": "2026-12-05T00:00:00Z"
  },
  "proof": {
    "alg": "EdDSA",
    "kid": "did:web:khoaphan.dev#passkey-01",
    "jws": "eyJhbGciOiJFZERTQSJ9..base64url_signature"
  }
}
```

## Binding AP2 to `x402` Over A2A `v1.0.1`

AP2 and `x402` are **complementary, not competing**:
- **AP2** proves *who authorized the agent to spend up to X on item Y*.
- **`x402`** settles the exact minor-unit transfer over HTTP/A2A once `CartMandate.totalMinor <= IntentMandate.constraints.perTransactionMaxMinor` is verified!
- See [TECH-007: AP2 + x402 Bound Mandate Checkout Flow](tech-007-ap2-x402-bound-mandate-checkout-flow.md).
