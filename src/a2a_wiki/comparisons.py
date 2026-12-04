"""Structured Side-by-Side Protocol Comparison Matrices (`wiki_compare_protocols`)."""

from __future__ import annotations

import os
import sys
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

COMPARISON_MATRICES: dict[str, dict[str, Any]] = {
    "a2a-v1.0.1-vs-mcp-2026": {
        "comparison_id": "a2a-v1.0.1-vs-mcp-2026",
        "title": "A2A v1.0.1 vs MCP 2026 (Agent-to-Agent Delegation vs Agent-to-Tool Context)",
        "columns": ["Dimension", "A2A v1.0.1 (Linux Foundation / Google)", "MCP 2026 (Anthropic / Official Registry)"],
        "rows": [
            ["Architectural Layer", "Horizontal peer-to-peer multi-agent delegation", "Vertical model-to-tool, resource & prompt context"],
            ["Remote Opacity", "Opaque peer (hides internal prompts, memory & tools)", "Transparent tool contract (`inputSchema` exposed to host LLM)"],
            ["Discovery Document", "`GET /.well-known/agent-card.json` + `/.well-known/jwks.json`", "`tools/list` over `stdio`/HTTP + `server.json` / `.mcpb` `manifest.json`"],
            ["Primary Wire RPC", "PascalCase JSON-RPC 2.0 (`SendMessage`, `GetTask`, `CancelTask`), `HTTP+JSON`, `gRPC`", "Slash-namespaced JSON-RPC 2.0 (`tools/call`, `resources/read`, `prompts/get`)"],
            ["Execution Horizon", "Stateful `Task` lifecycle (`TASK_STATE_WORKING`, SSE `SubscribeToTask`, webhooks)", "Fast synchronous tool/resource invocation (ms to seconds)"],
            ["Cryptographic Identity", "RFC 8032 Ed25519 + RFC 8785 JCS `signatures[]` embedded in `AgentCard`", "GitHub OIDC `mcp-publisher` provenance + SHA-256 `.mcpb` bundle pinning"],
            ["Commerce & Payments", "Native `AP2` (`IntentMandate`/`CartMandate`) + `x402` HTTP 402 settlement", "Wrapped via explicit payment tools or HTTP middleware"],
        ],
        "when_to_use": (
            "Use MCP (`.mcpb`) to equip an IDE or agent runtime with deterministic local/API tools and grounded "
            "documentation; use A2A `v1.0.1` when delegating multi-step autonomous tasks across organizational "
            "or framework boundaries."
        ),
        "citations": [
            "https://khoaphan.dev/a2a-wiki/spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix/",
            "https://khoaphan.dev/a2a-wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge/",
        ],
    },
    "a2a-v0.3-vs-a2a-v1.0.1": {
        "comparison_id": "a2a-v0.3-vs-a2a-v1.0.1",
        "title": "A2A v0.3 Legacy Draft vs A2A v1.0.1 Strict ProtoJSON Specification",
        "columns": ["Wire Surface", "Legacy A2A v0.3 (Hallucinated by Base LLMs)", "Normative A2A v1.0.1 (Production Standard)"],
        "rows": [
            ["Well-Known Path", "`/.well-known/agent.json`", "`/.well-known/agent-card.json`"],
            ["Endpoint Binding", "Root `\"url\"` + `\"preferredTransport\"`", "`\"supportedInterfaces\": [{\"url\": \"...\", \"protocolBinding\": \"JSONRPC\", \"protocolVersion\": \"1.0\"}]`"],
            ["Send & Stream RPC", "`message/send`, `message/stream`, `tasks/sendSubscribe`", "`SendMessage`, `SendStreamingMessage`, `SubscribeToTask`"],
            ["Task Query & Cancel", "`tasks/get`, `tasks/cancel`", "`GetTask`, `ListTasks`, `CancelTask`"],
            ["Role Enum", "`\"user\"`, `\"agent\"`", "`\"ROLE_USER\"`, `\"ROLE_AGENT\"`"],
            ["TaskState Enum", "`\"submitted\"`, `\"working\"`, `\"input-required\"`, `\"completed\"`", "`\"TASK_STATE_SUBMITTED\"`, `\"TASK_STATE_WORKING\"`, `\"TASK_STATE_INPUT_REQUIRED\"`, `\"TASK_STATE_COMPLETED\"`"],
            ["Message `Part` Format", "Tagged union (`{\"kind\": \"text\", \"text\": \"...\"}`)", "Flattened ProtoJSON oneof (`{\"text\": \"...\"}`, `{\"raw\": \"...\"}`, `{\"url\": \"...\"}`, `{\"data\": {...}}`)"],
            ["Unknown Root Keys", "Loosely tolerated in early drafts", "Rejected by `S4-REJECT-005` (`homepage`, `license`, `author` forbidden at root)"],
        ],
        "when_to_use": (
            "Always emit strict A2A `v1.0.1` at `/.well-known/agent-card.json` and in `SendMessage` clients; "
            "only expose a read-only `/.well-known/agent.json` projection if backwards compatibility with v0.3 callers is required."
        ),
        "citations": [
            "https://khoaphan.dev/a2a-wiki/raw-001-a2a-v03-to-v101-breaking-changes/",
            "https://khoaphan.dev/a2a-wiki/spec-001-a2a-v101-agent-card-schema/",
            "https://khoaphan.dev/a2a-wiki/spec-005-s4-reject-005-protojson-strict-conformance/",
        ],
    },
    "x402-vs-ap2-vs-stripe-webhooks": {
        "comparison_id": "x402-vs-ap2-vs-stripe-webhooks",
        "title": "x402 v2 HTTP 402 vs AP2 Mandates vs Traditional Stripe Webhooks",
        "columns": ["Capability", "x402 v2 (HTTP 402 Micropayments)", "AP2 v1.0 (Agent Payments Protocol)", "Stripe / Traditional Webhooks"],
        "rows": [
            ["Core Role", "Stateless per-call crypto/stablecoin settlement rail", "Cryptographic user-intent & merchant-cart authorization VDCs", "Fiat merchant checkout & asynchronous event notification"],
            ["Minimum Viable Ticket", "Sub-cent (`$0.001+` in integer minor units, `USDC`/`sBTC`)", "Rail-agnostic (governs `$0.01` `x402` calls up to enterprise B2B carts)", "Card network floor (`~$0.50+` due to `$0.30 + 2.9%` fixed fee)"],
            ["Account / Session Setup", "Zero signup; inline `PAYMENT-REQUIRED` -> `PAYMENT-SIGNATURE`", "DID / Passkey-signed `IntentMandate`, `CartMandate`, `PaymentMandate`", "Customer session, API keys, hosted checkout or saved payment method"],
            ["Amount Representation", "Base-10 integer minor-unit string (`\"250000\"` = `0.25 USDC`)", "Base-10 integer minor-unit string + currency decimals", "Integer cents (`amount_total: 2500` = `$25.00`)"],
            ["Replay / Double-Spend Defense", "Atomic `(network, payer, nonce)` guard -> `HTTP 409 PAYER_NONCE_UNVERIFIED`", "`mandateId` + `expiresAt` + SHA-256 `cartHash` JWS verification", "`event.id` / `idempotency_key` deduplication in `SQLite WAL` / DB"],
        ],
        "when_to_use": (
            "Combine `AP2` (`IntentMandate` budget policy + `CartMandate` line-item lock) with `x402` for autonomous "
            "agent-to-agent API micropayments; use idempotent Stripe/bank webhooks for human B2B fiat invoicing."
        ),
        "citations": [
            "https://khoaphan.dev/a2a-wiki/spec-008-x402-http-402-micropayments/",
            "https://khoaphan.dev/a2a-wiki/spec-009-ap2-agent-payments-protocol-mandates/",
            "https://khoaphan.dev/a2a-wiki/tech-007-ap2-x402-bound-mandate-checkout-flow/",
        ],
    },
    "mcpb-v0.2-vs-mcpb-v0.3": {
        "comparison_id": "mcpb-v0.2-vs-mcpb-v0.3",
        "title": "Legacy .dxt / .mcpb v0.2 vs Anthropic .mcpb v0.3 + Official MCP Registry",
        "columns": ["Packaging Field", "Legacy .dxt / .mcpb v0.1-v0.2", "Normative .mcpb v0.3 + Registry 2025-12-11"],
        "rows": [
            ["Archive Extension", "`.dxt` (Desktop Extension draft)", "`.mcpb` (MCP Bundle standard ZIP)"],
            ["Manifest Version Key", "`\"dxt_version\": \"0.1\"` or `\"manifest_version\": \"0.2\"`", "`\"manifest_version\": \"0.3\"`"],
            ["Launcher Path Resolution", "Often assumed bundle `cwd` (`[\"launcher.py\"]` -> breaks!)", "Explicit `[\"-B\", \"${__dirname}/a2a_wiki_launcher.py\"]`"],
            ["Official Registry Descriptor", "None (manual GitHub download only)", "Root `server.json` (`2025-12-11/server.schema.json`, `description <= 100` chars)"],
            ["Registry Auth & Integrity", "Manual upload", "Passwordless GitHub OIDC (`mcp-publisher`) + mandatory 64-hex `fileSha256`"],
            ["Icon Contract", "Optional / unvalidated", "`256x256` RGBA `icon.png` inside `.mcpb` + HTTPS tag URL in `server.json`"],
        ],
        "when_to_use": (
            "Always ship `.mcpb` with `manifest_version: \"0.3\"`, `${__dirname}`-prefixed launcher args, and a "
            "validated root `server.json` (`<= 100` char description) for one-click Claude Desktop & Registry install."
        ),
        "citations": [
            "https://khoaphan.dev/a2a-wiki/spec-006-mcpb-v03-manifest-and-packaging/",
            "https://khoaphan.dev/a2a-wiki/spec-007-mcp-registry-server-json-and-oidc/",
        ],
    },
}


