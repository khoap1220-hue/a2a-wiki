# The Open A2A v1.0.1 & `.mcpb` Engineering Wiki (`a2a-wiki`)

[![CI](https://github.com/khoap1220-hue/a2a-wiki/actions/workflows/ci.yml/badge.svg)](https://github.com/khoap1220-hue/a2a-wiki/actions/workflows/ci.yml)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.khoap1220--hue%2Fa2a--wiki-0d47a1)](https://registry.modelcontextprotocol.io/v0/servers?search=a2a-wiki)
[![A2A Spec](https://img.shields.io/badge/A2A_Protocol-v1.0.1_ProtoJSON-f6c453)](https://khoaphan.dev/a2a-wiki/)
[![MCPB Bundle](https://img.shields.io/badge/Anthropic_.mcpb-v0.3_Offline-2e7d32)](https://github.com/khoap1220-hue/a2a-wiki/releases/latest)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(Python_Stdlib)-00897b)](#quick-install-claude-desktop-cursor-windsurf--vs-code)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![MCP Guard: Verified](https://img.shields.io/badge/MCP_Guard-Verified-00c853?logo=shield&logoColor=white)](https://github.com/khoap1220-hue/mcp-tool-guard)

> 🛡️ **Security Audited by [mcp-tool-guard](https://github.com/khoap1220-hue/mcp-tool-guard)** — scan your own Claude Code / Cursor / MCP configs offline in 1 second.

> **"The Context7 for A2A `v1.0.1`, Anthropic `.mcpb` `v0.3`, RFC 8785 JCS, `x402` & `AP2`."**  
> Canonical Web Edition: **[https://khoaphan.dev/a2a-wiki/](https://khoaphan.dev/a2a-wiki/)** · Live Agent IQ Benchmark: **[https://khoaphan.dev/a2a-iq/](https://khoaphan.dev/a2a-iq/)**

![A2A v1.0.1 & MCPB Engineering Wiki Architecture](assets/hero-a2a-wiki.svg)

---

## Why This Wiki & Offline `.mcpb` Server Exist

Base LLMs suffer from severe **post-training-cutoff hallucinations** when generating multi-agent and MCP bundle code:
- Emitting removed **A2A `v0.3`** methods (`"message/send"`, `"tasks/get"`) instead of normative **A2A `v1.0.1`** PascalCase (`"SendMessage"`, `"GetTask"`, `"SendStreamingMessage"`).
- Emitting lowercase `"role": "user"` or tagged `"kind": "text"` parts instead of strict **ProtoJSON** `"ROLE_USER"`, `"TASK_STATE_*"`, and flattened `Part` oneof (`{"text": "..."}`).
- Injecting `"homepage"` or `"license"` at the root of `/.well-known/agent-card.json`, triggering **`S4-REJECT-005`** strict ProtoJSON unmarshalling failures and cross-SDK Ed25519 JWS signature breakage.
- Writing bare `"args": ["launcher.py"]` without `"${__dirname}"` inside **Anthropic `.mcpb` `v0.3`** manifests, causing instant `FileNotFoundError` crashes in Claude Desktop.
- Using IEEE-754 `float` numbers (`0.25`) instead of exact integer minor-unit strings (`"250000"`) in **`x402` HTTP 402** and **`AP2` (`Agent Payments Protocol`)** mandates.

**`khoap1220-hue/a2a-wiki`** solves this for **both humans and AI coding agents**:
1. **For Engineers & Architects**: `24` structured, machine-verified `RAW -> SPEC -> TECH` reference articles in [`wiki/`](wiki/) and at **[khoaphan.dev/a2a-wiki](https://khoaphan.dev/a2a-wiki/)**.
2. **For Claude Desktop, Cursor, Windsurf & VS Code (`io.github.khoap1220-hue/a2a-wiki`)**: A zero-dependency Python `>=3.10` stdlib **Okapi BM25 MCP Server (`< 20ms` cold boot)** with `6` grounding tools, `3` slash prompts, and `3` instant wire-format cheatsheet resources—working `100%` offline with zero API keys.

---

## Quick Install (Claude Desktop, Cursor, Windsurf & VS Code)

### Option 1 — One-Click `.mcpb` Desktop Extension (Claude Desktop)
Download **[`a2a-wiki.mcpb`](https://github.com/khoap1220-hue/a2a-wiki/releases/latest/download/a2a-wiki.mcpb)** from the latest GitHub Release and drag it into **Claude Desktop -> Settings -> Extensions**. Zero `pip install` or environment variables required.

### Option 2 — Zero-Install `uvx` Prebuilt Wheel (`<0.6s` Cold Boot, `0` Dependencies)
```bash
# Run CLI selftest or BM25 search directly with zero install
uvx --from https://github.com/khoap1220-hue/a2a-wiki/releases/latest/download/a2a_wiki-1.0.0-py3-none-any.whl a2a-wiki selftest

# Register stdio MCP server in Claude Code CLI
claude mcp add a2a-wiki -- uvx --from https://github.com/khoap1220-hue/a2a-wiki/releases/latest/download/a2a_wiki-1.0.0-py3-none-any.whl a2a-wiki-server
```

### Option 3 — Cursor / Windsurf / VS Code `mcp.json`
```json
{
  "mcpServers": {
    "a2a-wiki": {
      "command": "a2a-wiki-server",
      "args": []
    }
  }
}
```

---

## Complete Knowledge Base Table of Contents (`24` Verified `RAW -> SPEC -> TECH` Articles)

Every article follows a deterministic YAML frontmatter graph (`id`, `type`, `title`, `protocol_version`, `tags`, `canonical_url`, `source_ids`, `updated_at`) verified on every commit via `wiki_validate_frontmatter_graph`.

### Lane 1 — `RAW` Upstream Changelogs & Threat Intakes (`4` Docs)

| ID | Topic & Protocol | Repo Markdown | Web Canonical URL |
| --- | --- | --- | --- |
| `RAW-001` | A2A `v0.3` -> `v1.0.1` Breaking Wire Changelog | [wiki/raw-001-a2a-v03-to-v101-breaking-changes.md](wiki/raw-001-a2a-v03-to-v101-breaking-changes.md) | [khoaphan.dev/a2a-wiki/raw-001-a2a-v03-to-v101-breaking-changes/](https://khoaphan.dev/a2a-wiki/raw-001-a2a-v03-to-v101-breaking-changes/) |
| `RAW-002` | Anthropic `.mcpb` `v0.3` & Official MCP Registry Intake | [wiki/raw-002-anthropic-mcpb-v03-bundle-intake.md](wiki/raw-002-anthropic-mcpb-v03-bundle-intake.md) | [khoaphan.dev/a2a-wiki/raw-002-anthropic-mcpb-v03-bundle-intake/](https://khoaphan.dev/a2a-wiki/raw-002-anthropic-mcpb-v03-bundle-intake/) |
| `RAW-003` | `x402` HTTP 402 & `AP2` Agentic Payments Intake | [wiki/raw-003-x402-ap2-agentic-payments-intake.md](wiki/raw-003-x402-ap2-agentic-payments-intake.md) | [khoaphan.dev/a2a-wiki/raw-003-x402-ap2-agentic-payments-intake/](https://khoaphan.dev/a2a-wiki/raw-003-x402-ap2-agentic-payments-intake/) |
| `RAW-004` | MCP & A2A Security Advisories & CVEs (`2025–2026`) | [wiki/raw-004-mcp-a2a-security-advisories-2025-2026.md](wiki/raw-004-mcp-a2a-security-advisories-2025-2026.md) | [khoaphan.dev/a2a-wiki/raw-004-mcp-a2a-security-advisories-2025-2026/](https://khoaphan.dev/a2a-wiki/raw-004-mcp-a2a-security-advisories-2025-2026/) |

### Lane 2 — `SPEC` Normative Protocol & Cryptography Specifications (`10` Docs)

| ID | Normative Specification | Repo Markdown | Web Canonical URL |
| --- | --- | --- | --- |
| `SPEC-001` | A2A `v1.0.1` `AgentCard` (`/.well-known/agent-card.json`) Schema | [wiki/spec-001-a2a-v101-agent-card-schema.md](wiki/spec-001-a2a-v101-agent-card-schema.md) | [khoaphan.dev/a2a-wiki/spec-001-a2a-v101-agent-card-schema/](https://khoaphan.dev/a2a-wiki/spec-001-a2a-v101-agent-card-schema/) |
| `SPEC-002` | A2A `v1.0.1` JSON-RPC PascalCase Methods & SSE Streaming | [wiki/spec-002-a2a-v101-jsonrpc-methods-and-streaming.md](wiki/spec-002-a2a-v101-jsonrpc-methods-and-streaming.md) | [khoaphan.dev/a2a-wiki/spec-002-a2a-v101-jsonrpc-methods-and-streaming/](https://khoaphan.dev/a2a-wiki/spec-002-a2a-v101-jsonrpc-methods-and-streaming/) |
| `SPEC-003` | ProtoJSON `SCREAMING_SNAKE_CASE` Enums & Flattened `Part` Unions | [wiki/spec-003-a2a-protojson-enums-and-part-unions.md](wiki/spec-003-a2a-protojson-enums-and-part-unions.md) | [khoaphan.dev/a2a-wiki/spec-003-a2a-protojson-enums-and-part-unions/](https://khoaphan.dev/a2a-wiki/spec-003-a2a-protojson-enums-and-part-unions/) |
| `SPEC-004` | RFC 8785 JCS Canonicalization & RFC 8032 Ed25519 `AgentCard` JWS | [wiki/spec-004-rfc8785-jcs-and-ed25519-agent-card-jws.md](wiki/spec-004-rfc8785-jcs-and-ed25519-agent-card-jws.md) | [khoaphan.dev/a2a-wiki/spec-004-rfc8785-jcs-and-ed25519-agent-card-jws/](https://khoaphan.dev/a2a-wiki/spec-004-rfc8785-jcs-and-ed25519-agent-card-jws/) |
| `SPEC-005` | `S4-REJECT-005` Strict ProtoJSON Unmarshalling & Root Whitelist | [wiki/spec-005-s4-reject-005-protojson-strict-conformance.md](wiki/spec-005-s4-reject-005-protojson-strict-conformance.md) | [khoaphan.dev/a2a-wiki/spec-005-s4-reject-005-protojson-strict-conformance/](https://khoaphan.dev/a2a-wiki/spec-005-s4-reject-005-protojson-strict-conformance/) |
| `SPEC-006` | Anthropic `.mcpb` `v0.3` Manifest Schema & `${__dirname}` Layout | [wiki/spec-006-mcpb-v03-manifest-and-packaging.md](wiki/spec-006-mcpb-v03-manifest-and-packaging.md) | [khoaphan.dev/a2a-wiki/spec-006-mcpb-v03-manifest-and-packaging/](https://khoaphan.dev/a2a-wiki/spec-006-mcpb-v03-manifest-and-packaging/) |
| `SPEC-007` | Official MCP Registry `server.json` (`2025-12-11`) & GitHub OIDC | [wiki/spec-007-mcp-registry-server-json-and-oidc.md](wiki/spec-007-mcp-registry-server-json-and-oidc.md) | [khoaphan.dev/a2a-wiki/spec-007-mcp-registry-server-json-and-oidc/](https://khoaphan.dev/a2a-wiki/spec-007-mcp-registry-server-json-and-oidc/) |
| `SPEC-008` | `x402` v2 HTTP 402 Micropayments, Minor Units & Nonce Replay | [wiki/spec-008-x402-http-402-micropayments.md](wiki/spec-008-x402-http-402-micropayments.md) | [khoaphan.dev/a2a-wiki/spec-008-x402-http-402-micropayments/](https://khoaphan.dev/a2a-wiki/spec-008-x402-http-402-micropayments/) |
| `SPEC-009` | `AP2` (`Agent Payments Protocol`) `IntentMandate` & `CartMandate` | [wiki/spec-009-ap2-agent-payments-protocol-mandates.md](wiki/spec-009-ap2-agent-payments-protocol-mandates.md) | [khoaphan.dev/a2a-wiki/spec-009-ap2-agent-payments-protocol-mandates/](https://khoaphan.dev/a2a-wiki/spec-009-ap2-agent-payments-protocol-mandates/) |
| `SPEC-010` | MCP `2026` vs A2A `v1.0.1` Boundary & Security Advisory Matrix | [wiki/spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix.md](wiki/spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix.md) | [khoaphan.dev/a2a-wiki/spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix/](https://khoaphan.dev/a2a-wiki/spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix/) |

### Lane 3 — `TECH` Framework Guides & Production Zero-Dep Code Recipes (`10` Docs)

| ID | Implementation Guide / Code Recipe | Repo Markdown | Web Canonical URL |
| --- | --- | --- | --- |
| `TECH-001` | `FastA2A` & `Pydantic-AI` ASGI Guide for Strict A2A `v1.0.1` | [wiki/tech-001-fasta2a-pydantic-ai-v101-guide.md](wiki/tech-001-fasta2a-pydantic-ai-v101-guide.md) | [khoaphan.dev/a2a-wiki/tech-001-fasta2a-pydantic-ai-v101-guide/](https://khoaphan.dev/a2a-wiki/tech-001-fasta2a-pydantic-ai-v101-guide/) |
| `TECH-002` | `a2a-adapter` (LangGraph/CrewAI) & `A2A <-> MCP` Skill Bridge | [wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge.md](wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge.md) | [khoaphan.dev/a2a-wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge/](https://khoaphan.dev/a2a-wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge/) |
| `TECH-003` | Pure-Python RFC 8032 Ed25519 + RFC 8785 JCS Signer Recipe | [wiki/tech-003-python-ed25519-jcs-agent-card-signer.md](wiki/tech-003-python-ed25519-jcs-agent-card-signer.md) | [khoaphan.dev/a2a-wiki/tech-003-python-ed25519-jcs-agent-card-signer/](https://khoaphan.dev/a2a-wiki/tech-003-python-ed25519-jcs-agent-card-signer/) |
| `TECH-004` | Sub-20ms Zero-Dep Python `.mcpb` Launcher & Dual `stdio` Framing | [wiki/tech-004-python-zero-dep-mcpb-launcher-pattern.md](wiki/tech-004-python-zero-dep-mcpb-launcher-pattern.md) | [khoaphan.dev/a2a-wiki/tech-004-python-zero-dep-mcpb-launcher-pattern/](https://khoaphan.dev/a2a-wiki/tech-004-python-zero-dep-mcpb-launcher-pattern/) |
| `TECH-005` | TypeScript `esbuild` Single-File Offline `.mcpb` `v0.3` Bundler | [wiki/tech-005-ts-esbuild-offline-mcpb-bundler.md](wiki/tech-005-ts-esbuild-offline-mcpb-bundler.md) | [khoaphan.dev/a2a-wiki/tech-005-ts-esbuild-offline-mcpb-bundler/](https://khoaphan.dev/a2a-wiki/tech-005-ts-esbuild-offline-mcpb-bundler/) |
| `TECH-006` | `x402` Integer Minor-Unit Math & HTTP `409` Nonce Guard Recipe | [wiki/tech-006-x402-minor-unit-and-nonce-guard.md](wiki/tech-006-x402-minor-unit-and-nonce-guard.md) | [khoaphan.dev/a2a-wiki/tech-006-x402-minor-unit-and-nonce-guard/](https://khoaphan.dev/a2a-wiki/tech-006-x402-minor-unit-and-nonce-guard/) |
| `TECH-007` | `AP2` + `x402` Bound Mandate Checkout Over A2A `SendMessage` | [wiki/tech-007-ap2-x402-bound-mandate-checkout-flow.md](wiki/tech-007-ap2-x402-bound-mandate-checkout-flow.md) | [khoaphan.dev/a2a-wiki/tech-007-ap2-x402-bound-mandate-checkout-flow/](https://khoaphan.dev/a2a-wiki/tech-007-ap2-x402-bound-mandate-checkout-flow/) |
| `TECH-008` | SQLite `WAL` Crash-Safe Idempotent Webhook & Task Store Recipe | [wiki/tech-008-sqlite-wal-idempotent-webhook-and-task-store.md](wiki/tech-008-sqlite-wal-idempotent-webhook-and-task-store.md) | [khoaphan.dev/a2a-wiki/tech-008-sqlite-wal-idempotent-webhook-and-task-store/](https://khoaphan.dev/a2a-wiki/tech-008-sqlite-wal-idempotent-webhook-and-task-store/) |
| `TECH-009` | SSRF-Guarded & DNS-Pinned HTTPS `AgentCard` Discovery | [wiki/tech-009-ssrf-dns-pinned-agent-card-discovery.md](wiki/tech-009-ssrf-dns-pinned-agent-card-discovery.md) | [khoaphan.dev/a2a-wiki/tech-009-ssrf-dns-pinned-agent-card-discovery/](https://khoaphan.dev/a2a-wiki/tech-009-ssrf-dns-pinned-agent-card-discovery/) |
| `TECH-010` | Post-Cutoff LLM Hallucination Linter Ruleset & Migration Playbook | [wiki/tech-010-llm-hallucination-linter-and-migration-playbook.md](wiki/tech-010-llm-hallucination-linter-and-migration-playbook.md) | [khoaphan.dev/a2a-wiki/tech-010-llm-hallucination-linter-and-migration-playbook/](https://khoaphan.dev/a2a-wiki/tech-010-llm-hallucination-linter-and-migration-playbook/) |

---

## MCP Tools, Slash Prompts & Resources Reference

### `6` Read-Only Grounding Tools (`readOnlyHint: true`)

| Tool Name | Purpose | Key Inputs |
| --- | --- | --- |
| `wiki_search` | Sub-millisecond Okapi BM25 search across all 24 articles | `query`, `doc_type` (`RAW`/`SPEC`/`TECH`), `tag`, `limit` |
| `wiki_get_article` | Full Markdown spec, parsed JSON schemas & code blocks | `identifier` (`doc_id`, slug, or alias like `"agent-card"`, `"x402"`) |
| `wiki_compare_protocols` | Side-by-side matrices (`A2A v1.0.1 vs MCP 2026`, `v0.3 vs v1.0.1`, `x402 vs AP2`, `.mcpb v0.2 vs v0.3`) | `comparison` |
| `wiki_check_hallucination` | Deterministic linter catching `v0.3` RPCs, `S4-REJECT-005`, missing `${__dirname}`, and `x402` floats | `snippet`, `artifact_hint` |
| `wiki_get_code_recipe` | Copy-paste zero-dep Python/TypeScript production recipes | `recipe_id` (`5` built-in recipes) |
| `wiki_validate_frontmatter_graph` | Verify `RAW -> SPEC -> TECH` YAML frontmatter & `source_ids` DAG | `wiki_dir` (defaults to bundled `wiki/`), `strict_coverage` |

### `3` Slash Prompts & `3` Built-in Resources

| Type | Identifier | Description |
| --- | --- | --- |
| Prompt | `ground-llm-on-a2a-v1` | Ground coding agent on A2A `v1.0.1` ProtoJSON & `S4-REJECT-005` before codegen |
| Prompt | `check-code-for-a2a-v03-hallucinations` | Audit generated JSON/code against post-cutoff `v0.3`, `.mcpb`, and `x402` traps |
| Prompt | `compare-a2a-vs-mcp-architecture` | Architectural decision matrix for MCP tools vs A2A remote peers & `AP2`/`x402` |
| Resource | `a2a-wiki://index/catalog` | Complete JSON catalog of all 24 `RAW`, `SPEC`, and `TECH` articles |
| Resource | `a2a-wiki://cheatsheet/v1.0.1-wire-format` | Instant A2A `v1.0.1` methods, enums, `Part` oneof & `S4-REJECT-005` cheatsheet |
| Resource | `a2a-wiki://cheatsheet/mcpb-v0.3-manifest` | Instant `.mcpb` `v0.3` (`${__dirname}`) & `server.json` (`<= 100` chars) cheatsheet |

---

## Instant A2A `v0.3` -> `v1.0.1` Cheatsheet

| Surface | Hallucinated `v0.3` (Fails!) | Normative `v1.0.1` (Strict ProtoJSON) |
| --- | --- | --- |
| Discovery URI | `/.well-known/agent.json` | `/.well-known/agent-card.json` |
| Endpoint Field | Root `"url": "https://..."` | `"supportedInterfaces": [{"url": "https://...", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}]` |
| Send & Stream | `"message/send"`, `"tasks/sendSubscribe"` | `"SendMessage"`, `"SendStreamingMessage"` |
| Task Ops | `"tasks/get"`, `"tasks/cancel"` | `"GetTask"`, `"ListTasks"`, `"CancelTask"`, `"SubscribeToTask"` |
| Enums | `"role": "user"`, `"state": "working"` | `"role": "ROLE_USER"`, `"state": "TASK_STATE_WORKING"` |
| `Part` Union | `{"kind": "text", "text": "..."}` | `{"text": "..."}` (no `"kind"` or `"type"` discriminator!) |

---

## CLI Usage & Local Verification

```bash
# Run deterministic offline self-test (BM25 + DAG + Linter + 5 Recipes)
a2a-wiki selftest --json

# Search articles from terminal
a2a-wiki search "S4-REJECT-005 AgentCard"

# Validate RAW -> SPEC -> TECH frontmatter graph
a2a-wiki validate-graph

# Lint an LLM-generated file for v0.3 / MCPB / x402 hallucinations
a2a-wiki lint path/to/agent-card.json
```

---

## Companion Ecosystem & Written A2A Architecture Sprints

- **Benchmark Your Agent's A2A `v1.0.1` & MCP Security IQ (`60–160` Scale)**: **[https://khoaphan.dev/a2a-iq/](https://khoaphan.dev/a2a-iq/)**
- **Web Reference Wiki**: **[https://khoaphan.dev/a2a-wiki/](https://khoaphan.dev/a2a-wiki/)**
- **Production A2A `v1.0.1`, `.mcpb` `v0.3` & `x402`/`AP2` Engineering Sprints**: Delivered via **100% written asynchronous engineering workflows** (written GitHub specs, deterministic test suites, and signed Code-First PR deliverables) at **[https://khoaphan.dev/services/](https://khoaphan.dev/services/)**.

## License

MIT © [Khoa Phan](https://khoaphan.dev/a2a-wiki/)
