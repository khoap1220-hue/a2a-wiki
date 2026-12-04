"""Spec-Compliant Zero-Dependency `stdio` MCP Server (`a2a-wiki-server`).

Exposes:
- 6 Read-Only Tools (`readOnlyHint=True`): `wiki_search`, `wiki_get_article`,
  `wiki_compare_protocols`, `wiki_check_hallucination`, `wiki_get_code_recipe`,
  `wiki_validate_frontmatter_graph`.
- 3 Slash Prompts: `ground-llm-on-a2a-v1`, `check-code-for-a2a-v03-hallucinations`,
  `compare-a2a-vs-mcp-architecture`.
- 3 Built-in Resources: `a2a-wiki://index/catalog`,
  `a2a-wiki://cheatsheet/v1.0.1-wire-format`, `a2a-wiki://cheatsheet/mcpb-v0.3-manifest`.

Supports both newline-delimited JSON-RPC 2.0 (`2025-03-26` / `2026-07-28`) and `Content-Length` framed stdio.
"""

from __future__ import annotations

import json
import os
import sys

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, BinaryIO

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

from . import __version__  # noqa: E402

SUPPORTED_PROTOCOLS: frozenset[str] = frozenset(
    {"2024-11-05", "2025-03-26", "2025-06-18", "2026-07-28"}
)
DEFAULT_PROTOCOL = "2025-03-26"

