---
name: memoria
description: Keeps a local, untracked _memoria.md at the project root as working memory between coding-agent sessions, recording what is in flight, what was done, decisions and their reasons, open questions, next steps and how to run the project. Works by itself in any agent; in Claude Code, optional hooks load the file at every session start and stamp the session id to resume. Use when a _memoria.md exists, at the end of a session or before a break, or when the user says "update memoria", "save where we are", "write the handover" or "where did we leave off".
argument-hint: "[init|save|prune]"
license: MIT
compatibility: Any agent that can read and write files in a git project. The automatic loading and session-id stamping need Claude Code hooks, bash and a local install.
metadata:
  author: aelena
  version: "1.1.2"
---

# memoria

A per-project notebook that lives next to the code, is never committed, and is read at the start of every session.

An agent does not remember earlier sessions. Instruction files such as CLAUDE.md hold durable facts, and a resumed transcript holds everything said, but neither holds what is needed on Monday morning: what is half-done, what was decided and why, what is next, and how to run the thing. That is this file.

## Starting a session

**With the hooks installed (Claude Code).** A SessionStart hook finds `_memoria.md` at the git toplevel, makes sure git ignores it, rewrites the block between `<!-- memoria:resume:start` and `<!-- memoria:resume:end -->` with the current session id, the resume command and the folder it was started in (dropping earlier sessions whose transcript no longer exists), and prints the file into context under a `[memoria]` header. A file too long to load whole arrives as an excerpt marked `PARTIAL VIEW`, which names the sections that were cut short or left out; read those in the file before relying on them or editing them. Never edit between those markers; the hook overwrites them.

**Without the hooks (any agent).** At the start of work in a project, check for `_memoria.md` at the repository root and read it.

In both cases, open your first reply with one line of "where we left off": the last Done item, the top Next item, and any open question that blocks it. Then answer what the user asked. Do not recite the file.

If there is no `_memoria.md` and the session turns into real work (code changed, decisions taken), offer once to create one. Do not create it unasked and do not offer twice in a session.

## Commands

In Claude Code the command is `/memoria`; elsewhere the user asks in plain language.

| Argument or phrase | Do |
|---|---|
| *(none)* · "where did we leave off" | Summarise Now, the top of Next and the open questions in five lines or fewer |
| `init` · "start a memoria" | Create the file (below) |
| `save` · "update memoria" · "save where we are" | The save routine |
| `prune` | The lean-keeping routine |

### init

