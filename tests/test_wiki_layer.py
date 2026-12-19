from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import audit_wiki  # noqa: E402
import setup_wiki_layer  # noqa: E402


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _seed_valid_wiki(root: Path) -> None:
    _write(
        root / "SCHEMA.md",
        "# Schema\n\n## Approved Tags (2)\n- `architecture`, `knowledge-management`\n",
    )
    _write(root / "raw/2026-01-01-source.md", "# Source\n")
    _write(
        root / "entities/tool-a.md",
        "---\ntags:\n  - architecture\n---\nLinks: [[concepts/pattern-b]] [[comparisons/a-vs-b]] [[raw/2026-01-01-source]]\n",
    )
    _write(
        root / "concepts/pattern-b.md",
        "---\ntags:\n  - knowledge-management\n---\nLinks: [[entities/tool-a]] [[comparisons/a-vs-b]] [[raw/2026-01-01-source]]\n",
    )
    _write(
        root / "comparisons/a-vs-b.md",
        "---\ntags:\n  - architecture\n---\nLinks: [[entities/tool-a]] [[concepts/pattern-b]] [[raw/2026-01-01-source]]\n",
    )
    _write(
        root / "index.md",
        "# Index\n- [[entities/tool-a]]\n- [[concepts/pattern-b]]\n- [[comparisons/a-vs-b]]\n",
    )
    _write(root / "log.md", "# Log\n- `2026-01-01` | `init` | `seed` | `index.md`\n")


class WikiLayerTests(unittest.TestCase):
    def test_setup_plan_init_and_attach(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp) / "vault"
            init_plan = setup_wiki_layer.plan("init", "research-lab", wiki, git_init=True)
            self.assertEqual(init_plan["mode"], "init")
            self.assertTrue(init_plan["git_init"])
            self.assertGreater(len(init_plan["skeleton_dirs"]), 0)
            self.assertFalse(wiki.exists())

            attach_plan = setup_wiki_layer.plan("attach", "research-lab", wiki)
            self.assertEqual(attach_plan["mode"], "attach")
            self.assertEqual(attach_plan["skeleton_dirs"], [])
            self.assertEqual(len(attach_plan["commands"]), 4)

    def test_setup_rejects_invalid_profile(self) -> None:
        with self.assertRaises(ValueError):
            setup_wiki_layer.plan("init", "default", "/tmp/x")
        with self.assertRaises(ValueError):
            setup_wiki_layer.plan("init", "Bad Name", "/tmp/x")

    def test_setup_apply_init_creates_skeleton_without_content_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp) / "vault"
            planned = setup_wiki_layer.plan("init", "research-lab", wiki, git_init=False)
            result = setup_wiki_layer.apply_plan(planned, skip_hermes=True)
            self.assertEqual(result["status"], "PASS")
            for sub in setup_wiki_layer.WIKI_SUBDIRS:
                self.assertTrue((wiki / sub).is_dir())
            self.assertTrue((wiki / "index.md").is_file())
            self.assertTrue((wiki / "log.md").is_file())
            self.assertTrue((wiki / ".gitignore").is_file())
            self.assertEqual(list((wiki / "entities").glob("*.md")), [])

    def test_audit_passes_for_valid_interlinked_wiki(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp)
            _seed_valid_wiki(wiki)
            report = audit_wiki.audit(wiki)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["wiki_pages"], 3)
            self.assertEqual(report["broken_links"], [])
            self.assertEqual(report["orphan_pages"], [])

    def test_audit_detects_broken_link_orphan_and_bad_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp)
            _seed_valid_wiki(wiki)
            _write(
                wiki / "queries/2026-01-02-q.md",
                "---\ntags:\n  - unapproved-tag\n---\n[[entities/missing]]\n",
            )
            report = audit_wiki.audit(wiki)
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(len(report["broken_links"]), 1)
            self.assertIn("queries/2026-01-02-q", report["orphan_pages"])
            self.assertIn("queries/2026-01-02-q", report["missing_from_index"])
            self.assertEqual(report["invalid_tags"][0]["tag"], "unapproved-tag")


if __name__ == "__main__":
    unittest.main()
