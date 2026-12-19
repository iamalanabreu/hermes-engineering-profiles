#!/usr/bin/env python3
"""Audit an Obsidian-compatible LLM Wiki vault for link integrity, orphans, and schema tags."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

WIKI_DIRS = ("entities", "concepts", "comparisons", "queries")
WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
BACKTICK_TAG_RE = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`")


def load_approved_tags(schema_path: Path) -> set[str]:
    if not schema_path.is_file():
        return set()
    text = schema_path.read_text(encoding="utf-8")
    in_section = False
    tags: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = "approved tags" in stripped.lower()
            continue
        if in_section:
            tags.update(BACKTICK_TAG_RE.findall(stripped))
    return tags


def parse_frontmatter_tags(text: str) -> list[str]:
    if not text.startswith("---\n"):
        return []
    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return []
    fm = parts[1]
    tags: list[str] = []
    in_tags = False
    for line in fm.splitlines():
        if line.strip() == "tags:":
            in_tags = True
            continue
        if in_tags:
            if line.startswith("  - "):
                tags.append(line.strip()[2:].strip().strip("'\""))
            elif line.strip():
                in_tags = False
    return tags


def audit(wiki_path: str | Path, *, schema_path: str | Path | None = None, approved_tags: set[str] | None = None) -> dict:
    root = Path(wiki_path).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Wiki directory does not exist: {root}")

    schema = Path(schema_path).expanduser().resolve() if schema_path else root / "SCHEMA.md"
    allowed_tags = approved_tags if approved_tags is not None else load_approved_tags(schema)

    raw_dir = root / "raw"
    raw_files = sorted(raw_dir.glob("*.md")) if raw_dir.is_dir() else []

    wiki_pages: dict[str, Path] = {}
    for sub in WIKI_DIRS:
        sub_dir = root / sub
        if sub_dir.is_dir():
            for path in sorted(sub_dir.glob("*.md")):
                wiki_pages[f"{sub}/{path.stem}"] = path

    all_targets = set(wiki_pages.keys()) | {f"raw/{p.stem}" for p in raw_files}
    broken_links: list[dict[str, str]] = []
    invalid_tags: list[dict[str, str]] = []
    outgoing: dict[str, set[str]] = defaultdict(set)
    incoming: dict[str, set[str]] = defaultdict(set)

    for slug, path in wiki_pages.items():
        text = path.read_text(encoding="utf-8")
        if allowed_tags:
            for tag in parse_frontmatter_tags(text):
                if tag not in allowed_tags:
                    invalid_tags.append({"page": slug, "tag": tag})
        for match in WIKILINK_RE.findall(text):
            target = match.split("|", 1)[0].split("#", 1)[0].strip()
            if not target:
                continue
            if target not in all_targets:
                broken_links.append({"page": slug, "target": target})
            elif target in wiki_pages and target != slug:
                outgoing[slug].add(target)
                incoming[target].add(slug)

    orphans = sorted(slug for slug in wiki_pages if len(incoming[slug]) == 0)
    low_outgoing = sorted(slug for slug in wiki_pages if len(outgoing[slug]) < 2)
    non_reciprocal = [
        {"page": src, "target": dst}
        for src, targets in sorted(outgoing.items())
        for dst in sorted(targets)
        if src not in outgoing[dst]
    ]

    index_path = root / "index.md"
    index_text = index_path.read_text(encoding="utf-8") if index_path.is_file() else ""
    missing_from_index = sorted(slug for slug in wiki_pages if f"[[{slug}]]" not in index_text)

    log_path = root / "log.md"
    log_entries = (
        [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.startswith("- `")]
        if log_path.is_file()
        else []
    )

    ok = not (broken_links or orphans or low_outgoing or non_reciprocal or invalid_tags or missing_from_index)
    return {
        "status": "PASS" if ok else "FAIL",
        "wiki_path": str(root),
        "raw_sources": len(raw_files),
        "wiki_pages": len(wiki_pages),
        "log_entries": len(log_entries),
        "broken_links": broken_links,
        "orphan_pages": orphans,
        "pages_below_min_links": low_outgoing,
        "non_reciprocal_links": non_reciprocal,
        "invalid_tags": invalid_tags,
        "missing_from_index": missing_from_index,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wiki_path", help="Path to the LLM Wiki root directory")
    parser.add_argument("--schema", help="Optional path to SCHEMA.md")
    args = parser.parse_args()
    try:
        report = audit(args.wiki_path, schema_path=args.schema)
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "PASS" else 1
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
