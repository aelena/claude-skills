"""Shared helpers for the project-brain scripts. Python 3.9+ standard library only.

Finds a brain folder, reads ``brain.json``, and parses the item files,
the calendar and the decisions strictly enough for ``check.py`` to report
every deviation from ``FORMAT.md`` and for ``status.py`` to summarise them.
Nothing here writes to disk.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"
CONFIG_FILE = "brain.json"
INDEX_FILE = "00_INDEX.md"
ROADMAP_FILE = "roadmap.md"
LOG_FALLBACKS = ("log", "bitacora")

QUESTION_FIELDS = ["for", "status", "priority", "affects", "raised", "asked", "answer"]
DEPENDENCY_FIELDS = ["team", "needed", "blocks", "status", "last-checked", "fallback"]
FINDING_FIELDS = ["area", "severity", "confidence", "evidence", "seen", "source"]
MILESTONE_FIELDS = ["date", "stated-as", "source"]
OUTCOME_FIELDS = ["milestone", "status", "delivers", "owner", "depends", "activities", "to-start", "to-finish"]
OUTCOME_KINDS = ["foundation", "build"]
QUESTION_STATUSES = ["open", "ready", "asked", "answered", "dropped"]
PRIORITIES = ["high", "normal", "low"]
DEPENDENCY_STATUSES = ["unknown", "not-requested", "requested", "promised", "received", "late", "not-needed"]
SEVERITIES = ["critical", "high", "medium", "low"]
CONFIDENCES = ["verified", "inferred", "reported"]
QUESTION_CLOSED = {"answered", "dropped"}
DEPENDENCY_CLOSED = {"received", "not-needed"}
CONFIG_KEYS = {"title", "subtitle", "owner", "client", "dependencies_file", "dependencies_label",
               "log_dir", "log_label", "people"}
UNKNOWN = "—"

ANY_ITEM_HEAD = re.compile(r"^###\s+(.*?)\s*#*\s*$")
STRICT_HEAD = re.compile(r"^###\s+(Q\d{1,4}|D\d{1,4}|[A-Z]{2,6}-\d{1,4})\s+·\s+(\S.*?)\s*$")
LOOSE_HEAD = re.compile(r"^###\s+(Q\d{1,4}|D\d{1,4}|[A-Z]{2,6}-\d{1,4})(?![\w-])\s*[·•\-–—:.|]?\s*(.*?)\s*$")
FIELD = re.compile(r"^- ([A-Za-z][A-Za-z -]*?):(?:\s(.*))?$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_date(text: str) -> bool:
    """True for a real calendar date written ``YYYY-MM-DD``."""
    if not DATE.match(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
STAGE = re.compile(r"^Stage\s+(\d+)\s*[.:·\-–—]?\s*(.*)$", re.I)
ACTIVITY = re.compile(r"^(\d{1,3})[.)]\s+(.*)$")
DECISION = re.compile(r"^[-*]\s+(\d{4}-\d{2}-\d{2})\.\s+(.*)$")
REF = re.compile(r"(?<![\w-])(Q\d+|D\d+|[A-Z]{2,6}-\d{1,4})(?:\([a-z]\))?(?![\w-])"
                 r"|(?<![\w.(\-/])(\d{1,3})(?![\w)\-/])")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PLACEHOLDER = re.compile(r"\{\{[A-Z_]+\}\}")


def utf8_output() -> None:
    """Make stdout and stderr UTF-8 so middle dots and dashes print on any console."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


class BrainNotFound(Exception):
    """Raised when no brain folder can be located."""


# ---------------------------------------------------------------- locating and reading

