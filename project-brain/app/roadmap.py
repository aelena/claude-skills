"""The roadmap: outcomes above the calendar, with computed state.

``roadmap.md`` holds milestones (``MS-01``) and outcomes (``RM-01``). An
outcome names the calendar activities that deliver it, the outcomes it depends
on, and the questions or client inputs it needs. What can be computed is never
written by hand: whether an outcome can start, what holds it, what it unlocks,
the longest chain, and where the roadmap and the calendar disagree.

The functions here are pure. The app, ``scripts/check.py`` and
``scripts/status.py`` all use them, so they cannot tell different stories.
``python app/roadmap.py`` prints the roadmap in the terminal.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from parsers import Item, parse_waits, status_key

ROADMAP_FILE = "roadmap.md"
HAND_STATUSES = ["planned", "in-progress", "done", "parked"]
STATES = ["in-progress", "ready", "blocked", "waiting", "done", "parked"]
CLOSED = {"done", "parked"}


def normalise_milestone(item: Item) -> dict[str, Any]:
    """Turn a raw ``MS-`` item into the record the app shows."""
    f = item.fields
    return {"id": item.id, "title": item.title, "date": f.get("date", ""), "stated": f.get("stated-as", ""),
            "source": f.get("source", ""), "body": item.body}


def normalise_outcome(item: Item) -> dict[str, Any]:
    """Turn a raw ``RM-`` item into the record the app shows."""
    f = item.fields
    return {
        "id": item.id, "title": item.title, "milestone": f.get("milestone", ""),
        "status": status_key(f.get("status", ""), HAND_STATUSES, "planned"), "status_raw": f.get("status", ""),
        "kind": f.get("kind", "").lower(), "delivers": f.get("delivers", ""), "owner": f.get("owner", ""),
        "depends": list(dict.fromkeys(re.findall(r"\bRM-\d+\b", f.get("depends", "")))),
        "activities": list(dict.fromkeys(int(n) for n in re.findall(r"\b\d+\b", f.get("activities", "")))),
        "to_start": parse_waits(f.get("to-start", "")), "to_finish": parse_waits(f.get("to-finish", "")),
        "body": item.body, "line": item.line,
    }


def is_open(chip: dict[str, Any]) -> bool:
    """Whether a need still holds. Free text ("scores from the analyst") has no
    status anywhere, so it counts as open until taken off the line."""
    return bool(chip.get("blocking")) or chip["kind"] in ("text", "other")


def problem(level: str, item: str, text: str) -> dict[str, str]:
    """One disagreement. ``error``: a reference or a claim that cannot be true;
    ``warning``: something to reconcile. ``id`` is the outcome concerned, or empty."""
    return {"level": level, "id": item, "text": text}


def ancestors(graph: dict[str, list[str]], start: str) -> set[str]:
    """Every node reachable from ``start`` in ``graph``, cycles tolerated."""
    seen: set[str] = set()
    todo = list(graph.get(start, []))
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(graph.get(node, []))
    return seen


def analyse(outcomes: list[dict[str, Any]], milestones: list[dict[str, Any]],
            activities: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Add the computed fields to ``outcomes`` in place and return the rest.

    Chips in ``to_start`` and ``to_finish`` must already carry ``blocking``.
    ``activities`` maps a calendar number to its resolved record.
    """
    by_id = {o["id"]: o for o in outcomes}
    problems: list[dict[str, str]] = []
    for o in outcomes:
        for chip in o["to_start"] + o["to_finish"]:
            chip["open"] = is_open(chip)
    for o in outcomes:
        for dep in o["depends"]:
            if dep not in by_id:
                problems.append(problem("error", o["id"], f"{o['id']} depends on {dep}, which does not exist."))
    ups = {o["id"]: [d for d in o["depends"] if d in by_id] for o in outcomes}
    above = {i: ancestors(ups, i) for i in by_id}
    looped = sorted(i for i in by_id if i in above[i])
    if looped:
        problems.append(problem("error", looped[0], f"Circular dependency among {', '.join(looped)}."))
        ups = {i: [d for d in deps if not (i in looped and d in looped)] for i, deps in ups.items()}
        above = {i: ancestors(ups, i) for i in by_id}

    # depth and longest open chain, parents before children
    depth: dict[str, int] = {}
    chain: dict[str, list[str]] = {}
    for i in sorted(by_id, key=lambda i: (len(above[i]), i)):
        depth[i] = max((depth[d] + 1 for d in ups[i]), default=0)
        best = max((chain[d] for d in ups[i]), key=len, default=[])
        chain[i] = best + ([i] if by_id[i]["status"] not in CLOSED else [])
    longest = max(chain.values(), key=len, default=[])

    for o in outcomes:
        i = o["id"]
        below = [j for j in by_id if i in above[j] and by_id[j]["status"] not in CLOSED]
        undone = [d for d in ups[i] if by_id[d]["status"] != "done"]
        if o["status"] in ("in-progress", "done", "parked"):
            state = o["status"]
        elif any(is_open(c) for c in o["to_start"]):
            state = "blocked"
        else:
            state = "waiting" if undone else "ready"
        # an edge already implied by a longer path is left out of the map
        direct = [d for d in ups[i] if not any(d in above[e] for e in ups[i] if e != d)]
        o.update(state=state, waits_on=undone, unlocks=len(below), depth=depth[i], map_edges=direct,
                 on_chain=i in longest,
                 done_activities=sum(activities.get(n, {}).get("state") == "done" for n in o["activities"]))

    # what is still missing from other people, by how much of the roadmap stands behind it
    held: dict[str, dict[str, Any]] = {}
    for o in outcomes:
        if o["status"] in CLOSED:
            continue
        for field in ("to_start", "to_finish"):
            for chip in o[field]:
                if is_open(chip):
                    entry = held.setdefault(chip["ref"] or chip["label"], {"chip": chip, "to_start": [], "to_finish": []})
                    if o["id"] not in entry["to_start"] + entry["to_finish"]:
                        entry[field].append(o["id"])
    for entry in held.values():
        direct = set(entry["to_start"] + entry["to_finish"])
        entry["reach"] = sum(1 for j, o in by_id.items() if o["status"] not in CLOSED
                             and (j in direct or above[j] & direct))
    blockers = sorted(held.values(), key=lambda e: (-e["reach"], -len(e["to_start"]), e["chip"]["label"]))

    problems += _disagreements(outcomes, milestones, activities, by_id, above)
    return {"problems": problems, "blockers": blockers, "chain": longest}


