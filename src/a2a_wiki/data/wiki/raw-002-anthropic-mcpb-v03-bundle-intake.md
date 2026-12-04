---
id: RAW-002-anthropic-mcpb-v03-bundle-intake
type: RAW
status: refined
title: "Anthropic MCPB v0.3 Bundle Format & Official MCP Registry Field Intake"
protocol_version: "MCPB v0.3"
tags: [mcpb, dxt, manifest-v0.3, mcp-registry, claude-desktop, server-json, oidc]
canonical_url: "https://khoaphan.dev/a2a-wiki/raw-002-anthropic-mcpb-v03-bundle-intake/"
source_ids: []
target_agent: ba-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Anthropic `.mcpb` `v0.3` Bundle Format & Official MCP Registry Intake

## Evolution from `.dxt` (`0.1` / `0.2`) to `.mcpb` (`0.3`)

Anthropic transitioned Desktop Extensions from `.dxt` (`manifest_version: "0.1"` and `"0.2"`) to **MCP Bundles (`.mcpb`, `manifest_version: "0.3"`)** alongside the **Official Model Context Protocol Registry (`registry.modelcontextprotocol.io`, schema `2025-12-11`)**.

LLMs frequently hallucinate deprecated `.dxt` fields (`dxt_version`, bare relative script paths without `${__dirname}`, or oversized `server.json` descriptions exceeding the 100-character registry validator ceiling).

## Empirical Requirements Captured from Live Registry & Desktop Host Runs

| Artifact | Field / Constraint | Exact Rule | Failure Mode When Violated |
| --- | --- | --- | --- |
| `manifest.json` | `"manifest_version"` | Must be `"0.3"` | Rejected by `mcpb validate` / Claude Desktop v0.10+ |
| `manifest.json` | `server.mcp_config.args` | Must prefix script path with `${__dirname}` (e.g., `["-B", "${__dirname}/a2a_wiki_launcher.py"]`) | `FileNotFoundError` because host spawns in `%APPDATA%` or `/` |
| `manifest.json` | `"icon"` | `256x256` RGBA `icon.png` at bundle root | Broken extension tile in Claude Desktop / Glama |
| `server.json` | `"$schema"` | `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json` | `mcp-publisher validate` schema version error |
| `server.json` | `"name"` | `io.github.<owner>/<repo>` matching GitHub OIDC repository claim | `403 Forbidden` on `mcp-publisher publish` |
| `server.json` | `"description"` | `1..100` characters hard cap | Registry HTTP `400` validation rejection |
| `server.json` | `packages[].fileSha256` | Exact lowercase 64-hex SHA-256 of the GitHub Release `.mcpb` asset | Registry integrity mismatch error |

## Python Bytecode & Cold-Boot Hygiene

1. **Zero `.pyc` Pollution**: Unpacked `.mcpb` directories inside user profile folders should stay immutable. Always pass `"-B"` to `python` in `mcp_config.args` and set `os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")` + `sys.dont_write_bytecode = True` at the top of the launcher.
2. **Dual `stdio` Framing**: MCP hosts across versions send either **newline-delimited JSON-RPC (`2025-03-26` / `2026-07-28`)** or **`Content-Length` HTTP-style headers (`2024-11-05`)**. Production `.mcpb` stdio servers auto-detect framing per message and respond in matching framing.

## Related Specifications

- [SPEC-006: MCPB v0.3 Manifest & Packaging](spec-006-mcpb-v03-manifest-and-packaging.md)
- [SPEC-007: Official MCP Registry server.json & GitHub OIDC](spec-007-mcp-registry-server-json-and-oidc.md)
