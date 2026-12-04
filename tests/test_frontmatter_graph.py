"""Tests for `RAW -> SPEC -> TECH` YAML Frontmatter & DAG Integrity Validator."""

from __future__ import annotations

from pathlib import Path

from a2a_wiki.frontmatter_graph import parse_yaml_frontmatter, validate_frontmatter_graph


def test_bundled_wiki_passes_strict_frontmatter_graph_100_percent() -> None:
    report = validate_frontmatter_graph(strict_coverage=True)
    assert report["valid"] is True, f"Bundled wiki validation failed: {report['errors']}"
    assert report["total_documents"] == 24
    assert report["counts_by_type"] == {"RAW": 4, "SPEC": 10, "TECH": 10}
    assert report["orphan_raw_ids"] == []
    assert report["uncovered_spec_ids"] == []
    assert report["duplicate_ids"] == []
    assert report["missing_source_refs"] == []
    assert report["lane_direction_violations"] == []
    assert report["broken_markdown_links"] == []
    assert report["cycle_errors"] == []


def test_validator_catches_orphan_raw_and_uncovered_spec(tmp_path: Path) -> None:
    (tmp_path / "raw-001.md").write_text(
        "---\n"
        "id: RAW-001-orphan\n"
        "type: RAW\n"
        "title: Orphan Raw\n"
        "protocol_version: A2A v1.0.1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/raw-001/\n"
        "source_ids: []\n"
        "updated_at: 2026-12-04\n"
        "---\n# Raw\n",
        encoding="utf-8",
    )
    rep = validate_frontmatter_graph(tmp_path, strict_coverage=True)
    assert rep["valid"] is False
    assert "RAW-001-orphan" in rep["orphan_raw_ids"]


def test_validator_catches_missing_source_id_and_backward_lane_dependency(tmp_path: Path) -> None:
    (tmp_path / "raw-001.md").write_text(
        "---\n"
        "id: RAW-001-base\n"
        "type: RAW\n"
        "title: Base Raw\n"
        "protocol_version: A2A v1.0.1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/raw-001/\n"
        "source_ids: []\n"
        "updated_at: 2026-12-04\n"
        "---\n# Raw\n",
        encoding="utf-8",
    )
    (tmp_path / "tech-001.md").write_text(
        "---\n"
        "id: TECH-001-impl\n"
        "type: TECH\n"
        "title: Tech Impl\n"
        "protocol_version: A2A v1.0.1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/tech-001/\n"
        "source_ids: [SPEC-999-missing]\n"
        "updated_at: 2026-12-04\n"
        "---\n# Tech\n",
        encoding="utf-8",
    )
    (tmp_path / "spec-001.md").write_text(
        "---\n"
        "id: SPEC-001-bad\n"
        "type: SPEC\n"
        "title: Bad Spec\n"
        "protocol_version: A2A v1.0.1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/spec-001/\n"
        "source_ids: [RAW-001-base, TECH-001-impl]\n"
        "updated_at: 2026-12-04\n"
        "---\n# Spec\n",
        encoding="utf-8",
    )
    rep = validate_frontmatter_graph(tmp_path, strict_coverage=False)
    assert rep["valid"] is False
    assert any(m["missing_source_id"] == "SPEC-999-missing" for m in rep["missing_source_refs"])
    assert len(rep["lane_direction_violations"]) >= 1


def test_validator_catches_cycle_and_broken_markdown_link(tmp_path: Path) -> None:
    (tmp_path / "raw-001.md").write_text(
        "---\n"
        "id: RAW-001-a\n"
        "type: RAW\n"
        "title: Raw A\n"
        "protocol_version: v1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/a/\n"
        "source_ids: []\n"
        "updated_at: 2026-12-04\n"
        "---\nSee [missing](does-not-exist.md).\n",
        encoding="utf-8",
    )
    (tmp_path / "spec-001.md").write_text(
        "---\n"
        "id: SPEC-001-b\n"
        "type: SPEC\n"
        "title: Spec B\n"
        "protocol_version: v1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/b/\n"
        "source_ids: [RAW-001-a, SPEC-002-c]\n"
        "updated_at: 2026-12-04\n"
        "---\n# B\n",
        encoding="utf-8",
    )
    (tmp_path / "spec-002.md").write_text(
        "---\n"
        "id: SPEC-002-c\n"
        "type: SPEC\n"
        "title: Spec C\n"
        "protocol_version: v1\n"
        "tags: [a2a]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/c/\n"
        "source_ids: [RAW-001-a, SPEC-001-b]\n"
        "updated_at: 2026-12-04\n"
        "---\n# C\n",
        encoding="utf-8",
    )
    rep = validate_frontmatter_graph(tmp_path, strict_coverage=False)
    assert rep["valid"] is False
    assert len(rep["cycle_errors"]) >= 1
    assert len(rep["broken_markdown_links"]) == 1


def test_validator_rejects_secret_like_token_in_wiki_doc(tmp_path: Path) -> None:
    fake_tok = "AKIA" + ("1234567890ABCDEF")
    (tmp_path / "raw-001.md").write_text(
        "---\n"
        "id: RAW-001-sec\n"
        "type: RAW\n"
        "title: Secret Leak Test\n"
        "protocol_version: v1\n"
        "tags: [sec]\n"
        "canonical_url: https://khoaphan.dev/a2a-wiki/sec/\n"
        "source_ids: []\n"
        "updated_at: 2026-12-04\n"
        f"---\nLeaked {fake_tok}\n",
        encoding="utf-8",
    )
    rep = validate_frontmatter_graph(tmp_path, strict_coverage=False)
    assert rep["valid"] is False
    assert any("aws_access_key" in err for err in rep["errors"])


def test_yaml_block_list_parsing() -> None:
    fm, body, err = parse_yaml_frontmatter(
        "---\n"
        "id: RAW-001-list\n"
        "tags:\n"
        "  - a2a\n"
        "  - mcpb\n"
        "---\nHello\n"
    )
    assert err is None
    assert fm is not None
    assert fm["tags"] == ["a2a", "mcpb"]
    assert body.strip() == "Hello"