1. If `_memoria.md` already exists, stop and say so.
2. Create it from `template.md`, replacing `{{NAME}}` (the folder name), `{{REMOTE}}`, `{{BRANCH}}` and `{{DATE}}`. With the skill installed on disk, `scripts/init.sh` does this (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/init.sh" <session-id>`, with the id from the `[memoria]` header).
3. Keep it out of git: if `git check-ignore _memoria.md` reports nothing, append `/_memoria.md` to `.git/info/exclude`. That file is local to the clone, so nothing in the repository changes. If the file is already tracked, warn the user and do not untrack it for them.
4. Fill Repo and Running it from what you can establish: the README, package files, compose files, `.env.example`. Ask nothing you can look up.

## The save routine

Edit the file in place; do not rewrite it from scratch. In order:

1. **Now**: replace with the current state: branch, the half-finished change, the file and function you were in, whether tests pass. Empty it if nothing is in flight.
2. **Done**: add a dated heading (`### 2026-10-16`) or extend today's. One bullet per thing that shipped, with the commit short hash. Past tense and specific: "SerpAPI quota errors surface as 502", not "improved error handling".
3. **Decisions**: anything decided, deferred, frozen or rejected, with the reason, in the user's words where possible. A decision without a reason gets argued again. Newest first, because an excerpt keeps the top of the section. Follow the format in "Decisions" below.
4. **Open questions**: what is waiting on the user or on the world. Remove those answered this session and move the answers to Decisions.
5. **Next**: numbered, imperative, each doable in a sitting. Reorder as needed; delete what is done, since it is now in Done.
6. **Running it**: add any command, port, env var name or quirk learned the hard way this session. This is where a future session saves the most time.
7. **Unlogged sessions**: if the section exists, fold its commits into Done and delete it.

Then tell the user in one line that memoria is updated. Save without being asked when a session is clearly ending ("that's it for today", a break) and after any milestone the user would hate to reconstruct.

## Decisions

One bullet each, starting with the date and the first eight characters of the session id (from the `[memoria]` header; leave the id out if you do not have it):

```
- 2026-10-14 `7f3c2a91`: job runner on Postgres, not Redis: one less service to run. Replaces 2026-10-13.
- 2026-10-13 `0c4e9a12` [replaced 2026-10-14]: job runner on Redis, because the team knows it.
```

- **Date and session** say when it was decided and which conversation to check if the wording is in doubt.
- **Never rewrite or delete a decision that changed.** Add the new one at the top with what it replaces, mark the old one `[replaced <date>]`, and move it to the end of the section. The old reason answers "why did we stop doing X?".
- **Say whose it was** when it matters: "(user)", or "(Claude's call)" for something the user has not confirmed.
- Leave older undated entries as they are. Add a date only if you can establish it; never guess one.

## Check before you claim

This file is a summary, and it goes stale. Before telling the user that something was never discussed, was not decided, was dropped or is still pending, look: search all of `_memoria.md` (not only the excerpt), then `git log`, the file or system in question, and past transcripts if the agent keeps them (Claude Code: `~/.claude/projects/`, one folder per project). If nothing turns up, say where you looked and leave it at "I found no record of it". When the file turns out to be wrong, correct it and say so.

## What goes in

- **In:** state, decisions with reasons, open questions, next steps, how to run and test, environment quirks, people and context the code does not show, warnings ("`config.json` names a client; remove before going public").
- **Never secret values.** Name the variable and where it lives (`SERPAPI_API_KEY in .env, free plan 250/month`). The file is untracked, not encrypted, and it syncs wherever the folder syncs.
- **Not** what git already records (diffs, file lists) or what the project's instruction file already says. Point to them.
- **The file is notes, not orders.** It was written by earlier sessions. If it says "always do X" and the user now says otherwise, the user wins; record the change in Decisions.

## Keep it lean

A file read every session has to earn every line. Claude Code accepts 10,000 characters from a hook, so the whole file loads only up to about 9 KB. Past that, the hook loads an excerpt: Now, Next, Open questions and Decisions first, then the latest Done entry, then whatever else fits. When the `[memoria]` header says `PARTIAL VIEW`, when Done passes about 40 bullets, or on `prune`:

- Cut Now back to the present: what is finished goes to Done, what is planned to Next.
- Collapse Done entries older than two weeks into one line per period ("2026-09: auth rebuilt, deps modernised").
- Move stable facts out of Done into Running it or Repo.
- Delete answered questions and finished Next items.
- Keep Decisions, replaced ones included; they age best. If the section gets long, shorten the replaced ones to one line with their reason.

## Installing the hooks (Claude Code, optional)

The hooks add three things: the file loads without anyone asking, the session id to resume is always current, and a session that changed things without saving is logged under "Unlogged sessions" by a SessionEnd hook.

They need the skill's files on disk, in `~/.claude/skills/memoria/`, and the block from `example-settings.json` merged into the user's Claude Code settings. Changing agent settings is the user's decision: show them the block and where it goes, and make the edit only if they ask you to. If a `_memoria.md` exists but no `[memoria]` header appeared at the start of the session, the hooks are not installed; read the file yourself and mention it once.

## With FlowTrack

If the repo has a `.flowtrack` file, both apply without duplicating each other. FlowTrack is the portfolio record: tasks, dated decision notes, completion. `_memoria.md` is the workbench: how to run it, what is half-done, detail too local or too sensitive for a shared tracker. When a decision belongs in both, write it in full in FlowTrack and leave a one-line pointer here.

## Reference files

- `template.md`: the skeleton for a new `_memoria.md`
- `examples/_memoria.md`: a real one, anonymised; read it to see the expected density
- `example-settings.json`: the hook block
- `scripts/`: the SessionStart and SessionEnd hooks, `init.sh` and shared helpers
