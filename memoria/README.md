# memoria

A [Claude Code](https://code.claude.com/docs/en/skills) skill that gives every project a working memory between sessions: a local, untracked `_memoria.md` at the repo root, loaded automatically when a session starts.

## Why

Claude starts every session blank. What survives today is either too durable or too raw:

- **CLAUDE.md and auto-memory** hold facts that stay true for months. They are the wrong place for "the migration is half-done on `feat/queue`, tests red on purpose".
- **`claude --resume`** holds the whole transcript, behind an id you have to find among dozens of sessions in the picker.
- **Commit messages** say what changed, not what was decided against, what is waiting on whom, or what comes next.

So I kept telling Claude, in project after project: *keep an untracked `_memoria.md` with the resume command and a log of where we are.* This skill turns that into something that happens without asking, and fixes the parts that went wrong when it was done by hand:

| By hand | With the skill |
|---|---|
| The resume id was whatever someone remembered to paste, often stale | The SessionStart hook writes the current id and the folder it was started in, and keeps up to five earlier ones that can still be resumed |
| Claude only read the file if told to | The hook injects it into context at startup, resume, `/clear` and after compaction |
| A session that ended abruptly left no trace | The SessionEnd hook appends its commits under "Unlogged sessions" for the next one to fold in |
| A decision that changed was overwritten, and its reason lost | Decisions carry their date and session; a replaced one stays, marked, with its reason |
| Claude said "we never discussed that" from memory | It checks the file, git and past sessions first, and says where it looked |
| What was said, beyond the summary, was buried in transcripts | `/memoria recall <text>` searches this project's past sessions |
| Compacting a long session dropped unsaved decisions | The PreCompact hook asks the summary to keep them, and they are saved right after |
| A pasted key could sit in the file unnoticed | The SessionStart hook warns by line number, without repeating the value |
| Each repo needed the `.git/info/exclude` line added by hand | Added automatically; warns if the file is ever tracked |
| The file grew without bound | Past about 9 KB the hook loads an excerpt, most useful sections first, and says what it left out; `/memoria prune` trims the file |

It is the private twin of a `.flowtrack` file: `.flowtrack` is committed and points at the portfolio record; `_memoria.md` is never committed and holds the workbench.

## Install

1. Install the skill (from the repo root): `./install.sh memoria` or `.\install.ps1 -Skills memoria`.
2. Merge the hook block from [`example-settings.json`](example-settings.json) into `~/.claude/settings.json`. Merge, don't overwrite; other hooks can sit alongside.
3. Restart Claude Code.

Needs `bash` and `git` (Git Bash on Windows is enough). No jq, no network. `/memoria recall` also needs Node.

Updating from 1.1.2 or earlier: add the new `PreCompact` entry from `example-settings.json` to your settings.

## Use

Mostly you don't. Open a session in a repo with a `_memoria.md` and the first reply starts with where you left off. In a repo without one, Claude offers once to start it.

| Say | Effect |
|---|---|
| `/memoria init` | Create `_memoria.md` from the template and fill what can be established |
| `/memoria save`, "update memoria", "save where we are" | Update Now, Done, Decisions, Open questions, Next, Running it |
| `/memoria`, "where did we leave off" | Five-line summary |
| `/memoria recall <text>`, "why did we decide X" | Search past sessions of this project; prints dated passages |
| `/memoria prune` | Collapse old Done entries, drop answered questions |

## The file

```
# _memoria — <project>
<!-- memoria:resume:start … -->   ← managed by the hook: session id, resume command, history
<!-- memoria:resume:end -->
## Now              what is in flight
## Repo             remote, branch, history quirks, warnings
## Running it       commands, ports, env var names (never values), known breakages
## Done             dated, with commit hashes
## Decisions        date, session and reason; replaced ones stay, marked
## Open questions
## Next             numbered, each doable in a sitting
```

See [`examples/_memoria.md`](examples/_memoria.md) for a real one.

## Configuration

Environment variables, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `MEMORIA_FILE` | `_memoria.md` | File name at the project root |
| `MEMORIA_MAX_CHARS` | `9700` | Size of what is injected at session start, counted in bytes. Claude Code cuts hook output over 10,000 characters to a short preview, so keep it below that |
| `MEMORIA_HISTORY` | `5` | Earlier session ids kept in the Resume block. Claude Code deletes transcripts after 30 days by default (`cleanupPeriodDays`); sessions whose transcript is gone are dropped from the list |
| `MEMORIA_STATE_DIR` | `~/.claude/memoria` | Per-session state and `memoria.log` |

## Recall

`recall.js` reads the transcripts Claude Code keeps in `~/.claude/projects` and prints matching passages, newest first. It covers sessions started in the project or a subfolder, plus messages sent from inside the project in sessions started higher up. Tool output is not searched, and recognised credentials are masked.

It reaches as far back as your transcripts do: 30 days by default. Raising `cleanupPeriodDays` in Claude Code's settings keeps them longer, along with anything sensitive in them. The transcript format is internal to Claude Code and may change; if it does, recall says so instead of reporting no match.

## Files

- `SKILL.md` — when Claude engages and the save routine
- `template.md` — skeleton for new files
- `scripts/session_start.sh` — SessionStart hook
- `scripts/pre_compact.sh` — PreCompact hook
- `scripts/session_end.sh` — SessionEnd hook
- `scripts/recall.js` — search past sessions (Node, no dependencies)
- `scripts/init.sh` — create a new `_memoria.md`
- `scripts/lib.sh` — shared helpers
- `example-settings.json` — hook config
- `examples/_memoria.md` — worked example

Hooks always exit 0 and log to `~/.claude/memoria/memoria.log`; a broken hook never blocks a session.

## Part of claude-skills

One of ten skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). This one has its own page, with examples, at [aelena.com/claude-skills/skills/memoria](https://aelena.com/claude-skills/skills/memoria/) ([en español](https://aelena.com/claude-skills/es/skills/memoria/)); the [website](https://aelena.com/claude-skills/) covers all ten and builds the install command for any subset.
