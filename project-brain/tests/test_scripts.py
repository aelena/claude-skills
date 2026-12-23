"""Tests for the project-brain scripts. Standard library only.

Run from the skill folder:  python -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import check  # noqa: E402
import init  # noqa: E402
import new_day  # noqa: E402
import status  # noqa: E402

EXAMPLE = SKILL / "examples" / "brain"


def run(module, *argv: str) -> tuple[int, str]:
    """Call a script's main() and capture what it prints."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = module.main(list(argv))
    return code, out.getvalue()


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(root).parts}


class TempDirTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()


class InitTests(TempDirTest):
    ARGS = ("--project", "Acme fleet-telemetry", "--owner", "Lead", "--client", "Acme", "--no-git")

    def test_creates_the_tree(self) -> None:
        code, out = run(init, str(self.tmp), *self.ARGS)
        self.assertEqual(code, 0, out)
        for rel in ("brain/00_INDEX.md", "brain/FORMAT.md", "brain/brain.json", "brain/mandate.md",
                    "brain/people.md", "brain/decisions.md", "brain/questions.md", "brain/dependencies.md",
                    "brain/calendar.md", "brain/codebase/README.md", "brain/assessment/README.md",
                    "brain/collaborators/README.md", "brain/log/README.md", "brain/sources/README.md",
                    "CLAUDE.md", "README.md", ".gitignore"):
            self.assertTrue((self.tmp / rel).is_file(), rel)
        claude = (self.tmp / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn(init.BLOCK_START, claude)
        self.assertIn(init.BLOCK_END, claude)
        self.assertIn("Acme fleet-telemetry", claude)
        for path in (self.tmp / "brain").rglob("*.md"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"\{\{[A-Z_]+\}\}", path.name)
        self.assertEqual((self.tmp / ".gitignore").read_text(encoding="utf-8").count("!/brain/"), 1)
        self.assertFalse((self.tmp / ".git").exists())

    def test_is_idempotent_and_never_overwrites(self) -> None:
        run(init, str(self.tmp), *self.ARGS)
        (self.tmp / "brain" / "mandate.md").write_text("# Mine\n", encoding="utf-8")
        before = snapshot(self.tmp)
        code, out = run(init, str(self.tmp), "--project", "Another name", "--no-git")
        self.assertEqual(code, 0)
        self.assertIn("0 created or changed", out)
        self.assertEqual(snapshot(self.tmp), before)

    def test_appends_block_to_an_existing_claude_md(self) -> None:
        (self.tmp / "CLAUDE.md").write_text("# My rules\n\nKeep this.\n", encoding="utf-8")
        run(init, str(self.tmp), *self.ARGS)
        text = (self.tmp / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# My rules\n\nKeep this.\n"))
        self.assertEqual(text.count(init.BLOCK_START), 1)
        run(init, str(self.tmp), *self.ARGS)
        self.assertEqual((self.tmp / "CLAUDE.md").read_text(encoding="utf-8"), text)
        run(init, str(self.tmp), "--project", "Renamed", "--no-git", "--update-block")
        updated = (self.tmp / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("Renamed", updated)
        self.assertTrue(updated.startswith("# My rules\n\nKeep this.\n"))
        self.assertEqual(updated.count(init.BLOCK_START), 1)

    def test_existing_gitignore_is_kept_with_a_warning(self) -> None:
        (self.tmp / ".gitignore").write_text("*.log\n", encoding="utf-8")
        _, out = run(init, str(self.tmp), *self.ARGS)
        self.assertEqual((self.tmp / ".gitignore").read_text(encoding="utf-8"), "*.log\n")
        self.assertIn("not the project-brain allow-list", out)

    def test_custom_log_dir_and_app(self) -> None:
        run(init, str(self.tmp), *self.ARGS, "--log-dir", "bitacora", "--with-app")
        self.assertTrue((self.tmp / "brain" / "bitacora" / "README.md").is_file())
        self.assertFalse((self.tmp / "brain" / "log").exists())
        self.assertIn('"log_dir": "bitacora"', (self.tmp / "brain" / "brain.json").read_text(encoding="utf-8"))
        self.assertTrue((self.tmp / "app" / "server.py").is_file())
        self.assertTrue((self.tmp / "app" / "static" / "app.js").is_file())
        self.assertFalse((self.tmp / "app" / "tests").exists())

    def test_dry_run_writes_nothing(self) -> None:
        _, out = run(init, str(self.tmp), *self.ARGS, "--dry-run")
        self.assertIn("would create", out)
        self.assertEqual(list(self.tmp.iterdir()), [])

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_git_init(self) -> None:
        run(init, str(self.tmp), "--project", "P")
        self.assertTrue((self.tmp / ".git").exists())

    def test_no_assessment_leaves_it_out_and_passes_check(self) -> None:
        code, out = run(init, str(self.tmp), *self.ARGS, "--no-assessment")
        self.assertEqual(code, 0, out)
        self.assertFalse((self.tmp / "brain" / "assessment").exists())
        self.assertFalse((self.tmp / "brain" / "codebase").exists())
        for rel in ("brain/00_INDEX.md", "brain/calendar.md", "CLAUDE.md", "README.md"):
            text = (self.tmp / rel).read_text(encoding="utf-8")
            self.assertNotIn("<!--", text.replace(init.BLOCK_START, "").replace(init.BLOCK_END, ""), rel)
            self.assertNotIn("assessment/", text, rel)
        code, out = run(check, str(self.tmp), "--strict")
        self.assertEqual(code, 0, out)

    def test_default_tree_has_no_template_markers(self) -> None:
        run(init, str(self.tmp), *self.ARGS)
        for rel in ("brain/00_INDEX.md", "brain/calendar.md", "CLAUDE.md"):
            text = (self.tmp / rel).read_text(encoding="utf-8")
            self.assertNotIn("if:assessment", text, rel)
            self.assertNotIn("<!-- end -->", text, rel)
            self.assertIn("assessment/", text, rel)

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_refuses_a_product_repository(self) -> None:
        git = ["git", "-C", str(self.tmp)]
        subprocess.run(git + ["init", "-q"], check=True)
        (self.tmp / "main.py").write_text("print(1)\n", encoding="utf-8")
        subprocess.run(git + ["add", "main.py"], check=True)
        code, out = run(init, str(self.tmp), "--project", "P")
        self.assertEqual(code, 2, out)
        self.assertIn("already tracks 1 other file", out)
        self.assertFalse((self.tmp / "brain").exists())
        self.assertFalse((self.tmp / ".gitignore").exists())
        sub = self.tmp / "notes"
        sub.mkdir()
        code, out = run(init, str(sub), "--project", "P")
        self.assertEqual(code, 2, out)
        self.assertIn("is inside the git repository", out)
        self.assertEqual(list(sub.iterdir()), [])
        code, out = run(init, str(sub), "--project", "P", "--in-existing-repo")
        self.assertEqual(code, 0, out)
        self.assertTrue((sub / "brain" / "00_INDEX.md").exists())

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_init_again_in_its_own_repository(self) -> None:
        run(init, str(self.tmp), "--project", "P")
        subprocess.run(["git", "-C", str(self.tmp), "add", "-A"], check=True, capture_output=True)
        code, out = run(init, str(self.tmp), "--project", "P")
        self.assertEqual(code, 0, out)

    def test_fresh_brain_passes_check(self) -> None:
        run(init, str(self.tmp), *self.ARGS)
        code, out = run(check, str(self.tmp))
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)


class ExampleBrainTest(TempDirTest):
    """A private copy of the example brain to break on purpose."""

    def setUp(self) -> None:
        super().setUp()
        self.brain = self.tmp / "brain"
        shutil.copytree(EXAMPLE, self.brain)

    def edit(self, rel: str, old: str, new: str) -> None:
        path = self.brain / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"fixture text not found in {rel}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def assert_error(self, pattern: str) -> str:
        code, out = run(check, str(self.brain))
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"ERROR .*" + pattern)
        return out


class CheckTests(ExampleBrainTest):
    def test_example_passes_cleanly(self) -> None:
        code, out = run(check, str(EXAMPLE), "--strict")
        self.assertEqual(code, 0, out)
        self.assertIn("6 questions, 4 dependencies, 5 findings in 2 file(s), 8 outcomes, 13 activities", out)

    def test_impossible_date(self) -> None:
        self.edit("questions.md", "- raised: 2027-03-01", "- raised: 2027-13-01")
        self.assert_error(r"raised '2027-13-01' is not a YYYY-MM-DD date")

    def test_bad_enum(self) -> None:
        self.edit("questions.md", "- status: ready", "- status: pending")
        self.assert_error(r"Q1: status 'pending' is not one of")

    def test_missing_field(self) -> None:
        self.edit("dependencies.md", "- last-checked: 2027-03-02\n", "")
        self.assert_error(r"D2: missing field\(s\): last-checked")

    def test_empty_field(self) -> None:
        self.edit("assessment/02_testing.md", "- seen: 2027-03-01", "- seen:")
        self.assert_error(r"TEST-01: empty field\(s\) seen")

    def test_duplicate_id(self) -> None:
        self.edit("assessment/02_testing.md", "### TEST-03 ·", "### TEST-01 ·")
        self.assert_error(r"TEST-01: duplicate ID")

    def test_dangling_references(self) -> None:
        self.edit("calendar.md", "Waits for: Q4, 7.", "Waits for: Q44, 77.")
        out = self.assert_error(r"activity 10: refers to Q44, which does not exist")
        self.assertIn("activity 10: refers to calendar activity 77", out)
        self.edit("dependencies.md", "- blocks: 11", "- blocks: 11, SEC-09")
        self.assert_error(r"D1: refers to SEC-09")

    def test_bad_heading(self) -> None:
        self.edit("questions.md", "### Q4 · Which model", "### Q4 - Which model")
        self.assert_error(r"Q4: heading must be")
        self.edit("questions.md", "### Q4 - Which model", "### Which model")
        self.assert_error(r"level-3 heading is not an item")

    def test_status_consistency(self) -> None:
        self.edit("questions.md", "- asked: 2027-03-02\n- answer: —", "- asked: —\n- answer: —")
        self.assert_error(r"Q2: status is asked but 'asked' has no date")

    def test_broken_link_and_bad_json(self) -> None:
        self.edit("mandate.md", "[calendar](calendar.md)", "[calendar](calender.md)")
        self.assert_error(r"broken link to calender\.md")
        (self.brain / "brain.json").write_text("{not json", encoding="utf-8")
        self.assert_error(r"brain\.json is not valid JSON")

    def test_remedy_language_is_a_warning(self) -> None:
        self.edit("assessment/02_testing.md", "**Why it matters.** Real data", "**Why it matters.** We should delete it. Real data")
        code, out = run(check, str(self.brain))
        self.assertEqual(code, 0, out)
        self.assertIn("remedy language", out)
        self.assertEqual(run(check, str(self.brain), "--strict")[0], 1)

    def test_heading_inside_code_fence_is_ignored(self) -> None:
        self.edit("questions.md", "Kept for the record.", "Kept.\n\n```\n### not an item\n```")
        self.assertEqual(run(check, str(self.brain))[0], 0)

    def test_no_brain(self) -> None:
        self.assertEqual(run(check, str(self.tmp / "nowhere"))[0], 2)


class RoadmapTests(ExampleBrainTest):
    """The optional roadmap: absent, scaffolded, and contradicting the rest of the brain."""

    def remove_roadmap(self) -> None:
        (self.brain / "roadmap.md").unlink()
        self.edit("00_INDEX.md", "- [roadmap.md](roadmap.md)", "- a roadmap")

    def test_a_brain_without_a_roadmap_is_complete(self) -> None:
        self.remove_roadmap()
        code, out = run(check, str(self.brain), "--strict")
        self.assertEqual(code, 0, out)
        self.assertNotIn("outcomes", out)
        self.assertNotIn("Roadmap", run(status, str(self.brain))[1])

    def test_kind_is_optional_but_checked(self) -> None:
        path = self.brain / "roadmap.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"- kind: .*\n", "", text), encoding="utf-8")
        self.assertEqual(run(check, str(self.brain), "--strict")[0], 0)
        path.write_text(text.replace("- kind: build", "- kind: nice-to-have", 1), encoding="utf-8")
        self.assert_error(r"RM-04: kind 'nice-to-have' is not one of")

    def test_format_errors(self) -> None:
        for old, new, expected in (
                ("- status: in-progress", "- status: blocked", r"RM-01 has the unknown status"),
                ("- status: in-progress", "- status:", r"RM-01: status is required"),
                ("- date: 2027-03-31", "- date: 2027-02-31", r"MS-01: date '2027-02-31' is not a"),
                ("- owner: Lead\n", "", r"RM-01: missing field\(s\): owner"),
                ("### MS-02 ·", "### QA-02 ·", r"QA-02: the roadmap holds"),
                ("### RM-08 ·", "### RM-07 ·", r"RM-07: duplicate ID")):
            with self.subTest(new=new):
                shutil.copy(EXAMPLE / "roadmap.md", self.brain / "roadmap.md")
                self.edit("roadmap.md", old, new)
                self.assert_error(expected)

    def test_disagreements_with_the_calendar(self) -> None:
        self.edit("roadmap.md", "- to-finish: Q4", "- to-finish: Q44")
        out = self.assert_error(r"RM-05 needs Q44, which does not exist")
        self.assertIn("Calendar 10 waits for Q4, which RM-05 does not list", out)
        self.edit("roadmap.md", "- activities: 13", "- activities: —")
        code, out = run(check, str(self.brain))
        self.assertRegex(out, r"WARN\w* .*Calendar activity 13 is in no outcome")

    def test_scaffold_with_a_roadmap(self) -> None:
        for extra in ((), ("--no-assessment",)):
            with self.subTest(extra=extra):
                root = self.tmp / f"new{len(extra)}"
                root.mkdir()
                run(init, str(root), *InitTests.ARGS, *extra)
                self.assertFalse((root / "brain" / "roadmap.md").exists())
                self.assertNotIn("roadmap", (root / "brain" / "00_INDEX.md").read_text(encoding="utf-8"))
                before = snapshot(root)
                run(init, str(root), *InitTests.ARGS, *extra, "--with-roadmap")
                after = snapshot(root)
                self.assertEqual(set(after) - set(before), {"brain/roadmap.md"})
                self.assertEqual({k: after[k] for k in before}, before)
                fresh = self.tmp / f"fresh{len(extra)}"
                fresh.mkdir()
                run(init, str(fresh), *InitTests.ARGS, *extra, "--with-roadmap")
                self.assertIn("(roadmap.md)", (fresh / "brain" / "00_INDEX.md").read_text(encoding="utf-8"))
                code, out = run(check, str(fresh), "--strict")
                self.assertEqual(code, 0, out)
                self.assertIn("1 outcomes", out)


class NewDayTests(TempDirTest):
    def setUp(self) -> None:
        super().setUp()
        run(init, str(self.tmp), "--project", "P", "--owner", "Lead", "--no-git")
        self.brain = self.tmp / "brain"

    def test_creates_once(self) -> None:
        code, out = run(new_day, str(self.tmp), "--date", "2027-03-03")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("created"))
        path = self.brain / "log" / "2027-03-03.md"
        self.assertTrue(path.read_text(encoding="utf-8").startswith("# Log 2027-03-03 (Wednesday)"))
        path.write_text(path.read_text(encoding="utf-8") + "\n- my note\n", encoding="utf-8")
        before = path.read_bytes()
        code, out = run(new_day, str(self.tmp), "--date", "2027-03-03")
        self.assertTrue(out.startswith("exists"))
        self.assertEqual(path.read_bytes(), before)

    def test_prompts_are_numbered_quoted_and_placed_before_done(self) -> None:
        run(new_day, str(self.tmp), "--date", "2027-03-03", "--prompt", "First line.\n\nThird line.")
        run(new_day, str(self.tmp), "--date", "2027-03-03", "--prompt", "Again.", "--who", "Sponsor")
        text = (self.brain / "log" / "2027-03-03.md").read_text(encoding="utf-8")
        self.assertIn("## Prompt 1 (Lead, verbatim)\n\n> First line.\n>\n> Third line.\n", text)
        self.assertIn("## Prompt 2 (Sponsor, verbatim)\n\n> Again.\n", text)
        self.assertLess(text.index("## Prompt 2"), text.index("## Done"))
        self.assertEqual(run(check, str(self.tmp))[0], 0)

    def test_bitacora_folder_is_used_when_no_log_dir_is_set(self) -> None:
        (self.brain / "brain.json").write_text('{"title": "P"}', encoding="utf-8")
        shutil.rmtree(self.brain / "log")
        (self.brain / "bitacora").mkdir()
        run(new_day, str(self.tmp), "--date", "2027-03-03")
        self.assertTrue((self.brain / "bitacora" / "2027-03-03.md").is_file())

    def test_default_date_is_today(self) -> None:
        run(new_day, str(self.tmp))
        self.assertTrue((self.brain / "log" / f"{date.today().isoformat()}.md").is_file())