def _render_markdown_table(columns: list[str], rows: list[list[str]]) -> str:
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join([header, sep, *body])


def compare_protocols(comparison: str) -> dict[str, Any]:
    """Resolve and render a structured side-by-side protocol comparison matrix."""
    raw = comparison.strip().lower()
    key: str | None = None

    if raw in COMPARISON_MATRICES:
        key = raw
    elif "v0.3" in raw and ("v1" in raw or "1.0" in raw):
        key = "a2a-v0.3-vs-a2a-v1.0.1"
    elif "x402" in raw or "ap2" in raw or "stripe" in raw or "payment" in raw:
        key = "x402-vs-ap2-vs-stripe-webhooks"
    elif "mcpb" in raw or "dxt" in raw or "v0.2" in raw:
        key = "mcpb-v0.2-vs-mcpb-v0.3"
    elif "mcp" in raw and "a2a" in raw:
        key = "a2a-v1.0.1-vs-mcp-2026"

    if key is None:
        return {
            "found": False,
            "requested": comparison,
            "available_comparisons": list(COMPARISON_MATRICES.keys()),
            "error": (
                f"Unknown comparison {comparison!r}. Choose one of: "
                + ", ".join(COMPARISON_MATRICES.keys())
            ),
        }

    entry = COMPARISON_MATRICES[key]
    return {
        "found": True,
        "comparison_id": entry["comparison_id"],
        "title": entry["title"],
        "columns": entry["columns"],
        "rows": entry["rows"],
        "markdown_table": _render_markdown_table(entry["columns"], entry["rows"]),
        "when_to_use": entry["when_to_use"],
        "citations": entry["citations"],
    }
