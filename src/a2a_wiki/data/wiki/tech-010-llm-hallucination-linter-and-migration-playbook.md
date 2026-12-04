---
id: TECH-010-llm-hallucination-linter-and-migration-playbook
type: TECH
status: current
title: "Post-Cutoff LLM Hallucination Linter Ruleset & v0.3-to-v1.0.1 Migration Playbook"
protocol_version: "A2A v1.0.1 + MCPB v0.3 + x402 v2"
tags: [hallucination, linter, migration, v0.3, v1.0.1, mcpb, x402, ci-gate]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-010-llm-hallucination-linter-and-migration-playbook/"
source_ids: [SPEC-002-a2a-v101-jsonrpc-methods-and-streaming, SPEC-003-a2a-protojson-enums-and-part-unions, SPEC-005-s4-reject-005-protojson-strict-conformance, SPEC-006-mcpb-v03-manifest-and-packaging, SPEC-008-x402-http-402-micropayments]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Post-Cutoff LLM Hallucination Linter Ruleset & Migration Playbook

## Deterministic Rule Catalog (`HAL-A2A-001` .. `HAL-SEC-008`)

`io.github.khoap1220-hue/a2a-wiki` ships `wiki_check_hallucination` to catch the 8 highest-frequency post-cutoff LLM code-generation bugs before a commit or PR is opened:

| Rule ID | Severity | Hallucinated Pattern | Deterministic Fix | Normative Spec |
| --- | --- | --- | --- | --- |
| `HAL-A2A-001` | `CRITICAL` | `"method": "message/send"`, `"tasks/get"`, `"tasks/cancel"`, `"tasks/sendSubscribe"` | Replace with PascalCase `SendMessage`, `GetTask`, `CancelTask`, `SendStreamingMessage` | `SPEC-002` |
| `HAL-A2A-002` | `HIGH` | `"role": "user"` / `"agent"` or lowercase `"state": "working"` / `"completed"` or `"kind": "text"` in A2A payloads | Use ProtoJSON `ROLE_USER`, `ROLE_AGENT`, `TASK_STATE_*`, and flattened `Part` (`{"text": "..."}`) | `SPEC-003` |
| `HAL-A2A-003` | `CRITICAL` | Top-level `"homepage"`, `"license"`, `"repository"`, `"author"`, or root `"url"` in `agent-card.json`, or `/.well-known/agent.json` | Move endpoint into `supportedInterfaces[]`, use `documentationUrl` / `provider`, serve `/.well-known/agent-card.json` (`S4-REJECT-005`) | `SPEC-001`, `SPEC-005` |
| `HAL-MCPB-004` | `CRITICAL` | Bare `args: ["launcher.py"]` without `${__dirname}`, or `dxt_version` / `manifest_version: "0.2"` in `.mcpb` `manifest.json` | Set `"manifest_version": "0.3"` and `"args": ["-B", "${__dirname}/<launcher>.py"]` | `SPEC-006` |
| `HAL-MCPB-005` | `HIGH` | `server.json` `"description"` `> 100` chars or missing `io.github.<owner>/` prefix | Trim `server.json` `description` to `<= 100` chars and match GitHub OIDC namespace | `SPEC-007` |
| `HAL-X402-006` | `CRITICAL` | IEEE-754 float amounts (`"amount": 0.25`, `"maxAmountRequired": 1.5`, `float(amount)`, `amount * 0.975`) in `x402` / `AP2` | Use integer minor-unit strings (`"250000"`) and integer basis-point division | `SPEC-008` |
| `HAL-JWS-007` | `CRITICAL` | `"alg": "none"` or `"alg": "HS256"` on `AgentCard.signatures[]` | Require `"alg": "EdDSA"` (`Ed25519`) over RFC 8785 JCS bytes | `SPEC-004` |
| `HAL-SEC-008` | `HIGH` | Pinning vulnerable `mcp-remote < 0.1.16` (`CVE-2025-6514`) or `@modelcontextprotocol/inspector < 0.14.1` (`CVE-2025-49596`) | Upgrade to patched versions in `package.json` / lockfiles | `SPEC-010` |

## Recommended IDE Workflow (`Claude Desktop` / `Cursor` / `Windsurf`)

1. Run slash prompt `/ground-llm-on-a2a-v1` or call `wiki_search` before drafting A2A `AgentCard`, `FastA2A`, `.mcpb`, or `x402` code.
2. Pull exact wire schemas with `wiki_get_article` and zero-dep code templates with `wiki_get_code_recipe`.
3. Pass every generated JSON payload and code block through `wiki_check_hallucination` until `finding_count == 0`.
