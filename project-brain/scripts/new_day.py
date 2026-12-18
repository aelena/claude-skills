#!/usr/bin/env python3
"""Create today's daily log file, and optionally append a verbatim prompt.

Usage:
    python new_day.py [BRAIN] [--date YYYY-MM-DD] [--prompt TEXT | --prompt-file PATH] [--who NAME]

Creates ``<brain>/<log_dir>/YYYY-MM-DD.md`` from ``templates/day.md`` if it
does not exist; an existing file is never rewritten, only appended to. With
``--prompt`` or ``--prompt-file`` (``-`` reads standard input) the text is
added as the next ``## Prompt N (<who>, verbatim)`` section, quoted with
``>``, before ``## Done``. Prints the path of the day file.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brainlib import utf8_output, TEMPLATES, BrainNotFound, find_brain, load_config, read_text  # noqa: E402

FALLBACK_TEMPLATE = "# Log {{DATE}} ({{WEEKDAY}})\n\n## Done\n\n## Decided today\n\n## Open at end of day\n"


def day_text(day: date) -> str:
    """The new day file's content, from the template."""
    path = TEMPLATES / "day.md"
    text = read_text(path) if path.is_file() else FALLBACK_TEMPLATE
    return text.replace("{{DATE}}", day.isoformat()).replace("{{WEEKDAY}}", day.strftime("%A"))


def quote(prompt: str) -> str:
    """Quote a prompt verbatim with ``>``; blank lines become a bare ``>``."""
    lines = prompt.replace("\r\n", "\n").strip("\n").split("\n")
    return "\n".join(("> " + line) if line.strip() else ">" for line in lines)


def add_prompt(text: str, prompt: str, who: str) -> str:
    """Insert the next prompt section before ``## Done`` (or at the end)."""
    number = len(re.findall(r"^## Prompt\b", text, re.M)) + 1
    section = f"## Prompt {number} ({who}, verbatim)\n\n{quote(prompt)}\n\n"
    m = re.search(r"^## Done\b", text, re.M)
    if m:
        return text[: m.start()] + section + text[m.start():]
    return text.rstrip("\n") + "\n\n" + section.rstrip("\n") + "\n"


def ensure_day(brain: Path, day: date) -> tuple[Path, bool]:
    """Create the day file if absent. Return ``(path, created)``."""
    config, _ = load_config(brain)
    folder = brain / str(config["log_dir"])
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{day.isoformat()}.md"
    if path.exists():
        return path, False
    path.write_text(day_text(day), encoding="utf-8", newline="\n")
    return path, True


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Create today's log file; optionally append a verbatim prompt.")
    parser.add_argument("brain", nargs="?", type=Path, help="brain folder, or the folder that holds brain/")
    parser.add_argument("--date", type=date.fromisoformat, default=None, help="day to use (default today)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--prompt", help="prompt text to append verbatim")
    group.add_argument("--prompt-file", help="file holding the prompt; '-' reads standard input")
    parser.add_argument("--who", help="who wrote the prompt (default: owner in brain.json)")
    args = parser.parse_args(argv)
    utf8_output()
    try:
        brain = find_brain(args.brain)
    except BrainNotFound as exc:
        print(f"new_day: {exc}", file=sys.stderr)
        return 2
    day = args.date or date.today()
    path, created = ensure_day(brain, day)
    prompt = args.prompt
    if args.prompt_file:
        prompt = sys.stdin.read() if args.prompt_file == "-" else read_text(Path(args.prompt_file))
    if prompt and prompt.strip():
        config, _ = load_config(brain)
        who = args.who or str(config.get("owner") or "the user")
        path.write_text(add_prompt(read_text(path), prompt, who), encoding="utf-8", newline="\n")
    print(f"{'created' if created else 'exists '} {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
