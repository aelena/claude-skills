## Why it exists

Claude starts every session blank. What survives today is either too durable or too raw:

- **CLAUDE.md and auto-memory** hold facts that stay true for months. They are the wrong place for "the migration is half-done on `feat/queue`, tests red on purpose".
- **`claude --resume`** holds the whole transcript, behind an id you have to find among dozens of sessions in the picker.
- **Commit messages** say what changed. They do not say what was decided against, what is waiting on whom, or what comes next.

So I kept typing the same instruction into project after project:

> Keep an untracked `_memoria.md` with the resume command and a log of where we are.

This skill turns that into something that happens without asking, and fixes the parts that went wrong when I did it by hand.

## By hand, and with the skill

| By hand | With the skill |
|---|---|
| The resume id was whatever someone remembered to paste, often stale | The `SessionStart` hook writes the current id and the folder it was started in, and keeps up to five earlier ones that can still be resumed |
| Claude only read the file if told to | The hook loads it into context at startup, on resume, after `/clear` and after compaction |
| A session that ended abruptly left no trace | The `SessionEnd` hook appends its commits under "Unlogged sessions" for the next one to fold in |
| A decision that changed was overwritten, and its reason lost | Decisions carry their date and session; a replaced one stays, marked, with its reason |
| Claude said "we never discussed that" from memory | It checks the file, git and past sessions first, and says where it looked |
| What was said, beyond the summary, was buried in transcripts | `/memoria recall <text>` searches this project's past sessions |
| Compacting a long session dropped unsaved decisions | The PreCompact hook asks the summary to keep them, and they are saved right after |
| A pasted key could sit in the file unnoticed | The SessionStart hook warns by line number, without repeating the value |
| Each repo needed the `.git/info/exclude` line added by hand | Added automatically, with a warning if the file is ever tracked |
| The file grew without bound | Past about 9 KB the hook loads an excerpt, most useful sections first, and says what it left out; `/memoria prune` trims the file |

## What a session looks like

Mostly you do nothing. Open a session in a repo that has a `_memoria.md` and the first reply starts with where you left off:

```
> let's carry on

Where we left off: AI triage shipped (c4098d2). Next is the
scheduler and alerts. One open question: the positioning,
waiting on two prospect calls.
```

In a repo without one, Claude offers once to start it. It never creates the file unasked, because not every repo deserves one.

| Say | Effect |
|---|---|
| `/memoria init` | Create `_memoria.md` from the template and fill in what can be established |
| `/memoria save`, "update memoria", "save where we are" | Update Now, Done, Decisions, Open questions, Next and Running it |
| `/memoria`, "where did we leave off" | A five-line summary |
| `/memoria recall <text>`, "why did we decide X" | Search this project's past sessions and print dated passages |
| `/memoria prune` | Collapse old Done entries and drop answered questions |

## The file

Seven sections, each with one job. The block at the top belongs to the hook; the rest belongs to you and Claude.

```
# _memoria — <project>

## Resume           session id and resume command (written by the hook)
## Now              what is in flight
## Repo             remote, branch, history quirks, warnings
## Running it       commands, ports, env var names (never values)
## Done             dated, with commit hashes
## Decisions        date, session and reason; replaced ones stay
## Open questions
## Next             numbered, each doable in a sitting
```

The repository has a [full worked example](https://github.com/aelena/claude-skills/blob/main/memoria/examples/_memoria.md), anonymised from a real project.

## Install

1. Install the skill from the repo root: `./install.sh memoria`, or `.\install.ps1 -Skills memoria` on Windows.
2. Merge the hook block from [`example-settings.json`](https://github.com/aelena/claude-skills/blob/main/memoria/example-settings.json) into `~/.claude/settings.json`. Merge it; other hooks can sit alongside.
3. Restart Claude Code.

It needs `bash` and `git`, and Git Bash on Windows is enough. There is no `jq` and no network access. `/memoria recall` also needs Node, and reaches as far back as Claude Code keeps transcripts: 30 days by default.

The hooks are optional. Without them the skill still works in any agent: reading the file at the start of a session and saving it at the end are written out as plain steps. What you lose is the automatic part.

## Configuration

Environment variables, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `MEMORIA_FILE` | `_memoria.md` | File name at the project root |
| `MEMORIA_MAX_CHARS` | `9700` | Size of what is loaded at session start, in bytes. Keep it below 10,000, where Claude Code cuts hook output to a short preview |
| `MEMORIA_HISTORY` | `5` | Earlier session ids kept in the Resume block; those whose transcript is gone are dropped |
| `MEMORIA_STATE_DIR` | `~/.claude/memoria` | Per-session state and `memoria.log` |

## What it will not do

- **Commit the file.** It is excluded through `.git/info/exclude`, so even your `.gitignore` stays untouched.
- **Store secrets.** The file records the names of environment variables and where they live, never their values.
- **Block a session.** The hooks always exit 0 and log to `~/.claude/memoria/memoria.log`. A broken hook costs you the summary, nothing else.
- **Rewrite a file it did not create.** A hand-written `_memoria.md` without the resume markers is left alone; the hook asks Claude to convert it with you.
