"""BM25 Ranking Accuracy, Article Retrieval, and Protocol Comparison Matrix Tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from a2a_wiki.bm25_engine import BM25WikiIndex, get_wiki_index, tokenize_technical
from a2a_wiki.comparisons import COMPARISON_MATRICES, compare_protocols

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_bundled_corpus_has_24_articles_and_synced_wheel_copy() -> None:
    idx = get_wiki_index()
    assert len(idx.documents) == 24
    root_mds = {p.name: p.read_bytes() for p in (REPO_ROOT / "wiki").glob("*.md")}
    wheel_mds = {
        p.name: p.read_bytes()
        for p in (REPO_ROOT / "src" / "a2a_wiki" / "data" / "wiki").glob("*.md")
    }
    assert set(root_mds.keys()) == set(wheel_mds.keys())
    for fname, content in root_mds.items():
        assert content == wheel_mds[fname], f"Out-of-sync wheel wiki file: {fname}"


@pytest.mark.parametrize(
    ("query", "expected_top_id"),
    [
        ("S4-REJECT-005 unknown fields homepage license", "SPEC-005-s4-reject-005-protojson-strict-conformance"),
        ("SendMessage SendStreamingMessage GetTask PascalCase", "SPEC-002-a2a-v101-jsonrpc-methods-and-streaming"),
        ("ROLE_USER TASK_STATE_WORKING Part oneof", "SPEC-003-a2a-protojson-enums-and-part-unions"),
        ("RFC 8785 JCS Ed25519 jwks.json", "SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws"),
        ("manifest_version 0.3 __dirname mcpb", "SPEC-006-mcpb-v03-manifest-and-packaging"),
        ("mcp-publisher github-oidc server.json fileSha256", "SPEC-007-mcp-registry-server-json-and-oidc"),
        ("x402 HTTP 402 minor units PAYER_NONCE_UNVERIFIED", "SPEC-008-x402-http-402-micropayments"),
        ("AP2 IntentMandate CartMandate PaymentMandate", "SPEC-009-ap2-agent-payments-protocol-mandates"),
        ("FastA2A Pydantic-AI ASGI Broker Storage", "TECH-001-fasta2a-pydantic-ai-v101-guide"),
        ("esbuild dist/server.cjs single-file offline node", "TECH-005-ts-esbuild-offline-mcpb-bundler"),
        ("SQLite WAL BEGIN IMMEDIATE idempotent webhook", "TECH-008-sqlite-wal-idempotent-webhook-and-task-store"),
        ("SSRF DNS rebinding 169.254.169.254 CGNAT", "TECH-009-ssrf-dns-pinned-agent-card-discovery"),
    ],
)
def test_bm25_top1_ranking_accuracy_across_12_queries(query: str, expected_top_id: str) -> None:
    idx = get_wiki_index()
    res = idx.search(query, limit=3)
    assert res["returned_count"] >= 1
    assert res["search_latency_ms"] < 25.0
    assert res["results"][0]["doc_id"] == expected_top_id
    assert res["results"][0]["canonical_url"].startswith("https://khoaphan.dev/a2a-wiki/")


def test_bm25_lane_and_tag_filters() -> None:
    idx = get_wiki_index()
    raw_only = idx.search("", doc_type="RAW", limit=10)
    assert raw_only["matched_count"] == 4
    assert all(r["type"] == "RAW" for r in raw_only["results"])

    x402_tagged = idx.search("", tag="x402", limit=10)
    assert x402_tagged["matched_count"] >= 3
    assert all("x402" in r["tags"] for r in x402_tagged["results"])


@pytest.mark.parametrize(
    ("identifier", "expected_doc_id"),
    [
        ("SPEC-001-a2a-v101-agent-card-schema", "SPEC-001-a2a-v101-agent-card-schema"),
        ("spec-001-a2a-v101-agent-card-schema.md", "SPEC-001-a2a-v101-agent-card-schema"),
        ("agent-card", "SPEC-001-a2a-v101-agent-card-schema"),
        ("s4-reject-005", "SPEC-005-s4-reject-005-protojson-strict-conformance"),
        ("x402", "SPEC-008-x402-http-402-micropayments"),
        ("ap2", "SPEC-009-ap2-agent-payments-protocol-mandates"),
        ("mcpb", "SPEC-006-mcpb-v03-manifest-and-packaging"),
        ("fasta2a", "TECH-001-fasta2a-pydantic-ai-v101-guide"),
    ],
)
def test_wiki_get_article_by_id_slug_and_alias(identifier: str, expected_doc_id: str) -> None:
    idx = get_wiki_index()
    art = idx.get_article(identifier)
    assert art["found"] is True
    assert art["doc_id"] == expected_doc_id
    assert len(art["markdown"]) > 200
    assert art["canonical_url"].startswith("https://khoaphan.dev/a2a-wiki/")


def test_wiki_get_article_unknown_returns_suggestions() -> None:
    idx = get_wiki_index()
    art = idx.get_article("nonexistent-quantum-teleport-spec")
    assert art["found"] is False
    assert "suggestions" in art


@pytest.mark.parametrize(
    ("selector", "expected_id"),
    [
        ("a2a-v1.0.1-vs-mcp-2026", "a2a-v1.0.1-vs-mcp-2026"),
        ("A2A v1.0.1 vs MCP 2026", "a2a-v1.0.1-vs-mcp-2026"),
        ("a2a-v0.3-vs-a2a-v1.0.1", "a2a-v0.3-vs-a2a-v1.0.1"),
        ("A2A v0.3 vs A2A v1.0.1", "a2a-v0.3-vs-a2a-v1.0.1"),
        ("x402-vs-ap2-vs-stripe-webhooks", "x402-vs-ap2-vs-stripe-webhooks"),
        ("x402 vs AP2 vs Stripe Webhooks", "x402-vs-ap2-vs-stripe-webhooks"),
        ("mcpb-v0.2-vs-mcpb-v0.3", "mcpb-v0.2-vs-mcpb-v0.3"),
        (".mcpb v0.2 vs .mcpb v0.3", "mcpb-v0.2-vs-mcpb-v0.3"),
    ],
)
def test_all_4_protocol_comparison_matrices_and_natural_aliases(selector: str, expected_id: str) -> None:
    assert len(COMPARISON_MATRICES) == 4
    cmp_res = compare_protocols(selector)
    assert cmp_res["found"] is True
    assert cmp_res["comparison_id"] == expected_id
    assert len(cmp_res["rows"]) >= 5
    assert "| Dimension |" in cmp_res["markdown_table"] or "| Wire Surface |" in cmp_res["markdown_table"] or "| Capability |" in cmp_res["markdown_table"] or "| Packaging Field |" in cmp_res["markdown_table"]


def test_compare_protocols_unknown_graceful_error() -> None:
    res = compare_protocols("gopher-vs-ftp")
    assert res["found"] is False
    assert len(res["available_comparisons"]) == 4


def test_technical_tokenizer_splits_compound_and_camelcase() -> None:
    toks = tokenize_technical("SendStreamingMessage v1.0.1 S4-REJECT-005")
    assert "sendstreamingmessage" in toks
    assert "streaming" in toks
    assert "v1.0.1" in toks
    assert "s4-reject-005" in toks
    assert "reject" in toks


def test_wheel_wiki_fallback_works_without_repo_root_wiki(tmp_path: Path) -> None:
    wheel_wiki = REPO_ROOT / "src" / "a2a_wiki" / "data" / "wiki"
    isolated_idx = BM25WikiIndex(wiki_dir=wheel_wiki)
    assert len(isolated_idx.documents) == 24
