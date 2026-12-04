"""Post-Cutoff LLM Hallucination Linter (`wiki_check_hallucination`).

Detects A2A `v0.3` legacy wire payloads, `S4-REJECT-005` unknown root fields, `.mcpb` `v0.3`
`${__dirname}` omissions, `server.json` description overflows, `x402` IEEE-754 float amounts,
JWS `alg: none` downgrades, and vulnerable MCP package versions.
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

V03_RPC_METHODS_RE = re.compile(
    r"""['"](message/send|message/stream|tasks/send|tasks/sendSubscribe|tasks/get|tasks/cancel|tasks/resubscribe|agent/authenticatedExtendedCard)['"]"""
)
V03_METHOD_FIX_MAP: dict[str, str] = {
    "message/send": "SendMessage",
    "tasks/send": "SendMessage",
    "message/stream": "SendStreamingMessage",
    "tasks/sendSubscribe": "SendStreamingMessage",
    "tasks/get": "GetTask",
    "tasks/cancel": "CancelTask",
    "tasks/resubscribe": "SubscribeToTask",
    "agent/authenticatedExtendedCard": "GetExtendedAgentCard",
}

LOWERCASE_ROLE_RE = re.compile(r"""['"]role['"]\s*:\s*['"](user|agent|assistant)['"]""")
LOWERCASE_TASK_STATE_RE = re.compile(
    r"""['"]state['"]\s*:\s*['"](submitted|working|input-required|input_required|completed|canceled|cancelled|failed|rejected|auth-required)['"]"""
)
DISCRIMINATED_PART_RE = re.compile(
    r"""['"](?:kind|type)['"]\s*:\s*['"](?:text|file|data)['"]"""
)
LEGACY_WELL_KNOWN_RE = re.compile(r"""/\.well-known/agent\.json\b""")

FORBIDDEN_CARD_ROOT_KEYS: dict[str, str] = {
    "homepage": "Replace root 'homepage' with 'documentationUrl' or 'provider.url' (S4-REJECT-005).",
    "license": "Remove root 'license' or move into 'capabilities.extensions[].params' (S4-REJECT-005).",
    "repository": "Replace root 'repository' with 'documentationUrl' (S4-REJECT-005).",
    "author": "Replace root 'author' with 'provider: {\"organization\": ..., \"url\": ...}' (S4-REJECT-005).",
    "url": "Move root 'url' into 'supportedInterfaces: [{\"url\": ..., \"protocolBinding\": \"JSONRPC\", \"protocolVersion\": \"1.0\"}]' (S4-REJECT-005).",
    "preferredTransport": "Remove 'preferredTransport'; order preferred binding first in 'supportedInterfaces[]' (S4-REJECT-005).",
    "protocolVersion": "Move root 'protocolVersion' inside each 'supportedInterfaces[]' entry (S4-REJECT-005).",
}

FLOAT_X402_JSON_RE = re.compile(
    r"""['"](?:amount|maxAmountRequired|totalMinor|perTransactionMaxMinor|amountMinor)['"]\s*:\s*(-?\d+\.\d+)"""
)
FLOAT_X402_CODE_RE = re.compile(
    r"""(?:\bfloat\s*\(\s*[A-Za-z_]*amount[A-Za-z0-9_]*\s*\)|\b[A-Za-z_]*amount[A-Za-z0-9_]*\s*\*\s*0\.\d+|\b0\.\d+\s*\*\s*[A-Za-z_]*amount[A-Za-z0-9_]*)"""
)
JWS_INSECURE_ALG_RE = re.compile(r"""['"]alg['"]\s*:\s*['"](none|HS256|HS384|HS512)['"]""", re.IGNORECASE)
VULN_MCP_REMOTE_RE = re.compile(r"""['"]mcp-remote['"]\s*:\s*['"][^'"]*?\b0\.(?:0\.\d+|1\.(?:[0-9]|1[0-5]))\b""")
VULN_INSPECTOR_RE = re.compile(
    r"""['"]@modelcontextprotocol/inspector['"]\s*:\s*['"][^'"]*?\b0\.(?:[0-9]|1[0-3]|14\.0)\b"""
)


def _line_of_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, max(offset, 0)) + 1


