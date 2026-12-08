# break-time

An ambient [Claude Code](https://code.claude.com/docs/en/skills) skill that nudges you to take a break when you've been coding too long.

**You don't invoke it to get reminders**: once installed, it runs automatically on every prompt via a `UserPromptSubmit` hook. `/break-time` is there to check, snooze or reset the timer. Claude itself can't track wall-clock time across responses, but a shell hook can. When a threshold is crossed, Claude gets a one-line nudge injected into its context and mentions it naturally in its response.

## Install

It needs Claude Code, a local install and bash (Git Bash on Windows).

1. From a clone of [claude-skills](https://github.com/aelena/claude-skills), install the skill:
   ```bash
   ./install.sh break-time              # macOS / Linux
   ```
   ```powershell
   .\install.ps1 -Skills break-time     # Windows
   ```
   Or copy this folder to `~/.claude/skills/break-time/`.

2. Wire up the hook in `~/.claude/settings.json`. Merge this into the existing file (don't overwrite):
   ```json
   {
     "hooks": {
       "UserPromptSubmit": [
         {
           "matcher": "*",
           "hooks": [
             {
               "type": "command",
               "command": "bash ~/.claude/skills/break-time/scripts/check_break.sh"
             }
           ]
         }
       ]
     }
   }
   ```

3. Restart Claude Code so the harness picks up the new hook.

4. Done. Defaults: nudges at 45, 90, 120 minutes of active work. Idle for 10+ minutes resets the session.

## Additional Configuration

In optional file `~/.claude/break-time.conf`:

Tailor your settings

```bash
THRESHOLDS="30 60 90"   # minutes — when to nudge
IDLE_GAP=15             # minutes of idle = new session
STYLE=poetic            # friendly | aggressive | poetic
```

## Commands

| Command | Effect |
|---|---|
| `/break-time` | Show the current state: time worked, next threshold, snooze status |
| `/break-time next` | Show when the next nudge fires |
| `/break-time snooze 60` | Snooze for 60 minutes |
| `/break-time reset` | Reset the session timer |
| `/break-time configure` | Help editing `~/.claude/break-time.conf` |

Plain language works as well: "snooze break-time", "when's my next break?", "I'm taking a break now". The scripts behind these are in `scripts/` and can be run directly, e.g. `bash ~/.claude/skills/break-time/scripts/state.sh`.

## How it works

Read `HOOKS-101.md` for the full beginner-friendly explanation of Claude Code hooks. It's an useful tutorial even if you never install this skill. If the nudge isn't appearing, check `tail ~/.claude/break-time.log` for diagnostics.

## Files

- `SKILL.md` — skill definition Claude loads
- `HOOKS-101.md` — **on writing Claude Code hooks**
- `example-settings.json` — copy-paste hook config
- `scripts/check_break.sh` — the hook itself
- `scripts/snooze.sh` — snooze for N minutes
- `scripts/reset.sh` — reset session timer
- `scripts/state.sh` — print human-readable state
- `scripts/next.sh` — print just the next scheduled nudge

## Part of claude-skills

One of nine skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). This one has its own page, with examples, at [aelena.com/claude-skills/skills/break-time](https://aelena.com/claude-skills/skills/break-time/) ([en español](https://aelena.com/claude-skills/es/skills/break-time/)); the [website](https://aelena.com/claude-skills/) covers all nine and builds the install command for any subset.