def find_brain(start: Optional[Path] = None) -> Path:
    """Return the brain folder for ``start`` (default: the current directory).

    ``start`` may be the brain itself (holds ``00_INDEX.md``) or a folder
    that holds ``brain/00_INDEX.md``. Without an argument, the current
    directory and its parents are searched.
    """
    if start is not None:
        start = Path(start).resolve()
        for candidate in (start, start / "brain"):
            if (candidate / INDEX_FILE).is_file():
                return candidate
        raise BrainNotFound(f"no {INDEX_FILE} in {start} or {start / 'brain'}")
    here = Path.cwd().resolve()
    for folder in (here, *here.parents):
        if (folder / "brain" / INDEX_FILE).is_file():
            return folder / "brain"
        if folder.name == "brain" and (folder / INDEX_FILE).is_file():
            return folder
    raise BrainNotFound(f"no brain/{INDEX_FILE} in {here} or any parent; pass the path")


def read_text(path: Path) -> str:
    """Read UTF-8 text (BOM and CRLF tolerated) with ``\\n`` line endings."""
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def load_config(brain: Path) -> tuple[dict[str, Any], Optional[str]]:
    """Return ``(config, error)``. Defaults fill whatever ``brain.json`` lacks."""
    config: dict[str, Any] = {
        "title": brain.parent.name, "subtitle": "Project brain", "owner": "the user", "client": "the client",
        "dependencies_file": "dependencies.md", "dependencies_label": "Dependencies",
        "log_dir": "", "log_label": "Log", "people": [],
    }
    error = None
    path = brain / CONFIG_FILE
    if path.is_file():
        try:
            raw = json.loads(read_text(path))
            if not isinstance(raw, dict):
                raise ValueError("top level is not an object")
            config.update({k: v for k, v in raw.items() if v is not None})
        except ValueError as exc:
            error = f"{CONFIG_FILE} is not valid JSON: {exc}"
    if not config["log_dir"]:
        config["log_dir"] = next((d for d in LOG_FALLBACKS if (brain / d).is_dir()), "log")
    return config, error


def split_front_matter(text: str) -> tuple[dict[str, str], str, int]:
    """Split a leading ``---`` block; return ``(meta, body, body_offset_lines)``."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, text, 0
    for end in range(1, min(len(lines), 60)):
        if lines[end].strip() == "---":
            meta: dict[str, str] = {}
            last = ""
            for line in lines[1:end]:
                m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
                if m:
                    last = m.group(1).lower()
                    meta[last] = m.group(2).strip()
                elif last and line.startswith(" "):
                    meta[last] = (meta[last] + " " + line.strip()).strip()
            return meta, "\n".join(lines[end + 1:]), end + 1
    return {}, text, 0


def strip_fences(lines: list[str]) -> list[bool]:
    """For each line, True if it is inside (or is) a fenced code block."""
    inside: list[bool] = []
    mark: Optional[str] = None
    for line in lines:
        m = FENCE.match(line)
        if mark is None and m:
            mark = m.group(1)
            inside.append(True)
        elif mark is not None:
            inside.append(True)
            if m and m.group(1)[0] == mark[0] and len(m.group(1)) >= len(mark) and line.strip() == m.group(1):
                mark = None
        else:
            inside.append(False)
    return inside


# ---------------------------------------------------------------- items

@dataclass
class Item:
    """One tracked item as written, with what was wrong with its shape."""

    id: str
    title: str
    path: str
    line: int
    group: str = ""
    fields: dict[str, str] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)
    body: str = ""
    strict_heading: bool = True
    shape_problems: list[str] = field(default_factory=list)

    def value(self, key: str) -> str:
        """The field value with the unknown marker mapped to ``""``."""
        v = self.fields.get(key, "").strip()
        return "" if v in (UNKNOWN, "-", "–") else v


@dataclass
class ItemFile:
    """An item file: its items plus headings that look like items but are not."""

    path: str
    meta: dict[str, str]
    items: list[Item]
    bad_headings: list[tuple[int, str]]


def parse_items(text: str, path: str) -> ItemFile:
    """Parse ``### ID · title`` items with their field lists and bodies."""
    meta, body, offset = split_front_matter(text)
    lines = body.split("\n")
    fenced = strip_fences(lines)
    items: list[Item] = []
    bad: list[tuple[int, str]] = []
    group = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if fenced[i]:
            i += 1
            continue
        h = HEADING.match(line)
        if h and len(h.group(1)) == 2:
            group = h.group(2)
        if not line.startswith("### "):
            i += 1
            continue
        loose = LOOSE_HEAD.match(line)
        if not loose:
            bad.append((offset + i + 1, line.strip()))
            i += 1
            continue
        strict = STRICT_HEAD.match(line)
        item = Item(loose.group(1), loose.group(2), path, offset + i + 1, group, strict_heading=bool(strict))
        i += 1
        while i < len(lines):
            fm = FIELD.match(lines[i])
            if not fm:
                break
            key = fm.group(1).strip()
            if key != key.lower():
                item.shape_problems.append(f"field key '{key}' is not lower case")
            key = key.lower()
            if key in item.fields:
                item.shape_problems.append(f"field '{key}' appears twice")
            item.fields[key] = (fm.group(2) or "").strip()
            item.order.append(key)
            i += 1
        start = i
        if i < len(lines) and lines[i].strip():
            item.shape_problems.append("no blank line between the fields and the body")
        while i < len(lines):
            if not fenced[i]:
                h2 = HEADING.match(lines[i])
                if h2 and len(h2.group(1)) <= 3:
                    break
            i += 1
        item.body = "\n".join(lines[start:i]).strip("\n")
        items.append(item)
    return ItemFile(path, meta, items, bad)


