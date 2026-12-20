## Why it exists

Taking over a codebase for a client produces a lot of knowledge in the first two weeks: what you are responsible for, who knows what, what was decided and why, what you are waiting for, what the code really does as opposed to what the handover says. Claude remembers none of it between sessions, and a single notes file stops working around week three, when reading it costs a whole context.

A project brain is a folder of small Markdown nodes with an index. Claude reads the index, then only the nodes the task needs.

| Usual fix | What goes wrong | With a brain |
|---|---|---|
| One long notes file | By week three it costs a whole context to read | An index and one node per topic |
| Notes inside the product repository | Client documents and assessments end up in the product's history | A separate private repository with an allow-list `.gitignore` |
| Questions scattered through chat | Nobody knows what was asked, of whom, or what came back | Each question routed to a person, with status and priority |
| "We're waiting on the client" | Work stops until it arrives | A dependency register where every item has a fallback |
| A code review full of fixes | The argument about fixes starts before the problem is agreed | Assessment first: symptoms and diagnosis, no remedies |
| A plan in hours | Wrong by Wednesday | Activities, their order and what each waits for |

## Where it fits

It was built for taking over an existing codebase, and that is where all of it applies. For a new build, a research project or internal work, `init --no-assessment` leaves out the assessment and the code reviews, and "client" means whoever your inputs come from: a platform team, a vendor, a sponsor.

For work of a few days, or with nobody to wait for, it is too much. [`memoria`](../memoria/) alone is enough, and the skill says so instead of scaffolding.

## What is in a brain

```
<working folder>/        its own private git repository
  CLAUDE.md              standing rules, between project-brain markers
  .gitignore             allow-list: brain/, app/, CLAUDE.md, README.md
  brain/
    00_INDEX.md          one line per node; read first
    mandate.md           what you own, work packages, out of scope
    people.md            roles, teams, who owes what
    decisions.md         dated, append-only, with reasons
    questions.md         Q items: for, status, priority, affects, answer
    dependencies.md      D items: team, needed, blocks, status, fallback
    calendar.md          stages, numbered activities, "Waits for: ..."
    assessment/          findings by area: severity, confidence, evidence
    codebase/            read-only reviews, as written
    log/                 one file per worked day
    sources/             text extracts of the plan documents
```

The working folder usually also holds client documents, which is why the `.gitignore` is an allow-list: nothing is tracked unless it is named.

## Items have a fixed shape

Questions, dependencies and findings are written the same way every time, so a person, Claude, a script and the app all read them alike.

```
### Q5 · Which CI plan does the organisation pay for?
- for: Sponsor
- status: ready
- priority: high
- affects: 4, D2
- raised: 2027-03-01
- asked: —
- answer: —

The question in full, as it would be put to the person, with
the evidence that raised it.
```

IDs are never reused or renumbered. A closed item stays where it is and changes status. Every fact says where it came from, when, and whether it was `verified` (read or run), `inferred`, or only `reported` by a document or a person. A handover note saying "all tests pass" is `reported` until someone runs them.

## Commands

| Say | What happens |
|---|---|
| `/project-brain init` | Asks once for the project, your role, the client, the product repository and the people; scaffolds the brain and runs `git init` |
| `/project-brain day` | Creates today's log file and records your directional prompt verbatim |
| `/project-brain ask <person>` | Drafts one message with that person's open questions, for you to send |
| `/project-brain status` | Questions by person, dependencies at risk, findings by severity, the current calendar stage and the latest log day |
| `/project-brain assess <area>` | A read-only review written as findings: symptom, diagnosis, why it matters |
| `/project-brain check` | Validates every item against the format and reports; it does not fix |
| `/project-brain app` | Installs or starts the companion app |

The scripts behind them (`init.py`, `new_day.py`, `status.py`, `check.py`) need Python 3.9 or later and nothing else, and run without Claude.

## Assessment before remediation

A finding describes what is observed and why, with evidence, and stops there.

```
### REPO-01 · The CI workflow has never passed on main
- severity: high
- confidence: verified
- evidence: `gh run list --branch main` (88 runs, 0 success)

**Symptom.** What is observed, with numbers.
**Diagnosis.** Why it is so, as far as the evidence shows.
**Why it matters.** The consequence for delivery or the client.
```

A finding with a fix attached starts an argument about the fix before anyone has agreed on the problem. Remedies are written later, in separate files, when you ask. Findings are worded so that the previous owner could read them without being blamed, and the assessment also names what is in good shape.

## The companion app

`python app/server.py --open` serves a read-only view of the brain on 127.0.0.1: a Today page, the calendar with each "waits for" resolved, questions grouped by person with "copy as message", dependencies, findings with filters and a printable report, decisions, the daily log and full-text search. Python standard library on the server, plain HTML and JavaScript in the browser, no build step and no network. The Markdown stays the single source of truth; the app never writes.

## With memoria

[`memoria`](../memoria/) is the handover note: what is in flight, what is next, how to resume. The brain is the knowledge base that note points into. Facts, decisions and questions live only in the brain; `_memoria.md` holds one-line pointers such as "see brain/questions.md Q4".

## What it will not do

- **Send anything to anyone.** It drafts the message; you send it. A question becomes `asked` only after you say it went out.
- **Touch the product repository.** It is read-only until you say otherwise, and reviews of it run as read-only agents that each write one file in the brain.
- **Scaffold inside a product repository.** `init` refuses a folder that already tracks other files, because the allow-list `.gitignore` would hide every new file there.
- **Commit or push on its own**, or write a secret value into the brain. It names the variable and where it lives.
- **Fix what `check` reports** unless you ask.
