---
name: project-brain
description: Sets up and maintains a project brain, a version-controlled folder of small linked Markdown nodes that holds the durable context of a multi-week engagement, separate from the product code. Tracks the mandate, people, decisions, questions routed to whoever can answer them, external dependencies with fallbacks, an assessment of the inherited codebase (symptoms and diagnosis, no remedies), a calendar of activities and dependencies, an optional roadmap of outcomes, and a daily log of directional prompts. Scripts scaffold, validate and summarise it; an optional local app browses it. Use when the user says "set up a project brain", "start the log" or "start the bitácora", "what do we need from the client", "draft the questions for X", "where are we on the project", or when the folder holds brain/00_INDEX.md.
argument-hint: "[init|day|ask <person>|status|assess <area>|check|app]"
license: MIT
compatibility: Any agent that can read and write files. The scripts and the companion app need Python 3.9 or later (standard library only) and git. Paths in the commands assume the skill is installed on disk, as in Claude Code.
metadata:
  author: aelena
  version: "1.1.0"
---

# project-brain

A persistent, structured context for an engagement that runs over weeks: one person, often a technical lead taking over an existing codebase for a client, working with Claude across many sessions. The brain is a `brain/` folder of small Markdown nodes, one topic each, in a working folder that is its own private git repository, separate from the product repository.

Claude does not remember earlier sessions, and one long file does not scale: by week three it costs a whole context to read. The brain splits what is known into nodes with an index, gives every tracked item a fixed shape so tools can count and check it, and keeps each day's log in its own file.

## Where it fits

- **Taking over a codebase** for a client or another team: the full brain, assessment included. This is what it was built for.
- **A new build, research or an internal project** with nothing inherited: the same brain without `assessment/` and `codebase/` (`init --no-assessment`). "Client" then means whoever the inputs come from: a platform team, a vendor, a sponsor.
- **Work of a few days, or with nobody to wait for**: too much. A handover note (the memoria skill) is enough; say so instead of scaffolding.

## Recognising a brain

A brain is present when the working folder holds `brain/00_INDEX.md` (or the current folder is `brain/`). Its settings are in `brain/brain.json`, its item formats in `brain/FORMAT.md`, its standing rules in the root `CLAUDE.md` between `<!-- project-brain:start -->` and `<!-- project-brain:end -->`.

## Starting a session

1. Read the rules block in `CLAUDE.md` (it usually loads by itself) and `brain/00_INDEX.md`.
2. Read today's log file if it exists, otherwise the latest one: its "Open at end of day" is where to start.
3. If the rules say so, `git fetch` the product repository and fast-forward if the remote is ahead. Never anything else there without permission.
4. Then read only the nodes the task needs. Do not read the whole brain, the codebase reviews or the sources folder "to get context".

Open the first reply with one line: the latest log day, the top open item, and anything blocking it. Then answer what the user asked.

## Commands

In Claude Code the command is `/project-brain <command>`; elsewhere the user asks in plain language. Scripts live in this skill's `scripts/` folder (`${CLAUDE_SKILL_DIR}/scripts/` in Claude Code). Each takes the working folder or the brain folder as an optional first argument and has `--help`.

| Command | Phrases | Do |
|---|---|---|
| `init` | "set up a project brain" | Ask once, briefly, then scaffold (below) |
| `day` | "start the log", "start the bitácora", "new day" | Create today's log file; record the user's directional prompt verbatim |
| `ask <person>` | "draft the questions for X", "what do we need from the client" | Draft the batch as a message; change nothing until the user says it was sent |
| `status` | "where are we on the project" | `scripts/status.py`, then at most three lines of your own |
| `assess <area>` | "assess the testing", "review the repo hygiene" | Read-only review, written as findings in the fixed format |
| `roadmap` | "draft a roadmap", "what will be ready by the review" | Outcomes above the calendar, in `roadmap.md` (optional) |
| `check` | "check the brain" | `scripts/check.py`; report, do not fix unasked |
| `app` | "open the brain app" | Install or start the companion app |

### init

