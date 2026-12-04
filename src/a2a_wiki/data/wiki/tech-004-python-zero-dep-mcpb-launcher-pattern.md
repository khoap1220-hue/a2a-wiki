---
id: TECH-004-python-zero-dep-mcpb-launcher-pattern
type: TECH
status: current
title: "Sub-20ms Zero-Dependency Python MCPB v0.3 Launcher & Dual Stdio Framing"
protocol_version: "MCPB v0.3"
tags: [python, mcpb, launcher, stdio, content-length, json-rpc, cold-boot]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-004-python-zero-dep-mcpb-launcher-pattern/"
source_ids: [SPEC-006-mcpb-v03-manifest-and-packaging, SPEC-007-mcp-registry-server-json-and-oidc]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Sub-20ms Zero-Dependency Python `.mcpb` Launcher & Dual `stdio` Pattern

## Solving External-`cwd` Failures & `.pyc` Pollution

When Claude Desktop, Cursor, or Windsurf unpacks a `.mcpb` archive, it executes `python -B ${__dirname}/<launcher>.py` while keeping the host's own working directory (`/` or `%LOCALAPPDATA%`). Relying on relative imports or `PYTHONPATH=.` breaks immediately.

## Canonical Root Launcher (`a2a_wiki_launcher.py`)

```python
#!/usr/bin/env python3
"""Self-contained zero-dependency `.mcpb` offline launcher."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

_BUNDLE_ROOT = Path(__file__).resolve().parent
_SRC_DIR = _BUNDLE_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from a2a_wiki.mcp_server import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
```

## Dual `stdio` Framing (`Content-Length` + JSONL Auto-Detection)

Different MCP clients use either newline-delimited JSON-RPC (`2025-03-26` / `2026-07-28`) or LSP-style `Content-Length: N\r\n\r\n` (`2024-11-05`). Auto-detect per message on binary `sys.stdin.buffer`:

```python
import json
from typing import Any, BinaryIO


def read_mcp_message(stream: BinaryIO) -> tuple[Any | None, bool]:
    while True:
        line = stream.readline()
        if not line:
            return None, False
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stream.read(length)
            return (json.loads(body.decode("utf-8")) if body else None), True
        return json.loads(stripped.decode("utf-8")), False


def write_mcp_message(stream: BinaryIO, payload: dict[str, Any], framed: bool) -> None:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if framed:
        stream.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()
```

## CI External-`cwd` Verification Gate

Always extract the built `.mcpb` into a temporary directory, wipe `PYTHONPATH`, `chdir` into a separate empty temp folder, and assert `initialize` + `tools/list` completes in `< 50ms` with `list(unpack_dir.rglob("*.pyc")) == []`.
