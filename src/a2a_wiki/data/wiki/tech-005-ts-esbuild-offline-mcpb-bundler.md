---
id: TECH-005-ts-esbuild-offline-mcpb-bundler
type: TECH
status: current
title: "TypeScript esbuild Single-File Offline MCPB v0.3 Bundler Recipe"
protocol_version: "MCPB v0.3"
tags: [typescript, nodejs, esbuild, mcpb, offline-bundle, cjs, recipe]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-005-ts-esbuild-offline-mcpb-bundler/"
source_ids: [SPEC-006-mcpb-v03-manifest-and-packaging, SPEC-007-mcp-registry-server-json-and-oidc]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# TypeScript `esbuild` Single-File Offline `.mcpb` Bundler Recipe

## Eliminating `node_modules/` Zip Bloat in Node `.mcpb` Extensions

Shipping `node_modules/` inside a `.mcpb` archive inflates download size from `80 KB` to `35+ MB`, triggers Windows `MAX_PATH` extraction errors, and fails on native `.node` addons across macOS ARM64 vs Windows x64.

Compile your TypeScript MCP server into **one self-contained CommonJS file (`dist/server.cjs`)** with `esbuild` (`ts-esbuild-offline-mcpb`):

```javascript
// scripts/build-mcpb.mjs
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

await build({
  entryPoints: ["src/index.ts"],
  outfile: "dist/server.cjs",
  bundle: true,
  platform: "node",
  target: "node20",
  format: "cjs",
  minify: true,
  sourcemap: false,
  legalComments: "none",
  // Keep only Node built-ins external; inline @modelcontextprotocol/sdk & zod
  external: ["node:*"],
});

const bundleBytes = readFileSync("dist/server.cjs");
const sha256 = createHash("sha256").update(bundleBytes).digest("hex");
console.log(JSON.stringify({ outfile: "dist/server.cjs", bytes: bundleBytes.length, sha256 }));
```

## Matching `manifest.json` `server` Block for Node `.mcpb`

```json
{
  "manifest_version": "0.3",
  "name": "example-ts-mcp",
  "display_name": "Example TypeScript Offline MCP Server",
  "version": "1.0.0",
  "icon": "icon.png",
  "compatibility": {
    "claude_desktop": ">=0.10.0",
    "platforms": ["darwin", "win32", "linux"],
    "runtimes": {
      "node": ">=20.0.0"
    }
  },
  "server": {
    "type": "node",
    "entry_point": "dist/server.cjs",
    "mcp_config": {
      "command": "node",
      "args": ["${__dirname}/dist/server.cjs"]
    }
  }
}
```

## Why CommonJS (`format: "cjs"`) Beats ESM Inside `.mcpb`

Bundling CJS dependencies (`express`, legacy crypto helpers, or SDK subpaths) into ESM emits dynamic `createRequire` shims that fail when `package.json` `"type": "module"` is absent or mismatched. Targeting `format: "cjs"` with `.cjs` extension runs identically on Node 20/22 regardless of surrounding directory state.
