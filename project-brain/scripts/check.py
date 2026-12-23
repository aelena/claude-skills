#!/usr/bin/env python3
"""Validate a project brain against FORMAT.md. Reports; never fixes.

Usage:
    python check.py [BRAIN] [--strict] [--quiet]

BRAIN is the brain folder or the folder holding ``brain/``; without it the
current directory and its parents are searched. Exit code 0 when there are no
errors (warnings allowed unless --strict), 1 when there are, 2 when no brain
is found.

Errors are deviations a tool or a reader would trip on: a missing field, a
value outside its list, a duplicate ID, a reference to an item or activity
that does not exist, a heading that looks like an item but is not one, a
broken link inside the brain. Warnings are style: remedy language in a
finding, a node missing from the index, an unfilled placeholder. If the brain
has a ``roadmap.md``, it is also compared with the calendar, the questions and
the dependencies; a brain without one is complete as it is.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brainlib import (  # noqa: E402
    utf8_output,
    CONFIDENCES, CONFIG_KEYS, DEPENDENCY_FIELDS, DEPENDENCY_STATUSES, FINDING_FIELDS, INDEX_FILE, LINK,
    MILESTONE_FIELDS, OUTCOME_FIELDS, OUTCOME_KINDS, PLACEHOLDER, PRIORITIES, QUESTION_FIELDS, QUESTION_STATUSES,
    SEVERITIES, UNKNOWN, Brain, BrainNotFound, Item, ItemFile, computed_roadmap, find_brain,
    is_date, load_brain, norm, parse_decisions, read_text, references, split_front_matter, strip_fences,
)

REMEDY_WORDS = re.compile(r"\b(should|recommend(?:ed|s|ation)?|we propose|must be (?:fixed|changed|replaced)"
                          r"|fix (?:it|this) by|the fix is|to fix this)\b", re.I)
FINDING_LABELS = ("**Symptom.**", "**Diagnosis.**", "**Why it matters.**")


@dataclass
class Problem:
    """One reported problem."""

    level: str  # "error" or "warning"
    path: str
    line: int
    message: str

    def render(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        return f"{'ERROR' if self.level == 'error' else 'WARN '} {where}  {self.message}"


class Checker:
    """Collects problems over one brain."""

    def __init__(self, brain: Brain) -> None:
        self.brain = brain
        self.problems: list[Problem] = []

    def error(self, path: str, line: int, message: str) -> None:
        self.problems.append(Problem("error", path, line, message))

    def warn(self, path: str, line: int, message: str) -> None:
        self.problems.append(Problem("warning", path, line, message))

    # ------------------------------------------------------------ generic item checks

    def check_shape(self, f: ItemFile, item: Item, fields: list[str], optional: tuple[str, ...] = ()) -> None:
        where = f"{item.id}:"
        if not item.strict_heading:
            self.error(f.path, item.line, f"{where} heading must be '### {item.id} · <title>' "
                                          "(middle dot with a space either side, then a title)")
        for problem in item.shape_problems:
            self.error(f.path, item.line, f"{where} {problem}")
        missing = [k for k in fields if k not in item.fields]
        if missing:
            self.error(f.path, item.line, f"{where} missing field(s): {', '.join(missing)}")
        extra = [k for k in item.order if k not in fields and k not in optional]
        if extra:
            self.warn(f.path, item.line, f"{where} unknown field(s): {', '.join(extra)}")
        present = [k for k in item.order if k in fields]
        if present != [k for k in fields if k in present]:
            self.warn(f.path, item.line, f"{where} fields out of order; expected {', '.join(fields)}")
        empty = [k for k in fields if k in item.fields and not item.fields[k].strip()]
        if empty:
            self.error(f.path, item.line, f"{where} empty field(s) {', '.join(empty)}; write {UNKNOWN} for unknown")

    def check_enum(self, f: ItemFile, item: Item, key: str, allowed: list[str]) -> None:
        raw = item.value(key)
        if key in item.fields and raw and norm(raw) not in allowed:
            self.error(f.path, item.line, f"{item.id}: {key} '{raw}' is not one of {', '.join(allowed)}")
        elif key in item.fields and not raw:
            self.error(f.path, item.line, f"{item.id}: {key} is required; one of {', '.join(allowed)}")

    def check_date(self, f: ItemFile, item: Item, key: str, required: bool = False) -> None:
        raw = item.value(key)
        if raw and not is_date(raw):
            self.error(f.path, item.line, f"{item.id}: {key} '{raw}' is not a YYYY-MM-DD date or {UNKNOWN}")
        elif required and not raw and key in item.fields:
            self.error(f.path, item.line, f"{item.id}: {key} needs a date")

    def bad_headings(self, f: ItemFile) -> None:
        for line, text in f.bad_headings:
            self.error(f.path, line, f"level-3 heading is not an item ('### ID · title'): {text[:60]}")

    # ------------------------------------------------------------ files

    def questions(self) -> None:
        f = self.brain.questions
        if f is None:
            self.error("questions.md", 0, "file missing")
            return
        self.bad_headings(f)
        people = [str(p) for p in self.brain.config.get("people") or []]
        for item in f.items:
            if not re.fullmatch(r"Q\d+", item.id):
                self.error(f.path, item.line, f"{item.id}: question IDs are Q and a number")
            self.check_shape(f, item, QUESTION_FIELDS)
            self.check_enum(f, item, "status", QUESTION_STATUSES)
            self.check_enum(f, item, "priority", PRIORITIES)
            self.check_date(f, item, "raised", required=True)
            self.check_date(f, item, "asked")
            status = norm(item.value("status"))
            if status == "asked" and not item.value("asked"):
                self.error(f.path, item.line, f"{item.id}: status is asked but 'asked' has no date")
            if status in ("answered", "dropped") and not item.value("answer"):
                self.error(f.path, item.line, f"{item.id}: status is {status} but 'answer' is empty")
            who = [w.strip() for w in item.value("for").split(",") if w.strip()]
            if not who and "for" in item.fields:
                self.error(f.path, item.line, f"{item.id}: 'for' must name who can answer")
            if people:
                unknown = [w for w in who if w not in people]
                if unknown:
                    self.warn(f.path, item.line, f"{item.id}: 'for' names {', '.join(unknown)}, "
                                                 f"not in brain.json people ({', '.join(people)})")
            if not item.body.strip():
                self.warn(f.path, item.line, f"{item.id}: no body; write the question in full")

    def dependencies(self) -> None:
        f = self.brain.dependencies
        rel = str(self.brain.config["dependencies_file"])
        if f is None:
            self.error(rel, 0, "file missing (set dependencies_file in brain.json if it has another name)")
            return
        self.bad_headings(f)
        for item in f.items:
            if not re.fullmatch(r"D\d+", item.id):
                self.error(f.path, item.line, f"{item.id}: dependency IDs are D and a number")
            self.check_shape(f, item, DEPENDENCY_FIELDS)
            self.check_enum(f, item, "status", DEPENDENCY_STATUSES)
            self.check_date(f, item, "last-checked")
            if "fallback" in item.fields and not item.value("fallback") and "fallback" not in item.body.lower():
                self.warn(f.path, item.line, f"{item.id}: no fallback; say in the body why there is none")

    def findings(self) -> None:
        for f in self.brain.findings:
            self.bad_headings(f)
            prefixes = Counter(item.id.split("-")[0] for item in f.items)
            if len(prefixes) > 1:
                self.warn(f.path, 0, f"more than one ID prefix in one file: {', '.join(sorted(prefixes))}")
            for item in f.items:
                if not re.fullmatch(r"[A-Z]{2,6}-\d{1,4}", item.id):
                    self.error(f.path, item.line, f"{item.id}: finding IDs are PREFIX-NN, e.g. REPO-01")
                    continue
                self.check_shape(f, item, FINDING_FIELDS)
                self.check_enum(f, item, "severity", SEVERITIES)
                self.check_enum(f, item, "confidence", CONFIDENCES)
                self.check_date(f, item, "seen")
                if "evidence" in item.fields and not item.value("evidence"):
                    self.warn(f.path, item.line, f"{item.id}: no evidence")
                positions = [item.body.find(label) for label in FINDING_LABELS]
                if -1 in positions:
                    missing = [label.strip("*. ") for label, pos in zip(FINDING_LABELS, positions) if pos < 0]
                    self.warn(f.path, item.line, f"{item.id}: body lacks {', '.join(missing)}")
                elif positions != sorted(positions):
                    self.warn(f.path, item.line, f"{item.id}: Symptom, Diagnosis, Why it matters out of order")
                m = REMEDY_WORDS.search(item.body)
                if m:
                    self.warn(f.path, item.line, f"{item.id}: remedy language ('{m.group(0)}'); "
                                                 "the assessment holds symptoms and diagnosis only")

    def roadmap(self) -> None:
        f = self.brain.roadmap
        if f is None:
            return
        self.bad_headings(f)
        reserved = {i.id.split("-")[0] for g in self.brain.findings for i in g.items} & {"RM", "MS"}
        if reserved:
            self.warn(f.path, 0, f"finding prefix {', '.join(sorted(reserved))} is also used by the roadmap")
        for item in f.items:
            if re.fullmatch(r"MS-\d+", item.id):
                self.check_shape(f, item, MILESTONE_FIELDS)
                self.check_date(f, item, "date")
                if "source" in item.fields and not item.value("source"):
                    self.warn(f.path, item.line, f"{item.id}: no source; say who set this milestone, and when")
            elif re.fullmatch(r"RM-\d+", item.id):
                self.check_shape(f, item, OUTCOME_FIELDS, optional=("kind",))
                if "status" in item.fields and not item.value("status"):
                    self.error(f.path, item.line, f"{item.id}: status is required")
                if item.value("kind"):
                    self.check_enum(f, item, "kind", OUTCOME_KINDS)
                if "**Done when.**" not in item.body:
                    self.warn(f.path, item.line, f"{item.id}: body lacks **Done when.**")
            else:
                self.error(f.path, item.line, f"{item.id}: the roadmap holds MS-NN milestones and RM-NN outcomes")
        lines = {item.id: item.line for item in f.items}
        for p in (computed_roadmap(self.brain) or {}).get("problems", []):
            self.problems.append(Problem(p["level"], f.path, lines.get(p["id"], 0), p["text"]))

    def duplicates(self) -> None:
        seen: dict[str, Item] = {}
        for item in self.brain.all_items():
            if item.id in seen:
                first = seen[item.id]
                self.error(item.path, item.line, f"{item.id}: duplicate ID (first at {first.path}:{first.line}); "
                                                 "IDs are never reused")
            else:
                seen[item.id] = item

    def calendar(self) -> None:
        path = self.brain.root / "calendar.md"
        if not path.is_file():
            self.error("calendar.md", 0, "file missing")
            return
        numbers = Counter(a.number for a in self.brain.activities)
        for a in self.brain.activities:
            if numbers[a.number] > 1:
                self.error("calendar.md", a.line, f"activity {a.number} is numbered more than once; "
                                                  "numbers run across the whole file")
                numbers[a.number] = 1  # report once
        order = [a.number for a in self.brain.activities]
        if order != sorted(order):
            self.warn("calendar.md", 0, "activity numbers are not in ascending order")

    def references(self) -> None:
        ids = {item.id for item in self.brain.all_items()}
        activities = {a.number for a in self.brain.activities}

        def check(path: str, line: int, owner: str, text: str) -> None:
            for ref in references(text):
                if ref.isdigit():
                    if int(ref) not in activities:
                        self.error(path, line, f"{owner}: refers to calendar activity {ref}, which does not exist")
                elif ref not in ids:
                    self.error(path, line, f"{owner}: refers to {ref}, which does not exist")

        if self.brain.questions:
            for item in self.brain.questions.items:
                check(item.path, item.line, item.id, item.value("affects"))
        if self.brain.dependencies:
            for item in self.brain.dependencies.items:
                check(item.path, item.line, item.id, item.value("blocks"))
        for a in self.brain.activities:
            check("calendar.md", a.line, f"activity {a.number}", a.waits)

    def decisions(self) -> None:
        path = self.brain.root / "decisions.md"
        if not path.is_file():
            self.error("decisions.md", 0, "file missing")
            return
        text = read_text(path)
        _, body, offset = split_front_matter(text)
        lines = body.split("\n")
        fenced = strip_fences(lines)
        for index, line in enumerate(lines):
            if not fenced[index] and re.match(r"^[-*]\s+\d", line) and not re.match(r"^[-*]\s+\d{4}-\d{2}-\d{2}\.\s", line):
                self.warn("decisions.md", offset + index + 1, "decision line should start '- YYYY-MM-DD. '")
        dates = [d for _, d, _ in parse_decisions(text)]
        if dates != sorted(dates):
            self.warn("decisions.md", 0, "decisions are not in date order; the file is append-only, newest last")

    def log(self) -> None:
        log_dir = self.brain.log_dir
        rel = str(self.brain.config["log_dir"])
        if not log_dir.is_dir():
            self.warn(rel, 0, "log folder missing")
            return
        for path in sorted(log_dir.glob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            if not is_date(path.stem):
                self.warn(f"{rel}/{path.name}", 0, "log files are named YYYY-MM-DD.md")
                continue
            text = read_text(path)
            for m in re.finditer(r"^## Prompt[^\n]*\n((?:(?!^## )[\s\S])*)", text, re.M):
                if not re.search(r"^>", m.group(1), re.M):
                    line = text[: m.start()].count("\n") + 1
                    self.warn(f"{rel}/{path.name}", line, "prompt section without a '>' quote; prompts are verbatim")

    def config(self) -> None:
        if self.brain.config_error:
            self.error("brain.json", 0, self.brain.config_error)
            return
        if not (self.brain.root / "brain.json").is_file():
            self.warn("brain.json", 0, "missing; defaults are used (run init.py or copy the template)")
            return
        unknown = sorted(set(self.brain.config) - CONFIG_KEYS)
        if unknown:
            self.warn("brain.json", 0, f"unknown key(s): {', '.join(unknown)}")
        people = self.brain.config.get("people")
        if not isinstance(people, list) or not all(isinstance(p, str) for p in people):
            self.error("brain.json", 0, "'people' must be a list of names")

    def files(self) -> None:
        """Links, placeholders, front-matter dates and index coverage over every Markdown file."""
        root = self.brain.root
        index_path = root / INDEX_FILE
        index = read_text(index_path) if index_path.is_file() else ""
        for path in sorted(root.rglob("*.md")):
            rel = path.relative_to(root).as_posix()
            if any(part.startswith(".") for part in rel.split("/")):
                continue
            text = read_text(path)
            meta, body, offset = split_front_matter(text)
            if meta.get("updated") and not is_date(meta["updated"]):
                self.warn(rel, 1, f"front matter 'updated: {meta['updated']}' is not a date")
            lines = text.split("\n")
            fenced = strip_fences(lines)
            for number, line in enumerate(lines, start=1):
                if fenced[number - 1]:
                    continue
                if PLACEHOLDER.search(line):
                    self.warn(rel, number, f"unfilled placeholder {PLACEHOLDER.search(line).group(0)}")
                for m in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
                    target = m.group(1).split("#")[0]
                    if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                        continue
                    resolved = (path.parent / target).resolve()
                    try:
                        resolved.relative_to(root)
                    except ValueError:
                        continue  # outside the brain: not ours to check
                    if not resolved.exists():
                        self.error(rel, number, f"broken link to {m.group(1)}")
            top = rel.split("/")[0]
            if rel == INDEX_FILE or path.parent.name == self.brain.config["log_dir"] or top.startswith(
                    ("baseline", "sources")) or path.parent == self.brain.log_dir:
                continue
            if rel not in index and f"{top}/" not in index:
                self.warn(rel, 0, f"not mentioned in {INDEX_FILE}")

    def run(self) -> list[Problem]:
        for step in (self.config, self.questions, self.dependencies, self.findings, self.roadmap,
                     self.duplicates, self.calendar, self.references, self.decisions, self.log, self.files):
            step()
        return self.problems


def check(root: Path) -> tuple[Brain, list[Problem]]:
    """Load and check a brain; return it with the problems found."""
    brain = load_brain(root)
    return brain, Checker(brain).run()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a project brain against FORMAT.md (report only).")
    parser.add_argument("brain", nargs="?", type=Path, help="brain folder, or the folder that holds brain/")
    parser.add_argument("--strict", action="store_true", help="exit non-zero on warnings too")
    parser.add_argument("--quiet", action="store_true", help="print only the summary line and errors")
    args = parser.parse_args(argv)
    utf8_output()
    try:
        root = find_brain(args.brain)
    except BrainNotFound as exc:
        print(f"check: {exc}", file=sys.stderr)
        return 2
    brain, problems = check(root)
    errors = [p for p in problems if p.level == "error"]
    warnings = [p for p in problems if p.level == "warning"]
    print(f"check: {root}")
    for p in sorted(problems, key=lambda p: (p.level != "error", p.path, p.line)):
        if p.level == "error" or not args.quiet:
            print(p.render())
    q = len(brain.questions.items) if brain.questions else 0
    d = len(brain.dependencies.items) if brain.dependencies else 0
    f = sum(len(x.items) for x in brain.findings)
    r = sum(i.id.startswith("RM-") for i in brain.roadmap.items) if brain.roadmap else 0
    print(f"{q} questions, {d} dependencies, {f} findings in {len(brain.findings)} file(s), "
          f"{f'{r} outcomes, ' if brain.roadmap else ''}"
          f"{len(brain.activities)} activities, {len(brain.log_days())} log day(s). "
          f"{len(errors)} error(s), {len(warnings)} warning(s).")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
