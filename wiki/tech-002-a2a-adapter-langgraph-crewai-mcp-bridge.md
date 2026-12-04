---
id: TECH-002-a2a-adapter-langgraph-crewai-mcp-bridge
type: TECH
status: current
title: "a2a-adapter Multi-Framework Wrapper & Bidirectional A2A <-> MCP Skill Bridge"
protocol_version: "a2a-adapter / A2A v1.0.1"
tags: [a2a-adapter, langgraph, crewai, mcp-bridge, skills, tools, json-schema]
canonical_url: "https://khoaphan.dev/a2a-wiki/tech-002-a2a-adapter-langgraph-crewai-mcp-bridge/"
source_ids: [SPEC-001-a2a-v101-agent-card-schema, SPEC-002-a2a-v101-jsonrpc-methods-and-streaming, SPEC-010-mcp-2026-vs-a2a-v101-security-and-cve-matrix]
target_agent: dev-agent
created_at: "2026-12-04"
updated_at: "2026-12-04"
---

# `a2a-adapter` Multi-Framework Wrapper & Bidirectional `A2A <-> MCP` Skill Bridge

## Bridging `AgentSkill[]` (`A2A v1.0.1`) and `Tool[]` (`MCP 2026`)

In hybrid multi-agent stacks, local IDE hosts (Claude Desktop, Cursor) speak **MCP `tools/call`**, while remote domain specialists (LangGraph graphs, CrewAI crews, n8n webhooks) expose **A2A `v1.0.1` `AgentCard.skills[]`**.

Use deterministic schema translation (`a2a-to-mcp-skill-bridge`) so every A2A skill maps cleanly to a strict JSON Schema 2020-12 MCP tool without losing MIME constraints or `contextId` continuity:

```python
from __future__ import annotations

import re
from typing import Any


def a2a_skills_to_mcp_tools(agent_card: dict[str, Any], prefix: str = "a2a") -> list[dict[str, Any]]:
    """Convert A2A v1.0.1 AgentCard.skills[] into MCP 2026 Tool[] definitions."""
    interfaces = agent_card.get("supportedInterfaces") or []
    primary_url = interfaces[0]["url"] if interfaces else ""
    default_out = agent_card.get("defaultOutputModes") or ["application/json"]
    tools: list[dict[str, Any]] = []

    for skill in agent_card.get("skills", []):
        raw_id = str(skill.get("id") or skill.get("name") or "skill")
        safe_slug = re.sub(r"[^a-z0-9_]+", "_", raw_id.lower()).strip("_")
        tool_name = f"{prefix}_{safe_slug}"[:64]
        out_modes = skill.get("outputModes") or default_out

        tools.append(
            {
                "name": tool_name,
                "description": (
                    f"[A2A Skill -> {primary_url}] {skill.get('description', '').strip()} "
                    f"(outputModes: {', '.join(out_modes)})"
                ).strip(),
                "annotations": {
                    "title": skill.get("name", tool_name),
                    "readOnlyHint": False,
                    "destructiveHint": False,
                    "idempotentHint": False,
                    "openWorldHint": True,
                },
                "inputSchema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["instruction"],
                    "properties": {
                        "instruction": {
                            "type": "string",
                            "description": "Natural-language or structured task instruction sent via SendMessage.",
                        },
                        "data": {
                            "type": "object",
                            "description": "Optional structured JSON payload encoded as an A2A v1.0.1 DataPart.",
                        },
                        "context_id": {
                            "type": "string",
                            "description": "Optional A2A contextId for multi-turn task continuity.",
                        },
                    },
                },
            }
        )
    return tools
```

## Wrapping LangGraph / CrewAI via `a2a-adapter`

1. **Map `contextId` -> LangGraph `thread_id`**: Pass `message.contextId` directly into `config={"configurable": {"thread_id": context_id}}` so LangGraph checkpointers resume multi-turn state natively.
2. **Interrupts -> `TASK_STATE_INPUT_REQUIRED`**: When a LangGraph human-in-the-loop interrupt fires, emit `TaskStatus(state="TASK_STATE_INPUT_REQUIRED")` with the question in `status.message.parts[0].text` rather than hanging the HTTP socket.