READONLY_ANNOTATIONS: dict[str, Any] = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "wiki_search",
        "description": (
            "Sub-millisecond offline BM25 full-text and tag search across 24 bundled A2A v1.0.1, "
            "Anthropic .mcpb v0.3, RFC 8785 JCS, x402, AP2, FastA2A, a2a-adapter, and CVE security "
            "reference articles. Returns ranked snippets, doc_id, canonical_url, and key invariants."
        ),
        "annotations": {
            "title": "Search A2A v1.0.1 & MCPB Wiki (BM25)",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "query": {
                    "type": "string",
                    "default": "",
                    "description": "Technical search query (e.g. 'S4-REJECT-005', 'SendMessage v1.0.1', 'mcpb dirname', 'x402 minor units').",
                },
                "doc_type": {
                    "type": "string",
                    "enum": ["", "RAW", "SPEC", "TECH"],
                    "default": "",
                    "description": "Optional lane filter: RAW (changelogs), SPEC (normative specs), or TECH (code guides).",
                },
                "tag": {
                    "type": "string",
                    "default": "",
                    "description": "Optional exact tag filter (e.g. 'ed25519', 'x402', 'ap2', 'mcpb', 'protojson').",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 25,
                    "default": 5,
                    "description": "Maximum number of ranked articles to return (1..25).",
                },
            },
        },
    },
    {
        "name": "wiki_get_article",
        "description": (
            "Retrieve the complete Markdown specification, wire-format JSON examples, key invariants, "
            "and copy-paste Python/TypeScript reference code for any bundled doc_id, filename slug, "
            "or topic alias (e.g. 'SPEC-001-a2a-v101-agent-card-schema', 'agent-card', 's4-reject-005', 'x402', 'ap2', 'mcpb')."
        ),
        "annotations": {
            "title": "Get Full A2A / MCPB Wiki Article",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["identifier"],
            "properties": {
                "identifier": {
                    "type": "string",
                    "description": "Document ID, wiki filename slug, or short topic alias.",
                },
                "include_raw_markdown": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include full Markdown body text in the response.",
                },
                "extract_code_blocks": {
                    "type": "boolean",
                    "default": True,
                    "description": "Extract fenced JSON/Python/TypeScript code blocks as structured arrays.",
                },
            },
        },
    },
    {
        "name": "wiki_compare_protocols",
        "description": (
            "Return a structured side-by-side protocol comparison matrix and Markdown table for: "
            "'a2a-v1.0.1-vs-mcp-2026', 'a2a-v0.3-vs-a2a-v1.0.1', 'x402-vs-ap2-vs-stripe-webhooks', "
            "or 'mcpb-v0.2-vs-mcpb-v0.3'."
        ),
        "annotations": {
            "title": "Compare A2A, MCP, MCPB & Payment Protocols",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["comparison"],
            "properties": {
                "comparison": {
                    "type": "string",
                    "description": (
                        "Comparison selector: 'a2a-v1.0.1-vs-mcp-2026', 'a2a-v0.3-vs-a2a-v1.0.1', "
                        "'x402-vs-ap2-vs-stripe-webhooks', or 'mcpb-v0.2-vs-mcpb-v0.3'."
                    ),
                },
            },
        },
    },
    {
        "name": "wiki_check_hallucination",
        "description": (
            "Deterministically lint an LLM-generated A2A JSON payload, AgentCard, .mcpb manifest.json, "
            "server.json, or code snippet for post-cutoff hallucinations (e.g. 'message/send' instead of "
            "'SendMessage', lowercase 'role': 'user' instead of 'ROLE_USER', root 'homepage'/'license' "
            "breaking S4-REJECT-005, bare args without '${__dirname}' in .mcpb, or IEEE-754 float amounts in x402)."
        ),
        "annotations": {
            "title": "Lint Snippet for Post-Cutoff A2A / MCPB Hallucinations",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["snippet"],
            "properties": {
                "snippet": {
                    "type": "string",
                    "description": "JSON payload, manifest, or Python/TypeScript snippet to audit.",
                },
                "artifact_hint": {
                    "type": "string",
                    "default": "auto",
                    "description": "Optional context hint: 'auto', 'agent-card', 'a2a-rpc', 'mcpb', 'server.json', or 'x402'.",
                },
            },
        },
    },
    {
        "name": "wiki_get_code_recipe",
        "description": (
            "Return production-tested zero-dependency code recipes: 'python-ed25519-agent-card-signer', "
            "'ts-esbuild-offline-mcpb', 'sqlite-wal-idempotent-webhook', 'x402-minor-unit-guard', or "
            "'a2a-to-mcp-skill-bridge'."
        ),
        "annotations": {
            "title": "Get Zero-Dependency Production Code Recipe",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["recipe_id"],
            "properties": {
                "recipe_id": {
                    "type": "string",
                    "enum": [
                        "python-ed25519-agent-card-signer",
                        "ts-esbuild-offline-mcpb",
                        "sqlite-wal-idempotent-webhook",
                        "x402-minor-unit-guard",
                        "a2a-to-mcp-skill-bridge",
                    ],
                    "description": "Identifier of the production zero-dep recipe to retrieve.",
                },
            },
        },
    },
    {
        "name": "wiki_validate_frontmatter_graph",
        "description": (
            "Run deterministic RAW -> SPEC -> TECH YAML frontmatter, source_ids DAG traceability, "
            "broken relative link, and zero-secret verification across bundled or custom wiki/ directories."
        ),
        "annotations": {
            "title": "Validate RAW -> SPEC -> TECH Wiki Frontmatter Graph",
            **READONLY_ANNOTATIONS,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "wiki_dir": {
                    "type": "string",
                    "default": "",
                    "description": "Optional directory path to validate; defaults to the bundled 24-article a2a-wiki corpus.",
                },
                "strict_coverage": {
                    "type": "boolean",
                    "default": True,
                    "description": "Require every RAW doc to have >=1 SPEC child and every SPEC doc to have >=1 TECH child.",
                },
            },
        },
    },
]

MCP_PROMPTS: list[dict[str, Any]] = [
    {
        "name": "ground-llm-on-a2a-v1",
        "description": "Ground your coding agent on strict A2A v1.0.1 ProtoJSON, Ed25519 JCS, and S4-REJECT-005 before writing code.",
        "arguments": [
            {"name": "feature_goal", "description": "A2A feature or integration you are building", "required": False},
        ],
    },
    {
        "name": "check-code-for-a2a-v03-hallucinations",
        "description": "Audit generated A2A JSON-RPC, AgentCard, .mcpb manifest, or x402 payment code for post-cutoff hallucinations.",
        "arguments": [
            {"name": "code_or_json", "description": "Generated JSON or code snippet to lint", "required": False},
        ],
    },
    {
        "name": "compare-a2a-vs-mcp-architecture",
        "description": "Decide cleanly between MCP 2026 tools (.mcpb), A2A v1.0.1 remote skills, x402 micropayments, and AP2 mandates.",
        "arguments": [
            {"name": "system_context", "description": "Brief summary of your multi-agent or IDE tool architecture", "required": False},
        ],
    },
]

