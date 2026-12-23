"""Pure parsers for the brain's Markdown files. Standard library only.

Every function here takes text and returns plain data; nothing touches the
disk. The shapes parsed are defined in ``brain/FORMAT.md``. Where real files
drift from that format the parsers are lenient rather than strict, and the
README lists each leniency. The strict check lives in the skill's
``scripts/check.py``.
"""

from __future__ import annotations

import posixpath
import re
from datetime import date
from dataclasses import dataclass, field
from typing import Any, Optional

from mdrender import normalise, plain_text, split_front_matter

# ---------------------------------------------------------------- vocabulary

QUESTION_STATUSES = ["open", "ready", "asked", "answered", "dropped"]
PRIORITIES = ["high", "normal", "low"]
DEPENDENCY_STATUSES = ["late", "unknown", "not-requested", "requested", "promised",
                       "received", "not-needed"]
SEVERITIES = ["critical", "high", "medium", "low"]
CONFIDENCES = ["verified", "inferred", "reported"]
QUESTION_CLOSED = {"answered", "dropped"}
DEPENDENCY_CLOSED = {"received", "not-needed"}
TEXT_SUFFIXES = {".md", ".txt"}
KNOWN_FIELDS = {"for", "status", "priority", "affects", "raised", "asked", "answer", "team", "needed",
                "blocks", "last-checked", "fallback", "area", "severity", "confidence", "evidence",
                "seen", "source", "milestone", "kind", "delivers", "owner", "depends", "activities", "to-start",
                "to-finish", "date", "stated-as"}

ID_PATTERN = r"[A-Z]{1,6}-?\d{1,4}"
ITEM_HEAD_RE = re.compile(r"^###\s+(" + ID_PATTERN + r")(?![\w-])\s*(?:[·•\-–—:.|]\s*)?(.*?)\s*#*\s*$")
FIELD_RE = re.compile(r"^ {0,3}[-*]\s+([A-Za-z][A-Za-z -]{0,30}?)\s*:(?:\s+(.*))?$")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
STAGE_RE = re.compile(r"^Stage\s+(\d+)\s*[.:·\-–—]?\s*(.*)$", re.I)
ACTIVITY_RE = re.compile(r"^(\d{1,3})[.)]\s+(.*)$")
DECISION_RE = re.compile(r"^[-*]\s+(\d{4}-\d{2}-\d{2})[.:]?\s+(.*)$")
WAIT_REF_RE = re.compile(
    r"(?<![\w-])(Q\d+|D\d+|[A-Z]{2,6}-\d{1,4})(\([a-z]\))?(?![\w-])"
    r"|(?<![\w.(\-])(\d{1,3})(?![\w)\-])")
MENTION_RE = re.compile(r"(?<![\w-])(Q\d+|D\d+|[A-Z]{2,6}-\d{1,4})(?![\w-])")


class BrainPathError(ValueError):
    """Raised when a requested path is not an allowed file inside the brain."""


# ---------------------------------------------------------------- item files

@dataclass
class Item:
    """One tracked item: a question, a dependency or a finding."""

    id: str
    title: str
    fields: dict[str, str] = field(default_factory=dict)
    body: str = ""
    group: str = ""
    line: int = 0


@dataclass
class Group:
    """A ``##`` section of an item file: free notes plus items."""

    title: str
    notes: str = ""
    items: list[Item] = field(default_factory=list)


@dataclass
class ItemFile:
    """A parsed item file (``questions.md``, an assessment file, ...)."""

    meta: dict[str, str]
    title: str
    groups: list[Group]

    @property
    def items(self) -> list[Item]:
        return [item for group in self.groups for item in group.items]


def clean_value(value: Optional[str]) -> str:
    """Normalise a field value; the placeholders for "unknown" become ``""``."""
    value = (value or "").strip()
    return "" if value in ("—", "–", "-", "?", "n/a", "N/A", "TBD", "tbd") else value


