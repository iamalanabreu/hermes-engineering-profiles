#!/usr/bin/env python3
"""Preview or apply an agnostic LLM Wiki second-brain layer for any Hermes profile.

Dry-run by default: outputs a JSON plan without mutating the filesystem or Hermes.
Pass --apply to execute. In --mode init, only the empty wiki skeleton is created
so the user can complete the 5-question Intake and approve SCHEMA.md first.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import re
import shutil
import subprocess

VALID_MODES = ("attach", "init")
PROFILE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
WIKI_SUBDIRS = ("raw/assets", "entities", "concepts", "comparisons", "queries")

GITIGNORE_CONTENT = """.DS_Store
._*
.obsidian/workspace*.json
.trash/
"""

INDEX_TEMPLATE = """---
title: "LLM Wiki Index"
type: index
status: active
context: general
tags:
  - knowledge-management
created: {today}
updated: {today}
---

# Index

## Entities

## Concepts

## Comparisons

## Queries

## Raw Sources
"""

LOG_TEMPLATE = """---
title: "LLM Wiki Log"
type: log
status: active
context: general
tags:
  - knowledge-management
created: {today}
updated: {today}
---

# Log

- `{today}` | `init` | `wiki-initialization` | `index.md`, `log.md`, `.gitignore`
"""


def validate_profile_name(profile: str) -> str:
    if not PROFILE_RE.fullmatch(profile) or profile == "default":
        raise ValueError(f"Invalid profile name: {profile!r}")
    return profile


def build_commands(
    profile: str,
    wiki_path: Path,
    *,
    hermes_bin: str = "hermes",
    timezone: str = "UTC",
    cron_expr: str = "0 18 * * 0",
) -> list[list[str]]:
    path_str = str(wiki_path)
    lint_prompt = (
        f"Run the weekly LLM Wiki lint audit on {path_str}. "
        "Check for: (1) broken [[wikilinks]], (2) orphan pages with no incoming links, "
        "(3) contested pages, (4) pages at least 90 days behind their newest source, "
        "and (5) tags outside the approved schema. Report findings highest severity first. "
        "Do NOT modify, delete, rename, or create any files until approved."
    )
    return [
        [hermes_bin, "-p", profile, "skills", "install", "official/research/llm-wiki"],
        [hermes_bin, "-p", profile, "config", "set", "--force", "WIKI_PATH", path_str],
        [hermes_bin, "-p", profile, "config", "set", "--force", "OBSIDIAN_VAULT_PATH", path_str],
        [
            hermes_bin,
            "-p",
            profile,
            "cron",
            "create",
            cron_expr,
            "--name",
            "llm-wiki-weekly-lint",
            "--skill",
            "llm-wiki",
            "--skill",
            "llm-wiki-ops",
            "--workdir",
            path_str,
            "--timezone",
            timezone,
            "--deliver",
            f"bot-chat:{profile}",
            lint_prompt,
        ],
    ]


def plan(
    mode: str,
    profile: str,
    wiki_path: str | Path,
    *,
    hermes_bin: str = "hermes",
    timezone: str = "UTC",
    cron_expr: str = "0 18 * * 0",
    git_init: bool = False,
) -> dict:
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode: {mode!r}")
    validate_profile_name(profile)
    resolved = Path(wiki_path).expanduser().resolve()
    commands = build_commands(
        profile,
        resolved,
        hermes_bin=hermes_bin,
        timezone=timezone,
        cron_expr=cron_expr,
    )
    skeleton_dirs = [str(resolved / sub) for sub in WIKI_SUBDIRS] if mode == "init" else []
    skeleton_files = (
        [str(resolved / ".gitignore"), str(resolved / "index.md"), str(resolved / "log.md")]
        if mode == "init"
        else []
    )
    return {
        "mode": mode,
        "profile": profile,
        "wiki_path": str(resolved),
        "timezone": timezone,
        "cron": cron_expr,
        "git_init": bool(git_init and mode == "init"),
        "skeleton_dirs": skeleton_dirs,
        "skeleton_files": skeleton_files,
        "commands": commands,
        "notes": [
            "Dry-run by default; pass --apply to execute.",
            "No wiki content pages are created before the 5-question Intake and Schema approval.",
            "Add llm-wiki and llm-wiki-ops to skills.auto_load in the target profile config.yaml if desired.",
        ],
    }


def apply_plan(
    planned: dict,
    *,
    skip_hermes: bool = False,
) -> dict:
    wiki_root = Path(planned["wiki_path"])
    created_files: list[str] = []
    if planned["mode"] == "init":
        today = date.today().isoformat()
        for sub in WIKI_SUBDIRS:
            (wiki_root / sub).mkdir(parents=True, exist_ok=True)
        defaults = {
            ".gitignore": GITIGNORE_CONTENT,
            "index.md": INDEX_TEMPLATE.format(today=today),
            "log.md": LOG_TEMPLATE.format(today=today),
        }
        for rel, content in defaults.items():
            target = wiki_root / rel
            if not target.exists():
                target.write_text(content, encoding="utf-8")
                created_files.append(str(target))
        if planned["git_init"] and not (wiki_root / ".git").exists():
            git_bin = shutil.which("git")
            if git_bin is None:
                raise ValueError("git executable not found")
            subprocess.run([git_bin, "init", "-b", "main"], cwd=wiki_root, check=True)

    executed: list[list[str]] = []
    if not skip_hermes:
        hermes_bin = planned["commands"][0][0]
        executable = shutil.which(hermes_bin)
        if executable is None:
            raise ValueError(f"Hermes executable not found: {hermes_bin!r}")
        for cmd in planned["commands"]:
            run_cmd = [executable, *cmd[1:]]
            res = subprocess.run(run_cmd, check=False)
            if res.returncode != 0:
                raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(run_cmd)}")
            executed.append(run_cmd)

    return {
        "status": "PASS",
        "mode": planned["mode"],
        "profile": planned["profile"],
        "wiki_path": str(wiki_root),
        "created_files": created_files,
        "executed_commands": executed,
        "skipped_hermes": skip_hermes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=VALID_MODES)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--wiki-path", required=True)
    parser.add_argument("--hermes", default="hermes")
    parser.add_argument("--timezone", default="UTC")
    parser.add_argument("--cron", default="0 18 * * 0")
    parser.add_argument("--git-init", action="store_true")
    parser.add_argument("--skip-hermes", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        planned = plan(
            args.mode,
            args.profile,
            args.wiki_path,
            hermes_bin=args.hermes,
            timezone=args.timezone,
            cron_expr=args.cron,
            git_init=args.git_init,
        )
        if not args.apply:
            print(json.dumps(planned, indent=2))
            return 0
        result = apply_plan(planned, skip_hermes=args.skip_hermes)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
