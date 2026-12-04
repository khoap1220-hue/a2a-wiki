"""A2A v1.0.1, Anthropic `.mcpb` v0.3 & `x402`/`AP2` Offline BM25 Engineering Wiki MCP Server."""

from __future__ import annotations

import os
import sys

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

__version__ = "1.0.0"

__all__ = ["__version__"]
