"""Tests for `wiki_check_hallucination` (all post-cutoff traps) and `wiki_get_code_recipe`."""

from __future__ import annotations

from pathlib import Path

import pytest

from a2a_wiki.hallucination_linter import check_hallucinations
from a2a_wiki.recipes import RECIPE_META, get_code_recipe


def test_trap_1_v03_slash_methods_detected() -> None:
    bad_rpc = '{"jsonrpc": "2.0", "id": 1, "method": "message/send", "params": {}}'
    res = check_hallucinations(bad_rpc)
    assert res["passed"] is False
    assert any(f["rule_id"] == "HAL-A2A-001" and "SendMessage" in f["fix"] for f in res["findings"])


def test_trap_2_lowercase_role_state_and_discriminated_part_detected() -> None:
    bad_msg = (
        '{"method": "SendMessage", "params": {"message": {"role": "user", '
        '"parts": [{"kind": "text", "text": "hello"}], "state": "working"}}}'
    )
    res = check_hallucinations(bad_msg)
    assert res["passed"] is False
    rules = [f["rule_id"] for f in res["findings"]]
    assert rules.count("HAL-A2A-002") >= 3


def test_trap_3_s4_reject_005_forbidden_card_root_keys_and_legacy_uri() -> None:
    bad_card = (
        '{"name": "Demo", "url": "https://example.com/a2a", "homepage": "https://example.com", '
        '"license": "MIT", "skills": [{"id": "s1", "name": "S1", "description": "d", "tags": ["a"]}]}'
    )
    res = check_hallucinations(bad_card, artifact_hint="agent-card")
    assert res["passed"] is False
    s4_findings = [f for f in res["findings"] if f["rule_id"] == "HAL-A2A-003"]
    assert len(s4_findings) >= 3

    legacy_path = "GET https://example.com/.well-known/agent.json"
    res2 = check_hallucinations(legacy_path)
    assert any(f["rule_id"] == "HAL-A2A-003" for f in res2["findings"])


def test_trap_4_mcpb_bare_args_without_dirname_and_legacy_dxt() -> None:
    bad_manifest = (
        '{"manifest_version": "0.2", "name": "demo", "server": {"type": "python", '
        '"mcp_config": {"command": "python", "args": ["launcher.py"]}}}'
    )
    res = check_hallucinations(bad_manifest)
    assert res["passed"] is False
    mcpb_findings = [f for f in res["findings"] if f["rule_id"] == "HAL-MCPB-004"]
    assert len(mcpb_findings) >= 2
    assert any("${__dirname}" in f["fix"] for f in mcpb_findings)


def test_trap_5_x402_ieee754_float_amounts_and_fee_math_detected() -> None:
    bad_x402 = '{"x402Version": 2, "accepts": [{"amount": 0.25, "maxAmountRequired": 1.50}]}'
    res_json = check_hallucinations(bad_x402)
    assert res_json["passed"] is False
    assert any(f["rule_id"] == "HAL-X402-006" for f in res_json["findings"])

    bad_py = "net_payout = int(gross_amount * 0.975)\nval = float(amount_in)"
    res_py = check_hallucinations(bad_py)
    assert res_py["passed"] is False
    assert len([f for f in res_py["findings"] if f["rule_id"] == "HAL-X402-006"]) >= 2


def test_trap_6_server_json_over_100_chars_jws_alg_none_and_cves() -> None:
    overlong_server = (
        '{"$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json", '
        f'"description": "{"A" * 105}", "packages": [{{"registryType": "mcpb"}}]}}'
    )
    res_srv = check_hallucinations(overlong_server)
    assert any(f["rule_id"] == "HAL-MCPB-005" for f in res_srv["findings"])

    res_jws = check_hallucinations('{"alg": "none", "kid": "k1"}')
    assert any(f["rule_id"] == "HAL-JWS-007" for f in res_jws["findings"])

    res_cve = check_hallucinations('{"dependencies": {"mcp-remote": "0.1.12", "@modelcontextprotocol/inspector": "0.14.0"}}')
    assert len([f for f in res_cve["findings"] if f["rule_id"] == "HAL-SEC-008"]) == 2


def test_clean_v101_and_mcpb_v03_pass_with_zero_findings() -> None:
    clean_rpc = (
        '{"jsonrpc": "2.0", "id": "1", "method": "SendMessage", '
        '"params": {"message": {"messageId": "m1", "role": "ROLE_USER", "parts": [{"text": "hi"}]}}}'
    )
    assert check_hallucinations(clean_rpc)["passed"] is True

    clean_mcpb = (
        '{"manifest_version": "0.3", "name": "a2a-wiki", "server": {"type": "python", '
        '"mcp_config": {"command": "python", "args": ["-B", "${__dirname}/a2a_wiki_launcher.py"]}}}'
    )
    assert check_hallucinations(clean_mcpb)["passed"] is True


@pytest.mark.parametrize("recipe_id", list(RECIPE_META.keys()))
def test_all_5_code_recipes_retrieved_and_python_recipes_execute(recipe_id: str, tmp_path: Path) -> None:
    res = get_code_recipe(recipe_id)
    assert res["found"] is True
    assert len(res["code"]) > 250
    assert res["canonical_url"].startswith("https://khoaphan.dev/a2a-wiki/")

    if res["language"] == "python":
        ns: dict[str, object] = {}
        compiled = compile(res["code"], f"<{recipe_id}>", "exec")
        exec(compiled, ns)  # noqa: S102

        if recipe_id == "python-ed25519-agent-card-signer":
            sign_fn = ns["sign_agent_card_jws"]
            assert callable(sign_fn)
            card, jwks = sign_fn({"name": "Test", "version": "1.0.1"}, b"\x01" * 32)
            assert len(card["signatures"]) == 1
            assert jwks["keys"][0]["crv"] == "Ed25519"
        elif recipe_id == "x402-minor-unit-guard":
            parse_fn = ns["parse_human_to_minor_units"]
            guard_cls = ns["PayerNonceGuard"]
            assert callable(parse_fn) and callable(guard_cls)
            assert parse_fn("0.25", 6) == 250_000
            guard = guard_cls()
            first = guard.verify_and_reserve(network="eip155:8453", payer="0xabc", nonce="n1")
            second = guard.verify_and_reserve(network="eip155:8453", payer="0xabc", nonce="n1")
            assert first["http_status"] == 200
            assert second["http_status"] == 409
            assert second["body"]["error"] == "PAYER_NONCE_UNVERIFIED"
        elif recipe_id == "sqlite-wal-idempotent-webhook":
            ledger_cls = ns["IdempotentWebhookLedger"]
            assert callable(ledger_cls)
            ledger = ledger_cls(tmp_path / "wh.sqlite")
            r1 = ledger.process_once(idempotency_key="evt-1", source_topic="x402", payload={"a": 1}, amount_minor=100)
            r2 = ledger.process_once(idempotency_key="evt-1", source_topic="x402", payload={"a": 1}, amount_minor=100)
            assert r1 == {"http_status": 200, "success": True, "duplicate": False}
            assert r2 == {"http_status": 200, "success": True, "duplicate": True}
        elif recipe_id == "a2a-to-mcp-skill-bridge":
            bridge_fn = ns["a2a_skills_to_mcp_tools"]
            assert callable(bridge_fn)
            tools = bridge_fn(
                {
                    "supportedInterfaces": [{"url": "https://example.com/a2a", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
                    "skills": [{"id": "audit", "name": "Audit", "description": "Run audit", "tags": ["sec"]}],
                }
            )
            assert len(tools) == 1
            assert tools[0]["inputSchema"]["additionalProperties"] is False