def parse_item_file(text: str) -> ItemFile:
    """Parse a file of tracked items.

    Shape: ``### Q5 · title`` then ``- key: value`` lines then a body.
    Text that belongs to no item is kept as the notes of its ``##`` group; the
    group with an empty title holds whatever precedes the first ``##``.
    """
    meta, body, offset = split_front_matter(text)
    lines = body.split("\n")
    title = ""
    groups = [Group("")]
    notes: list[str] = []
    i, n = 0, len(lines)

    def close_group() -> None:
        groups[-1].notes = "\n".join(notes).strip("\n")
        notes.clear()

    while i < n:
        line = lines[i]
        fence = FENCE_LINE_RE.match(line)
        if fence:  # copy a fenced block verbatim into the notes
            mark = fence.group(1)
            notes.append(line)
            i += 1
            while i < n:
                notes.append(lines[i])
                i += 1
                if re.match(r"^\s*" + re.escape(mark[0]) + "{" + str(len(mark)) + r",}\s*$", notes[-1]):
                    break
            continue
        head = HEAD_RE.match(line)
        new_item = ITEM_HEAD_RE.match(line)
        if new_item:
            item = Item(new_item.group(1), plain_text(new_item.group(2)),
                        group=groups[-1].title, line=offset + i + 1)
            i += 1
            if i + 1 < n and not lines[i].strip():  # tolerate one blank line before known fields
                peek = FIELD_RE.match(lines[i + 1])
                if peek and peek.group(1).strip().lower().replace(" ", "-") in KNOWN_FIELDS:
                    i += 1
            last_key = ""
            while i < n:
                fm = FIELD_RE.match(lines[i])
                if fm:
                    last_key = fm.group(1).strip().lower().replace(" ", "-")
                    item.fields[last_key] = clean_value(fm.group(2))
                elif last_key and lines[i].startswith("  ") and lines[i].strip():
                    item.fields[last_key] = (item.fields[last_key] + " " + lines[i].strip()).strip()
                else:
                    break
                i += 1
            buf: list[str] = []
            in_fence: Optional[str] = None
            while i < n:
                cur = lines[i]
                fm2 = FENCE_LINE_RE.match(cur)
                if in_fence:
                    if fm2 and fm2.group(1)[0] == in_fence[0] and len(fm2.group(1)) >= len(in_fence) \
                            and cur.strip() == fm2.group(1):
                        in_fence = None
                elif fm2:
                    in_fence = fm2.group(1)
                else:
                    hm = HEAD_RE.match(cur)
                    if hm and len(hm.group(1)) <= 3:
                        break
                buf.append(cur)
                i += 1
            item.body = "\n".join(buf).strip("\n")
            groups[-1].items.append(item)
            continue
        if head and len(head.group(1)) == 1 and not title:
            title = plain_text(head.group(2))
        elif head and len(head.group(1)) == 2:
            close_group()
            groups.append(Group(plain_text(head.group(2))))
        else:
            notes.append(line)
        i += 1
    close_group()
    return ItemFile(meta, title, [g for g in groups if g.title or g.items or g.notes.strip()])


def status_key(value: str, known: list[str], default: str) -> str:
    """Map a free-text status to a known key, ``default`` or ``"other"``."""
    value = clean_value(value).lower()
    if not value:
        return default
    for key in sorted(known, key=len, reverse=True):
        if re.match(re.escape(key).replace(r"\-", "[- ]") + r"(?![\w-])", value):
            return key
    return "other"


def people_in(text: str, people: list[str]) -> list[str]:
    """Return the known ``people`` named in ``text``, in order of appearance."""
    text = re.sub(r"\([^)]*\)", " ", text)
    found: list[tuple[int, str]] = []
    for person in people:
        m = re.search(r"(?<!\w)" + re.escape(person).replace(r"\ ", "[ -]?") + r"(?!\w)", text, re.I)
        if m:
            found.append((m.start(), person))
    return [person for _, person in sorted(found)]


def first_sentence(text: str, limit: int = 90) -> str:
    """First sentence of ``text`` as plain text, cut to ``limit`` characters."""
    flat = plain_text(text)
    m = re.search(r"(?<=[.?!])\s", flat)
    sentence = flat[: m.start()] if m else flat
    return sentence if len(sentence) <= limit else sentence[: limit - 1].rstrip() + "…"