def _make_finding(
    *,
    rule_id: str,
    severity: str,
    line: int,
    hallucination: str,
    fix: str,
    doc_id: str,
    slug: str,
) -> dict[str, Any]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "line": line,
        "hallucination": hallucination,
        "fix": fix,
        "doc_id": doc_id,
        "canonical_url": f"https://khoaphan.dev/a2a-wiki/{slug}/",
    }


def check_hallucinations(snippet: str, artifact_hint: str = "auto") -> dict[str, Any]:
    """Lint an LLM-generated JSON payload or code snippet for post-cutoff A2A/MCPB/x402 traps."""
    findings: list[dict[str, Any]] = []
    hint = artifact_hint.strip().lower()

    # Try JSON parse when snippet looks like JSON
    parsed_json: dict[str, Any] | None = None
    stripped = snippet.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                parsed_json = obj
        except json.JSONDecodeError:
            parsed_json = None

    is_mcpb_manifest = bool(
        hint in {"mcpb", "manifest", "manifest.json"}
        or (
            parsed_json is not None
            and (
                "manifest_version" in parsed_json
                or "dxt_version" in parsed_json
                or "mcp_config" in json.dumps(parsed_json)
            )
        )
        or '"mcp_config"' in snippet
        or '"dxt_version"' in snippet
    )
    is_server_json = bool(
        hint in {"server.json", "mcp-registry"}
        or (
            parsed_json is not None
            and (
                "server.schema.json" in str(parsed_json.get("$schema", ""))
                or ("packages" in parsed_json and "registryType" in json.dumps(parsed_json))
            )
        )
    )
    is_agent_card = bool(
        hint in {"agent-card", "agent-card.json", "agentcard"}
        or (
            parsed_json is not None
            and not is_mcpb_manifest
            and not is_server_json
            and (
                "skills" in parsed_json
                or "supportedInterfaces" in parsed_json
                or "defaultInputModes" in parsed_json
                or "capabilities" in parsed_json
            )
        )
    )

    # 1. Legacy v0.3 slash-delimited JSON-RPC method names
    for m in V03_RPC_METHODS_RE.finditer(snippet):
        bad_method = m.group(1)
        replacement = V03_METHOD_FIX_MAP.get(bad_method, "SendMessage")
        findings.append(
            _make_finding(
                rule_id="HAL-A2A-001",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"Legacy A2A v0.3 JSON-RPC method {bad_method!r} was removed in v1.0.1.",
                fix=f"Use PascalCase A2A v1.0.1 method {replacement!r}.",
                doc_id="SPEC-002-a2a-v101-jsonrpc-methods-and-streaming",
                slug="spec-002-a2a-v101-jsonrpc-methods-and-streaming",
            )
        )

    # 2. ProtoJSON enum & Part oneof hallucinations (skip MCP prompts role="user" unless A2A context)
    is_mcp_prompt_only = ("prompts/get" in snippet or '"messages"' in snippet) and not (
        "SendMessage" in snippet
        or "message/send" in snippet
        or "parts" in snippet
        or "contextId" in snippet
        or "messageId" in snippet
        or hint.startswith("a2a")
    )
    if not is_mcp_prompt_only:
        for m in LOWERCASE_ROLE_RE.finditer(snippet):
            bad_role = m.group(1)
            norm_role = "ROLE_USER" if bad_role == "user" else "ROLE_AGENT"
            findings.append(
                _make_finding(
                    rule_id="HAL-A2A-002",
                    severity="HIGH",
                    line=_line_of_offset(snippet, m.start()),
                    hallucination=f"Lowercase role {bad_role!r} fails strict A2A v1.0.1 ProtoJSON enum parsing.",
                    fix=f"Use SCREAMING_SNAKE_CASE ProtoJSON enum {norm_role!r}.",
                    doc_id="SPEC-003-a2a-protojson-enums-and-part-unions",
                    slug="spec-003-a2a-protojson-enums-and-part-unions",
                )
            )

    for m in LOWERCASE_TASK_STATE_RE.finditer(snippet):
        bad_state = m.group(1)
        norm_state = "TASK_STATE_" + bad_state.upper().replace("-", "_").replace("CANCELLED", "CANCELED")
        findings.append(
            _make_finding(
                rule_id="HAL-A2A-002",
                severity="HIGH",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"Legacy v0.3 task state {bad_state!r} fails A2A v1.0.1 ProtoJSON parsing.",
                fix=f"Use {norm_state!r}.",
                doc_id="SPEC-003-a2a-protojson-enums-and-part-unions",
                slug="spec-003-a2a-protojson-enums-and-part-unions",
            )
        )

    if '"parts"' in snippet or "'parts'" in snippet or hint.startswith("a2a"):
        for m in DISCRIMINATED_PART_RE.finditer(snippet):
            findings.append(
                _make_finding(
                    rule_id="HAL-A2A-002",
                    severity="CRITICAL",
                    line=_line_of_offset(snippet, m.start()),
                    hallucination=f"Discriminated v0.3 Part tag ({m.group(0)}) triggers S4-REJECT-005 unknown field error.",
                    fix="Flatten Part oneof directly to {'text': '...'}, {'raw': '...'}, {'url': '...'}, or {'data': {...}}.",
                    doc_id="SPEC-003-a2a-protojson-enums-and-part-unions",
                    slug="spec-003-a2a-protojson-enums-and-part-unions",
                )
            )

    # 3. S4-REJECT-005 AgentCard forbidden root fields & legacy well-known URI
    for m in LEGACY_WELL_KNOWN_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-A2A-003",
                severity="HIGH",
                line=_line_of_offset(snippet, m.start()),
                hallucination="Legacy discovery path '/.well-known/agent.json' is deprecated in A2A v1.0.1.",
                fix="Serve strict v1.0.1 AgentCard at '/.well-known/agent-card.json'.",
                doc_id="SPEC-001-a2a-v101-agent-card-schema",
                slug="spec-001-a2a-v101-agent-card-schema",
            )
        )

    if is_agent_card and parsed_json is not None:
        for bad_key, fix_msg in FORBIDDEN_CARD_ROOT_KEYS.items():
            if bad_key in parsed_json:
                key_match = re.search(rf"""['"]{re.escape(bad_key)}['"]\s*:""", snippet)
                line_no = _line_of_offset(snippet, key_match.start()) if key_match else 1
                findings.append(
                    _make_finding(
                        rule_id="HAL-A2A-003",
                        severity="CRITICAL",
                        line=line_no,
                        hallucination=f"Forbidden root key {bad_key!r} on A2A v1.0.1 AgentCard violates S4-REJECT-005.",
                        fix=fix_msg,
                        doc_id="SPEC-005-s4-reject-005-protojson-strict-conformance",
                        slug="spec-005-s4-reject-005-protojson-strict-conformance",
                    )
                )

    # 4. Anthropic .mcpb v0.3 manifest & server.json hallucinations
    if is_mcpb_manifest:
        if parsed_json is not None:
            if "dxt_version" in parsed_json or parsed_json.get("manifest_version") in {"0.1", "0.2"}:
                findings.append(
                    _make_finding(
                        rule_id="HAL-MCPB-004",
                        severity="CRITICAL",
                        line=1,
                        hallucination="Deprecated .dxt / manifest_version < 0.3 detected in MCP bundle manifest.",
                        fix="Set '\"manifest_version\": \"0.3\"' in manifest.json.",
                        doc_id="SPEC-006-mcpb-v03-manifest-and-packaging",
                        slug="spec-006-mcpb-v03-manifest-and-packaging",
                    )
                )
            mcp_cfg = (parsed_json.get("server") or {}).get("mcp_config") or {}
            args = mcp_cfg.get("args")
            if isinstance(args, list):
                script_args = [str(a) for a in args if str(a).endswith((".py", ".js", ".cjs", ".mjs"))]
                for sa in script_args:
                    if "${__dirname}" not in sa:
                        findings.append(
                            _make_finding(
                                rule_id="HAL-MCPB-004",
                                severity="CRITICAL",
                                line=1,
                                hallucination=f"Bare script path {sa!r} in mcp_config.args lacks '${{__dirname}}' and crashes from external host cwd.",
                                fix=f"Prefix entry script with '${{__dirname}}/' (e.g. [\"-B\", \"${{__dirname}}/{sa.lstrip('./')}\"]).",
                                doc_id="SPEC-006-mcpb-v03-manifest-and-packaging",
                                slug="spec-006-mcpb-v03-manifest-and-packaging",
                            )
                        )
        else:
            bare_args_match = re.search(
                r"""['"]args['"]\s*:\s*\[\s*(?:['"]-B['"]\s*,\s*)?['"](?!\$\{__dirname\})([^'"]+\.(?:py|js|cjs|mjs))['"]""",
                snippet,
            )
            if bare_args_match:
                bad_script = bare_args_match.group(1)
                findings.append(
                    _make_finding(
                        rule_id="HAL-MCPB-004",
                        severity="CRITICAL",
                        line=_line_of_offset(snippet, bare_args_match.start()),
                        hallucination=f"Bare script path {bad_script!r} in .mcpb args lacks '${{__dirname}}'.",
                        fix=f"Use '${{__dirname}}/{bad_script}' so Claude Desktop resolves the unpacked bundle path.",
                        doc_id="SPEC-006-mcpb-v03-manifest-and-packaging",
                        slug="spec-006-mcpb-v03-manifest-and-packaging",
                    )
                )

    if is_server_json and parsed_json is not None:
        desc = str(parsed_json.get("description", ""))
        if len(desc) > 100:
            findings.append(
                _make_finding(
                    rule_id="HAL-MCPB-005",
                    severity="HIGH",
                    line=1,
                    hallucination=f"server.json description is {len(desc)} chars (> 100-char MCP Registry hard limit).",
                    fix="Shorten server.json 'description' to <= 100 characters.",
                    doc_id="SPEC-007-mcp-registry-server-json-and-oidc",
                    slug="spec-007-mcp-registry-server-json-and-oidc",
                )
            )

    # 5. x402 / AP2 IEEE-754 float traps
    for m in FLOAT_X402_JSON_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-X402-006",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"IEEE-754 float payment amount ({m.group(0)}) causes rounding drift and signature mismatch in x402/AP2.",
                fix="Encode exact atomic minor units as a base-10 integer string (e.g. '\"250000\"' for 0.25 USDC at 6 decimals).",
                doc_id="SPEC-008-x402-http-402-micropayments",
                slug="spec-008-x402-http-402-micropayments",
            )
        )

    for m in FLOAT_X402_CODE_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-X402-006",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"IEEE-754 floating-point fee/amount arithmetic ({m.group(0)}) violates x402 integer minor-unit invariants.",
                fix="Parse via Decimal and compute basis points with integer floor division: (amount_minor * (10_000 - fee_bps)) // 10_000.",
                doc_id="TECH-006-x402-minor-unit-and-nonce-guard",
                slug="tech-006-x402-minor-unit-and-nonce-guard",
            )
        )

    # 6. JWS alg: none / symmetric HS256 downgrade
    for m in JWS_INSECURE_ALG_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-JWS-007",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"Insecure or symmetric JWS algorithm ({m.group(0)}) forbidden on A2A AgentCard signatures.",
                fix="Enforce asymmetric '\"alg\": \"EdDSA\"' (RFC 8032 Ed25519) over RFC 8785 JCS canonical bytes.",
                doc_id="SPEC-004-rfc8785-jcs-and-ed25519-agent-card-jws",
                slug="spec-004-rfc8785-jcs-and-ed25519-agent-card-jws",
            )
        )

    # 7. Known vulnerable MCP packages
    for m in VULN_MCP_REMOTE_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-SEC-008",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"Vulnerable mcp-remote version ({m.group(0)}) affected by CVE-2025-6514 (CVSS 9.6 OS command injection).",
                fix="Upgrade to 'mcp-remote >= 0.1.16'.",
                doc_id="SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
                slug="spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
            )
        )

    for m in VULN_INSPECTOR_RE.finditer(snippet):
        findings.append(
            _make_finding(
                rule_id="HAL-SEC-008",
                severity="CRITICAL",
                line=_line_of_offset(snippet, m.start()),
                hallucination=f"Vulnerable @modelcontextprotocol/inspector ({m.group(0)}) affected by CVE-2025-49596 (CVSS 9.4 RCE).",
                fix="Upgrade to '@modelcontextprotocol/inspector >= 0.14.1'.",
                doc_id="SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
                slug="spec-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix",
            )
        )

    cited_urls = sorted({f["canonical_url"] for f in findings})
    return {
        "passed": len(findings) == 0,
        "finding_count": len(findings),
        "detected_context": {
            "is_agent_card": is_agent_card,
            "is_mcpb_manifest": is_mcpb_manifest,
            "is_server_json": is_server_json,
        },
        "findings": findings,
        "cited_articles": cited_urls,
    }
