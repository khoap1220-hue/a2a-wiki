---
id: SPEC-006-mcpb-v03-manifest-and-packaging
type: SPEC
status: approved
title: "Anthropic MCPB v0.3 Manifest Schema, ${__dirname} Resolution & Bundle Layout"
protocol_version: "MCPB v0.3"
tags: [mcpb, manifest-v0.3, claude-desktop, dirname, packaging, stdio]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-006-mcpb-v03-manifest-and-packaging/"
source_ids: [RAW-002-anthropic-mcpb-v03-bundle-intake]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Anthropic `.mcpb` `v0.3` Manifest & Bundle Packaging Specification

## What Is an `.mcpb` Archive?

An **MCP Bundle (`.mcpb`)** is a standard ZIP archive containing `manifest.json` (`"manifest_version": "0.3"`), a `256x256` RGBA `icon.png`, and a self-contained offline runtime (`python`, `node`, or `binary`) installable in one click inside **Claude Desktop, Cursor, Windsurf, and Glama**.

## Canonical `manifest.json` (`v0.3`)

```json
{
  "manifest_version": "0.3",
  "name": "a2a-wiki",
  "display_name": "A2A v1.0.1 & MCPB Engineering Wiki (Context7 for A2A)",
  "version": "1.0.0",
  "description": "Offline BM25 A2A v1.0.1, MCPB v0.3, RFC 8785 JCS, x402 & AP2 reference wiki for LLMs.",
  "author": {
    "name": "Khoa Phan",
    "email": "khoa@khoaphan.dev",
    "url": "https://khoaphan.dev/services/"
  },
  "repository": {
    "type": "git",
    "url": "https://github.com/khoap1220-hue/a2a-wiki"
  },
  "homepage": "https://khoaphan.dev/a2a-wiki/",
  "documentation": "https://khoaphan.dev/a2a-wiki/",
  "support": "https://github.com/khoap1220-hue/a2a-wiki/issues",
  "icon": "icon.png",
  "license": "MIT",
  "compatibility": {
    "claude_desktop": ">=0.10.0",
    "platforms": ["darwin", "win32", "linux"],
    "runtimes": {
      "python": ">=3.10"
    }
  },
  "tools": [
    {
      "name": "wiki_search",
      "description": "BM25 full-text search across A2A v1.0.1, MCPB v0.3, x402, and AP2 articles."
    }
  ],
  "prompts": [
    {
      "name": "ground-llm-on-a2a-v1",
      "description": "Ground coding agent on strict A2A v1.0.1 ProtoJSON before generating code.",
      "arguments": ["feature_goal"],
      "text": "Query a2a-wiki for `${arguments.feature_goal}` and verify v1.0.1 conformance."
    }
  ],
  "server": {
    "type": "python",
    "entry_point": "a2a_wiki_launcher.py",
    "mcp_config": {
      "command": "python",
      "args": ["-B", "${__dirname}/a2a_wiki_launcher.py"]
    }
  }
}
```

## Five Non-Negotiable `.mcpb` `v0.3` Rules

1. **`manifest_version` MUST equal `"0.3"`**: Never use `"dxt_version"` or `"0.1"` / `"0.2"`.
2. **Always Anchor Entry Paths with `${__dirname}`**: Desktop hosts launch `mcp_config.command` with `cwd` set to the host application root (`/` on macOS, `%LOCALAPPDATA%` on Windows), NOT the unpacked extension folder. Writing `"args": ["launcher.py"]` fails immediately with `can't open file 'launcher.py': [Errno 2] No such file or directory`. Always write `"args": ["-B", "${__dirname}/a2a_wiki_launcher.py"]` or `["${__dirname}/dist/index.cjs"]`.
3. **Zero Runtime `pip install` on Startup**: `.mcpb` Python extensions must either bundle pure-Python wheels in `lib/` or use `100%` Python `>=3.10` standard library (`dependencies = []`) for `< 20ms` cold boot and offline determinism.
4. **Suppress `.pyc` Writes (`-B` + `PYTHONDONTWRITEBYTECODE=1`)**: Prevents read-only directory permission errors and uninstaller residue.
5. **Deterministic ZIP Entries**: Forward-slash POSIX `arcname` paths (`manifest.json` at archive root, NOT nested inside a top-level subdirectory!).