def normalise_question(item: Item, people: Optional[list[str]] = None) -> dict[str, Any]:
    """Turn a raw question item into the record the app shows.

    ``people`` is the configured list of who can answer (``brain.json``). A
    name in ``for`` that is not in the list is kept as written.
    """
    known = people or []
    f = item.fields
    closed_group = item.group.lower().startswith("closed")
    who = [p.strip() for p in re.split(r",|\band\b|/", f.get("for", "")) if p.strip()]
    people: list[str] = []
    for name in who:
        people.extend(people_in(name, known) or [name])
    if not people:
        people = people_in(item.group, known) or ["Unassigned"]
    title = item.title or first_sentence(item.body)
    return {
        "id": item.id, "title": title, "for": list(dict.fromkeys(people)),
        "status": status_key(f.get("status", ""), QUESTION_STATUSES,
                             "answered" if closed_group else "open"),
        "status_raw": f.get("status", ""),
        "priority": status_key(f.get("priority", ""), PRIORITIES, "normal"),
        "affects": f.get("affects", ""), "raised": f.get("raised", ""),
        "asked": f.get("asked", ""), "answer": f.get("answer", ""),
        "group": item.group, "body": item.body, "line": item.line,
    }


def normalise_dependency(item: Item) -> dict[str, Any]:
    """Turn a raw dependency item into the record the app shows."""
    f = item.fields
    return {
        "id": item.id, "title": item.title or first_sentence(item.body),
        "team": f.get("team", ""), "needed": f.get("needed", ""), "blocks": f.get("blocks", ""),
        "status": status_key(f.get("status", ""), DEPENDENCY_STATUSES, "unknown"),
        "status_raw": f.get("status", ""), "last_checked": f.get("last-checked", ""),
        "fallback": f.get("fallback", ""), "needed_rank": needed_rank(f.get("needed", "")),
        "group": item.group, "body": item.body, "line": item.line,
    }


MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december")


def needed_rank(needed: str, today: Optional[date] = None) -> float:
    """Order "needed" values by how soon they bite, in months from now. Lower is sooner.

    Understands "now" / "kickoff" / "asap", "week N", "month N", an ISO date
    and a month name (the next such month). Anything else sorts late.
    """
    today = today or date.today()
    text = needed.lower()
    if not text:
        return 50.0
    if re.search(r"\b(now|kickoff|asap|immediately)\b", text):
        return 0.0
    m = re.search(r"weeks?\s+(\d+)", text)
    if m:
        return int(m.group(1)) / 4.0
    m = re.search(r"months?\s+(\d+)", text)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d{4})-(\d{2})(?:-(\d{2}))?", text)
    if m:
        try:
            when = date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15))
            return (when - today).days / 30.0
        except ValueError:
            return 20.0
    for number, word in enumerate(MONTHS, start=1):
        if word in text:
            return float((number - today.month) % 12)
    return 30.0 if "long" in text else 20.0


def normalise_finding(item: Item, path: str) -> dict[str, Any]:
    """Turn a raw finding item into the record the app shows."""
    f = item.fields
    sections: dict[str, str] = {}
    for m in re.finditer(r"\*\*(Symptom|Diagnosis|Why it matters)\.?\*\*\.?\s*(.*?)(?=\n\s*\n\*\*|\Z)",
                         item.body, re.S):
        sections[m.group(1).lower().replace(" ", "_")] = m.group(2).strip()
    return {
        "id": item.id, "title": item.title, "file": path,
        "prefix": re.match(r"[A-Z]+", item.id).group(0),  # type: ignore[union-attr]
        "area": f.get("area", ""),
        "severity": status_key(f.get("severity", ""), SEVERITIES, "other"),
        "severity_raw": f.get("severity", ""),
        "confidence": status_key(f.get("confidence", ""), CONFIDENCES, "other"),
        "evidence": f.get("evidence", ""), "seen": f.get("seen", ""), "source": f.get("source", ""),
        "symptom": first_sentence(sections.get("symptom", ""), 200),
        "has_sections": sorted(sections),
        "group": item.group, "body": item.body, "line": item.line,
    }


# ---------------------------------------------------------------- calendar

def split_waits(text: str) -> tuple[str, str, str]:
    """Split activity text into ``(before, waits, after)`` around "Waits for:"."""
    m = re.search(r"\bWaits? for:\s*", text)
    if not m:
        return text.strip(), "", ""
    rest = text[m.end():]
    end = re.search(r"\.(?=\s+[A-Z*_`\[]|\s*$)", rest)
    waits = rest[: end.start()] if end else rest
    after = rest[end.end():] if end else ""
    return text[: m.start()].strip(), waits.strip(), after.strip()


