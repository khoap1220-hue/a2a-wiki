"""Sub-Millisecond Zero-Dependency Okapi BM25 Knowledge Search & Article Grounding Engine."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

from .frontmatter_graph import (  # noqa: E402
    WikiDocument,
    parse_wiki_document,
    resolve_default_wiki_dir,
)

COMPOUND_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*[A-Za-z0-9]|[A-Za-z0-9]+")
SUBTOKEN_SPLIT_RE = re.compile(r"[._+-]+")
CAMEL_BOUNDARY_RE = re.compile(r"([a-z0-9])([A-Z])")

STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "how",
        "in",
        "into",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "with",
    }
)

TOPIC_ALIASES: dict[str, str] = {
    "agent-card": "SPEC-001-a2a-v101-agent-card-schema",
    "agent-card.json": "SPEC-001-a2a-v101-agent-card-schema",
    "sendmessage": "SPEC-002-a2a-v101-jsonrpc-methods-and-streaming",
    "wire-format": "SPEC-002-a2a-v101-jsonrpc-methods-and-streaming",
    "jsonrpc": "SPEC-002-a2a-v101-jsonrpc-methods-and-streaming",
    "protojson": "SPEC-003-a2a-protojson-enums-and-part-unions",
    "enums": "SPEC-003-a2a-protojson-enums-and-part-unions",
    "role_user": "SPEC-003-a2a-protojson-enums-and-part-unions",
    "jcs": "SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws",
    "rfc8785": "SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws",
    "ed25519": "SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws",
    "jwks": "SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws",
    "s4-reject-005": "SPEC-005-s4-reject-005-protojson-strict-conformance",
    "mcpb": "SPEC-006-mcpb-v03-manifest-and-packaging",
    "manifest.json": "SPEC-006-mcpb-v03-manifest-and-packaging",
    "server.json": "SPEC-007-mcp-registry-server-json-and-oidc",
    "mcp-registry": "SPEC-007-mcp-registry-server-json-and-oidc",
    "oidc": "SPEC-007-mcp-registry-server-json-and-oidc",
    "x402": "SPEC-008-x402-http-402-micropayments",
    "http-402": "SPEC-008-x402-http-402-micropayments",
    "ap2": "SPEC-009-ap2-agent-payments-protocol-mandates",
    "mandates": "SPEC-009-ap2-agent-payments-protocol-mandates",
    "cve": "SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
    "security": "SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
    "fasta2a": "TECH-001-fasta2a-pydantic-ai-v101-guide",
    "pydantic-ai": "TECH-001-fasta2a-pydantic-ai-v101-guide",
    "a2a-adapter": "TECH-002-a2a-adapter-langgraph-crewai-mcp-bridge",
    "langgraph": "TECH-002-a2a-adapter-langgraph-crewai-mcp-bridge",
    "esbuild": "TECH-005-ts-esbuild-offline-mcpb-bundler",
    "sqlite-wal": "TECH-008-sqlite-wal-idempotent-webhook-and-task-store",
    "ssrf": "TECH-009-ssrf-dns-pinned-agent-card-discovery",
    "hallucination": "TECH-010-llm-hallucination-linter-and-migration-playbook",
}


def tokenize_technical(text: str) -> list[str]:
    """Tokenize technical protocol strings preserving compound terms (`v1.0.1`, `s4-reject-005`) + sub-parts."""
    tokens: list[str] = []
    for match in COMPOUND_TOKEN_RE.finditer(text):
        raw = match.group(0)
        low = raw.lower().strip(".")
        if not low or low in STOPWORDS:
            continue
        tokens.append(low)

        # Split camelCase (`SendMessage` -> `send`, `message`)
        de_camel = CAMEL_BOUNDARY_RE.sub(r"\1 \2", raw).lower()
        for part in re.split(r"[\s._+-]+", de_camel):
            if part and part != low and part not in STOPWORDS and len(part) >= 2:
                tokens.append(part)
    return tokens


class BM25WikiIndex:
    """In-memory Okapi BM25 (`k1=1.5`, `b=0.75`) index over structured A2A & MCPB wiki documents."""

    def __init__(self, wiki_dir: Path | None = None, *, k1: float = 1.5, b: float = 0.75) -> None:
        self.wiki_dir = wiki_dir or resolve_default_wiki_dir()
        self.k1 = k1
        self.b = b
        self.documents: list[WikiDocument] = []
        self.by_id: dict[str, WikiDocument] = {}
        self.by_id_lower: dict[str, WikiDocument] = {}
        self.by_slug: dict[str, WikiDocument] = {}

        self._doc_term_freqs: list[dict[str, float]] = []
        self._doc_lengths: list[float] = []
        self._doc_freqs: dict[str, int] = {}
        self._avgdl: float = 1.0

        self._load_and_index()

    def _load_and_index(self) -> None:
        md_paths = sorted(
            p for p in self.wiki_dir.glob("*.md") if p.name.upper() not in {"README.MD", "AGENT_GUIDE.MD"}
        )
        for p in md_paths:
            doc, errs = parse_wiki_document(p)
            if doc is None or errs:
                raise ValueError(f"Invalid bundled wiki article {p.name}: {errs}")
            self.documents.append(doc)
            self.by_id[doc.doc_id] = doc
            self.by_id_lower[doc.doc_id.lower()] = doc
            self.by_slug[doc.slug.lower()] = doc

        for doc in self.documents:
            tf: dict[str, float] = {}
            weighted_fields: tuple[tuple[str, float], ...] = (
                (doc.title, 4.0),
                (doc.doc_id.replace("-", " "), 3.5),
                (" ".join(doc.tags), 3.5),
                (doc.protocol_version, 2.5),
                (" ".join(doc.headings), 2.2),
                (doc.body_markdown, 1.0),
            )
            total_len = 0.0
            for field_text, weight in weighted_fields:
                for tok in tokenize_technical(field_text):
                    tf[tok] = tf.get(tok, 0.0) + weight
                    total_len += weight

            self._doc_term_freqs.append(tf)
            self._doc_lengths.append(max(total_len, 1.0))
            for tok in tf:
                self._doc_freqs[tok] = self._doc_freqs.get(tok, 0) + 1

        if self._doc_lengths:
            self._avgdl = sum(self._doc_lengths) / len(self._doc_lengths)

    def _extract_snippet(self, doc: WikiDocument, query_terms: list[str], max_chars: int = 280) -> str:
        paragraphs = [
            re.sub(r"\s+", " ", blk).strip()
            for blk in re.split(r"\r?\n\r?\n", doc.body_markdown)
            if blk.strip() and not blk.lstrip().startswith("```")
        ]
        if not paragraphs:
            return doc.title
        best_para = paragraphs[0]
        best_hits = -1
        for para in paragraphs:
            low_p = para.lower()
            hits = sum(1 for qt in query_terms if qt in low_p)
            if not para.startswith("#") and hits > best_hits:
                best_hits = hits
                best_para = para
        if len(best_para) <= max_chars:
            return best_para
        return best_para[: max_chars - 3].rstrip() + "..."

    def search(
        self,
        query: str = "",
        *,
        doc_type: str = "",
        tag: str = "",
        limit: int = 5,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        norm_type = doc_type.strip().upper()
        norm_tag = tag.strip().lower()
        capped_limit = max(1, min(int(limit), 25))
        q_terms = list(dict.fromkeys(tokenize_technical(query)))
        n_docs = len(self.documents)

        scored: list[tuple[float, WikiDocument]] = []
        for idx, doc in enumerate(self.documents):
            if norm_type and doc.doc_type != norm_type:
                continue
            if norm_tag and norm_tag not in {t.lower() for t in doc.tags}:
                continue

            if not q_terms:
                # Deterministic catalog order (`SPEC` first, then `TECH`, then `RAW`)
                lane_boost = {"SPEC": 3.0, "TECH": 2.0, "RAW": 1.0}.get(doc.doc_type, 1.0)
                scored.append((lane_boost, doc))
                continue

            tf_map = self._doc_term_freqs[idx]
            dl = self._doc_lengths[idx]
            score = 0.0
            for term in q_terms:
                f = tf_map.get(term, 0.0)
                if f <= 0.0:
                    continue
                df = self._doc_freqs.get(term, 0)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = f + self.k1 * (1.0 - self.b + self.b * (dl / self._avgdl))
                score += idf * ((f * (self.k1 + 1.0)) / denom)

            # Exact phrase / tag bonus
            q_low = query.strip().lower()
            if q_low and q_low in doc.title.lower():
                score += 3.0
            if q_low and q_low in {t.lower() for t in doc.tags}:
                score += 2.5
            if q_low in TOPIC_ALIASES and TOPIC_ALIASES[q_low] == doc.doc_id:
                score += 5.0

            if score > 0.0:
                scored.append((score, doc))

        scored.sort(key=lambda pair: (-pair[0], pair[1].doc_id))
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        results = [
            {
                "rank": rank,
                "doc_id": doc.doc_id,
                "slug": doc.slug,
                "type": doc.doc_type,
                "title": doc.title,
                "protocol_version": doc.protocol_version,
                "score": round(score, 4),
                "canonical_url": doc.canonical_url,
                "github_wiki_path": f"wiki/{doc.file_name}",
                "tags": list(doc.tags),
                "source_ids": list(doc.source_ids),
                "key_invariants": list(doc.key_invariants[:4]),
                "snippet": self._extract_snippet(doc, q_terms),
            }
            for rank, (score, doc) in enumerate(scored[:capped_limit], start=1)
        ]

        return {
            "query": query,
            "filters": {"doc_type": norm_type or None, "tag": norm_tag or None},
            "total_corpus_articles": n_docs,
            "matched_count": len(scored),
            "returned_count": len(results),
            "search_latency_ms": elapsed_ms,
            "results": results,
        }

    def get_article(
        self,
        identifier: str,
        *,
        include_raw_markdown: bool = True,
        extract_code_blocks: bool = True,
    ) -> dict[str, Any]:
        needle = identifier.strip()
        low = needle.lower().removesuffix(".md").strip("/")
        if "/" in low:
            low = low.rsplit("/", 1)[-1]

        doc: WikiDocument | None = (
            self.by_id.get(needle)
            or self.by_id_lower.get(low)
            or self.by_slug.get(low)
        )

        if doc is None and low in TOPIC_ALIASES:
            doc = self.by_id.get(TOPIC_ALIASES[low])

        if doc is None:
            # Prefix match on ID (`SPEC-005`, `TECH-003`, `RAW-001`)
            for candidate in self.documents:
                if candidate.doc_id.lower().startswith(low) or low in candidate.slug.lower():
                    doc = candidate
                    break

        if doc is None:
            fallback = self.search(needle, limit=3)
            return {
                "found": False,
                "identifier": identifier,
                "error": f"Article {identifier!r} not found in bundled a2a-wiki corpus.",
                "suggestions": [
                    {"doc_id": r["doc_id"], "slug": r["slug"], "title": r["title"], "canonical_url": r["canonical_url"]}
                    for r in fallback["results"]
                ],
            }

        json_schemas: list[Any] = []
        for blk in doc.code_blocks:
            if blk["language"] == "json":
                try:
                    json_schemas.append(json.loads(blk["code"]))
                except json.JSONDecodeError:
                    pass

        payload: dict[str, Any] = {
            "found": True,
            "doc_id": doc.doc_id,
            "slug": doc.slug,
            "type": doc.doc_type,
            "status": doc.status,
            "title": doc.title,
            "protocol_version": doc.protocol_version,
            "tags": list(doc.tags),
            "canonical_url": doc.canonical_url,
            "github_url": f"https://github.com/khoap1220-hue/a2a-wiki/blob/main/wiki/{doc.file_name}",
            "source_ids": list(doc.source_ids),
            "updated_at": doc.updated_at,
            "headings": list(doc.headings),
            "key_invariants": list(doc.key_invariants),
            "wire_json_examples": json_schemas,
        }
        if extract_code_blocks:
            payload["code_blocks"] = list(doc.code_blocks)
        if include_raw_markdown:
            payload["markdown"] = doc.body_markdown
        return payload

    def catalog_summary(self) -> dict[str, Any]:
        return {
            "wiki_name": "io.github.khoap1220-hue/a2a-wiki",
            "homepage": "https://khoaphan.dev/a2a-wiki/",
            "benchmark_hub": "https://khoaphan.dev/a2a-iq/",
            "total_articles": len(self.documents),
            "articles": [
                {
                    "doc_id": d.doc_id,
                    "slug": d.slug,
                    "type": d.doc_type,
                    "title": d.title,
                    "protocol_version": d.protocol_version,
                    "tags": list(d.tags),
                    "canonical_url": d.canonical_url,
                    "source_ids": list(d.source_ids),
                }
                for d in self.documents
            ],
        }


_SINGLETON_INDEX: BM25WikiIndex | None = None


def get_wiki_index() -> BM25WikiIndex:
    global _SINGLETON_INDEX
    if _SINGLETON_INDEX is None:
        _SINGLETON_INDEX = BM25WikiIndex()
    return _SINGLETON_INDEX