MCP_RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "a2a-wiki://index/catalog",
        "name": "A2A & MCPB Engineering Wiki Complete Catalog",
        "description": "Machine-readable index of all 24 bundled RAW, SPEC, and TECH reference articles with canonical URLs.",
        "mimeType": "application/json",
    },
    {
        "uri": "a2a-wiki://cheatsheet/v1.0.1-wire-format",
        "name": "A2A v1.0.1 Strict ProtoJSON Wire-Format Cheatsheet",
        "description": "Quick-reference JSON templates for /.well-known/agent-card.json, SendMessage, ROLE_USER, TASK_STATE_*, and S4-REJECT-005.",
        "mimeType": "application/json",
    },
    {
        "uri": "a2a-wiki://cheatsheet/mcpb-v0.3-manifest",
        "name": "Anthropic .mcpb v0.3 & Official MCP Registry server.json Cheatsheet",
        "description": "Canonical manifest_version 0.3 (${__dirname}) and server.json (<=100 char description + GitHub OIDC) reference.",
        "mimeType": "application/json",
    },
]


def _render_prompt_text(prompt_name: str, arguments: dict[str, Any]) -> str | None:
    if prompt_name == "ground-llm-on-a2a-v1":
        goal = str(arguments.get("feature_goal") or "A2A v1.0.1 service and signed AgentCard")
        return (
            f"Before writing any code for `{goal}`, ground strictly on A2A v1.0.1:\n"
            "1. Call `wiki_search` for relevant specs (`agent-card`, `SendMessage`, `S4-REJECT-005`, `x402`, or `mcpb`).\n"
            "2. Call `wiki_get_article` on `SPEC-001-a2a-v101-agent-card-schema`, `SPEC-002-a2a-v101-jsonrpc-methods-and-streaming`, and `SPEC-005-s4-reject-005-protojson-strict-conformance`.\n"
            "3. Retrieve zero-dep implementation templates with `wiki_get_code_recipe`.\n"
            "4. Run `wiki_check_hallucination` on every generated JSON payload and code block so `finding_count == 0`."
        )
    if prompt_name == "check-code-for-a2a-v03-hallucinations":
        snippet = str(arguments.get("code_or_json") or "<paste A2A JSON, manifest.json, or x402 snippet>")
        return (
            "Audit the following snippet for post-training-cutoff A2A v0.3, S4-REJECT-005, .mcpb v0.3, and x402 float hallucinations:\n\n"
            f"```\n{snippet}\n```\n\n"
            "1. Pass the exact snippet to `wiki_check_hallucination`.\n"
            "2. For every finding returned, fetch its normative spec via `wiki_get_article` and rewrite the code cleanly."
        )
    if prompt_name == "compare-a2a-vs-mcp-architecture":
        ctx = str(arguments.get("system_context") or "hybrid IDE tools + remote multi-agent workflows")
        return (
            f"Evaluate the protocol boundaries for `{ctx}`:\n"
            "1. Call `wiki_compare_protocols` with `a2a-v1.0.1-vs-mcp-2026` and `x402-vs-ap2-vs-stripe-webhooks`.\n"
            "2. Recommend where to use local `.mcpb` v0.3 stdio tools vs horizontal A2A v1.0.1 `SendMessage` peers, citing canonical `https://khoaphan.dev/a2a-wiki/` specs."
        )
    return None


