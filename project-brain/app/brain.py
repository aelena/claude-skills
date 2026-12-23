"""The brain folder on disk, as JSON payloads for the HTTP server.

:class:`Brain` binds the pure parsers in ``parsers.py`` to a folder, resolves
cross references between items and files, renders Markdown and builds what
each view of the app needs. It re-reads whatever changed on every call and
never writes to the brain.
"""

from __future__ import annotations

import html
import json
import posixpath
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import quote

from mdrender import Renderer, normalise, plain_text, split_front_matter
from parsers import (
    CONFIDENCES, DEPENDENCY_CLOSED, DEPENDENCY_STATUSES, HEAD_RE, ITEM_HEAD_RE,
    PRIORITIES, QUESTION_CLOSED, QUESTION_STATUSES, SEVERITIES, TEXT_SUFFIXES, BrainPathError, ItemFile,
    normalise_dependency, normalise_finding, normalise_question, parse_calendar, parse_decisions,
    parse_index, parse_item_file, safe_relative, split_sections,
)
from roadmap import CLOSED as ROADMAP_CLOSED, ROADMAP_FILE, STATES, analyse, normalise_milestone, normalise_outcome

# ---------------------------------------------------------------- the brain

LIBRARY_GROUPS = [
    ("assessment", "Assessment"), ("codebase", "Codebase reviews"), ("collaborators", "Collaborators"),
]
LIBRARY_TAIL = [("baseline", "Baseline"), ("sources", "Sources")]
LOG_FALLBACKS = ("log", "bitacora")
CONFIG_FILE = "brain.json"
DEFAULT_CONFIG: dict[str, Any] = {
    "title": "",                       # empty: the name of the folder that holds the brain
    "subtitle": "Project brain",
    "client": "the client",
    "dependencies_file": "dependencies.md",
    "dependencies_label": "Dependencies",
    "log_dir": "",                     # empty: log/ if present, else bitacora/, else log/
    "log_label": "Log",
    "people": [],
}


def load_config(root: Path) -> dict[str, Any]:
    """Read ``brain.json`` from the brain root, filling defaults.

    A missing or unreadable file gives the defaults; unknown keys are kept.
    The log folder is resolved here: the configured name, else ``log/`` or
    ``bitacora/`` when one exists, else ``log``.
    """
    config = dict(DEFAULT_CONFIG)
    try:
        raw = json.loads((root / CONFIG_FILE).read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict):
            config.update({k: v for k, v in raw.items() if v is not None})
    except (OSError, ValueError):
        pass
    if not config["title"]:
        config["title"] = root.parent.name or "Project"
    if not isinstance(config["people"], list):
        config["people"] = []
    config["people"] = [str(p) for p in config["people"] if str(p).strip()]
    log_dir = str(config.get("log_dir") or "").strip("/\\")
    if not log_dir or "/" in log_dir or "\\" in log_dir or log_dir.startswith("."):
        log_dir = next((d for d in LOG_FALLBACKS if (root / d).is_dir()), "log")
    config["log_dir"] = log_dir
    dep = str(config.get("dependencies_file") or "dependencies.md")
    config["dependencies_file"] = dep if dep.endswith(".md") and "/" not in dep and ".." not in dep \
        else "dependencies.md"
    return config


