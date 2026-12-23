"""Tests for the roadmap: computed state, blockers, longest chain, disagreements."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import roadmap  # noqa: E402
from brain import Brain  # noqa: E402

CALENDAR = """# Calendar

## Stage 0. Ground

1. Set up. *Done 2027-01-04.*
2. Build. Waits for: 1, Q1.
3. Ship. Waits for: 2, D1.
"""
QUESTIONS = """# Questions

### Q1 · Which key?
- for: Sponsor
- status: open

### Q2 · Old
- for: Sponsor
- status: answered
"""
DEPENDENCIES = """# Inputs

### D1 · User list
- team: IT
- status: unknown
"""
MILESTONES = """# Roadmap

### MS-02 · Later
- date: 2027-02-15

### MS-01 · Sooner
- date: 2027-01-07
"""


def outcome(num: int, **fields: str) -> str:
    base = {"milestone": "MS-01", "status": "planned", "depends": "—", "activities": "—", "to-start": "—", "to-finish": "—"}
    base.update({k.replace("_", "-"): v for k, v in fields.items()})
    return f"\n### RM-0{num} · Outcome {num}\n" + "".join(f"- {k}: {v}\n" for k, v in base.items()) + "\nBody.\n"


GOOD = [
    dict(status="done", activities="1"),
    dict(depends="RM-01", activities="2", to_start="Q2", to_finish="Q1, scores from the analyst"),
    dict(depends="RM-02", activities="3", to_start="D1", milestone="MS-02"),
    dict(depends="RM-01, RM-02", milestone="MS-02"),
]


class RoadmapTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name, text in (("calendar.md", CALENDAR), ("questions.md", QUESTIONS), ("dependencies.md", DEPENDENCIES)):
            (self.root / name).write_text(text, encoding="utf-8")

    def load(self, *changes: dict) -> dict:
        """The good roadmap with ``changes[n]`` laid over outcome n + 1."""
        rows = [{**row, **(changes[n] if n < len(changes) else {})} for n, row in enumerate(GOOD)]
        text = MILESTONES + "".join(outcome(n + 1, **row) for n, row in enumerate(rows))
        (self.root / "roadmap.md").write_text(text, encoding="utf-8")
        return Brain(self.root).api_roadmap()

    def test_states_are_computed(self) -> None:
        data = self.load()
        self.assertEqual({o["id"]: o["state"] for o in data["items"]},
                         {"RM-01": "done", "RM-02": "ready", "RM-03": "blocked", "RM-04": "waiting"})
        self.assertEqual([m["id"] for m in data["milestones"]], ["MS-01", "MS-02"])  # by date
        self.assertEqual(data["problems"], [])
        self.assertEqual([o["unlocks"] for o in data["items"]], [3, 2, 0, 0])

    def test_blockers_count_what_stands_behind_them(self) -> None:
        reach = {b["chip"]["label"]: b["reach"] for b in self.load()["blockers"]}
        self.assertEqual(reach, {"Q1": 3, "scores from the analyst": 3, "D1": 1})  # the answered Q2 holds nothing

    def test_chain_and_map_edges(self) -> None:
        data = self.load()
        self.assertEqual(data["chain"], ["RM-02", "RM-03"])  # done work is not on the chain
        self.assertEqual(data["items"][3]["map_edges"], ["RM-02"])  # RM-01 is implied by RM-02

    def assertProblem(self, data: dict, text: str) -> None:
        self.assertTrue(any(text in p["text"] for p in data["problems"]), data["problems"])

    def test_each_disagreement_is_reported(self) -> None:
        cases = [
            ("depends on RM-09, which does not exist", [{}, dict(depends="RM-01, RM-09")]),
            ("Circular dependency among RM-02, RM-03", [{}, dict(depends="RM-03")]),
            ("RM-02 has no known milestone", [{}, dict(milestone="MS-07")]),
            ("RM-03 is due before RM-02", [{}, dict(milestone="MS-02"), dict(milestone="MS-01")]),
            ("unknown status", [{}, dict(status="nearly")]),
            ("activity 9, which does not exist", [{}, dict(activities="2, 9")]),
            ("activity 2 is in no outcome", [{}, dict(activities="—")]),
            ("activity 3 is in both", [{}, dict(activities="2, 3")]),
            ("needs Q8, which does not exist", [{}, dict(to_start="Q8")]),
            ("RM-02 is done but calendar 2 is not", [{}, dict(status="done")]),
            ("Every calendar activity of RM-01 is done", [dict(status="in-progress")]),
            ("Calendar 3 waits for 2, but RM-03 does not depend on RM-02", [{}, {}, dict(depends="RM-01")]),
            ("Calendar 2 waits for Q1, which RM-02 does not list", [{}, dict(to_finish="—")]),
        ]
        for expected, changes in cases:
            with self.subTest(expected):
                self.assertProblem(self.load(*changes), expected)

    def test_references_link_to_the_roadmap(self) -> None:
        self.load()
        (self.root / "note.md").write_text("# Note\n\nSee RM-02.\n", encoding="utf-8")
        self.assertIn('href="#/roadmap/RM-02"', Brain(self.root).api_file("note.md")["html"])

    def test_overview_shows_the_next_unfinished_milestone(self) -> None:
        self.load()
        summary = Brain(self.root).api_overview()["roadmap"]
        self.assertEqual((summary["milestone"]["id"], summary["done"], summary["total"]), ("MS-01", 1, 2))
        self.assertEqual([o["id"] for o in summary["movable"]], ["RM-02"])

    def test_a_brain_without_a_roadmap(self) -> None:
        brain = Brain(self.root)
        self.assertFalse(brain.api_config()["roadmap"])
        self.assertIsNone(brain.api_overview()["roadmap"])
        self.assertEqual(brain.api_roadmap()["items"], [])
        self.load()
        self.assertTrue(Brain(self.root).api_config()["roadmap"])

    def test_kind_is_optional(self) -> None:
        self.assertEqual([o["kind"] for o in self.load()["items"]], ["", "", "", ""])
        path = self.root / "roadmap.md"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "- status: planned", "- kind: foundation\n- status: planned", 1), encoding="utf-8")
        data = Brain(self.root).api_roadmap()
        self.assertEqual(sorted(o["kind"] for o in data["items"]), ["", "", "", "foundation"])
        self.assertEqual(data["problems"], [])
        self.assertIn("* Outcome", roadmap.as_text(data))

    def test_a_milestone_may_have_no_date_yet(self) -> None:
        self.load()
        path = self.root / "roadmap.md"
        path.write_text(path.read_text(encoding="utf-8").replace("- date: 2027-01-07", "- date: —"), encoding="utf-8")
        data = Brain(self.root).api_roadmap()
        self.assertEqual(data["problems"], [])
        self.assertEqual([m["id"] for m in data["milestones"]], ["MS-02", "MS-01"])  # undated last

    def test_a_finding_prefix_may_be_rm(self) -> None:
        self.load()
        (self.root / "assessment").mkdir()
        (self.root / "assessment" / "01_risk.md").write_text("### RM-77 · A finding\n- severity: low\n", encoding="utf-8")
        chip = Brain(self.root)
        chip._fresh()
        out = chip._chip({"ref": "RM-77", "kind": "roadmap", "label": "RM-77", "text": ""}, {}, {})
        self.assertEqual((out["kind"], out["blocking"], out["href"]), ("finding", False, "#/assessment/RM-77"))

    def test_terminal_print(self) -> None:
        out = io.StringIO()
        self.load({}, dict(activities="—"))
        with contextlib.redirect_stdout(out):
            self.assertEqual(roadmap.main(["--brain", str(self.root)]), 0)
        self.assertIn("[!] RM-03 Outcome 3  <- D1", out.getvalue())
        self.assertIn("Calendar activity 2 is in no outcome", out.getvalue())
        (self.root / "roadmap.md").unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(roadmap.main(["--brain", str(self.root)]), 1)


if __name__ == "__main__":
    unittest.main()
