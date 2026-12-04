"""Deterministic YAML Frontmatter Parser & `RAW -> SPEC -> TECH` Graph Validator.

Implements the `matrix-lap-wiki-du-an` machine-readable frontmatter contract with zero external
dependencies (`Python >= 3.10` stdlib only).
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

VALID_LANES: frozenset[str] = frozenset({"RAW", "SPEC", "TECH"})
LANE_ALIASES: dict[str, str] = {
    "RAW": "RAW",
    "raw": "RAW",
    "SPEC": "SPEC",
    "spec": "SPEC",
    "TECH": "TECH",
    "tech": "TECH",
    "technical": "TECH",
    "TECHNICAL": "TECH",
}
REQUIRED_FRONTMATTER_KEYS: tuple[str, ...] = (
    "id",
    "type",
    "title",
    "protocol_version",
    "tags",
    "canonical_url",
    "source_ids",
    "updated_at",
)
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCED_BLOCK_RE = re.compile(r"```([A-Za-z0-9_+-]*)\r?\n(.*?)```", re.DOTALL)
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#?\s]+)(?:#[^)]*)?\)")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$", re.MULTILINE)
BULLET_INVARIANT_RE = re.compile(r"^(?:\d+\.|-)\s+\*\*([^*]+)\*\*:\s*(.+)$", re.MULTILINE)

SECRET_LIKE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("github_token", re.compile(r"(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("api_secret_key", re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-|ant-|svcacct-)?[A-Za-z0-9_-]{16,}")),
    ("private_key_header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("telegram_bot_token", re.compile(r"bot\d{8,}:[A-Za-z0-9_-]{20,}")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


@dataclass(frozen=True)
class WikiDocument:
    doc_id: str
    slug: str
    file_name: str
    doc_type: str
    status: str
    title: str
    protocol_version: str
    tags: tuple[str, ...]
    canonical_url: str
    source_ids: tuple[str, ...]
    updated_at: str
    created_at: str
    frontmatter: dict[str, Any]
    body_markdown: str
    raw_markdown: str
    headings: tuple[str, ...]
    key_invariants: tuple[str, ...]
    code_blocks: tuple[dict[str, str], ...]


def resolve_default_wiki_dir() -> Path:
    """Locate bundled `wiki/` directory in repo/MCPB bundle layout or installed wheel package."""
    pkg_dir = Path(__file__).resolve().parent
    repo_wiki = pkg_dir.parent.parent / "wiki"
    if repo_wiki.is_dir() and any(repo_wiki.glob("*.md")):
        return repo_wiki
    wheel_wiki = pkg_dir / "data" / "wiki"
    if wheel_wiki.is_dir() and any(wheel_wiki.glob("*.md")):
        return wheel_wiki
    raise FileNotFoundError("Bundled a2a-wiki Markdown corpus directory not found.")


def _unquote_yaml_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    return val


def parse_yaml_frontmatter(raw_markdown: str) -> tuple[dict[str, Any] | None, str, str | None]:
    """Parse leading `--- ... ---` YAML frontmatter block deterministically."""
    text = raw_markdown.lstrip("\ufeff")
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, raw_markdown, "Missing opening '---' YAML frontmatter fence"

    lines = text.splitlines(keepends=True)
    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, raw_markdown, "Missing closing '---' YAML frontmatter fence"

    fm_lines = [ln.rstrip("\r\n") for ln in lines[1:end_idx]]
    body = "".join(lines[end_idx + 1 :]).lstrip("\r\n")

    parsed: dict[str, Any] = {}
    current_list_key: str | None = None

    for line_no, raw_ln in enumerate(fm_lines, start=2):
        stripped = raw_ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            if current_list_key is None:
                return None, body, f"Unexpected YAML list item at line {line_no}"
            item_val = _unquote_yaml_scalar(stripped[2:])
            parsed[current_list_key].append(item_val)
            continue

        current_list_key = None
        if ":" not in raw_ln:
            return None, body, f"Malformed YAML key-value line {line_no}: {raw_ln!r}"
        key_part, val_part = raw_ln.split(":", 1)
        key = key_part.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", key):
            return None, body, f"Invalid YAML key {key!r} at line {line_no}"

        val_str = val_part.strip()
        if val_str == "":
            parsed[key] = []
            current_list_key = key
        elif val_str.startswith("[") and val_str.endswith("]"):
            inner = val_str[1:-1].strip()
            if not inner:
                parsed[key] = []
            else:
                parsed[key] = [_unquote_yaml_scalar(tok) for tok in inner.split(",") if tok.strip()]
        else:
            parsed[key] = _unquote_yaml_scalar(val_str)

    return parsed, body, None


def parse_wiki_document(md_path: Path) -> tuple[WikiDocument | None, list[str]]:
    """Parse a Markdown wiki article into a `WikiDocument` plus any structural errors."""
    raw_text = md_path.read_text(encoding="utf-8")
    errors: list[str] = []

    for label, pat in SECRET_LIKE_PATTERNS:
        if pat.search(raw_text):
            errors.append(f"{md_path.name}: secret-like pattern rejected ({label})")

    fm, body, fm_err = parse_yaml_frontmatter(raw_text)
    if fm is None:
        errors.append(f"{md_path.name}: {fm_err or 'Invalid frontmatter'}")
        return None, errors

    for req_key in REQUIRED_FRONTMATTER_KEYS:
        if req_key not in fm:
            errors.append(f"{md_path.name}: missing required frontmatter key '{req_key}'")

    raw_type = str(fm.get("type", "")).strip()
    norm_type = LANE_ALIASES.get(raw_type, "")
    if not norm_type:
        errors.append(f"{md_path.name}: invalid type {raw_type!r}; expected RAW | SPEC | TECH")

    doc_id = str(fm.get("id", "")).strip()
    if not doc_id:
        errors.append(f"{md_path.name}: empty 'id'")
    elif norm_type == "RAW" and not doc_id.upper().startswith("RAW-"):
        errors.append(f"{md_path.name}: RAW document id {doc_id!r} must start with 'RAW-'")
    elif norm_type == "SPEC" and not doc_id.upper().startswith("SPEC-"):
        errors.append(f"{md_path.name}: SPEC document id {doc_id!r} must start with 'SPEC-'")
    elif norm_type == "TECH" and not doc_id.upper().startswith(("TECH-", "ARCH-", "DB-")):
        errors.append(f"{md_path.name}: TECH document id {doc_id!r} must start with 'TECH-' or 'ARCH-'")

    tags_raw = fm.get("tags")
    if not isinstance(tags_raw, list) or not tags_raw:
        errors.append(f"{md_path.name}: 'tags' must be a non-empty list")
        tags_tuple: tuple[str, ...] = ()
    else:
        tags_tuple = tuple(str(t).strip() for t in tags_raw if str(t).strip())

    sources_raw = fm.get("source_ids")
    if not isinstance(sources_raw, list):
        errors.append(f"{md_path.name}: 'source_ids' must be a list")
        sources_tuple: tuple[str, ...] = ()
    else:
        sources_tuple = tuple(str(s).strip() for s in sources_raw if str(s).strip())

    canonical_url = str(fm.get("canonical_url", "")).strip()
    if not canonical_url.startswith("https://"):
        errors.append(f"{md_path.name}: 'canonical_url' must start with 'https://'")

    updated_at = str(fm.get("updated_at", "")).strip()
    if not ISO_DATE_RE.match(updated_at):
        errors.append(f"{md_path.name}: 'updated_at' must match YYYY-MM-DD (got {updated_at!r})")

    created_at = str(fm.get("created_at", updated_at)).strip()
    title = str(fm.get("title", "")).strip()
    if not title:
        errors.append(f"{md_path.name}: 'title' must be non-empty")

    protocol_version = str(fm.get("protocol_version", "")).strip()
    if not protocol_version:
        errors.append(f"{md_path.name}: 'protocol_version' must be non-empty")

    headings = tuple(m.group(2).strip() for m in HEADING_RE.finditer(body))
    invariants = tuple(
        f"{m.group(1).strip()}: {m.group(2).strip()}" for m in BULLET_INVARIANT_RE.finditer(body)
    )[:8]
    code_blocks = tuple(
        {"language": (m.group(1) or "text").strip().lower(), "code": m.group(2).strip()}
        for m in FENCED_BLOCK_RE.finditer(body)
    )

    doc = WikiDocument(
        doc_id=doc_id,
        slug=md_path.stem,
        file_name=md_path.name,
        doc_type=norm_type or raw_type,
        status=str(fm.get("status", "current")).strip(),
        title=title,
        protocol_version=protocol_version,
        tags=tags_tuple,
        canonical_url=canonical_url,
        source_ids=sources_tuple,
        updated_at=updated_at,
        created_at=created_at,
        frontmatter=fm,
        body_markdown=body,
        raw_markdown=raw_text,
        headings=headings,
        key_invariants=invariants,
        code_blocks=code_blocks,
    )
    return doc, errors


def validate_frontmatter_graph(
    wiki_dir: str | Path | None = None,
    *,
    strict_coverage: bool = True,
) -> dict[str, Any]:
    """Deterministically verify `RAW -> SPEC -> TECH` frontmatter & `source_ids` graph integrity."""
    target_dir = Path(wiki_dir).resolve() if wiki_dir else resolve_default_wiki_dir()
    if not target_dir.is_dir():
        return {
            "valid": False,
            "wiki_dir": str(target_dir),
            "total_documents": 0,
            "errors": [f"Directory does not exist: {target_dir}"],
        }

    md_files = sorted(
        p for p in target_dir.rglob("*.md") if p.name.upper() not in {"README.MD", "AGENT_GUIDE.MD"}
    )
    if not md_files:
        return {
            "valid": False,
            "wiki_dir": str(target_dir),
            "total_documents": 0,
            "errors": [f"No wiki Markdown articles found in {target_dir}"],
        }

    errors: list[str] = []
    duplicate_ids: list[str] = []
    missing_source_refs: list[dict[str, str]] = []
    lane_direction_violations: list[str] = []
    broken_markdown_links: list[dict[str, str]] = []

    docs_by_id: dict[str, WikiDocument] = {}
    docs_with_paths: list[tuple[Path, WikiDocument]] = []

    for md_file in md_files:
        doc, doc_errs = parse_wiki_document(md_file)
        errors.extend(doc_errs)
        if doc is None or not doc.doc_id:
            continue
        if doc.doc_id in docs_by_id:
            duplicate_ids.append(doc.doc_id)
            errors.append(f"Duplicate document id {doc.doc_id!r} in {md_file.name}")
            continue
        docs_by_id[doc.doc_id] = doc
        docs_with_paths.append((md_file, doc))

    referenced_by_spec: set[str] = set()
    referenced_by_tech: set[str] = set()

    for md_file, doc in docs_with_paths:
        # Check relative Markdown links
        for link_match in MD_LINK_RE.finditer(doc.body_markdown):
            target_href = link_match.group(1).strip()
            if target_href.startswith(("http://", "https://", "mailto:", "a2a-wiki://")):
                continue
            resolved_link = (md_file.parent / target_href).resolve()
            if not resolved_link.is_file():
                broken_markdown_links.append({"file": md_file.name, "link": target_href})
                errors.append(f"{md_file.name}: broken relative Markdown link {target_href!r}")

        if doc.doc_type == "RAW":
            if doc.source_ids:
                for sid in doc.source_ids:
                    if sid not in docs_by_id:
                        missing_source_refs.append({"doc_id": doc.doc_id, "missing_source_id": sid})
                        errors.append(f"{doc.doc_id}: missing source_id {sid!r}")
        elif doc.doc_type == "SPEC":
            if not doc.source_ids:
                lane_direction_violations.append(f"{doc.doc_id}: SPEC must reference >= 1 RAW source_id")
                errors.append(f"{doc.doc_id}: SPEC must reference at least one RAW source_id")
            has_raw_parent = False
            for sid in doc.source_ids:
                parent = docs_by_id.get(sid)
                if parent is None:
                    missing_source_refs.append({"doc_id": doc.doc_id, "missing_source_id": sid})
                    errors.append(f"{doc.doc_id}: missing source_id {sid!r}")
                elif parent.doc_type == "TECH":
                    msg = f"{doc.doc_id}: SPEC cannot depend backward on TECH document {sid!r}"
                    lane_direction_violations.append(msg)
                    errors.append(msg)
                elif parent.doc_type == "RAW":
                    has_raw_parent = True
                    referenced_by_spec.add(sid)
            if doc.source_ids and not has_raw_parent and not any(
                sid not in docs_by_id for sid in doc.source_ids
            ):
                msg = f"{doc.doc_id}: SPEC must trace to at least one RAW source_id"
                lane_direction_violations.append(msg)
                errors.append(msg)
        elif doc.doc_type == "TECH":
            if not doc.source_ids:
                lane_direction_violations.append(f"{doc.doc_id}: TECH must reference >= 1 SPEC source_id")
                errors.append(f"{doc.doc_id}: TECH must reference at least one SPEC source_id")
            has_spec_parent = False
            for sid in doc.source_ids:
                parent = docs_by_id.get(sid)
                if parent is None:
                    missing_source_refs.append({"doc_id": doc.doc_id, "missing_source_id": sid})
                    errors.append(f"{doc.doc_id}: missing source_id {sid!r}")
                elif parent.doc_type == "SPEC":
                    has_spec_parent = True
                    referenced_by_tech.add(sid)
            if doc.source_ids and not has_spec_parent and not any(
                sid not in docs_by_id for sid in doc.source_ids
            ):
                msg = f"{doc.doc_id}: TECH must trace to at least one SPEC source_id"
                lane_direction_violations.append(msg)
                errors.append(msg)

    # Cycle detection (3-color DFS)
    color: dict[str, int] = {did: 0 for did in docs_by_id}
    cycle_errors: list[str] = []

    def _dfs(node_id: str, stack: list[str]) -> None:
        color[node_id] = 1
        for dep_id in docs_by_id[node_id].source_ids:
            if dep_id not in docs_by_id:
                continue
            if color[dep_id] == 1:
                cycle_path = " -> ".join([*stack, node_id, dep_id])
                cycle_errors.append(cycle_path)
                errors.append(f"Cycle detected in source_ids graph: {cycle_path}")
            elif color[dep_id] == 0:
                _dfs(dep_id, [*stack, node_id])
        color[node_id] = 2

    for did in sorted(docs_by_id):
        if color[did] == 0:
            _dfs(did, [])

    raw_ids = sorted(d.doc_id for d in docs_by_id.values() if d.doc_type == "RAW")
    spec_ids = sorted(d.doc_id for d in docs_by_id.values() if d.doc_type == "SPEC")
    tech_ids = sorted(d.doc_id for d in docs_by_id.values() if d.doc_type == "TECH")

    orphan_raw_ids = [rid for rid in raw_ids if rid not in referenced_by_spec]
    uncovered_spec_ids = [sid for sid in spec_ids if sid not in referenced_by_tech]

    if strict_coverage:
        for rid in orphan_raw_ids:
            errors.append(f"Orphan RAW document {rid!r} is not referenced by any SPEC")
        for sid in uncovered_spec_ids:
            errors.append(f"Uncovered SPEC document {sid!r} is not referenced by any TECH")

    return {
        "valid": len(errors) == 0,
        "wiki_dir": str(target_dir),
        "total_documents": len(docs_by_id),
        "counts_by_type": {
            "RAW": len(raw_ids),
            "SPEC": len(spec_ids),
            "TECH": len(tech_ids),
        },
        "orphan_raw_ids": orphan_raw_ids,
        "uncovered_spec_ids": uncovered_spec_ids,
        "duplicate_ids": duplicate_ids,
        "missing_source_refs": missing_source_refs,
        "lane_direction_violations": lane_direction_violations,
        "broken_markdown_links": broken_markdown_links,
        "cycle_errors": cycle_errors,
        "errors": errors,
    }