def _split_commas(text: str) -> list[str]:
    parts, depth, cur = [], 0, []
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


def ref_kind(ref: str) -> str:
    """Classify a reference token: question, dependency, activity, ..."""
    if ref.isdigit():
        return "activity"
    if re.fullmatch(r"Q\d+", ref):
        return "question"
    if re.fullmatch(r"D\d+", ref):
        return "dependency"
    if ref.startswith("RM-"):
        return "roadmap"
    if "-" in ref:
        return "finding"
    return "other"


def parse_waits(waits: str) -> list[dict[str, str]]:
    """Turn the text after "Waits for:" into reference chips.

    Each chip is ``{"ref", "kind", "label", "text"}``. A part with no
    recognisable reference becomes a chip of kind ``"text"``.
    """
    chips: list[dict[str, str]] = []
    for part in _split_commas(waits):
        flat = plain_text(part)
        found = list(WAIT_REF_RE.finditer(flat))
        if not found:
            chips.append({"ref": "", "kind": "text", "label": flat, "text": ""})
            continue
        for index, m in enumerate(found):
            ref = m.group(1) or m.group(3)
            label = ref + (m.group(2) or "")
            extra = flat if index == 0 and flat != label else ""
            chips.append({"ref": ref, "kind": ref_kind(ref), "label": label, "text": extra})
    return chips


def activity_state_from_text(text: str) -> str:
    """Read a hand-written state out of the activity text, if any."""
    flat = plain_text(text).lower()
    if re.search(r"\b(under way|in progress)\b", flat):
        return "under way"
    if re.search(r"(^|[.(]\s*)done\b", flat) or "[x]" in flat:
        return "done"
    return ""


def parse_calendar(text: str) -> dict[str, Any]:
    """Parse ``calendar.md`` into stages with activities and note sections."""
    meta, body, offset = split_front_matter(text)
    title, intro = "", []
    sections: list[dict[str, Any]] = []
    current: Optional[dict[str, Any]] = None
    activity: Optional[dict[str, Any]] = None
    blank = False
    for index, line in enumerate(body.split("\n")):
        head = HEAD_RE.match(line)
        if head and len(head.group(1)) == 1 and not title:
            title = plain_text(head.group(2))
            continue
        if head and len(head.group(1)) == 2:
            stage = STAGE_RE.match(plain_text(head.group(2)))
            current = {
                "kind": "stage" if stage else "note",
                "number": int(stage.group(1)) if stage else None,
                "title": plain_text(head.group(2)),
                "name": stage.group(2).strip() if stage else plain_text(head.group(2)),
                "activities": [], "notes": [],
            }
            sections.append(current)
            activity = None
            continue
        if current is None:
            intro.append(line)
            continue
        m = ACTIVITY_RE.match(line) if current["kind"] == "stage" else None
        if m:
            activity = {"number": int(m.group(1)), "text": m.group(2).strip(), "line": offset + index + 1}
            current["activities"].append(activity)
            blank = False
        elif not line.strip():
            blank = True
            current["notes"].append(line)
        elif activity is not None and not head and (not blank or line.startswith((" ", "\t"))):
            activity["text"] += " " + line.strip()
            blank = False
        else:
            activity = None
            current["notes"].append(line)
    for section in sections:
        section["notes"] = "\n".join(section["notes"]).strip("\n")
        for act in section["activities"]:
            before, waits, after = split_waits(act["text"])
            act.update(before=before, waits_raw=waits, after=after, waits=parse_waits(waits),
                       noted_state=activity_state_from_text(act["text"]),
                       title=first_sentence(before, 100))
            seen = {chip["ref"] for chip in act["waits"]}
            mentions = []
            for mm in MENTION_RE.finditer(plain_text(before + " " + after)):
                if mm.group(1) not in seen:
                    seen.add(mm.group(1))
                    mentions.append({"ref": mm.group(1), "kind": ref_kind(mm.group(1)),
                                     "label": mm.group(1), "text": ""})
            act["mentions"] = mentions
    return {"meta": meta, "title": title, "intro": "\n".join(intro).strip("\n"), "sections": sections}