def _disagreements(outcomes: list[dict[str, Any]], milestones: list[dict[str, Any]],
                   activities: dict[int, dict[str, Any]], by_id: dict[str, dict[str, Any]],
                   above: dict[str, set[str]]) -> list[dict[str, str]]:
    """Where the roadmap contradicts itself, the calendar or the item files."""
    out: list[dict[str, str]] = []
    dates = {m["id"]: m["date"] for m in milestones}
    home: dict[int, str] = {}
    for o in outcomes:
        i = o["id"]
        if o["milestone"] not in dates:
            out.append(problem("error", i, f"{i} has no known milestone ({o['milestone'] or 'empty'})."))
        for d in o["depends"]:
            before, due = dates.get(by_id[d]["milestone"], "") if d in by_id else "", dates.get(o["milestone"], "")
            if before and due and before > due:
                out.append(problem("warning", i, f"{i} is due before {d}, which it depends on."))
        if o["status"] == "other":
            out.append(problem("error", i, f"{i} has the unknown status \"{o['status_raw']}\"."))
        for n in o["activities"]:
            if n not in activities:
                out.append(problem("error", i, f"{i} names calendar activity {n}, which does not exist."))
            elif n in home:
                out.append(problem("error", i, f"Calendar activity {n} is in both {home[n]} and {i}."))
            else:
                home[n] = i
        for chip in o["to_start"] + o["to_finish"]:
            if chip.get("status") == "missing":
                out.append(problem("error", i, f"{i} needs {chip['label']}, which does not exist."))
        known = [n for n in o["activities"] if n in activities]
        if o["status"] == "done":
            left = [str(n) for n in known if activities[n]["state"] != "done"]
            if left:
                out.append(problem("error", i, f"{i} is done but calendar {', '.join(left)} is not."))
            if o["waits_on"]:
                out.append(problem("error", i, f"{i} is done but {', '.join(o['waits_on'])} is not."))
        elif known and o["done_activities"] == len(o["activities"]):
            out.append(problem("warning", i, f"Every calendar activity of {i} is done but {i} is not marked done."))
    for n in sorted(set(activities) - set(home)):
        out.append(problem("warning", "", f"Calendar activity {n} is in no outcome."))
    for n, i in sorted(home.items()):
        listed = {c["ref"] for j in {i} | above[i] for c in by_id[j]["to_start"] + by_id[j]["to_finish"]}
        for chip in activities[n]["waits"]:
            if chip["kind"] == "activity":
                other = home.get(int(chip["ref"]))
                if other and other != i and other not in above[i]:
                    out.append(problem("warning", i, f"Calendar {n} waits for {chip['ref']}, but {i} does not depend on {other}."))
            elif chip["kind"] in ("question", "dependency") and chip["blocking"] and chip["ref"] not in listed:
                out.append(problem("warning", i, f"Calendar {n} waits for {chip['ref']}, which {i} does not list."))
    return out


# ---------------------------------------------------------------- terminal

def as_text(data: dict[str, Any]) -> str:
    """The roadmap as plain text for the terminal."""
    marks = {"done": "x", "in-progress": ">", "ready": " ", "blocked": "!", "waiting": ".", "parked": "p"}
    kinds = any(o["kind"] == "foundation" for o in data["items"])
    lines = [data["title"], "[x] done  [>] in progress  [ ] ready  [!] blocked  [.] waits for an earlier outcome"
             + ("  * foundation" if kinds else ""), ""]
    for m in data["milestones"]:
        mine = [o for o in data["items"] if o["milestone"] == m["id"]]
        done = sum(o["state"] == "done" for o in mine)
        lines.append(f"{m['stated'] or m['date']} · {m['title']} ({done}/{len(mine)})")
        for o in mine:
            needs = [c["label"] for c in o["to_start"] if is_open(c)] if o["state"] == "blocked" else o["waits_on"]
            tail = f"  <- {', '.join(needs)}" if o["state"] in ("blocked", "waiting") else ""
            star = "" if not kinds else "*" if o["kind"] == "foundation" else " "
            lines.append(f"  [{marks[o['state']]}] {o['id']}{star} {o['title']}{tail}")
        lines.append("")
    lines.append("Longest chain: " + (" > ".join(data["chain"]) or "none"))
    lines.append("Most held up by: " + (", ".join(f"{b['chip']['label']} ({b['reach']})" for b in data["blockers"][:8]) or "nothing"))
    if data["problems"]:
        lines += ["", "Disagreements:"] + [f"  - {p['text']}" for p in data["problems"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    from brain import Brain  # here, because brain.py imports this module

    parser = argparse.ArgumentParser(description="Print the roadmap of a project brain.")
    parser.add_argument("--brain", type=Path, default=Path(__file__).resolve().parent.parent / "brain",
                        help="path to the brain folder (default ../brain next to the app)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    data = Brain(args.brain).api_roadmap()
    if not data["items"]:
        print(f"No outcomes found in {args.brain / ROADMAP_FILE}")
        return 1
    print(as_text(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