def _read_builtin_resource(uri: str) -> dict[str, Any] | None:
    if uri == "a2a-wiki://index/catalog":
        from .bm25_engine import get_wiki_index

        return get_wiki_index().catalog_summary()

    if uri == "a2a-wiki://cheatsheet/v1.0.1-wire-format":
        return {
            "protocol": "A2A v1.0.1",
            "discovery_path": "/.well-known/agent-card.json",
            "jwks_path": "/.well-known/jwks.json",
            "normative_rpc_methods": [
                "SendMessage",
                "SendStreamingMessage",
                "GetTask",
                "ListTasks",
                "CancelTask",
                "SubscribeToTask",
                "GetExtendedAgentCard",
            ],
            "forbidden_v03_methods": [
                "message/send",
                "message/stream",
                "tasks/send",
                "tasks/sendSubscribe",
                "tasks/get",
                "tasks/cancel",
            ],
            "role_enums": ["ROLE_USER", "ROLE_AGENT"],
            "task_state_enums": [
                "TASK_STATE_SUBMITTED",
                "TASK_STATE_WORKING",
                "TASK_STATE_INPUT_REQUIRED",
                "TASK_STATE_AUTH_REQUIRED",
                "TASK_STATE_COMPLETED",
                "TASK_STATE_FAILED",
                "TASK_STATE_CANCELED",
                "TASK_STATE_REJECTED",
            ],
            "part_oneof_examples": [
                {"text": "Hello A2A v1.0.1"},
                {"data": {"invoiceMinor": "250000"}, "mediaType": "application/json"},
                {"url": "https://example.com/spec.pdf", "mediaType": "application/pdf"},
            ],
            "s4_reject_005_forbidden_card_root_keys": [
                "homepage",
                "license",
                "repository",
                "author",
                "url",
                "preferredTransport",
                "protocolVersion",
            ],
            "canonical_docs": "https://khoaphan.dev/a2a-wiki/",
        }

    if uri == "a2a-wiki://cheatsheet/mcpb-v0.3-manifest":
        return {
            "manifest_version": "0.3",
            "required_launcher_pattern": {
                "command": "python",
                "args": ["-B", "${__dirname}/a2a_wiki_launcher.py"],
            },
            "registry_schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
            "registry_hard_limits": {
                "name_prefix": "io.github.<github_owner>/<repo_name>",
                "description_max_chars": 100,
                "icon_format": "256x256 RGBA PNG",
                "package_integrity": "lowercase 64-char SHA-256 hex matching GitHub Release .mcpb asset",
            },
            "canonical_docs": "https://khoaphan.dev/a2a-wiki/spec-006-mcpb-v03-manifest-and-packaging/",
        }

    return None


def _dispatch_tool_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "wiki_search":
        from .bm25_engine import get_wiki_index

        return get_wiki_index().search(
            query=str(arguments.get("query", "")),
            doc_type=str(arguments.get("doc_type", "")),
            tag=str(arguments.get("tag", "")),
            limit=int(arguments.get("limit", 5)),
        )

    if name == "wiki_get_article":
        from .bm25_engine import get_wiki_index

        if "identifier" not in arguments or not str(arguments["identifier"]).strip():
            raise ValueError("Missing required parameter 'identifier'")
        return get_wiki_index().get_article(
            identifier=str(arguments["identifier"]),
            include_raw_markdown=bool(arguments.get("include_raw_markdown", True)),
            extract_code_blocks=bool(arguments.get("extract_code_blocks", True)),
        )

    if name == "wiki_compare_protocols":
        from .comparisons import compare_protocols

        if "comparison" not in arguments or not str(arguments["comparison"]).strip():
            raise ValueError("Missing required parameter 'comparison'")
        return compare_protocols(str(arguments["comparison"]))

    if name == "wiki_check_hallucination":
        from .hallucination_linter import check_hallucinations

        if "snippet" not in arguments:
            raise ValueError("Missing required parameter 'snippet'")
        return check_hallucinations(
            snippet=str(arguments["snippet"]),
            artifact_hint=str(arguments.get("artifact_hint", "auto")),
        )

    if name == "wiki_get_code_recipe":
        from .recipes import get_code_recipe

        if "recipe_id" not in arguments or not str(arguments["recipe_id"]).strip():
            raise ValueError("Missing required parameter 'recipe_id'")
        return get_code_recipe(str(arguments["recipe_id"]))

    if name == "wiki_validate_frontmatter_graph":
        from .frontmatter_graph import validate_frontmatter_graph

        raw_dir = str(arguments.get("wiki_dir", "")).strip()
        return validate_frontmatter_graph(
            wiki_dir=raw_dir if raw_dir else None,
            strict_coverage=bool(arguments.get("strict_coverage", True)),
        )

    raise KeyError(f"Unknown tool: {name}")


