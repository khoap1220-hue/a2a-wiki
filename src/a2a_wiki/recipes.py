"""Production-Tested Zero-Dependency Code Recipes (`wiki_get_code_recipe`)."""

from __future__ import annotations

import os
import sys
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

from .bm25_engine import get_wiki_index  # noqa: E402

RECIPE_META: dict[str, dict[str, Any]] = {
    "python-ed25519-agent-card-signer": {
        "recipe_id": "python-ed25519-agent-card-signer",
        "title": "Pure-Python RFC 8032 Ed25519 + RFC 8785 JCS AgentCard Signer & JWKS Generator",
        "language": "python",
        "runtime_dependencies": "None (Python >= 3.10 stdlib only)",
        "doc_id": "TECH-003-python-ed25519-jcs-agent-card-signer",
        "invariants": [
            "Strips 'signatures' before computing UTF-16 key-sorted RFC 8785 JCS bytes",
            "Rejects IEEE-754 floats inside signed AgentCard documents",
            "Produces matching RFC 8037 OKP Ed25519 '/.well-known/jwks.json'",
        ],
    },
    "ts-esbuild-offline-mcpb": {
        "recipe_id": "ts-esbuild-offline-mcpb",
        "title": "TypeScript esbuild Single-File Offline Node.js CJS .mcpb v0.3 Bundler",
        "language": "javascript",
        "runtime_dependencies": "esbuild (build-time only; 0 runtime node_modules in .mcpb)",
        "doc_id": "TECH-005-ts-esbuild-offline-mcpb-bundler",
        "invariants": [
            "Inlines @modelcontextprotocol/sdk into single dist/server.cjs file",
            "Eliminates node_modules zip bloat and Windows MAX_PATH failures",
            "Uses '${__dirname}/dist/server.cjs' in manifest.json v0.3",
        ],
    },
    "sqlite-wal-idempotent-webhook": {
        "recipe_id": "sqlite-wal-idempotent-webhook",
        "title": "Crash-Safe SQLite WAL + BEGIN IMMEDIATE Idempotent Webhook & Task Store",
        "language": "python",
        "runtime_dependencies": "None (Python >= 3.10 sqlite3 stdlib)",
        "doc_id": "TECH-008-sqlite-wal-idempotent-webhook-and-task-store",
        "invariants": [
            "Acquires immediate write lock via BEGIN IMMEDIATE to prevent TOCTOU double-credit",
            "Returns HTTP 200 {success: True, duplicate: True} on identical payload retry",
            "Returns HTTP 409 IDEMPOTENCY_PAYLOAD_MISMATCH if key is reused with altered body",
        ],
    },
    "x402-minor-unit-guard": {
        "recipe_id": "x402-minor-unit-guard",
        "title": "x402 Exact Integer Minor-Unit Parser, Basis-Point Math & HTTP 409 Nonce Guard",
        "language": "python",
        "runtime_dependencies": "None (Python >= 3.10 decimal/threading stdlib)",
        "doc_id": "TECH-006-x402-minor-unit-and-nonce-guard",
        "invariants": [
            "Rejects IEEE-754 float inputs with TypeError; parses exact Decimal strings only",
            "Computes fees via integer floor division: (gross_minor * (10_000 - fee_bps)) // 10_000",
            "Returns HTTP 409 PAYER_NONCE_UNVERIFIED + Base64 PAYMENT-RESPONSE header on replay",
        ],
    },
    "a2a-to-mcp-skill-bridge": {
        "recipe_id": "a2a-to-mcp-skill-bridge",
        "title": "Deterministic A2A v1.0.1 AgentCard.skills[] -> MCP 2026 Tool[] Schema Bridge",
        "language": "python",
        "runtime_dependencies": "None (Python >= 3.10 stdlib)",
        "doc_id": "TECH-002-a2a-adapter-langgraph-crewai-mcp-bridge",
        "invariants": [
            "Maps supportedInterfaces[0].url and outputModes into strict MCP JSON Schema 2020-12",
            "Preserves multi-turn A2A contextId across MCP tool invocations",
            "Sets additionalProperties: False on generated MCP inputSchema",
        ],
    },
}


def get_code_recipe(recipe_id: str) -> dict[str, Any]:
    """Retrieve a production-tested zero-dep code recipe with extracted runnable source."""
    slug = recipe_id.strip().lower()
    meta = RECIPE_META.get(slug)
    if meta is None:
        for k, v in RECIPE_META.items():
            if slug in k or k in slug:
                meta = v
                break

    if meta is None:
        return {
            "found": False,
            "requested_recipe": recipe_id,
            "available_recipes": list(RECIPE_META.keys()),
            "error": (
                f"Unknown recipe {recipe_id!r}. Available recipes: "
                + ", ".join(RECIPE_META.keys())
            ),
        }

    idx = get_wiki_index()
    art = idx.get_article(meta["doc_id"], include_raw_markdown=False, extract_code_blocks=True)
    blocks = art.get("code_blocks") or []
    primary_code = blocks[0]["code"] if blocks else ""

    return {
        "found": True,
        "recipe_id": meta["recipe_id"],
        "title": meta["title"],
        "language": meta["language"],
        "runtime_dependencies": meta["runtime_dependencies"],
        "invariants": meta["invariants"],
        "doc_id": meta["doc_id"],
        "canonical_url": art["canonical_url"],
        "github_url": art["github_url"],
        "code": primary_code,
        "additional_blocks": blocks[1:],
    }