class Brain:
    """A brain folder on disk. Every public method re-reads what changed."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self._lock = threading.RLock()
        self._cache: dict[str, Any] = {}
        self._cache_version = ""

    # ------------------------------------------------------------ files

    def scan(self) -> list[dict[str, Any]]:
        """List every ``.md`` and ``.txt`` file with its mtime and size."""
        found: list[dict[str, Any]] = []
        if not self.root.is_dir():
            return found
        for path in self.root.rglob("*"):
            try:
                rel = path.relative_to(self.root).as_posix()
                if any(part.startswith(".") for part in rel.split("/")):
                    continue
                if path.suffix.lower() not in TEXT_SUFFIXES or not path.is_file():
                    continue
                stat = path.stat()
            except OSError:
                continue  # a file being rewritten or removed right now
            found.append({"path": rel, "mtime": stat.st_mtime, "size": stat.st_size})
        found.sort(key=lambda f: f["path"].lower())
        return found

    def version(self) -> str:
        """A token that changes whenever any brain file changes."""
        return self._version_of(self.scan())

    def _version_of(self, files: list[dict[str, Any]]) -> str:
        newest = max((f["mtime"] for f in files), default=0.0)
        try:  # brain.json is not a library file, but a change to it must refresh the views
            stat = (self.root / CONFIG_FILE).stat()
            config = f"-{int(stat.st_mtime * 1000)}.{stat.st_size}"
        except OSError:
            config = ""
        return f"{int(newest * 1000)}-{len(files)}-{sum(f['size'] for f in files)}{config}"

    def resolve(self, rel: str) -> Path:
        """Return the absolute path for a brain-relative file, or raise."""
        rel = safe_relative(rel)
        path = (self.root / rel).resolve()
        try:
            path.relative_to(self.root)
        except ValueError as exc:
            raise BrainPathError("path escapes the brain") from exc
        if not path.is_file():
            raise FileNotFoundError(rel)
        return path

    def read(self, rel: str) -> str:
        """Read a brain file as UTF-8 (BOM and CRLF tolerated); '' if missing."""
        try:
            return normalise(self.resolve(rel).read_text(encoding="utf-8-sig", errors="replace"))
        except (OSError, BrainPathError):
            return ""

    def _fresh(self) -> list[dict[str, Any]]:
        """Drop the cache if the brain changed; return the current file list."""
        files = self.scan()
        version = self._version_of(files)
        if version != self._cache_version:
            self._cache = {}
            self._cache_version = version
        self._cache["files"] = files
        return files

    def _memo(self, key: str, build: Callable[[], Any]) -> Any:
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def _paths(self) -> dict[str, str]:
        return self._memo("paths", lambda: {f["path"].lower(): f["path"] for f in self._cache["files"]})

    # ------------------------------------------------------------ parsing

    def _item_file(self, rel: str) -> ItemFile:
        return self._memo("items:" + rel, lambda: parse_item_file(self.read(rel)))

    def _assessment_paths(self) -> list[str]:
        """Assessment files in report order: the README first, then by name."""
        paths = [f["path"] for f in self._cache["files"]
                 if f["path"].lower().startswith("assessment/") and f["path"].lower().endswith(".md")]
        return sorted(paths, key=lambda p: (posixpath.basename(p).lower() != "readme.md", p.lower()))

    def config(self) -> dict[str, Any]:
        """The brain's ``brain.json`` with defaults filled in (cached per version)."""
        return self._memo("config", lambda: load_config(self.root))

    def _people(self) -> list[str]:
        return list(self.config()["people"])

    def _dep_file(self) -> str:
        return self.config()["dependencies_file"]

    def _log_dir(self) -> str:
        return self.config()["log_dir"]

    def _questions(self) -> list[dict[str, Any]]:
        return self._memo("q", lambda: [normalise_question(i, self._people())
                                        for i in self._item_file("questions.md").items])

    def _dependencies(self) -> list[dict[str, Any]]:
        return self._memo("d", lambda: [normalise_dependency(i)
                                        for i in self._item_file(self._dep_file()).items])

    def _findings(self) -> list[dict[str, Any]]:
        def build() -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            for rel in self._assessment_paths():
                out.extend(normalise_finding(item, rel) for item in self._item_file(rel).items)
            return out
        return self._memo("f", build)

    def has_roadmap(self) -> bool:
        """The roadmap is optional: without the file the app does not mention it."""
        return ROADMAP_FILE in self._paths()

    def _outcomes(self) -> list[dict[str, Any]]:
        return self._memo("rm", lambda: [normalise_outcome(i) for i in self._item_file(ROADMAP_FILE).items
                                         if i.id.startswith("RM-")])

    def _calendar(self) -> dict[str, Any]:
        return self._memo("cal", lambda: parse_calendar(self.read("calendar.md")))

    def _refs(self) -> dict[str, dict[str, str]]:
        """Every known item id with its kind, title, status and route."""
        def build() -> dict[str, dict[str, str]]:
            refs: dict[str, dict[str, str]] = {}
            for q in self._questions():
                refs.setdefault(q["id"], {"kind": "question", "title": q["title"], "status": q["status"],
                                          "href": "#/questions/" + q["id"]})
            for d in self._dependencies():
                refs.setdefault(d["id"], {"kind": "dependency", "title": d["title"], "status": d["status"],
                                          "href": "#/dependencies/" + d["id"]})
            for f in self._findings():
                refs.setdefault(f["id"], {"kind": "finding", "title": f["title"], "status": f["severity"],
                                          "href": "#/assessment/" + f["id"]})
            for o in self._outcomes():
                refs.setdefault(o["id"], {"kind": "roadmap", "title": o["title"], "status": o["status"],
                                          "href": "#/roadmap/" + o["id"]})
            return refs
        return self._memo("refs", build)

    # ------------------------------------------------------------ rendering

    def _link_resolver(self, current: str) -> Callable[[str], Optional[str]]:
        base = posixpath.dirname(current)
        paths = self._paths()

        def resolve(url: str) -> Optional[str]:
            target, _, frag = url.partition("#")
            target = target.replace("\\", "/")
            if not target:
                return f"#/library/{quote(current, safe='/')}?h={quote(frag)}" if frag and current else None
            for start in (base, ""):
                cand = posixpath.normpath(posixpath.join(start, target))
                hit = paths.get(cand.lower())
                if hit and not cand.startswith(".."):
                    return "#/library/" + quote(hit, safe="/") + (f"?h={quote(frag)}" if frag else "")
            return None
        return resolve

    def _renderer(self, current: str = "") -> Renderer:
        hrefs = {ident: ref["href"] for ident, ref in self._refs().items()}
        return Renderer(refs=hrefs, resolve_link=self._link_resolver(current))

    def _html(self, md: str, current: str = "") -> str:
        return self._renderer(current).render(md).html if md.strip() else ""

    def _inline(self, md: str, current: str = "") -> str:
        return self._renderer(current).render_inline(md) if md.strip() else ""

    def _title_of(self, rel: str) -> str:
        def build() -> str:
            _, body, _ = split_front_matter(self.read(rel))
            for line in body.split("\n")[:40]:
                head = HEAD_RE.match(line)
                if head and len(head.group(1)) == 1:
                    return plain_text(head.group(2))
            return posixpath.basename(rel)
        return self._memo("title:" + rel, build)

    @staticmethod
    def _stamp(mtime: float) -> str:
        return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")

    # ------------------------------------------------------------ payloads

    def api_version(self) -> dict[str, Any]:
        return {"version": self.version(), "brain": str(self.root), "exists": self.root.is_dir()}

    def api_config(self) -> dict[str, Any]:
        """Title and labels for the client, from ``brain.json``."""
        with self._lock:
            self._fresh()
            c = self.config()
            return {**{key: c[key] for key in ("title", "subtitle", "client", "dependencies_file",
                                               "dependencies_label", "log_dir", "log_label", "people")},
                    "roadmap": self.has_roadmap()}

    def api_refs(self) -> dict[str, Any]:
        """Reference map for cross links plus the counts the sidebar shows."""
        with self._lock:
            self._fresh()
            questions, deps, findings = self._questions(), self._dependencies(), self._findings()
            return {
                "refs": self._refs(),
                "nav": {
                    "questions": sum(q["status"] not in QUESTION_CLOSED for q in questions),
                    "dependencies": sum(d["status"] not in DEPENDENCY_CLOSED for d in deps),
                    "assessment": len(findings),
                    "files": len(self._cache["files"]),
                },
            }

    def api_questions(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            parsed = self._item_file("questions.md")
            items = []
            for q in self._questions():
                items.append({**q, "body_html": self._html(q["body"], "questions.md"),
                              "answer_html": self._inline(q["answer"], "questions.md")})
            people = self._people()
            extra = [p for q in items for p in q["for"] if p not in people]
            return {
                "title": parsed.title or "Questions", "meta": parsed.meta, "path": "questions.md",
                "people": people + list(dict.fromkeys(extra)),
                "statuses": QUESTION_STATUSES, "priorities": PRIORITIES, "items": items,
                "notes": [{"group": g.title, "html": self._html(g.notes, "questions.md")}
                          for g in parsed.groups if g.notes.strip()],
            }

    def api_dependencies(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            rel = self._dep_file()
            parsed = self._item_file(rel)
            items = [{**d, "body_html": self._html(d["body"], rel),
                      "fallback_html": self._inline(d["fallback"], rel),
                      "blocks_html": self._inline(d["blocks"], rel)} for d in self._dependencies()]
            return {
                "title": parsed.title or self.config()["dependencies_label"], "meta": parsed.meta, "path": rel,
                "statuses": DEPENDENCY_STATUSES, "groups": [g.title for g in parsed.groups if g.items],
                "items": items,
                "notes": [{"group": g.title, "html": self._html(g.notes, rel)}
                          for g in parsed.groups if g.notes.strip()],
            }

    def _source_href(self, source: str, current: str) -> str:
        m = re.search(r"[\w./\-]+\.(?:md|txt)(?:#[\w\-]+)?", source)
        return (self._link_resolver(current)(m.group(0)) or "") if m else ""

    def api_assessment(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            files = []
            for rel in self._assessment_paths():
                parsed = self._item_file(rel)
                files.append({"path": rel, "title": parsed.title or posixpath.basename(rel),
                              "count": len(parsed.items)})
            items = [{**f, "body_html": self._html(f["body"], f["file"]),
                      "evidence_html": self._inline(f["evidence"], f["file"]),
                      "source_href": self._source_href(f["source"], f["file"])} for f in self._findings()]
            return {"files": files, "severities": SEVERITIES, "confidences": CONFIDENCES, "items": items,
                    "areas": sorted({f["area"] for f in items if f["area"]})}

    def api_assessment_report(self) -> dict[str, Any]:
        """The whole assessment, file by file, as one printable HTML page."""
        with self._lock:
            self._fresh()
            esc = html.escape
            parts: list[str] = []
            for rel in self._assessment_paths():
                parsed = self._item_file(rel)
                parts.append(f'<section class="report-file"><h1>{esc(parsed.title or rel)}</h1>')
                parts.append(f'<p class="report-path">{esc(rel)}</p>')
                for group in parsed.groups:
                    if group.title:
                        parts.append(f"<h2>{self._inline(group.title, rel)}</h2>")
                    parts.append(self._html(group.notes, rel))
                    for item in group.items:
                        f = normalise_finding(item, rel)
                        parts.append(
                            f'<article class="finding" id="f-{esc(f["id"])}"><h3><span class="fid">{esc(f["id"])}'
                            f"</span> {esc(f['title'])}</h3><p class=\"finding-meta\">"
                            f"Severity: <strong>{esc(f['severity_raw'] or 'not set')}</strong> · "
                            f"Confidence: {esc(item.fields.get('confidence', '') or 'not set')} · "
                            f"Area: {esc(f['area'] or 'not set')} · Seen: {esc(f['seen'] or 'not set')}</p>")
                        parts.append(self._html(f["body"], rel))
                        if f["evidence"]:
                            parts.append(f'<p class="evidence"><strong>Evidence.</strong> '
                                         f'{self._inline(f["evidence"], rel)}</p>')
                        if f["source"]:
                            parts.append(f'<p class="evidence"><strong>Source.</strong> '
                                         f'{self._inline(f["source"], rel)}</p>')
                        parts.append("</article>")
                parts.append("</section>")
            return {"html": "\n".join(p for p in parts if p), "files": len(self._assessment_paths()),
                    "findings": len(self._findings()), "generated": datetime.now().strftime("%Y-%m-%d %H:%M")}

    def _chip(self, chip: dict[str, str], states: dict[int, str], titles: dict[int, str]) -> dict[str, Any]:
        """Attach status, title, link and "is this still blocking" to a chip."""
        out: dict[str, Any] = {**chip, "status": "", "title": "", "href": "", "blocking": False}
        kind, ref = chip["kind"], chip["ref"]
        if kind in ("finding", "roadmap") and ref in self._refs():
            kind = out["kind"] = self._refs()[ref]["kind"]  # a finding prefix may also be RM
        if kind == "text":
            out["blocking"] = True
        elif kind == "activity":
            number = int(ref)
            out.update(status=(states.get(number) or "not done") if number in titles else "missing",
                       title=titles.get(number, ""),
                       href=f"#/calendar/{number}" if number in titles else "",
                       blocking=states.get(number) != "done")
        elif kind in ("question", "dependency", "finding", "roadmap"):
            known = self._refs().get(ref)
            if known and known["kind"] == kind:
                closed = {"question": QUESTION_CLOSED, "roadmap": ROADMAP_CLOSED}.get(kind, DEPENDENCY_CLOSED)
                out.update(status=known["status"], title=known["title"], href=known["href"],
                           blocking=kind != "finding" and known["status"] not in closed)
            else:
                out.update(status="missing", blocking=kind != "finding")
        return out

    def _calendar_resolved(self) -> dict[str, Any]:
        def build() -> dict[str, Any]:
            cal = self._calendar()
            rel = "calendar.md"
            acts = [a for s in cal["sections"] for a in s["activities"]]
            titles = {a["number"]: a["title"] for a in acts}
            noted = {a["number"]: a["noted_state"] for a in acts}
            sections = []
            for s in cal["sections"]:
                out_acts = []
                for a in s["activities"]:
                    waits = [self._chip(c, noted, titles) for c in a["waits"]]
                    state = a["noted_state"] or ("waiting" if any(c["blocking"] for c in waits) else "clear")
                    out_acts.append({
                        "number": a["number"], "title": a["title"], "state": state,
                        "html": self._inline(a["before"], rel), "after_html": self._inline(a["after"], rel),
                        "waits_raw": a["waits_raw"], "waits": waits,
                        "mentions": [self._chip(c, noted, titles) for c in a["mentions"]],
                    })
                sections.append({"kind": s["kind"], "number": s["number"], "title": s["title"],
                                 "name": s["name"], "activities": out_acts,
                                 "notes_html": self._html(s["notes"], rel)})
            stages = [s for s in sections if s["kind"] == "stage" and s["activities"]]
            current = next((s for s in stages if any(a["state"] != "done" for a in s["activities"])), None)
            return {"title": cal["title"] or "Calendar", "meta": cal["meta"], "path": rel,
                    "intro_html": self._html(cal["intro"], rel), "sections": sections,
                    "current_stage": current["number"] if current else None}
        return self._memo("cal_resolved", build)

    def api_calendar(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            return self._calendar_resolved()

    def _roadmap(self) -> dict[str, Any]:
        def build() -> dict[str, Any]:
            parsed = self._item_file(ROADMAP_FILE)
            acts = {a["number"]: a for s in self._calendar_resolved()["sections"] for a in s["activities"]}
            milestones = sorted((normalise_milestone(i) for i in parsed.items if i.id.startswith("MS-")),
                                key=lambda m: (m["date"] or "9999", m["id"]))
            items = [{**o, "to_start": [self._chip(c, {}, {}) for c in o["to_start"]],
                      "to_finish": [self._chip(c, {}, {}) for c in o["to_finish"]],
                      "body_html": self._html(o["body"], ROADMAP_FILE)} for o in self._outcomes()]
            result = analyse(items, milestones, acts)
            for o in items:
                o["activity_chips"] = [
                    {"kind": "activity", "ref": str(n), "label": str(n), "text": "", "title": acts[n]["title"],
                     "status": acts[n]["state"], "href": f"#/calendar/{n}"} for n in o["activities"] if n in acts]
            return {"title": parsed.title or "Roadmap", "meta": parsed.meta, "path": ROADMAP_FILE,
                    "states": STATES, "milestones": milestones, "items": items, **result,
                    "notes": [{"group": g.title, "html": self._html(g.notes, ROADMAP_FILE)}
                              for g in parsed.groups if g.notes.strip()]}
        return self._memo("roadmap", build)

    def api_roadmap(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            return self._roadmap()

    def _roadmap_summary(self) -> Optional[dict[str, Any]]:
        """The next unfinished milestone, what can move now and what holds the most."""
        if not self.has_roadmap():
            return None
        data = self._roadmap()
        slim = [{k: o[k] for k in ("id", "title", "state", "milestone", "unlocks")} for o in data["items"]]
        for m in data["milestones"]:
            mine = [o for o in slim if o["milestone"] == m["id"]]
            if any(o["state"] not in ROADMAP_CLOSED for o in mine):
                return {"milestone": {k: m[k] for k in ("id", "title", "date", "stated")},
                        "done": sum(o["state"] == "done" for o in mine), "total": len(mine),
                        "movable": [o for o in slim if o["state"] in ("in-progress", "ready")],
                        "blockers": data["blockers"][:5], "problems": len(data["problems"])}
        return None

    def _decisions(self) -> list[dict[str, Any]]:
        def build() -> list[dict[str, Any]]:
            parsed = parse_decisions(self.read("decisions.md"))
            items = [{**d, "html": self._inline(d["text"], "decisions.md")} for d in parsed["items"]]
            items.sort(key=lambda d: (d["date"], d["order"]), reverse=True)
            return items
        return self._memo("decisions", build)

    def api_decisions(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            return {"title": self._title_of("decisions.md"), "path": "decisions.md", "items": self._decisions()}

    def _log_days(self) -> list[dict[str, Any]]:
        days = []
        pattern = re.compile(r"(?i)" + re.escape(self._log_dir()) + r"/(\d{4}-\d{2}-\d{2})[^/]*\.md$")
        for f in self._cache["files"]:
            m = pattern.match(f["path"])
            if m:
                days.append({"date": m.group(1), "path": f["path"], "title": self._title_of(f["path"]),
                             "modified": self._stamp(f["mtime"])})
        days.sort(key=lambda d: d["date"], reverse=True)
        return days

    def _log_day(self, day: dict[str, Any]) -> dict[str, Any]:
        _, body, _ = split_front_matter(self.read(day["path"]))
        body = re.sub(r"\A\s*#\s+[^\n]*\n?", "", body)
        sections = []
        for title, text in split_sections(body, 2):
            kind = "prompt" if title.lower().startswith("prompt") else "note"
            sections.append({"title": title, "kind": kind, "html": self._html(text, day["path"])})
        return {**day, "sections": sections}

    def api_log(self) -> dict[str, Any]:
        """Every daily log file, newest first, split into prompt and note sections."""
        with self._lock:
            self._fresh()
            return {"dir": self._log_dir(), "label": self.config()["log_label"],
                    "days": [self._log_day(d) for d in self._log_days()]}

    def _library(self) -> list[dict[str, Any]]:
        files = self._cache["files"]
        index = parse_index(self.read("00_INDEX.md"))
        order = {path: n for n, path in enumerate(index)}

        def entry(f: dict[str, Any]) -> dict[str, Any]:
            return {"path": f["path"], "title": self._title_of(f["path"]) if f["path"].endswith(".md")
                    else posixpath.basename(f["path"]), "desc": index.get(f["path"], ""),
                    "modified": self._stamp(f["mtime"]), "size": f["size"]}

        def readme_first(f: dict[str, Any]) -> tuple:
            name = posixpath.basename(f["path"]).lower()
            return (f["path"].count("/"), order.get(f["path"], 999), name != "readme.md", f["path"].lower())

        root = [f for f in files if "/" not in f["path"]]
        start = [f for f in root if f["path"].lower() in ("00_index.md", "format.md")]
        core = sorted((f for f in root if f not in start),
                      key=lambda f: (order.get(f["path"], 999), f["path"].lower()))
        tops = sorted({f["path"].split("/")[0] for f in files if "/" in f["path"]}, key=str.lower)
        named: list[tuple[str, str]] = []
        log_dir = self._log_dir().lower()
        for prefix, label in LIBRARY_GROUPS + [(log_dir, self.config()["log_label"])]:
            named += [(t, label) for t in tops if t.lower() == prefix or
                      (prefix != log_dir and t.lower().startswith(prefix))]
        tail: list[tuple[str, str]] = []
        for prefix, label in LIBRARY_TAIL:
            tail += [(t, f"{label} ({t})" if prefix == "baseline" else label)
                     for t in tops if t.lower().startswith(prefix)]
        taken = {t for t, _ in named + tail}
        others = [(t, t) for t in tops if t not in taken]
        groups = [{"name": "Start here", "dir": "", "files": [entry(f) for f in start]},
                  {"name": "Core nodes", "dir": "", "files": [entry(f) for f in core]}]
        for top, label in named + others + tail:
            inside = [f for f in files if f["path"].startswith(top + "/")]
            if top.lower() == log_dir:
                inside.sort(key=lambda f: f["path"], reverse=True)
            else:
                inside.sort(key=readme_first)
            groups.append({"name": label, "dir": top, "files": [entry(f) for f in inside]})
        return [g for g in groups if g["files"]]

    def api_library(self) -> dict[str, Any]:
        with self._lock:
            self._fresh()
            return {"groups": self._library()}

    def api_file(self, rel: str) -> dict[str, Any]:
        """One file, rendered. Raises BrainPathError or FileNotFoundError."""
        with self._lock:
            self._fresh()
            path = self.resolve(rel)
            rel = self._paths().get(safe_relative(rel).lower(), safe_relative(rel))
            text = normalise(path.read_text(encoding="utf-8-sig", errors="replace"))
            stat = path.stat()
            base = {"path": rel, "modified": self._stamp(stat.st_mtime), "size": stat.st_size,
                    "lines": text.count("\n") + 1}
            if rel.lower().endswith(".txt"):
                return {**base, "title": posixpath.basename(rel), "meta": {}, "toc": [],
                        "html": '<pre class="plain">' + html.escape(text, quote=False) + "</pre>"}
            meta, body, _ = split_front_matter(text)
            rendered = self._renderer(rel).render(body)
            meta_html = {key: self._inline(value, rel) for key, value in meta.items()}
            return {**base, "title": self._title_of(rel), "meta": meta_html, "html": rendered.html,
                    "toc": [{k: t[k] for k in ("level", "text", "slug")} for t in rendered.toc]}

    def api_search(self, query: str, per_file: int = 6, limit: int = 40) -> dict[str, Any]:
        """Case-insensitive search: every term must occur on the same line.

        If no single line holds every term, lines holding any term are
        returned for the files that hold all of them.
        """
        with self._lock:
            files = self._fresh()
            terms = [t.lower() for t in query.split() if t][:8]
            if not terms or max(len(t) for t in terms) < 2:
                return {"query": query, "terms": terms, "total": 0, "files": [], "mode": "none"}
            order = [f["path"] for g in self._library() for f in g["files"]]
            known = {f["path"] for f in files}
            order += sorted(known - set(order))
            mark = re.compile("(" + "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + ")", re.I)

            def collect(mode: str) -> list[dict[str, Any]]:
                found: list[dict[str, Any]] = []
                for rel in order:
                    text = self.read(rel)
                    low = text.lower()
                    name_hit = all(t in rel.lower() for t in terms)
                    if not name_hit and not all(t in low for t in terms):
                        continue
                    hits = self._search_file(rel, text, terms, mode, mark)
                    if hits or name_hit:
                        found.append({"path": rel, "title": self._title_of(rel) if rel.endswith(".md")
                                      else posixpath.basename(rel), "count": len(hits),
                                      "href": "#/library/" + quote(rel, safe="/"), "hits": hits[:per_file]})
                return found

            mode = "all"
            results = collect("all")
            if len(terms) > 1 and not any(r["count"] for r in results):
                loose = collect("any")
                if loose:
                    results, mode = loose, "any"
            total = sum(r["count"] for r in results)
            return {"query": query, "terms": terms, "total": total, "files": results[:limit],
                    "more_files": max(0, len(results) - limit), "mode": mode}

    def _search_file(self, rel: str, text: str, terms: list[str], mode: str,
                     mark: re.Pattern) -> list[dict[str, Any]]:
        _, body, offset = split_front_matter(text) if rel.endswith(".md") else ({}, text, 0)
        toc = self._memo("toc:" + rel, lambda: Renderer().render(body).toc) if rel.endswith(".md") else []
        is_items = rel in ("questions.md", self._dep_file(), ROADMAP_FILE) or rel.lower().startswith("assessment/")
        refs = self._refs()
        hits: list[dict[str, Any]] = []
        heading: Optional[dict] = None
        item_id = ""
        pos = 0
        test = all if mode == "all" else any
        for index, line in enumerate(body.split("\n")):
            while pos < len(toc) and toc[pos]["line"] <= index:
                heading = toc[pos]
                pos += 1
                item_id = ""
            if is_items:
                m = ITEM_HEAD_RE.match(line)
                if m:
                    item_id = m.group(1)
            low = line.lower()
            if not line.strip() or not test(t in low for t in terms):
                continue
            first = min(low.find(t) for t in terms if t in low)
            start = max(0, first - 70)
            snippet = ("…" if start else "") + line[start:start + 240].strip() + ("…" if len(line) > start + 240 else "")
            href = "#/library/" + quote(rel, safe="/") + (f"?h={quote(heading['slug'])}" if heading else "")
            if item_id and item_id in refs:
                href = refs[item_id]["href"]
            hits.append({"line": offset + index + 1, "heading": heading["text"] if heading else "",
                         "item": item_id, "href": href,
                         "snippet_html": "".join(
                             f"<mark>{html.escape(part, quote=False)}</mark>" if i % 2
                             else html.escape(part, quote=False)
                             for i, part in enumerate(mark.split(snippet)))})
        return hits

    def api_overview(self) -> dict[str, Any]:
        """Everything the Today view needs, in one payload."""
        with self._lock:
            files = self._fresh()
            questions, deps, findings = self._questions(), self._dependencies(), self._findings()
            slim = lambda q: {k: q[k] for k in ("id", "title", "status", "priority", "for")}  # noqa: E731
            people = list(dict.fromkeys(self._people() + [p for q in questions for p in q["for"]]))
            by_person = []
            for person in people:
                mine = [q for q in questions if person in q["for"]]
                if mine:
                    counts = {s: sum(q["status"] == s for q in mine) for s in QUESTION_STATUSES + ["other"]}
                    by_person.append({"person": person, "total": len(mine), "counts": counts,
                                      "high_open": sum(q["status"] == "open" and q["priority"] == "high"
                                                       for q in mine)})
            high_open = [slim(q) for q in questions if q["priority"] == "high" and q["status"] in ("open", "ready")]
            waiting = [slim(q) for q in questions if q["status"] == "asked"]
            dep_rank = {"late": 0, "unknown": 1, "not-requested": 1, "other": 2}
            attention = sorted((d for d in deps if d["status"] in dep_rank),
                               key=lambda d: (d["status"] != "late", d["needed_rank"]))
            cal = self._calendar_resolved()
            stage = next((s for s in cal["sections"] if s["kind"] == "stage"
                          and s["number"] == cal["current_stage"]), None)
            days = self._log_days()
            latest = None
            if days:
                day = self._log_day(days[0])
                open_end = next((s for s in day["sections"] if "open" in s["title"].lower()), None)
                latest = {"date": day["date"], "title": day["title"], "modified": day["modified"],
                          "prompts": sum(s["kind"] == "prompt" for s in day["sections"]),
                          "sections": [s["title"] for s in day["sections"] if s["title"]],
                          "open_title": open_end["title"] if open_end else "",
                          "open_html": open_end["html"] if open_end else ""}
            sev_rank = {s: n for n, s in enumerate(SEVERITIES)}
            top = sorted(findings, key=lambda f: sev_rank.get(f["severity"], 9))[:8]
            recent = sorted(files, key=lambda f: f["mtime"], reverse=True)[:8]
            return {
                "brain": str(self.root), "exists": self.root.is_dir(),
                "questions": {"total": len(questions), "by_person": by_person, "high_open": high_open,
                              "waiting": waiting, "statuses": QUESTION_STATUSES,
                              "open": sum(q["status"] not in QUESTION_CLOSED for q in questions)},
                "dependencies": {
                    "total": len(deps),
                    "counts": {s: sum(d["status"] == s for d in deps) for s in DEPENDENCY_STATUSES + ["other"]},
                    "attention": [{k: d[k] for k in ("id", "title", "status", "needed", "team", "blocks")}
                                  for d in attention[:10]],
                    "attention_total": len(attention)},
                "assessment": {
                    "total": len(findings), "files": len(self._assessment_paths()),
                    "counts": {s: sum(f["severity"] == s for f in findings) for s in SEVERITIES + ["other"]},
                    "top": [{k: f[k] for k in ("id", "title", "severity", "confidence", "area")} for f in top]},
                "calendar": {
                    "stage": {"number": stage["number"], "title": stage["title"]} if stage else None,
                    "done": sum(a["state"] == "done" for a in stage["activities"]) if stage else 0,
                    "total": len(stage["activities"]) if stage else 0,
                    "next": [a for a in stage["activities"] if a["state"] != "done"][:6] if stage else []},
                "roadmap": self._roadmap_summary(),
                "log": latest,
                "decisions": self._decisions()[:5],
                "recent": [{"path": f["path"], "modified": self._stamp(f["mtime"]),
                            "title": self._title_of(f["path"]) if f["path"].endswith(".md")
                            else posixpath.basename(f["path"])} for f in recent],
            }
