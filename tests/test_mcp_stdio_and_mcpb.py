"""End-to-End MCP `stdio` JSON-RPC, Prompts, Resources, Assets, and External-`cwd` `.mcpb` Boot Tests."""

from __future__ import annotations

import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from a2a_wiki.cli import main as cli_main
from a2a_wiki.mcp_server import (
    MCP_PROMPTS,
    MCP_RESOURCES,
    MCP_TOOLS,
    handle_jsonrpc_message,
    serve_stdio,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_all_6_mcp_tools_have_readonly_hint_and_strict_schemas() -> None:
    assert len(MCP_TOOLS) == 6
    expected = {
        "wiki_search",
        "wiki_get_article",
        "wiki_compare_protocols",
        "wiki_check_hallucination",
        "wiki_get_code_recipe",
        "wiki_validate_frontmatter_graph",
    }
    assert {t["name"] for t in MCP_TOOLS} == expected
    for tool in MCP_TOOLS:
        assert tool["annotations"]["readOnlyHint"] is True
        assert tool["annotations"]["destructiveHint"] is False
        assert tool["inputSchema"]["type"] == "object"
        assert tool["inputSchema"]["additionalProperties"] is False


def test_initialize_ping_and_protocol_negotiation() -> None:
    init_resp = handle_jsonrpc_message(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}
    )
    assert init_resp is not None
    assert init_resp["result"]["protocolVersion"] == "2025-03-26"
    assert init_resp["result"]["serverInfo"]["name"] == "a2a-wiki"
    assert "tools" in init_resp["result"]["capabilities"]
    assert "prompts" in init_resp["result"]["capabilities"]
    assert "resources" in init_resp["result"]["capabilities"]

    assert handle_jsonrpc_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "ping"}) == {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {},
    }


@pytest.mark.parametrize(
    "prompt_name",
    [
        "ground-llm-on-a2a-v1",
        "check-code-for-a2a-v03-hallucinations",
        "compare-a2a-vs-mcp-architecture",
    ],
)
def test_all_3_prompts_list_and_get(prompt_name: str) -> None:
    plist = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 10, "method": "prompts/list"})
    assert plist is not None
    assert len(plist["result"]["prompts"]) == 3
    assert len(MCP_PROMPTS) == 3

    pget = handle_jsonrpc_message(
        {"jsonrpc": "2.0", "id": 11, "method": "prompts/get", "params": {"name": prompt_name, "arguments": {}}}
    )
    assert pget is not None
    assert pget["result"]["messages"][0]["role"] == "user"
    assert len(pget["result"]["messages"][0]["content"]["text"]) > 60


@pytest.mark.parametrize(
    "resource_uri",
    [
        "a2a-wiki://index/catalog",
        "a2a-wiki://cheatsheet/v1.0.1-wire-format",
        "a2a-wiki://cheatsheet/mcpb-v0.3-manifest",
    ],
)
def test_all_3_resources_list_and_read(resource_uri: str) -> None:
    rlist = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 20, "method": "resources/list"})
    assert rlist is not None
    assert len(rlist["result"]["resources"]) == 3
    assert len(MCP_RESOURCES) == 3

    rread = handle_jsonrpc_message(
        {"jsonrpc": "2.0", "id": 21, "method": "resources/read", "params": {"uri": resource_uri}}
    )
    assert rread is not None
    parsed = json.loads(rread["result"]["contents"][0]["text"])
    assert isinstance(parsed, dict)


def test_all_6_tools_dispatch_over_jsonrpc() -> None:
    calls = [
        ("wiki_search", {"query": "AgentCard S4-REJECT-005", "limit": 2}),
        ("wiki_get_article", {"identifier": "agent-card"}),
        ("wiki_compare_protocols", {"comparison": "a2a-v1.0.1-vs-mcp-2026"}),
        ("wiki_check_hallucination", {"snippet": '{"method": "message/send"}'}),
        ("wiki_get_code_recipe", {"recipe_id": "x402-minor-unit-guard"}),
        ("wiki_validate_frontmatter_graph", {}),
    ]
    for idx, (tname, targs) in enumerate(calls, start=100):
        resp = handle_jsonrpc_message(
            {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tname, "arguments": targs}}
        )
        assert resp is not None
        assert resp["result"]["isError"] is False
        data = json.loads(resp["result"]["content"][0]["text"])
        assert isinstance(data, dict)


