"""Tests for the parsers and for the Brain payloads over a fixture folder."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from brain import Brain  # noqa: E402
from parsers import (  # noqa: E402
    BrainPathError, needed_rank, normalise_dependency, normalise_finding, normalise_question,
    parse_calendar, parse_decisions, parse_index, parse_item_file, parse_waits, people_in, safe_relative,
    split_decision, split_sections, split_waits, status_key,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"
BRAIN = FIXTURES / "brain"

PEOPLE = ["Lead", "Sponsor", "Domain owner", "Client", "Org admin", "Claude"]

NEW_QUESTIONS = """# Open questions

## For the Sponsor

### Q5 · GitHub account: billing and plan
- for: Sponsor, Org admin
- status: open
- priority: high
- affects: 3, 4
- raised: 2027-03-01
- asked: —
- answer: —

Body line one.

- a body bullet: with a colon

### Q6 - Dash separator, no fields

Only a body.
### Q7 · Ready one
- For: Lead and Claude
- Status: Ready (worded 2027-03-02)
- priority: weird

## Closed

### Q8 · Old one
- status: dropped
"""


class ItemFileTests(unittest.TestCase):
    def test_fields_body_and_groups(self) -> None:
        parsed = parse_item_file(NEW_QUESTIONS)
        self.assertEqual(parsed.title, "Open questions")
        self.assertEqual([i.id for i in parsed.items], ["Q5", "Q6", "Q7", "Q8"])
        q5 = parsed.items[0]
        self.assertEqual(q5.title, "GitHub account: billing and plan")
        self.assertEqual(q5.fields["for"], "Sponsor, Org admin")
        self.assertEqual(q5.fields["asked"], "")  # the em dash means unknown
        self.assertEqual(q5.group, "For the Sponsor")
        self.assertTrue(q5.body.startswith("Body line one."))
        self.assertIn("- a body bullet: with a colon", q5.body)
        self.assertEqual(q5.line, 5)

    def test_lenient_separator_case_and_missing_blank_line(self) -> None:
        parsed = parse_item_file(NEW_QUESTIONS)
        q6, q7, q8 = parsed.items[1:]
        self.assertEqual((q6.title, q6.fields, q6.body), ("Dash separator, no fields", {}, "Only a body."))
        self.assertEqual(q7.fields["for"], "Lead and Claude")
        self.assertEqual(q8.group, "Closed")

    def test_question_normalisation(self) -> None:
        q5, q6, q7, q8 = [normalise_question(i, PEOPLE) for i in parse_item_file(NEW_QUESTIONS).items]
        self.assertEqual((q5["for"], q5["status"], q5["priority"]), (["Sponsor", "Org admin"], "open", "high"))
        self.assertEqual((q6["for"], q6["status"], q6["priority"]), (["Sponsor"], "open", "normal"))
        self.assertEqual((q7["for"], q7["status"], q7["priority"]), (["Lead", "Claude"], "ready", "other"))
        self.assertEqual(q7["status_raw"], "Ready (worded 2027-03-02)")
        self.assertEqual(q8["status"], "dropped")

    def test_unconfigured_people_are_kept_as_written(self) -> None:
        q5, q6, q7, _ = [normalise_question(i) for i in parse_item_file(NEW_QUESTIONS).items]
        self.assertEqual(q5["for"], ["Sponsor", "Org admin"])
        self.assertEqual(q6["for"], ["Unassigned"])  # no "for" field and no configured names
        self.assertEqual(q7["for"], ["Lead", "Claude"])

    def test_dependency_normalisation(self) -> None:
        d1, d2, d3 = [normalise_dependency(i) for i in
                      parse_item_file((BRAIN / "dependencies.md").read_text(encoding="utf-8")).items]
        self.assertEqual((d1["team"], d1["needed"], d1["status"], d1["fallback"]),
                         ("IT / Identity", "Month 1", "late", "password login stays"))
        self.assertEqual((d2["status"], d2["last_checked"]), ("received", ""))
        self.assertEqual((d3["team"], d3["needed"], d3["status"]), ("", "At kickoff", "unknown"))

    def test_item_heading_inside_a_code_fence_is_not_an_item(self) -> None:
        parsed = parse_item_file((BRAIN / "questions.md").read_text(encoding="utf-8"))
        self.assertEqual([i.id for i in parsed.items], ["Q1", "Q2", "Q3"])
        self.assertIn("### Q99", parsed.items[0].body)
        self.assertIn("A plain bullet", {g.title: g.notes for g in parsed.groups}["Notes"])

    def test_findings(self) -> None:
        text = (BRAIN / "assessment" / "01_repository.md").read_text(encoding="utf-8")
        parsed = parse_item_file(text)
        self.assertEqual(parsed.meta, {"updated": "2027-03-01"})
        self.assertEqual(parsed.title, "01 · Repository and delivery process")
        first, second = [normalise_finding(i, "assessment/01_repository.md") for i in parsed.items]
        self.assertEqual((first["id"], first["prefix"], first["severity"], first["confidence"]),
                         ("REPO-01", "REPO", "critical", "verified"))
        self.assertEqual(first["area"], "Delivery process")
        self.assertIn("gh run list", first["evidence"])
        self.assertEqual(first["source"], "codebase/testing.md")
        self.assertEqual(first["symptom"], "The workflow ran 120 times and never succeeded.")
        self.assertEqual(first["has_sections"], ["diagnosis", "symptom", "why_it_matters"])
        self.assertEqual(first["group"], "Critical")
        self.assertEqual((second["severity"], second["confidence"], second["source"]), ("medium", "inferred", ""))

    def test_status_key(self) -> None:
        known = ["unknown", "not-requested", "requested", "late", "not-needed"]
        self.assertEqual(status_key("Not requested", known, "unknown"), "not-requested")
        self.assertEqual(status_key("late (slipped 2027-01-10)", known, "unknown"), "late")
        self.assertEqual(status_key("—", known, "unknown"), "unknown")
        self.assertEqual(status_key("lately", known, "unknown"), "other")

    def test_needed_rank_orders_soonest_first(self) -> None:
        today = date(2027, 3, 1)
        values = ["Month 3", "At kickoff", "", "Month 1", "weeks 1 to 2", "Long lead", "2027-04-20", "May"]
        self.assertEqual(sorted(values, key=lambda v: needed_rank(v, today)),
                         ["At kickoff", "weeks 1 to 2", "Month 1", "2027-04-20", "May", "Month 3", "Long lead", ""])
        self.assertEqual(needed_rank("February", today), 11.0)  # the next February


class CalendarTests(unittest.TestCase):
    def test_split_waits(self) -> None:
        self.assertEqual(split_waits("**CI** green. Waits for: Q5(a). Expect real failures."),
                         ("**CI** green.", "Q5(a)", "Expect real failures."))
        self.assertEqual(split_waits("Typed settings. Waits for: 3, Q4 for the dump."),
                         ("Typed settings.", "3, Q4 for the dump", ""))
        self.assertEqual(split_waits("Store. Waits for: 10, 12. With contract tests (see REPO-02)."),
                         ("Store.", "10, 12", "With contract tests (see REPO-02)."))
        self.assertEqual(split_waits("No dependencies here."), ("No dependencies here.", "", ""))

    def test_parse_waits_references(self) -> None:
        chips = parse_waits("17, D2, Q5(a), the Domain owner's sign-off (Q12), "
                            "permission to work in the clone, SEC-01")
        self.assertEqual([(c["ref"], c["kind"]) for c in chips], [
            ("17", "activity"), ("D2", "dependency"), ("Q5", "question"),
            ("Q12", "question"), ("", "text"), ("SEC-01", "finding")])
        self.assertEqual(chips[2]["label"], "Q5(a)")
        self.assertEqual(chips[3]["text"], "the Domain owner's sign-off (Q12)")
        self.assertEqual(chips[4]["label"], "permission to work in the clone")
        self.assertEqual(chips[0]["text"], "")

    def test_dates_and_other_codes_are_not_activity_numbers(self) -> None:
        chips = parse_waits("the 2027-03-01 review, W8, 4")
        self.assertEqual([(c["ref"], c["kind"]) for c in chips], [("", "text"), ("", "text"), ("4", "activity")])

    def test_parse_calendar_structure(self) -> None:
        cal = parse_calendar((BRAIN / "calendar.md").read_text(encoding="utf-8"))
        self.assertEqual(cal["meta"]["status"], "fixture v1")
        self.assertEqual([(s["kind"], s["number"]) for s in cal["sections"]], [("stage", 0), ("stage", 1), ("note", None)])
        stage0, stage1, note = cal["sections"]
        self.assertEqual(stage0["name"], "Ground")
        self.assertEqual([a["number"] for a in stage0["activities"]], [1, 2, 3])
        self.assertEqual([a["number"] for a in stage1["activities"]], [4, 5, 6, 7])
        self.assertEqual(stage0["activities"][0]["noted_state"], "done")
        act2 = stage0["activities"][1]
        self.assertEqual([c["kind"] for c in act2["waits"]], ["text"])
        self.assertEqual([c["ref"] for c in act2["mentions"]], ["Q1", "Q2"])
        act4 = stage1["activities"][0]
        self.assertIn("without customer data.", act4["after"])  # wrapped line joined
        self.assertEqual([c["ref"] for c in act4["waits"]], ["3"])
        self.assertEqual([c["ref"] for c in stage1["activities"][1]["waits"]], ["4", "D1", "D2", ""])
        self.assertIn("Keep 4 and 5.", note["notes"])


class DecisionTests(unittest.TestCase):
    def test_split_decision(self) -> None:
        self.assertEqual(split_decision("Remote `main` is the authority. Lead."),
                         ("Remote `main` is the authority.", "Lead", ""))
        self.assertEqual(split_decision("The Sponsor owns the codebase. Lead. **Amended 2027-03-01, see below.**"),
                         ("The Sponsor owns the codebase.", "Lead", "Amended 2027-03-01, see below"))
        self.assertEqual(split_decision("One account per site may be right. Lead, not final."),
                         ("One account per site may be right.", "Lead, not final", ""))
        self.assertEqual(split_decision("English for everything."), ("English for everything.", "", ""))

    def test_parse_decisions(self) -> None:
        parsed = parse_decisions((BRAIN / "decisions.md").read_text(encoding="utf-8"))
        items = parsed["items"]
        self.assertEqual(parsed["title"], "Decisions")
        self.assertEqual([d["date"] for d in items],
                         ["2027-02-20", "2027-02-20", "2027-03-01", "2027-03-01", "2027-03-02"])
        self.assertEqual(items[0]["group"], "Carried over from the first phase")
        self.assertEqual(items[1]["note"], "Amended 2027-03-01, see below")
        self.assertEqual(items[3]["text"], "Q3 closed: the page was sent. Whether it was acted on is to be checked.")
        self.assertEqual(items[3]["by"], "Lead")
        self.assertEqual(items[4]["by"], "Lead, not final")


class SmallParserTests(unittest.TestCase):
    def test_people_names_are_text_not_patterns(self) -> None:
        people = ["Ana (PM", "C++ team", "A.B", "Domain owner"]
        self.assertEqual(people_in("C++ team, Domain-owner", people), ["C++ team", "Domain owner"])
        self.assertEqual(people_in("AxB", people), [])
        self.assertEqual(people_in("A.B and Ana (PM", people), ["A.B", "Ana (PM"])

    def test_split_sections_ignores_headings_in_fences(self) -> None:
        parts = split_sections("intro\n\n## A\ntext\n```\n## not a heading\n```\n## B\nmore")
        self.assertEqual([p[0] for p in parts], ["", "A", "B"])
        self.assertIn("## not a heading", parts[1][1])

    def test_parse_index(self) -> None:
        index = parse_index((BRAIN / "00_INDEX.md").read_text(encoding="utf-8"))
        self.assertEqual(list(index), ["mandate.md", "questions.md", "calendar.md", "codebase/testing.md"])
        self.assertEqual(index["codebase/testing.md"], "the testing review.")


class PathSafetyTests(unittest.TestCase):
    BAD = ["", "../outside.md", "..\\outside.md", "codebase/../../outside.md", "/etc/passwd.md",
           "C:/Windows/win.md", "C:\\Windows\\win.md", "\\\\server\\share\\x.md", "questions.md:stream.md",
           "./questions.md", "codebase//testing.md", "questions.md\x00.txt", "questions.md ", "server.py",
           "questions", "kickoff.html", ".."]
    # Legal as names but not present: percent signs are literal here (the HTTP layer decodes once).
    ABSENT = ["%2e%2e/outside.md", "..%2Foutside.md", "missing.md", "assessment/none.md"]

    def test_safe_relative_rejects_escapes_and_other_types(self) -> None:
        for bad in self.BAD:
            with self.subTest(path=bad):
                with self.assertRaises(BrainPathError):
                    safe_relative(bad)

    def test_safe_relative_accepts_plain_paths(self) -> None:
        self.assertEqual(safe_relative("codebase\\testing.md"), "codebase/testing.md")
        self.assertEqual(safe_relative("sources/kickoff.txt"), "sources/kickoff.txt")

    def test_brain_resolve_and_api_file(self) -> None:
        brain = Brain(BRAIN)
        self.assertTrue((FIXTURES / "outside.md").is_file())  # the bait exists
        for bad in self.BAD:
            with self.subTest(path=bad):
                with self.assertRaises((BrainPathError, FileNotFoundError)):
                    brain.api_file(bad)
        for absent in self.ABSENT:
            with self.subTest(path=absent):
                with self.assertRaises(FileNotFoundError):
                    brain.api_file(absent)
        self.assertEqual(brain.read("../outside.md"), "")


class BrainPayloadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.brain = Brain(BRAIN)

    def test_refs_and_nav_counts(self) -> None:
        data = self.brain.api_refs()
        self.assertEqual(set(data["refs"]), {"Q1", "Q2", "Q3", "D1", "D2", "D3", "REPO-01", "REPO-02", "SEC-01"})
        self.assertEqual(data["refs"]["D1"], {"kind": "dependency", "title": "Single sign-on app registration and user list",
                                              "status": "late", "href": "#/dependencies/D1"})
        self.assertEqual(data["nav"]["questions"], 2)
        self.assertEqual(data["nav"]["dependencies"], 2)
        self.assertEqual(data["nav"]["assessment"], 3)

    def test_questions_payload_cross_links(self) -> None:
        data = self.brain.api_questions()
        q1 = data["items"][0]
        self.assertEqual(data["people"], PEOPLE)
        self.assertIn('<a class="ref" data-ref="D1" href="#/dependencies/D1">D1</a>', q1["body_html"])
        self.assertIn('href="#/library/codebase/testing.md"', q1["body_html"])
        self.assertIn("### Q99", q1["body_html"])  # stays literal inside the code block
        self.assertIn("Parquet", data["items"][2]["answer_html"])
        self.assertEqual([n["group"] for n in data["notes"]], ["", "Notes"])

    def test_dependencies_payload(self) -> None:
        data = self.brain.api_dependencies()
        self.assertEqual(data["groups"], ["Blocks the work in this window", "Needed for the review gate"])
        self.assertEqual(data["path"], "dependencies.md")
        self.assertEqual([(d["id"], d["status"]) for d in data["items"]],
                         [("D1", "late"), ("D2", "received"), ("D3", "unknown")])
        self.assertEqual(data["meta"]["status"], "fixture")

    def test_assessment_payload_and_report(self) -> None:
        data = self.brain.api_assessment()
        self.assertEqual([f["path"] for f in data["files"]],
                         ["assessment/01_repository.md", "assessment/03_security.md"])
        first, _, sec = data["items"]
        self.assertEqual(first["source_href"], "#/library/codebase/testing.md")
        self.assertIn("<strong>Symptom.</strong>", first["body_html"])
        self.assertIn('data-ref="REPO-02"', first["body_html"])
        self.assertEqual((sec["severity"], sec["confidence"], sec["seen"]), ("critical", "reported", ""))
        report = self.brain.api_assessment_report()
        self.assertEqual((report["files"], report["findings"]), (2, 3))
        self.assertLess(report["html"].index("REPO-01"), report["html"].index("SEC-01"))
        self.assertIn("Preamble of the file.", report["html"])
        self.assertIn('<article class="finding" id="f-REPO-02">', report["html"])

    def test_calendar_resolves_statuses(self) -> None:
        cal = self.brain.api_calendar()
        acts = {a["number"]: a for s in cal["sections"] for a in s["activities"]}
        self.assertEqual(cal["current_stage"], 0)
        self.assertEqual({n: a["state"] for n, a in acts.items()},
                         {1: "done", 2: "waiting", 3: "waiting", 4: "waiting", 5: "waiting", 6: "clear", 7: "waiting"})
        q1 = acts[3]["waits"][0]
        self.assertEqual((q1["label"], q1["status"], q1["href"], q1["blocking"]),
                         ("Q1(a)", "open", "#/questions/Q1", True))
        by_ref = {c["ref"]: c for c in acts[5]["waits"]}
        self.assertEqual((by_ref["D1"]["status"], by_ref["D1"]["blocking"]), ("late", True))
        self.assertEqual((by_ref["D2"]["status"], by_ref["D2"]["blocking"]), ("received", False))
        self.assertEqual((by_ref["4"]["href"], by_ref["4"]["blocking"]), ("#/calendar/4", True))
        self.assertEqual((by_ref[""]["kind"], by_ref[""]["blocking"]), ("text", True))
        self.assertEqual([c["blocking"] for c in acts[6]["waits"]], [False, False])  # Q3 answered, D2 received
        missing = {c["ref"]: c["status"] for c in acts[7]["waits"]}
        self.assertEqual((missing["Q77"], missing["99"], missing["SEC-01"]), ("missing", "missing", "critical"))

    def test_assessment_readme_leads_the_report(self) -> None:
        self.brain._fresh()
        self.brain._cache["files"] = self.brain._cache["files"] + [
            {"path": "assessment/README.md", "mtime": 0.0, "size": 0}]
        self.assertEqual(self.brain._assessment_paths(), [
            "assessment/README.md", "assessment/01_repository.md", "assessment/03_security.md"])

    def test_decisions_are_newest_first(self) -> None:
        items = self.brain.api_decisions()["items"]
        self.assertEqual(items[0]["date"], "2027-03-02")
        self.assertEqual(items[-1]["text"], "Remote `main` is the authority.")
        self.assertIn("<code>main</code>", items[-1]["html"])
        self.assertIn('data-ref="Q3"', items[1]["html"])

    def test_log_days_and_prompts(self) -> None:
        data = self.brain.api_log()
        self.assertEqual((data["dir"], data["label"]), ("log", "Log"))
        days = data["days"]
        self.assertEqual([d["date"] for d in days], ["2027-03-02", "2027-03-01"])
        sections = days[1]["sections"]
        self.assertEqual([(s["title"], s["kind"]) for s in sections],
                         [("Prompt 1 (Lead, verbatim)", "prompt"), ("Done", "note"), ("Open at end of day", "note")])
        self.assertIn("<blockquote>", sections[0]["html"])
        self.assertIn("&lt;b&gt;html&lt;/b&gt;", sections[0]["html"])

    def test_config(self) -> None:
        cfg = self.brain.api_config()
        self.assertEqual((cfg["title"], cfg["client"], cfg["dependencies_label"], cfg["log_dir"]),
                         ("Acme fleet-telemetry", "Acme", "Client dependencies", "log"))
        self.assertEqual(cfg["people"], PEOPLE)

    def test_defaults_and_bitacora_fallback_without_brain_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Some engagement" / "brain"
            (root / "bitacora").mkdir(parents=True)
            (root / "bitacora" / "2027-01-05.md").write_text("# Day\n\n## Prompt 1\n\n> Go.\n", encoding="utf-8")
            (root / "dependencies.md").write_text("# Deps\n\n### D1 · A thing\n- status: late\n", encoding="utf-8")
            brain = Brain(root)
            cfg = brain.api_config()
            self.assertEqual((cfg["title"], cfg["log_dir"], cfg["people"]), ("Some engagement", "bitacora", []))
            self.assertEqual([d["date"] for d in brain.api_log()["days"]], ["2027-01-05"])
            self.assertEqual([d["id"] for d in brain.api_dependencies()["items"]], ["D1"])
            self.assertIn("Log", [g["name"] for g in brain.api_library()["groups"]])
            (root / "brain.json").write_text('{"log_dir": "../escape", "dependencies_file": "../x.md"}', encoding="utf-8")
            brain2 = Brain(root)
            self.assertEqual((brain2.api_config()["log_dir"], brain2.api_config()["dependencies_file"]),
                             ("bitacora", "dependencies.md"))

    def test_library_order_and_file_rendering(self) -> None:
        groups = self.brain.api_library()["groups"]
        self.assertEqual([g["name"] for g in groups],
                         ["Start here", "Core nodes", "Assessment", "Codebase reviews", "Log", "Sources"])
        core = [f["path"] for f in groups[1]["files"]]
        self.assertEqual(core[:3], ["mandate.md", "questions.md", "calendar.md"])  # the order of the index
        self.assertEqual([f["path"] for f in groups[4]["files"]], ["log/2027-03-02.md", "log/2027-03-01.md"])
        self.assertEqual(groups[1]["files"][0]["desc"], "what the engagement must deliver.")
        mandate = self.brain.api_file("mandate.md")  # written with a BOM and CRLF
        self.assertEqual(mandate["title"], "Mandate")
        self.assertEqual(mandate["meta"]["status"], "fixture with a BOM and CRLF line endings")
        self.assertIn('<h1 id="h-mandate">Mandate</h1>', mandate["html"])
        self.assertIn('<a class="filelink" href="#/library/calendar.md">the calendar</a>', mandate["html"])
        self.assertNotIn("\r", mandate["html"])
        testing = self.brain.api_file("codebase/testing.md")
        self.assertEqual([t["slug"] for t in testing["toc"]], ["testing-what-exists", "summary", "summary-2", "details"])
        text = self.brain.api_file("sources/kickoff.txt")
        self.assertIn("&lt;angle&gt; brackets &amp; ampersand", text["html"])

    def test_search(self) -> None:
        found = self.brain.api_search("isolation account")
        paths = [f["path"] for f in found["files"]]
        self.assertIn("codebase/testing.md", paths)
        hit = next(f for f in found["files"] if f["path"] == "codebase/testing.md")["hits"][0]
        self.assertEqual(hit["href"], "#/library/codebase/testing.md?h=details")
        self.assertIn("<mark>isolation</mark>", hit["snippet_html"])
        item_hit = self.brain.api_search("billing")["files"][0]["hits"][0]
        self.assertEqual((item_hit["item"], item_hit["href"]), ("Q1", "#/questions/Q1"))
        self.assertEqual(self.brain.api_search("<angle>")["files"][0]["hits"][0]["snippet_html"],
                         "Line two with <mark>&lt;angle&gt;</mark> brackets &amp; ampersand.")
        self.assertNotIn("&<mark>", str(self.brain.api_search("lt")))
        self.assertNotIn("&<mark>", str(self.brain.api_search("amp")))
        self.assertEqual(self.brain.api_search("zzzznothing")["total"], 0)
        self.assertEqual(self.brain.api_search(" ")["mode"], "none")
        self.assertEqual(self.brain.api_search("kickoff.txt")["files"][0]["path"], "sources/kickoff.txt")

    def test_overview(self) -> None:
        data = self.brain.api_overview()
        self.assertEqual([x["id"] for x in data["questions"]["high_open"]], ["Q1"])
        self.assertEqual([x["id"] for x in data["questions"]["waiting"]], ["Q2"])
        sponsor = next(p for p in data["questions"]["by_person"] if p["person"] == "Sponsor")
        self.assertEqual((sponsor["total"], sponsor["counts"]["open"], sponsor["high_open"]), (2, 1, 1))
        self.assertEqual([x["id"] for x in data["dependencies"]["attention"]], ["D1", "D3"])  # late first
        self.assertEqual(data["assessment"]["counts"]["critical"], 2)
        self.assertEqual(data["assessment"]["top"][0]["severity"], "critical")
        self.assertEqual(data["calendar"]["stage"]["number"], 0)
        self.assertEqual([a["number"] for a in data["calendar"]["next"]], [2, 3])
        self.assertEqual(data["log"]["date"], "2027-03-02")
        self.assertEqual(len(data["decisions"]), 5)
        self.assertEqual(len(data["recent"]), 8)

    def test_empty_or_missing_brain_does_not_crash(self) -> None:
        brain = Brain(FIXTURES / "does-not-exist")
        self.assertFalse(brain.api_version()["exists"])
        for name in ("api_refs", "api_overview", "api_roadmap", "api_calendar", "api_questions", "api_dependencies",
                     "api_assessment", "api_assessment_report", "api_decisions", "api_log", "api_library",
                     "api_config"):
            with self.subTest(endpoint=name):
                self.assertIsInstance(getattr(brain, name)(), dict)
        self.assertEqual(brain.api_search("anything")["total"], 0)


if __name__ == "__main__":
    unittest.main()
