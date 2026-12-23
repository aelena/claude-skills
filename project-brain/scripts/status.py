#!/usr/bin/env python3
"""Print a short overview of a project brain (15 lines at most).

Usage:
    python status.py [BRAIN]

Shows questions by status and by person, high-priority questions not yet
asked, dependencies at risk (late, unknown or not requested; soonest first),
findings by severity, the roadmap if there is one (next milestone, what can
move, what holds the most), the current calendar stage with its next activities,
and the latest log day. Read-only. BRAIN is found as in check.py.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brainlib import (  # noqa: E402
    utf8_output,
    DEPENDENCY_STATUSES, QUESTION_STATUSES, SEVERITIES, Brain, BrainNotFound, activity_states, computed_roadmap,
    find_brain, load_brain, norm, read_text,
)

AT_RISK = ("late", "unknown", "not-requested")


def needed_key(value: str) -> float:
    """Rough "how soon" order for a dependency's needed value; lower is sooner."""
    text = value.lower()
    if not text or text == "—":
        return 99.0
    if re.search(r"\b(now|kickoff|asap)\b", text):
        return 0.0
    m = re.search(r"weeks?\s+(\d+)", text)
    if m:
        return int(m.group(1)) / 4.0
    m = re.search(r"months?\s+(\d+)", text)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d{4})-(\d{2})", text)
    if m:  # months from now
        now = date.today()
        return (int(m.group(1)) - now.year) * 12 + int(m.group(2)) - now.month
    return 50.0


def cut(text: str, width: int) -> str:
    """Shorten ``text`` to ``width`` characters with an ellipsis."""
    text = re.sub(r"[*_`]", "", text).strip()
    return text if len(text) <= width else text[: width - 1].rstrip() + "…"


def roadmap_lines(brain: Brain) -> list[str]:
    """One or two lines on the roadmap; none if the brain has no roadmap."""
    data = computed_roadmap(brain)
    if not data or not data["items"]:
        return []
    items = data["items"]
    line = f"Roadmap: {sum(o['state'] == 'done' for o in items)}/{len(items)} outcomes done"
    for m in data["milestones"]:
        mine = [o for o in items if o["milestone"] == m["id"]]
        if any(o["state"] not in ("done", "parked") for o in mine):
            line += f" · next {cut(m['title'], 40)}, {m['stated'] or m['date'] or 'no date'}"
            break
    parts = []
    movable = [o["id"] for o in items if o["state"] in ("in-progress", "ready")]
    if movable:
        parts.append("can move: " + ", ".join(movable[:5]))
    if data["blockers"]:
        parts.append("holds the most: " + ", ".join(
            f"{cut(b['chip']['label'], 30)} ({b['reach']})" for b in data["blockers"][:3]))
    return [line] + (["  " + " · ".join(parts)] if parts else [])


def overview(brain: Brain) -> list[str]:
    """Build the overview lines."""
    out = [f"{brain.config['title']} · {brain.root}"]
    qs = brain.questions.items if brain.questions else []
    if qs:
        counts = Counter(norm(q.value("status")) for q in qs)
        out.append("Questions: " + f"{len(qs)} · " + " · ".join(
            f"{s} {counts[s]}" for s in QUESTION_STATUSES if counts[s]))
        per: dict[str, Counter] = {}
        for q in qs:
            for who in [w.strip() for w in q.value("for").split(",") if w.strip()] or ["unassigned"]:
                per.setdefault(who, Counter())[norm(q.value("status"))] += 1
        live = []
        for who, c in per.items():
            parts = [f"{c[s]} {s}" for s in ("open", "ready", "asked") if c[s]]
            if parts:
                live.append(f"{who}: {', '.join(parts)}")
        if live:
            out.append("  " + " · ".join(live))
        high = [q.id for q in qs if norm(q.value("priority")) == "high" and norm(q.value("status")) in ("open", "ready")]
        if high:
            out.append("  High priority, not yet asked: " + ", ".join(high))
    else:
        out.append("Questions: none")
    ds = brain.dependencies.items if brain.dependencies else []
    if ds:
        risk = sorted((d for d in ds if norm(d.value("status") or "unknown") in AT_RISK),
                      key=lambda d: (norm(d.value("status")) != "late", needed_key(d.value("needed"))))
        counts = Counter(norm(d.value("status") or "unknown") for d in ds)
        out.append(f"Dependencies: {len(ds)} · " + " · ".join(
            f"{s} {counts[s]}" for s in DEPENDENCY_STATUSES if counts[s]))
        if risk:
            shown = ", ".join(f"{d.id} {norm(d.value('status') or 'unknown')}"
                              + (f" (needed {d.value('needed')})" if d.value("needed") else "") for d in risk[:4])
            more = f", and {len(risk) - 4} more" if len(risk) > 4 else ""
            out.append(f"  At risk: {shown}{more}")
    else:
        out.append("Dependencies: none")
    fs = [i for f in brain.findings for i in f.items]
    if fs:
        counts = Counter(norm(f.value("severity")) for f in fs)
        out.append(f"Findings: {len(fs)} in {len(brain.findings)} file(s) · " + " · ".join(
            f"{s} {counts[s]}" for s in SEVERITIES if counts[s]))
    else:
        out.append("Findings: none yet")
    out.extend(roadmap_lines(brain))
    states = activity_states(brain)
    if brain.activities:
        stage_acts: dict[Optional[int], list] = {}
        for a in brain.activities:
            stage_acts.setdefault(a.stage, []).append(a)
        current = next((s for s, acts in stage_acts.items() if any(states[a.number] != "done" for a in acts)), None)
        if current is None:
            out.append(f"Calendar: all {len(brain.activities)} activities done")
        else:
            acts = stage_acts[current]
            done = sum(states[a.number] == "done" for a in acts)
            out.append(f"Calendar: {cut(acts[0].stage_title, 40)} · {done}/{len(acts)} done")
            for a in [a for a in acts if states[a.number] != "done"][:3]:
                out.append(f"  {a.number}. {cut(a.text.split(' Waits for')[0], 60)} [{states[a.number]}]")
    else:
        out.append("Calendar: no activities")
    days = brain.log_days()
    if days:
        text = read_text(days[-1])
        prompts = len(re.findall(r"^## Prompt", text, re.M))
        m = re.search(r"^## Open[^\n]*\n((?:(?!^## )[\s\S])*)", text, re.M)
        open_items = len(re.findall(r"^\s*[-*\d]", m.group(1), re.M)) if m else 0
        out.append(f"Log: latest {days[-1].stem} · {prompts} prompt(s) · {open_items} open at end of day")
    else:
        out.append(f"Log: no day files in {brain.config['log_dir']}/")
    return out[:15]


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Print a short overview of a project brain.")
    parser.add_argument("brain", nargs="?", type=Path, help="brain folder, or the folder that holds brain/")
    args = parser.parse_args(argv)
    utf8_output()
    try:
        root = find_brain(args.brain)
    except BrainNotFound as exc:
        print(f"status: {exc}", file=sys.stderr)
        return 2
    print("\n".join(overview(load_brain(root))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