# ---------------------------------------------------------------- calendar and decisions

@dataclass
class Activity:
    """A numbered calendar activity."""

    number: int
    text: str
    line: int
    stage: Optional[int]
    stage_title: str

    @property
    def waits(self) -> str:
        m = re.search(r"\bWaits? for:\s*(.*?)(?:\.(?=\s+[A-Z*_`\[]|\s*$)|$)", self.text)
        return m.group(1).strip() if m else ""

    @property
    def state(self) -> str:
        flat = re.sub(r"[*_`]", "", self.text).lower()
        if re.search(r"\b(under way|in progress)\b", flat):
            return "under way"
        if re.search(r"(^|[.(]\s*)done\b", flat) or "[x]" in flat:
            return "done"
        return ""


def parse_calendar(text: str) -> tuple[list[Activity], list[tuple[Optional[int], str]]]:
    """Return the activities and the stage headings, in file order."""
    _, body, offset = split_front_matter(text)
    lines = body.split("\n")
    fenced = strip_fences(lines)
    acts: list[Activity] = []
    stages: list[tuple[Optional[int], str]] = []
    stage: Optional[int] = None
    stage_title = ""
    current: Optional[Activity] = None
    for index, line in enumerate(lines):
        if fenced[index]:
            current = None
            continue
        h = HEADING.match(line)
        if h:
            current = None
            if len(h.group(1)) == 2:
                m = STAGE.match(h.group(2))
                stage = int(m.group(1)) if m else None
                stage_title = h.group(2)
                stages.append((stage, stage_title))
            continue
        m = ACTIVITY.match(line)
        if m and stage is not None:
            current = Activity(int(m.group(1)), m.group(2).strip(), offset + index + 1, stage, stage_title)
            acts.append(current)
        elif current is not None and line.strip() and line.startswith((" ", "\t")):
            current.text += " " + line.strip()
        else:
            current = None
    return acts, stages


def parse_decisions(text: str) -> list[tuple[int, str, str]]:
    """Return ``(line, date, text)`` for each decision line."""
    _, body, offset = split_front_matter(text)
    out = []
    for index, line in enumerate(body.split("\n")):
        m = DECISION.match(line)
        if m:
            out.append((offset + index + 1, m.group(1), m.group(2)))
    return out