def test_stdio_content_length_and_newline_framing() -> None:
    req_obj = {"jsonrpc": "2.0", "id": 77, "method": "ping"}
    raw = json.dumps(req_obj).encode("utf-8")
    framed_in = io.BytesIO(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
    framed_out = io.BytesIO()
    assert serve_stdio(framed_in, framed_out) == 0
    out_bytes = framed_out.getvalue()
    assert out_bytes.startswith(b"Content-Length:")
    body = out_bytes.split(b"\r\n\r\n", 1)[1]
    assert json.loads(body.decode("utf-8")) == {"jsonrpc": "2.0", "id": 77, "result": {}}


def test_cli_selftest_icon_svg_and_manifest_contracts(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["selftest", "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["passed"] is True
    assert out["articles_count"] == 24

    # Validate 256x256 RGBA PNG header
    icon_bytes = (REPO_ROOT / "icon.png").read_bytes()
    assert icon_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    width, height, bit_depth, color_type = struct.unpack(">IIBB", icon_bytes[16:26])
    assert (width, height, bit_depth, color_type) == (256, 256, 8, 6)

    # Validate SVG XML
    svg_root = ET.fromstring((REPO_ROOT / "assets" / "hero-a2a-wiki.svg").read_text(encoding="utf-8"))
    assert svg_root.tag.endswith("svg")

    # Validate manifest.json v0.3
    manifest = json.loads((REPO_ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == "0.3"
    assert manifest["name"] == "a2a-wiki"
    assert manifest["server"]["mcp_config"]["args"] == ["-B", "${__dirname}/a2a_wiki_launcher.py"]
    assert len(manifest["tools"]) == 6
    assert len(manifest["prompts"]) == 3


def test_unpacked_mcpb_external_cwd_zero_env_cold_boot_under_50ms() -> None:
    base_tmp = Path(tempfile.mkdtemp(prefix="a2a_wiki_mcpb_test_"))
    try:
        mcpb_zip = base_tmp / "a2a-wiki.mcpb"
        unpack_dir = base_tmp / "unpacked_bundle"
        work_cwd = base_tmp / "external_empty_cwd"
        unpack_dir.mkdir(parents=True)
        work_cwd.mkdir(parents=True)

        with zipfile.ZipFile(mcpb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for root_file in ("manifest.json", "icon.png", "LICENSE", "README.md", "a2a_wiki_launcher.py"):
                zf.write(REPO_ROOT / root_file, arcname=root_file)
            for md_file in sorted((REPO_ROOT / "wiki").glob("*.md")):
                zf.write(md_file, arcname=f"wiki/{md_file.name}")
            for py_file in sorted((REPO_ROOT / "src").rglob("*.py")):
                zf.write(py_file, arcname=py_file.relative_to(REPO_ROOT).as_posix())

        with zipfile.ZipFile(mcpb_zip, "r") as zf:
            zf.extractall(unpack_dir)

        launcher = unpack_dir / "a2a_wiki_launcher.py"
        assert launcher.is_file()

        minimal_env: dict[str, str] = {"PYTHONDONTWRITEBYTECODE": "1"}
        for k in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATH", "TEMP", "TMP", "HOME"):
            if k in os.environ:
                minimal_env[k] = os.environ[k]

        probe_code = (
            "import json, sys, time, io; "
            f"sys.path.insert(0, {str(unpack_dir / 'src')!r}); "
            "t0 = time.perf_counter(); "
            "from a2a_wiki.mcp_server import serve_stdio; "
            "inp = io.BytesIO("
            "b'{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"2025-03-26\"}}\\n'"
            "b'{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}\\n'"
            "); "
            "out = io.BytesIO(); "
            "serve_stdio(inp, out); "
            "dt_ms = (time.perf_counter() - t0) * 1000.0; "
            "lines = [json.loads(x) for x in out.getvalue().decode('utf-8').splitlines() if x.strip()]; "
            "print(json.dumps({'boot_and_rpc_ms': round(dt_ms, 3), 'tools': len(lines[1]['result']['tools'])}))"
        )

        samples_ms: list[float] = []
        for _ in range(3):
            proc_bench = subprocess.run(
                [sys.executable, "-B", "-c", probe_code],
                cwd=str(work_cwd),
                env=minimal_env,
                capture_output=True,
                text=True,
                check=True,
                timeout=10,
            )
            bench = json.loads(proc_bench.stdout.strip())
            assert bench["tools"] == 6
            samples_ms.append(float(bench["boot_and_rpc_ms"]))

        best_ms = min(samples_ms)
        assert best_ms < 50.0, f"Expected <50ms cold boot+RPC, got {samples_ms}ms"

        # Verify direct launcher execution (`python -B <unpacked>/a2a_wiki_launcher.py`) from external empty cwd
        stdin_payload = (
            '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26"}}\n'
            '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
            '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"wiki_search","arguments":{"query":"x402","limit":2}}}\n'
        )
        proc_launcher = subprocess.run(
            [sys.executable, "-B", str(launcher)],
            input=stdin_payload,
            cwd=str(work_cwd),
            env=minimal_env,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        out_lines = [json.loads(line) for line in proc_launcher.stdout.splitlines() if line.strip()]
        assert len(out_lines) == 3
        assert out_lines[0]["result"]["serverInfo"]["name"] == "a2a-wiki"
        assert len(out_lines[1]["result"]["tools"]) == 6
        assert out_lines[2]["result"]["isError"] is False
        assert list(unpack_dir.rglob("*.pyc")) == []
    finally:
        shutil.rmtree(base_tmp, ignore_errors=True)
