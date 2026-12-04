"""Command-line interface (`a2a-wiki`) for offline BM25 search, hallucination linting, and selftests."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

from . import __version__  # noqa: E402
from .bm25_engine import get_wiki_index  # noqa: E402
from .comparisons import COMPARISON_MATRICES, compare_protocols  # noqa: E402
from .frontmatter_graph import validate_frontmatter_graph  # noqa: E402
from .hallucination_linter import check_hallucinations  # noqa: E402
from .mcp_server import MCP_PROMPTS, MCP_RESOURCES, MCP_TOOLS, serve_stdio  # noqa: E402
from .recipes import RECIPE_META, get_code_recipe  # noqa: E402


def run_selftest() -> dict[str, Any]:
    """Execute deterministic end-to-end verification of BM25 index, DAG validator, linter, and recipes."""
    t0 = time.perf_counter()
    graph = validate_frontmatter_graph(strict_coverage=True)
    idx = get_wiki_index()
    s_res = idx.search("S4-REJECT-005 ProtoJSON AgentCard", limit=3)
    top_id = s_res["results"][0]["doc_id"] if s_res["results"] else ""
    cmp_res = compare_protocols("a2a-v1.0.1-vs-mcp-2026")
    lint_bad = check_hallucinations('{"method": "message/send", "params": {"role": "user", "amount": 0.25}}')
    lint_good = check_hallucinations('{"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": {"role": "ROLE_USER", "parts": [{"text": "ok"}]}}}')
    recipes_ok = all(get_code_recipe(rid)["found"] for rid in RECIPE_META)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    passed = (
        graph["valid"] is True
        and graph["total_documents"] >= 20
        and top_id == "SPEC-005-s4-reject-005-protojson-strict-conformance"
        and cmp_res["found"] is True
        and lint_bad["finding_count"] >= 3
        and lint_good["passed"] is True
        and recipes_ok is True
    )
    return {
        "passed": passed,
        "version": __version__,
        "articles_count": graph["total_documents"],
        "counts_by_type": graph["counts_by_type"],
        "tools_count": len(MCP_TOOLS),
        "prompts_count": len(MCP_PROMPTS),
        "resources_count": len(MCP_RESOURCES),
        "comparisons_count": len(COMPARISON_MATRICES),
        "recipes_count": len(RECIPE_META),
        "selftest_ms": elapsed_ms,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="a2a-wiki",
        description="Offline BM25 A2A v1.0.1, Anthropic .mcpb v0.3 & x402/AP2 Reference Wiki MCP Server.",
    )
    parser.add_argument("--version", "-V", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("serve", help="Run the MCP stdio server (default when no subcommand is given).")

    p_self = sub.add_parser("selftest", help="Run deterministic offline BM25, DAG & linter self-tests.")
    p_self.add_argument("--json", action="store_true", help="Emit JSON report.")

    p_search = sub.add_parser("search", help="Run BM25 full-text search across bundled A2A/MCPB docs.")
    p_search.add_argument("query", help="Search query string.")
    p_search.add_argument("--limit", type=int, default=5, help="Max results (default: 5).")

    p_graph = sub.add_parser("validate-graph", help="Validate RAW -> SPEC -> TECH frontmatter graph.")
    p_graph.add_argument("--wiki-dir", default="", help="Optional custom wiki directory path.")

    p_lint = sub.add_parser("lint", help="Check a JSON/code file for A2A v0.3 / MCPB / x402 hallucinations.")
    p_lint.add_argument("file_path", type=Path, help="Path to file to lint.")

    args = parser.parse_args(argv)
    if args.cmd in (None, "serve"):
        return serve_stdio()

    if args.cmd == "selftest":
        rep = run_selftest()
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            status = "PASS" if rep["passed"] else "FAIL"
            print(f"Selftest: {status} (v{rep['version']}, articles={rep['articles_count']}, {rep['selftest_ms']}ms)")
        return 0 if rep["passed"] else 1

    if args.cmd == "search":
        res = get_wiki_index().search(args.query, limit=args.limit)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "validate-graph":
        res = validate_frontmatter_graph(args.wiki_dir or None, strict_coverage=True)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["valid"] else 1

    if args.cmd == "lint":
        text = args.file_path.read_text(encoding="utf-8")
        res = check_hallucinations(text)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["passed"] else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
