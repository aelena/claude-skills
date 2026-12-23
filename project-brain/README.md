# project-brain

A [Claude Code](https://code.claude.com/docs/en/skills) skill for engagements that last weeks: a version-controlled folder of small, linked Markdown nodes that holds everything Claude and you need to know about the work, kept apart from the product code, plus scripts that scaffold, validate and summarise it and an optional local app to browse it.

## Why

Taking over a codebase for a client produces a lot of knowledge fast: what you are responsible for, who knows what, what was decided and why, what you are waiting for from the client, what the code really does versus what the handover says, and what happens in which order. Claude forgets all of it between sessions. The usual fixes fail in predictable ways:

| Usual fix | What goes wrong | With the skill |
|---|---|---|
| One long notes file | By week three it costs a whole context to read | An index and one node per topic; read only what the task needs |
| Notes inside the product repository | Client documents and assessments end up in the product's history | A separate private repository with an allow-list `.gitignore` |
| Questions scattered through chat | Nobody knows what was asked, of whom, or what came back | Each question routed to a person, with status and priority; batches drafted for you to send |
| "We're waiting on the client" | Work stops until it arrives | A dependency register where every item has a fallback |
| A code review full of fixes | The argument about fixes starts before the problem is agreed | Assessment first, symptoms and diagnosis only; remedies later, when you ask |
| A plan in hours | Wrong by Wednesday | Activities, order and what each waits for |
| "What will be ready by the review, and what is holding it?" | A slide, out of date by the next answer | An optional roadmap of outcomes; what is ready, blocked or waiting is computed from the other files |
| Chat history | Gone, or buried in a session picker | One log file per worked day with the directional prompts verbatim |

Every tracked item has a fixed shape (`### ID · title`, then `- key: value` fields, then a body), so a script can check it and the app can count it, and every fact says where it came from, when, and whether it was verified, inferred or only reported.

## Install

1. Install the skill (from the repo root): `./install.sh project-brain` or `.\install.ps1 -Skills project-brain`.
2. Restart Claude Code.

Needs Python 3.9 or later (standard library only) and git. No network, no packages.

## Use

Open Claude Code in the working folder for the engagement (not the product repository; `init` refuses a folder that already tracks other files) and say "set up a project brain" or `/project-brain init`. Claude asks once for the project name, your role, the client, the product repository and the people who will answer questions, then scaffolds the brain and runs `git init`. It never commits or pushes on its own.

It was built for taking over a codebase, but nothing else in it depends on that. For a new build, a research project or internal work, `init --no-assessment` leaves out `assessment/` and `codebase/`, and "client" is whoever your inputs come from. For work of a few days it is too much: use [`memoria`](../memoria/) alone.

| Say | Effect |
|---|---|
| `/project-brain init`, "set up a project brain" | Scaffold `brain/`, the rules block in `CLAUDE.md`, `README.md`, the allow-list `.gitignore`, `git init` |
| `/project-brain day`, "start the log", "start the bitácora" | Create today's log file and record your directional prompt verbatim |
| `/project-brain ask <person>`, "draft the questions for the sponsor" | A message with that person's open questions, for you to send; statuses change only when you confirm |
| `/project-brain status`, "where are we on the project" | Questions by person and status, dependencies at risk, findings by severity, current calendar stage, latest log day, in 15 lines |
| `/project-brain assess <area>`, "assess the testing" | Read-only review written as findings: symptom, diagnosis, why it matters |
| `/project-brain roadmap`, "draft a roadmap" | Milestones and outcomes above the calendar, in an optional `roadmap.md` |
| `/project-brain check` | Validate every item file against the format, and the roadmap against the calendar; report, don't fix |
| `/project-brain app` | Install or start the companion app |

The scripts also run on their own:

```bash
python scripts/init.py ~/work/acme --project "Acme fleet-telemetry" --owner Lead --client Acme --with-app
python scripts/init.py ~/work/billing --project "Billing rewrite" --client "Platform team" --no-assessment
python scripts/init.py ~/work/acme --project "Acme fleet-telemetry" --with-roadmap   # later, adds roadmap.md only
python scripts/new_day.py ~/work/acme --prompt "Today we focus on the CI history."
python scripts/status.py ~/work/acme
python scripts/check.py ~/work/acme        # exit 1 on errors; --strict fails on warnings too
```

## Layout of a brain

```
<working folder>/              its own private git repository
  CLAUDE.md                    standing rules, between project-brain markers
  README.md
  .gitignore                   allow-list: brain/, app/, CLAUDE.md, README.md
  app/                         companion app (optional)
  brain/
    00_INDEX.md                one line per node; read first
    FORMAT.md                  the fixed item formats
    brain.json                 title, labels, log folder, people
    mandate.md                 what you own, work packages, out of scope
    people.md                  roles, teams, who owes what
    decisions.md               dated, append-only, with reasons
    questions.md               Q items: for, status, priority, affects, raised, asked, answer
    dependencies.md            D items: team, needed, blocks, status, last-checked, fallback
    calendar.md                stages, numbered activities, "Waits for: ..."
    roadmap.md                 optional: milestones (MS) and outcomes (RM) above the calendar
    assessment/                findings by area: severity, confidence, evidence, seen, source
    codebase/                  read-only reviews, as written
    collaborators/             one file per close collaborator
    log/                       YYYY-MM-DD.md, one per worked day ("bitacora/" also works)
    sources/                   text extracts of the plan documents
```

[`examples/brain/`](examples/brain/) is a small, complete, fictional brain that passes `check`.

## The companion app

`python app/server.py --open` serves a read-only view of the brain at http://127.0.0.1:8765/: a Today page, the calendar with each dependency resolved and coloured, the roadmap (if the brain has one) as a list, a board and a dependency map, questions grouped by person with "copy as message", dependencies, findings with filters and a printable report, decisions, the daily log, a library of every file and full-text search. Python standard library on the server, plain HTML and JavaScript in the browser, no build. See [`app/README.md`](app/README.md).

## With memoria

[`memoria`](../memoria/) keeps an untracked `_memoria.md` handover note: what is in flight, what is next, how to resume. project-brain is the durable knowledge base that note points into. Use both: memoria for Monday morning, the brain for everything that must still be true in week six. Decisions, questions and facts live only in the brain; `_memoria.md` points to them.

## Files

- `SKILL.md`: when Claude engages, the session start, the commands and the rules
- `reference/FORMAT.md`: the item formats (copied into each brain)
- `reference/playbook.md`: the first-day sequence, question batches, neutral findings, the roadmap, guiding a less experienced collaborator, synced folders
- `reference/review-prompts.md`: briefs for four parallel read-only codebase reviews
- `templates/`: the brain skeleton, the day file, the root `CLAUDE.md` block, `README.md` and `.gitignore`
- `examples/brain/`: worked example
- `scripts/`: `init.py` (and `init.sh`), `new_day.py`, `status.py`, `check.py`, shared `brainlib.py`
- `app/`: the companion app and its tests
- `tests/`: tests for the scripts

Tests: `python -m unittest discover -s tests` and `python -m unittest discover -s app/tests`, from this folder.

## Notes

- **Keep the brain repository private.** An assessment names weaknesses with file and line.
- **Synced folders.** In OneDrive and similar, git can fail when files under `.git` become online-only. On Windows, pin the repository with `attrib +P -U .git /S /D`. See the playbook.
- **No secret values** in the brain. Name the variable and where it lives.
- **Credit.** The roadmap takes its idea, not its code, from [dgdev25/roadmap](https://github.com/dgdev25/roadmap) (MIT).

## Part of claude-skills

One of the skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). The [website](https://aelena.com/claude-skills/) covers them all and builds the install command for any subset.