class StatusTests(unittest.TestCase):
    def test_overview_of_the_example(self) -> None:
        code, out = run(status, str(EXAMPLE))
        self.assertEqual(code, 0)
        lines = out.strip().split("\n")
        self.assertLessEqual(len(lines), 15)
        self.assertIn("Questions: 6 · open 2 · ready 1 · asked 1 · answered 1 · dropped 1", out)
        self.assertIn("High priority, not yet asked: Q1, Q5", out)
        self.assertRegex(out, r"At risk: D2 late")
        self.assertIn("Findings: 5 in 2 file(s) · high 2 · medium 2 · low 1", out)
        self.assertIn("Roadmap: 0/8 outcomes done · next Staging open to Acme, Month 1", out)
        self.assertIn("can move: RM-01, RM-04", out)
        self.assertIn("Calendar: Stage 0. Ground · 2/4 done", out)
        self.assertIn("Log: latest 2027-03-01", out)


class ConsistencyTests(unittest.TestCase):
    def test_format_copies_are_identical(self) -> None:
        canonical = (SKILL / "reference" / "FORMAT.md").read_bytes()
        for copy in (SKILL / "templates" / "brain" / "FORMAT.md", EXAMPLE / "FORMAT.md"):
            self.assertEqual(copy.read_bytes(), canonical, copy)

    def test_app_reads_the_example_like_the_scripts(self) -> None:
        sys.path.insert(0, str(SKILL / "app"))
        try:
            from brain import Brain  # type: ignore[import-not-found]
        finally:
            sys.path.remove(str(SKILL / "app"))
        app = Brain(EXAMPLE)
        self.assertEqual(len(app.api_questions()["items"]), 6)
        self.assertEqual(len(app.api_dependencies()["items"]), 4)
        self.assertEqual(len(app.api_assessment()["items"]), 5)
        roadmap = app.api_roadmap()
        self.assertEqual((len(roadmap["items"]), roadmap["problems"]), (8, []))
        self.assertEqual(app.api_config()["people"], ["Lead", "Sponsor", "Domain owner", "Acme", "Claude"])

    def test_skill_front_matter(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m)
        meta = dict(re.findall(r"^([a-z-]+):\s*(.*)$", m.group(1), re.M))
        self.assertEqual(meta["name"], "project-brain")
        self.assertLess(len(meta["description"]), 1024)
        for key in ("argument-hint", "license", "compatibility"):
            self.assertIn(key, meta)


if __name__ == "__main__":
    unittest.main()
