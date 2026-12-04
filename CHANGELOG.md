# Changelog

All notable changes to `a2a-wiki` (`io.github.khoap1220-hue/a2a-wiki`) are documented in this file.

## [1.0.0] - 2026-12-04

### Added
- **24 Machine-Readable Engineering Wiki Articles (`RAW -> SPEC -> TECH`)**: Comprehensive reference documentation covering Linux Foundation / Google **A2A `v1.0.1` ProtoJSON**, **`/.well-known/agent-card.json`**, **RFC 8785 JCS + RFC 8032 Ed25519 JWS**, **`S4-REJECT-005` strict conformance**, **Anthropic `.mcpb` `v0.3`**, **Official MCP Registry `server.json` (`2025-12-11`)**, **`x402` HTTP 402 integer minor-unit micropayments**, **AP2 (`Agent Payments Protocol`) Verifiable Mandates**, **`FastA2A`**, **`a2a-adapter`**, and **2025–2026 MCP/A2A CVEs**.
- **Zero-Dependency `<20ms` Offline BM25 MCP Server (`a2a-wiki-server`)**:
  - `6` Read-Only Grounding Tools: `wiki_search`, `wiki_get_article`, `wiki_compare_protocols`, `wiki_check_hallucination`, `wiki_get_code_recipe`, and `wiki_validate_frontmatter_graph`.
  - `3` Slash Prompts: `ground-llm-on-a2a-v1`, `check-code-for-a2a-v03-hallucinations`, and `compare-a2a-vs-mcp-architecture`.
  - `3` Built-in Resources: `a2a-wiki://index/catalog`, `a2a-wiki://cheatsheet/v1.0.1-wire-format`, and `a2a-wiki://cheatsheet/mcpb-v0.3-manifest`.
- **Anthropic `.mcpb` `v0.3` Bundle & Official MCP Registry Server (`io.github.khoap1220-hue/a2a-wiki`)**: One-click offline desktop bundle with dual `Content-Length` + JSONL `stdio` framing and `256x256` RGBA sapphire/gold `icon.png`.
