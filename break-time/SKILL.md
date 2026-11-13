---
name: break-time
description: Tracks how long the user has been actively working in Claude Code and has Claude suggest a break at set intervals (45, 90 and 120 minutes by default), with commands to check, snooze, reset and configure the timer. Runs from a local UserPromptSubmit hook, so it needs Claude Code and a local install. Use when the user asks to set up break reminders or work-rest nudges, or says "when's my next break", "snooze break-time" or "I'm taking a break now".
argument-hint: "[next | snooze <minutes> | reset | configure]"
license: MIT
compatibility: Claude Code only, installed on disk with bash available. Depends on a UserPromptSubmit hook in the user's Claude Code settings and does nothing without it.
metadata:
  author: aelena
  version: "1.0.0"
---

# break-time

Nudges the user to take a break after a long stretch of work. A model cannot measure wall-clock time between responses; a hook can, because it runs in the harness on every prompt. The hook does the timing and hands Claude one line of context when a break is due.

## Requirements

This skill is a hook plus commands to manage it. It works only where all of these hold:

- Claude Code, with this skill's files on disk at `~/.claude/skills/break-time/`
- bash (Git Bash on Windows)
- the `UserPromptSubmit` hook from `example-settings.json` present in `~/.claude/settings.json`

If the skill is loaded in any other setting, say plainly that break-time needs a local Claude Code install and point to *Installation*. Do not imitate the timer by guessing at elapsed time.

## What the hook does

- Records the start of the active session, and starts a new one after 10 minutes without a prompt.
- On every prompt, computes the time worked in the current session.
- When a threshold is crossed, prints one short reminder, which the harness adds to Claude's context. Each threshold fires once per session.
- While snoozed, keeps counting and prints nothing.

## When a reminder arrives

Mention the break in one sentence in your own words at the start of the reply, then answer what the user asked. Do not repeat it later in the reply, do not withhold or shorten the answer, and do not bring it up again until the hook sends another.

## Commands

Start from the current state: run `bash "${CLAUDE_SKILL_DIR}/scripts/state.sh"`. `/break-time` with no argument needs nothing else.

| Argument or phrase | Do |
|---|---|
| *(none)* | Report the state: time worked this session, next threshold, snooze status |
| `next` · "when's my next break" | `scripts/next.sh`: when the next reminder fires and whether a snooze will mute it |
| `snooze [N]` · "snooze break-time" | `scripts/snooze.sh N`: silence reminders for N minutes, 60 by default |
| `reset` · "I'm taking a break now" | `scripts/reset.sh`: treat now as the start of a new session |
| `configure` | Help the user edit `~/.claude/break-time.conf` |

Run each as `bash "${CLAUDE_SKILL_DIR}/scripts/<name>.sh"`, and report its output in one or two lines.

## Configuration

`~/.claude/break-time.conf` is optional. Defaults:

```bash
THRESHOLDS="45 90 120"   # minutes worked at which to remind
IDLE_GAP=10              # minutes without a prompt that start a new session
STYLE=friendly           # friendly | aggressive | poetic (a haiku)
```

For `configure`, ask what the user wants changed, show the resulting file and write it after a yes.

## Installation

1. Put this folder at `~/.claude/skills/break-time/`.
2. Merge the hook block from `example-settings.json` into `~/.claude/settings.json`. Merge; do not replace the file. This is a change to the user's agent configuration, so show them the block and make the edit only if they ask you to.
3. Restart Claude Code.

The hook lives in settings and not in this skill's frontmatter because frontmatter hooks register only after the skill has been invoked, and a break reminder has to run in sessions where nobody invoked anything.

To turn it off, remove the hook block. The files can stay; without the hook they do nothing.

## How the hook behaves

- **It never blocks a prompt.** It always exits 0, so a failure costs the user nothing.
- **It is local.** It reads and writes `~/.claude/break-time.state` and logs errors to `~/.claude/break-time.log`. No network access.
- **Its output is one short paragraph**, at most once per threshold.

If reminders are not arriving, check in this order: the hook block is in settings, Claude Code was restarted, `break-time.log` has no errors, and `state.sh` shows a session start time.

## Reference files

- `HOOKS-101.md`: a tutorial on writing Claude Code hooks, using this one as the example. Read it when the user wants to understand or change the hook.
- `example-settings.json`: the hook block
- `scripts/check_break.sh`: the hook
- `scripts/state.sh`, `next.sh`, `snooze.sh`, `reset.sh`: the commands above