# ---------------------------------------------------------------- decisions

def split_decision(text: str) -> tuple[str, str, str]:
    """Split a decision line into ``(text, by, note)``.

    ``by`` is the short last sentence naming who decided; ``note`` is a
    trailing bold remark such as "Amended 2026-12-18".
    """
    note = ""
    m = re.search(r"\s*\*\*([^*]+)\*\*\s*$", text)
    if m and m.start() > 0:
        note, text = m.group(1).strip().rstrip("."), text[: m.start()]
    parts = re.split(r"(?<=[.?!])\s+", text.strip())
    by = ""
    if len(parts) > 1 and len(parts[-1].split()) <= 4 and re.match(r"[A-Z]", parts[-1]):
        by = parts.pop().rstrip(".")
    return " ".join(parts).strip(), by, note


def parse_decisions(text: str) -> dict[str, Any]:
    """Parse ``decisions.md``: ``- YYYY-MM-DD. Text. By.`` lines under groups."""
    meta, body, offset = split_front_matter(text)
    title, group = "", ""
    items: list[dict[str, Any]] = []
    last: Optional[dict[str, Any]] = None
    for index, line in enumerate(body.split("\n")):
        head = HEAD_RE.match(line)
        if head:
            if len(head.group(1)) == 1 and not title:
                title = plain_text(head.group(2))
            elif len(head.group(1)) >= 2:
                group = plain_text(head.group(2))
            last = None
            continue
        m = DECISION_RE.match(line)
        if m:
            last = {"date": m.group(1), "raw": m.group(2).strip(), "group": group,
                    "order": len(items), "line": offset + index + 1}
            items.append(last)
        elif last is not None and line.strip() and line.startswith((" ", "\t")):
            last["raw"] += " " + line.strip()
        elif line.strip():
            last = None
    for item in items:
        item["text"], item["by"], item["note"] = split_decision(item["raw"])
    return {"meta": meta, "title": title, "items": items}


# ---------------------------------------------------------------- sections

def split_sections(body: str, level: int = 2) -> list[tuple[str, str]]:
    """Split Markdown into ``(heading, text)`` pairs at headings of ``level``.

    Text before the first such heading comes back with an empty heading.
    Headings inside fenced code are ignored.
    """
    sections: list[tuple[str, list[str]]] = [("", [])]
    fence: Optional[str] = None
    for line in body.split("\n"):
        fm = FENCE_LINE_RE.match(line)
        if fm:
            if fence is None:
                fence = fm.group(1)
            elif fm.group(1)[0] == fence[0] and len(fm.group(1)) >= len(fence):
                fence = None
        head = HEAD_RE.match(line) if fence is None else None
        if head and len(head.group(1)) == level:
            sections.append((plain_text(head.group(2)), []))
        else:
            sections[-1][1].append(line)
    return [(title, "\n".join(lines).strip("\n")) for title, lines in sections
            if title or "\n".join(lines).strip()]


def parse_index(text: str) -> dict[str, str]:
    """Map each file linked from ``00_INDEX.md`` to its one-line description."""
    out: dict[str, str] = {}
    for line in normalise(text).split("\n"):
        m = re.match(r"^[-*]\s+\[[^\]]+\]\(([^)\s]+)\)\s*[:.\-–—]?\s*(.*)$", line)
        if m:
            out[posixpath.normpath(m.group(1))] = plain_text(m.group(2))
    return out


def safe_relative(rel: str) -> str:
    """Validate a brain-relative path and return it in POSIX form.

    Rejects empty paths, absolute paths, drive letters, ``..`` and ``.``
    segments, NULs and anything that is not a ``.md`` or ``.txt`` file name.
    """
    if not rel or "\x00" in rel:
        raise BrainPathError("empty or malformed path")
    rel = rel.replace("\\", "/")
    if rel.startswith("/") or ":" in rel:
        raise BrainPathError("absolute paths are not allowed")
    parts = rel.split("/")
    if any(part in ("", ".", "..") or part.strip() != part for part in parts):
        raise BrainPathError("path traversal is not allowed")
    if posixpath.splitext(rel)[1].lower() not in TEXT_SUFFIXES:
        raise BrainPathError("only .md and .txt files are served")
    return rel