def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request or notification."""
    method = msg.get("method")
    msg_id = msg.get("id")
    is_notification = "id" not in msg

    if is_notification or method == "notifications/initialized":
        return None

    params = msg.get("params") or {}
    if not isinstance(params, dict):
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
        }

    if method == "initialize":
        req_proto = str(params.get("protocolVersion") or DEFAULT_PROTOCOL)
        negotiated = req_proto if req_proto in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "prompts": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {
                    "name": "a2a-wiki",
                    "title": "A2A v1.0.1, MCPB & x402 Reference Wiki",
                    "version": __version__,
                },
                "instructions": (
                    "Use wiki_search and wiki_get_article to ground on A2A v1.0.1 ProtoJSON, "
                    ".mcpb v0.3, RFC 8785 JCS, x402, and AP2 before generating code, then run "
                    "wiki_check_hallucination to eliminate v0.3/float/manifest traps."
                ),
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = params.get("arguments") or {}
        if not isinstance(tool_args, dict):
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": "Tool arguments must be an object"},
            }
        try:
            output = _dispatch_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(output, indent=2, ensure_ascii=False)}],
                    "structuredContent": output,
                    "isError": False,
                },
            }
        except KeyError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": str(exc)},
            }
        except Exception as exc:
            err_payload = {"error": str(exc), "tool": tool_name}
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(err_payload, ensure_ascii=False)}],
                    "isError": True,
                },
            }

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": MCP_PROMPTS}}

    if method == "prompts/get":
        pname = str(params.get("name", ""))
        pargs = params.get("arguments") or {}
        rendered = _render_prompt_text(pname, pargs if isinstance(pargs, dict) else {})
        if rendered is None:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": f"Unknown prompt: {pname!r}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "description": f"Rendered A2A Wiki prompt: {pname}",
                "messages": [
                    {
                        "role": "user",
                        "content": {"type": "text", "text": rendered},
                    }
                ],
            },
        }

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": MCP_RESOURCES}}

    if method == "resources/templates/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"resourceTemplates": []}}

    if method == "resources/read":
        uri = str(params.get("uri", ""))
        res_data = _read_builtin_resource(uri)
        if res_data is None:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri!r}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(res_data, indent=2, ensure_ascii=False),
                    }
                ]
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _read_next_message(stream: BinaryIO) -> tuple[Any | None, bool]:
    """Read next JSON-RPC message supporting both newline-delimited JSON and `Content-Length` framing."""
    while True:
        first_line = stream.readline()
        if not first_line:
            return None, False
        stripped = first_line.strip()
        if not stripped:
            continue

        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr_line = stream.readline()
                if not hdr_line or hdr_line in (b"\r\n", b"\n"):
                    break
            payload = stream.read(length)
            if not payload:
                return None, True
            return json.loads(payload.decode("utf-8")), True

        return json.loads(stripped.decode("utf-8")), False


def _write_message(stream: BinaryIO, payload: dict[str, Any], framed: bool) -> None:
    encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if framed:
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        stream.write(header + encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Run the synchronous zero-dependency MCP `stdio` loop."""
    in_stream = stdin if stdin is not None else sys.stdin.buffer
    out_stream = stdout if stdout is not None else sys.stdout.buffer

    while True:
        try:
            msg, framed = _read_next_message(in_stream)
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            _write_message(out_stream, err_resp, False)
            continue

        if msg is None:
            return 0

        if isinstance(msg, list):
            responses = [r for item in msg if isinstance(item, dict) and (r := handle_jsonrpc_message(item)) is not None]
            if responses:
                encoded = json.dumps(responses, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                if framed:
                    out_stream.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
                else:
                    out_stream.write(encoded + b"\n")
                out_stream.flush()
            continue

        if not isinstance(msg, dict):
            _write_message(
                out_stream,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}},
                framed,
            )
            continue

        resp = handle_jsonrpc_message(msg)
        if resp is not None:
            _write_message(out_stream, resp, framed)


def main(argv: list[str] | None = None) -> int:
    """Entry point for `a2a-wiki-server`."""
    args = argv if argv is not None else sys.argv[1:]
    if "--version" in args or "-V" in args:
        print(f"a2a-wiki {__version__}")
        return 0
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
