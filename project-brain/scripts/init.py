#!/usr/bin/env python3
"""Create a project brain in a working folder. Idempotent; never overwrites.

Usage:
    python init.py [TARGET] --project NAME [--owner NAME] [--role TEXT] [--client NAME]
                   [--product-repo PATH] [--people "A,B,C"] [--log-dir log]
                   [--with-app] [--no-git] [--update-block] [--dry-run]

TARGET is the working folder (default: the current directory). The script

- creates ``TARGET/brain/`` from ``templates/brain/``, filling the
  ``{{PLACEHOLDERS}}``, and writes ``brain/brain.json``;
- creates ``TARGET/CLAUDE.md`` with the rules block, or appends the block
  between ``<!-- project-brain:start -->`` and ``<!-- project-brain:end -->``
  to an existing CLAUDE.md (``--update-block`` rewrites an existing block);
- creates ``TARGET/README.md`` and the allow-list ``TARGET/.gitignore`` if absent;
- with ``--with-app``, copies the companion app to ``TARGET/app/``;
- runs ``git init`` if TARGET is not yet a repository (unless ``--no-git``).

A file that already exists is kept as it is and reported as "kept". It never
commits and never pushes.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brainlib import SKILL_DIR, TEMPLATES, utf8_output  # noqa: E402

BLOCK_START = "<!-- project-brain:start -->"
BLOCK_END = "<!-- project-brain:end -->"
SYNCED_FOLDERS = ("onedrive", "dropbox", "google drive", "icloud")


class Report:
    """What init did, line by line."""

    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run
        self.lines: list[str] = []

    def add(self, action: str, path: Path, note: str = "") -> None:
        prefix = "would " + action if self.dry_run and action in ("create", "append", "update", "copy") else action
        self.lines.append(f"{prefix:<14} {path}{'  ' + note if note else ''}")


def fill(text: str, values: dict[str, str]) -> str:
    """Replace each ``{{KEY}}`` with its value."""
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def write_new(path: Path, text: str, report: Report) -> None:
    """Write ``text`` to ``path`` only if the file does not exist."""
    if path.exists():
        report.add("kept", path)
        return
    report.add("create", path)
    if not report.dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def scaffold_brain(brain: Path, values: dict[str, str], log_dir: str, dep_file: str, report: Report) -> None:
    """Copy the brain templates into ``brain``, renaming the log folder and dependency file."""
    source = TEMPLATES / "brain"
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(source).as_posix()
        if rel.startswith("log/"):
            rel = log_dir + rel[len("log"):]
        if rel == "dependencies.md":
            rel = dep_file
        text = fill(path.read_text(encoding="utf-8"), values)
        write_new(brain / rel, text, report)


def brain_json(args: argparse.Namespace, dep_file: str) -> str:
    """The content of ``brain/brain.json``."""
    people = [p.strip() for p in (args.people or "").split(",") if p.strip()]
    if not people:
        people = [args.owner, args.client, "Claude"]
    config = {
        "title": args.project,
        "subtitle": "Project brain",
        "owner": args.owner,
        "client": args.client,
        "dependencies_file": dep_file,
        "dependencies_label": f"{args.client} dependencies" if args.client != "the client" else "Dependencies",
        "log_dir": args.log_dir,
        "log_label": "Bitácora" if args.log_dir == "bitacora" else "Log",
        "people": list(dict.fromkeys(people)),
    }
    return json.dumps(config, indent=2, ensure_ascii=False) + "\n"


def claude_md(target: Path, block: str, update: bool, report: Report) -> None:
    """Create CLAUDE.md, or add (or with ``update`` refresh) the marked block in an existing one."""
    path = target / "CLAUDE.md"
    if not path.exists():
        write_new(path, block, report)
        return
    text = path.read_text(encoding="utf-8")
    if BLOCK_START in text and BLOCK_END in text:
        if not update:
            report.add("kept", path, "(block present; --update-block to refresh it)")
            return
        pattern = re.compile(re.escape(BLOCK_START) + r".*?" + re.escape(BLOCK_END), re.S)
        new = pattern.sub(lambda _: block.strip("\n"), text, count=1)
        if new == text:
            report.add("kept", path, "(block already current)")
            return
        report.add("update", path, "(block between the project-brain markers)")
        if not report.dry_run:
            path.write_text(new, encoding="utf-8", newline="\n")
        return
    report.add("append", path, "(block between the project-brain markers)")
    if not report.dry_run:
        path.write_text(text.rstrip("\n") + "\n\n" + block, encoding="utf-8", newline="\n")


def gitignore(target: Path, values: dict[str, str], report: Report) -> list[str]:
    """Create the allow-list .gitignore if absent. Return warnings."""
    path = target / ".gitignore"
    if path.exists():
        text = path.read_text(encoding="utf-8", errors="replace")
        report.add("kept", path)
        if "!/brain/" not in text:
            return [f"{path} exists and is not the project-brain allow-list. Review it: everything in this "
                    f"folder that it does not exclude (client documents included) can be committed. "
                    f"The allow-list is in {TEMPLATES / 'root' / 'gitignore.txt'}."]
        return []
    write_new(path, fill((TEMPLATES / "root" / "gitignore.txt").read_text(encoding="utf-8"), values), report)
    return []


def copy_app(target: Path, report: Report) -> None:
    """Copy the companion app (without its tests) to ``target/app``."""
    source = SKILL_DIR / "app"
    dest = target / "app"
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if not path.is_file() or rel.parts[0] == "tests" or "__pycache__" in rel.parts or path.suffix == ".pyc":
            continue
        out = dest / rel
        if out.exists():
            report.add("kept", out)
            continue
        report.add("copy", out)
        if not report.dry_run:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, out)


def git_init(target: Path, report: Report) -> list[str]:
    """Run ``git init`` unless the folder is already inside a repository."""
    if (target / ".git").exists():
        report.add("kept", target / ".git")
        return []
    git = shutil.which("git")
    if not git:
        return ["git not found; run 'git init' yourself."]
    inside = subprocess.run([git, "-C", str(target), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True)
    if inside.returncode == 0:
        return [f"{target} is inside the repository at {inside.stdout.strip()}; git init skipped. "
                "The brain should live in its own repository, separate from the product code."]
    report.add("create", target / ".git", "(git init)")
    if not report.dry_run:
        done = subprocess.run([git, "-C", str(target), "init", "-q", "-b", "main"], capture_output=True, text=True)
        if done.returncode != 0:
            return [f"git init failed: {done.stderr.strip()}"]
    return []


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Create a project brain in a working folder (never overwrites).")
    parser.add_argument("target", nargs="?", type=Path, default=Path.cwd(), help="working folder (default: here)")
    parser.add_argument("--project", required=True, help="project name, used as the title")
    parser.add_argument("--owner", default="Lead", help="how the user is named in the brain (default: Lead)")
    parser.add_argument("--role", default="—", help="one or two sentences: the user's role and mandate")
    parser.add_argument("--client", default="the client", help="who dependencies come from (default: the client)")
    parser.add_argument("--product-repo", default="—", help="path or URL of the product repository")
    parser.add_argument("--people", default="", help="comma-separated names allowed in a question's 'for'")
    parser.add_argument("--log-dir", default="log", help="daily log folder name (default: log; 'bitacora' works)")
    parser.add_argument("--dependencies-file", default="dependencies.md", help="dependency register file name")
    parser.add_argument("--with-app", action="store_true", help="copy the companion app to TARGET/app")
    parser.add_argument("--no-git", action="store_true", help="do not run git init")
    parser.add_argument("--update-block", action="store_true", help="refresh the rules block in CLAUDE.md")
    parser.add_argument("--dry-run", action="store_true", help="report what would be done; write nothing")
    args = parser.parse_args(argv)
    utf8_output()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.log_dir):
        parser.error("--log-dir must be a plain folder name")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.md", args.dependencies_file):
        parser.error("--dependencies-file must be a plain .md file name")
    target = args.target.resolve()
    if not target.is_dir():
        print(f"init: {target} is not a folder", file=sys.stderr)
        return 2

    values = {
        "PROJECT": args.project, "OWNER": args.owner, "ROLE": args.role, "CLIENT": args.client,
        "PRODUCT_REPO": args.product_repo, "DATE": date.today().isoformat(), "LOG_DIR": args.log_dir,
        "DEPENDENCIES_FILE": args.dependencies_file,
    }
    report = Report(args.dry_run)
    brain = target / "brain"
    scaffold_brain(brain, values, args.log_dir, args.dependencies_file, report)
    write_new(brain / "brain.json", brain_json(args, args.dependencies_file), report)
    claude_md(target, fill((TEMPLATES / "root" / "CLAUDE.md").read_text(encoding="utf-8"), values),
              args.update_block, report)
    write_new(target / "README.md", fill((TEMPLATES / "root" / "README.md").read_text(encoding="utf-8"), values),
              report)
    warnings = gitignore(target, values, report)
    if args.with_app:
        copy_app(target, report)
    if not args.no_git:
        warnings += git_init(target, report)
    if any(name in str(target).lower() for name in SYNCED_FOLDERS):
        warnings.append("This folder is synced by a cloud client. If git later says it cannot write under .git, "
                        "files there have become online-only placeholders. On Windows/OneDrive, pin the folder: "
                        "attrib +P -U .git /S /D (see reference/playbook.md, 'Synced folders').")

    print("\n".join(report.lines))
    created = sum(1 for line in report.lines if not line.startswith("kept"))
    print(f"{created} created or changed, {len(report.lines) - created} kept. Nothing committed or pushed.")
    for warning in warnings:
        print(f"note: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