def references(text: str) -> list[str]:
    """Item IDs and activity numbers mentioned in a field or a "Waits for" list.

    Dates and version-like numbers are skipped; so is anything in brackets
    that is not an ID.
    """
    text = re.sub(r"\d{4}-\d{2}-\d{2}", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    found = []
    for m in REF.finditer(text):
        found.append(m.group(1) or m.group(2))
    return found


# ---------------------------------------------------------------- the whole brain

@dataclass
class Brain:
    """Everything the scripts need from one brain folder."""

    root: Path
    config: dict[str, Any]
    config_error: Optional[str]
    questions: Optional[ItemFile]
    dependencies: Optional[ItemFile]
    findings: list[ItemFile]
    roadmap: Optional[ItemFile]
    activities: list[Activity]
    stages: list[tuple[Optional[int], str]]

    @property
    def log_dir(self) -> Path:
        return self.root / str(self.config["log_dir"])

    def all_items(self) -> list[Item]:
        out: list[Item] = []
        for f in [self.questions, self.dependencies, *self.findings, self.roadmap]:
            if f is not None:
                out.extend(f.items)
        return out

    def log_days(self) -> list[Path]:
        if not self.log_dir.is_dir():
            return []
        return sorted((p for p in self.log_dir.glob("*.md") if DATE.match(p.stem)), key=lambda p: p.stem)


def load_brain(root: Path) -> Brain:
    """Read and parse a brain folder."""
    config, error = load_config(root)

    def item_file(rel: str) -> Optional[ItemFile]:
        path = root / rel
        return parse_items(read_text(path), rel) if path.is_file() else None

    findings = []
    assessment = root / "assessment"
    if assessment.is_dir():
        for path in sorted(assessment.glob("*.md")):
            if path.name.lower() != "readme.md":
                findings.append(parse_items(read_text(path), f"assessment/{path.name}"))
    cal = root / "calendar.md"
    acts, stages = parse_calendar(read_text(cal)) if cal.is_file() else ([], [])
    return Brain(root, config, error, item_file("questions.md"), item_file(str(config["dependencies_file"])),
                 findings, item_file(ROADMAP_FILE), acts, stages)


def computed_roadmap(brain: Brain) -> Optional[dict[str, Any]]:
    """States, blockers and disagreements of the roadmap, or None without one.

    They are computed by the companion app's own code, so the scripts and the
    app always say the same.
    """
    if brain.roadmap is None:
        return None
    app = str(SKILL_DIR / "app")
    if app not in sys.path:
        sys.path.append(app)
    from brain import Brain as AppBrain  # type: ignore[import-not-found]

    return AppBrain(brain.root).api_roadmap()


def norm(value: str) -> str:
    """Lower-case an enum value and drop trailing remarks: ``Late (since 03-01)`` -> ``late``."""
    v = re.sub(r"^not\s+(requested|needed)\b", r"not-\1", value.strip().lower())
    m = re.match(r"[a-z][a-z-]*", v)
    return m.group(0) if m else v


def activity_states(brain: Brain) -> dict[int, str]:
    """``waiting``, ``clear``, ``done`` or ``under way`` for each activity."""
    q_status = {i.id: norm(i.value("status")) for i in (brain.questions.items if brain.questions else [])}
    d_status = {i.id: norm(i.value("status")) for i in (brain.dependencies.items if brain.dependencies else [])}
    noted = {a.number: a.state for a in brain.activities}
    out: dict[int, str] = {}
    for a in brain.activities:
        if a.state:
            out[a.number] = a.state
            continue
        waits = a.waits
        blocking = False
        refs = references(waits)
        for ref in refs:
            if ref.isdigit():
                blocking |= noted.get(int(ref)) != "done"
            elif ref in q_status:
                blocking |= q_status[ref] not in QUESTION_CLOSED
            elif ref in d_status:
                blocking |= d_status[ref] not in DEPENDENCY_CLOSED
            elif re.fullmatch(r"[QD]\d+", ref):
                blocking = True
        leftover = REF.sub("", re.sub(r"\d{4}-\d{2}-\d{2}", "", waits))
        if re.search(r"[A-Za-z]{3,}", re.sub(r"\b(and|or|for|the|of|with)\b", "", leftover)):
            blocking = True  # a dependency written as text is open until the activity says otherwise
        out[a.number] = "waiting" if blocking else "clear"
    return out