1. If `brain/00_INDEX.md` already exists, say so and stop; offer `check` instead.
2. Ask in one message, and accept "skip" for any of them: the project name; how the user wants to be named in the brain (a name or a role such as "Lead"); their role and mandate in a sentence; who external dependencies come from (the client's name); the product repository's path or URL; whether there is existing code to assess; the people who will answer questions; whether to install the companion app. Look up whatever the folder already shows instead of asking.
3. Run `python scripts/init.py <working-folder> --project ... --owner ... --role ... --client ... --product-repo ... --people "A,B,C" [--no-assessment] [--with-roadmap] [--with-app]`. Pass `--no-assessment` when there is no inherited code to assess; running init again without it adds the two folders later. It creates the tree from `templates/`, writes `brain/brain.json`, appends the rules block to an existing `CLAUDE.md` inside the markers (never overwrites), writes the allow-list `.gitignore` and `README.md` if absent, and runs `git init`. It never commits or pushes. Show the user its notes (an existing `.gitignore`, a synced folder).
4. The script refuses, writing nothing, a folder that is inside another git repository or that already tracks other files: that is the product repository, and the allow-list `.gitignore` would hide every new file in it. Tell the user and suggest a sibling folder; pass `--in-existing-repo` only if they insist. Likewise, if the product repository is cloned inside the working folder, stop and say so: the brain repository should not contain the product.
5. Then follow the first-day sequence in `reference/playbook.md`, one step at a time, with the user.

### day

Run `python scripts/new_day.py <folder>`; it creates `<log_dir>/YYYY-MM-DD.md` once and never rewrites it. When the user gives a directional prompt (long, or changing scope, priorities or rules), append it verbatim, typos included, with `--prompt-file -` (standard input) or `--prompt "..."`; the script numbers it and places it before `## Done`. Short operational requests are not logged. Fill Done, Decided today and Open at end of day as the session goes, and certainly before it ends. The log folder is `log/` by default; `bitacora/` is used if `brain.json` says so or if it is the folder that exists.

### ask <person>

1. Take the questions in `questions.md` whose `for` includes the person and whose status is `ready`, then `open` ones that are worded well enough, high priority first.
2. Draft one message: a line of context, then numbered questions, each with its ID in brackets and one or two sentences of evidence. For a client, group dependency requests (`dependencies.md`, status `not-requested` or `unknown`) with the questions that concern them, and say what to send up front so the answer comes back complete.
3. Show it to the user. Change no status. Only when the user confirms the message was sent: set `status: asked` and `asked:` to the date on each item sent, mark requested dependencies `requested` with `last-checked`, and note it in today's log. When answers come back, fill `answer:`, set `answered`, and move any decision to `decisions.md`.

### status

Run `python scripts/status.py <folder>` and show its output. Add no more than three lines: what blocks the current calendar stage, and what to do next. Do not reread the nodes to restate what the script printed.

### assess <area>

1. If the brain was set up without an assessment, run init again without `--no-assessment` first (it only adds what is missing), and add the two sections to `00_INDEX.md`. The area becomes one file in `assessment/`, `NN_<area>.md`, with one ID prefix (see `reference/FORMAT.md`). Extend the file if it exists; IDs continue from the highest one.
2. Work from read-only evidence: an existing review in `codebase/`, or a new one. For a new or broad review, use parallel read-only agents, one file each in `codebase/`, with the briefs in `reference/review-prompts.md`. Record the commit read.
3. Write each finding with `**Symptom.**`, `**Diagnosis.**`, `**Why it matters.**`, a severity, a confidence (`verified`, `inferred`, `reported`) and evidence with paths and lines or commands. No remedies and no "should": remediation is a separate file, written only when the user asks.
4. Update the counts table in `assessment/README.md` and the index line, then run `check`.

### roadmap

`brain/roadmap.md` is optional: milestones and outcomes above the calendar. Without it nothing else changes, so do not create it unasked; offer it when the calendar has outgrown a quick read (about fifteen activities, several milestones).

1. If it is missing, run init again with `--with-roadmap` (it only adds what is missing), and add its line to `00_INDEX.md`. If the brain was set up with `--no-assessment`, pass that too.
2. Draft it with the user from the calendar, the mandate and the dependency register, following "The roadmap" in `reference/playbook.md`. Milestone dates need a source; do not invent one.
3. Write only `planned`, `in-progress`, `done` or `parked`. Ready, blocked and waiting are computed.
4. After any change to it, the calendar, a question or a dependency, run `check`, which reports where they disagree. `python app/roadmap.py --brain <folder>/brain` in this skill's folder prints it.

### check

Run `python scripts/check.py <folder>`. Exit code 1 means errors: missing fields, values outside their lists, impossible dates, duplicate IDs, references to items or activities that do not exist, headings that look like items but are not, broken links. With a `roadmap.md`, also contradictions between it and the calendar. Report them; fix them only if the user asks or you introduced them this session. Warnings (remedy language in a finding, a node missing from the index) are worth a sentence, not a detour. Run it before every commit of the brain.

### app

The companion app is a read-only local web view of the brain: questions by person with "copy as message", dependencies, findings with a printable report, the calendar with each "waits for" resolved, the roadmap if there is one, decisions, the daily log, a library and search. If `app/` is missing from the working folder, offer `init --with-app` (it copies only missing files). Start it with `python app/server.py --open` (default port 8765, `--port` to change, `--brain` to point elsewhere). It binds to 127.0.0.1 and never writes. Title and labels come from `brain/brain.json`. Details in `app/README.md`.

## The rules

1. **Markdown is the single source of truth.** The scripts and the app only read it. Tracked items keep the fixed shape in `FORMAT.md` (`### ID · title`, then `- key: value` fields, then the body). IDs are never reused or renumbered; a closed item keeps its place and changes status.
2. **Every fact carries its source, its date and its confidence**: `verified` (read or run by us), `inferred`, or `reported` (claimed by a document or a person). A handover note saying "all tests pass" is `reported` until someone runs them.
3. **Questions are routed** to who can answer them, with status (`open`, `ready`, `asked`, `answered`, `dropped`) and priority. Nothing is sent to anyone without the user's go-ahead.
4. **External dependencies have a fallback.** Each records the owning team, when it is needed, what it blocks, its status and what we do if it slips, so the work never waits idle.
5. **Assessment before remediation.** Findings describe symptoms and diagnosis; remedies come later, separately, when the user asks. Write findings so the previous owner could read them without being blamed.
6. **The calendar holds activities, order and dependencies, not hours.**
7. **One log file per worked day**, with the directional prompts verbatim. It keeps each session's context small without losing the history.
8. **Context economy.** Read the index first and only the nodes the task needs. Extract large source documents to text once, into `sources/`, and read the extract.
9. **The brain repository is separate from the product repository.** The product repository is read-only until the user says otherwise. Reviews of it are delegated to parallel read-only agents that each write one file.
10. **Commit the brain at the end of each session**, after `check`. Push only to the remote the user gave, which is private by default: the assessment may name security weaknesses with file and line.
11. **No secret values** anywhere in the brain. Name the variable and where it lives.

When a node changes, update its `updated:` front-matter date and its line in `00_INDEX.md`. A new decision is a dated line in `decisions.md` with its reason; a new unknown is a question with someone to answer it.

## With memoria

The [memoria](../memoria/) skill keeps an untracked `_memoria.md` handover note at the working folder's root: what is in flight, the next step, how to resume. The brain is the durable knowledge base that note points into. Keep them apart: `_memoria.md` holds Now and Next and one-line pointers (`see brain/questions.md Q4`); facts, decisions and questions live only in the brain. At the end of a session, update the brain first, then memoria. The allow-list `.gitignore` keeps `_memoria.md` out of the brain repository.

## Synced folders

A working folder inside OneDrive, Dropbox or similar can turn files under `.git` into online-only placeholders, and git then fails to write (commits that half-complete, HEAD that will not move). On Windows with OneDrive, check with `attrib .git\HEAD` and pin the repository: `attrib +P -U .git /S /D`. Details in `reference/playbook.md`.

## Reference files

- `reference/FORMAT.md`: the item formats; copied into every brain as `brain/FORMAT.md`
- `reference/playbook.md`: running a multi-week engagement with the brain: the first-day sequence, question batches, working with a less experienced collaborator, writing findings neutrally, the roadmap, synced folders
- `reference/review-prompts.md`: briefs for the parallel read-only codebase reviews
- `templates/`: the brain skeleton, the day file, and the root `CLAUDE.md` block, `README.md` and `.gitignore`
- `examples/brain/`: a small, complete, fictional brain that passes `check`; read it to see the expected density
- `scripts/`: `init.py`, `new_day.py`, `status.py`, `check.py` (and `init.sh`, a thin wrapper)
- `app/`: the companion app, with its own README and tests
