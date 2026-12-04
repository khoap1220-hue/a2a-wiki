---
id: SPEC-007-mcp-registry-server-json-and-oidc
type: SPEC
status: approved
title: "Official Anthropic MCP Registry server.json (2025-12-11) & GitHub OIDC Publishing"
protocol_version: "MCP Registry 2025-12-11"
tags: [mcp-registry, server-json, github-oidc, mcp-publisher, sha256, mcpb]
canonical_url: "https://khoaphan.dev/a2a-wiki/spec-007-mcp-registry-server-json-and-oidc/"
source_ids: [RAW-002-anthropic-mcpb-v03-bundle-intake]
target_agent: coding-agent
approved_by: khoa-phan
approved_at: "2026-12-04"
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# Official MCP Registry `server.json` (`2025-12-11`) & GitHub OIDC Spec

## Normative `server.json` Structure

To publish a `.mcpb` server to `https://registry.modelcontextprotocol.io` via passwordless GitHub Actions OIDC (`mcp-publisher`), place `server.json` at the repository root:

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.khoap1220-hue/a2a-wiki",
  "title": "A2A v1.0.1, MCPB & x402 Reference Wiki",
  "description": "Offline BM25 A2A v1.0.1, agent-card JWS, MCPB v0.3 & x402/AP2 documentation wiki for LLMs.",
  "version": "1.0.0",
  "websiteUrl": "https://khoaphan.dev/a2a-wiki/",
  "repository": {
    "url": "https://github.com/khoap1220-hue/a2a-wiki",
    "source": "github"
  },
  "icons": [
    {
      "src": "https://raw.githubusercontent.com/khoap1220-hue/a2a-wiki/v1.0.0/icon.png",
      "mimeType": "image/png",
      "sizes": ["256x256"]
    }
  ],
  "packages": [
    {
      "registryType": "mcpb",
      "identifier": "https://github.com/khoap1220-hue/a2a-wiki/releases/download/v1.0.0/a2a-wiki.mcpb",
      "fileSha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
      "transport": {
        "type": "stdio"
      }
    }
  ]
}
```

## Critical Registry Validation Invariants

1. **Namespace Ownership (`io.github.<owner>/<repo>`)**: When authenticating with `./mcp-publisher login github-oidc`, the GitHub Actions OIDC JWT `repository` claim MUST match the `io.github.<owner>/` prefix in `name`.
2. **Hard `100`-Character Description Cap**: `len(server["description"])` MUST be `<= 100` Unicode code points. Descriptions of `101+` characters fail `./mcp-publisher validate` and `POST /v0/publish`.
3. **Immutable `fileSha256` Release Parity**: Build `.mcpb` deterministically **before** committing `server.json`, write its exact 64-char SHA-256 hex digest into `packages[0].fileSha256`, and upload the **exact same `.mcpb` binary** to the GitHub Release tag (`v1.0.0`) before `publish-mcp.yml` runs.
4. **GitHub Actions OIDC Permissions**: `publish-mcp.yml` MUST declare `permissions: { id-token: write, contents: read }`.

## Canonical `publish-mcp.yml` Workflow

```yaml
name: Publish to Official MCP Registry
on:
  workflow_dispatch:
  release:
    types: [published]
permissions:
  id-token: write
  contents: read
jobs:
  publish:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - name: Install mcp-publisher and publish via GitHub OIDC
        run: |
          curl -fsSL "https://github.com/modelcontextprotocol/registry/releases/download/v1.8.16/mcp-publisher_linux_amd64.tar.gz" | tar -xz mcp-publisher
          ./mcp-publisher validate
          ./mcp-publisher login github-oidc
          ./mcp-publisher publish
```
