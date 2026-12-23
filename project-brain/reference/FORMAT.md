# Brain formats

The Markdown files are the single source of truth. Four kinds of file hold lists of tracked items (questions, dependencies, assessment findings and, if there is one, the roadmap), and each item has a fixed shape so that people, Claude, `scripts/check.py` and the companion app all read it the same way. Everything else is ordinary Markdown with a small front-matter block.

## Items: the general rules

```
### <ID> · <short title>
- key: value
- key: value

Body in ordinary Markdown.
```

- An item starts with a level-3 heading: `### <ID> · <short title>`. The separator is a middle dot with one space either side.
- Directly under the heading comes the field list, one `- key: value` per line, keys in lower case, in the order shown below. Every field is present unless marked optional. An unknown or empty value is written `—` (em dash), never left blank.
- After one blank line comes the body.
- IDs are never reused or renumbered. A closed item keeps its place and changes `status`. A number that was skipped stays skipped; say so in the file's introduction.
- Level-2 headings (`## ...`) group items and are free text. Text that is not an item is allowed between them.
- Dates are `YYYY-MM-DD`.
- No secret values anywhere: name the variable and where it lives.

## Questions (`questions.md`)

```
### Q5 · Which CI plan does the organisation pay for?
- for: Sponsor
- status: ready
- priority: high
- affects: 4, D2
- raised: 2027-03-01
- asked: —
- answer: —

The question in full, as it would be put to the person, with the evidence
that raised it and where the detail lives.
```

- `id`: `Q` and a number, `Q1`, `Q2`, ...
- `for`: who can answer it. One of the names listed under `people` in `brain.json` (people.md says who each is). Two names separated by a comma if both must answer. `Claude` is allowed: a question Claude can settle by reading or running something.
- `status`: `open` (not yet worded for anyone), `ready` (worded, waiting for the go-ahead to send), `asked` (sent, waiting), `answered`, `dropped`.
- `priority`: `high` (blocks a calendar activity now), `normal`, `low`.
- `affects`: calendar activity numbers, dependency IDs, finding IDs or work-package codes from `mandate.md`. `—` if none.
- `raised`: the date the question was first written down.
- `asked`: the date it was sent. Required once `status` is `asked` or later, unless the question was answered without being asked (then `—`).
- `answer`: one line, starting with the date, once answered or dropped. The body can hold more. Move any decision that follows to `decisions.md`.

## Dependencies (`dependencies.md`)

What must come from the client or a third party for the work to proceed.

```
### D1 · Single sign-on app registration
- team: Client IT / Identity
- needed: Month 1
- blocks: 8, 12
- status: requested
- last-checked: 2027-03-04
- fallback: Build against a test directory; only configuration is missing at the end.

What exactly is needed, what to send them up front so the answer comes back
complete, and dated notes on each slip.
```

- `id`: `D` and a number.
- `team`: who owns it on their side. A team, not a person, unless only a person is known.
- `needed`: when it bites. `Week 2`, `Month 1`, an ISO date, a month name, `At kickoff`. Relative to the start of the engagement unless a date is given.
- `blocks`: calendar activity numbers or work-package codes.
- `status`: `unknown`, `not-requested`, `requested`, `promised`, `received`, `late`, `not-needed`.
- `last-checked`: the date the status was last confirmed with a person.
- `fallback`: what we do if it slips, so work never waits idle. `—` only when there is genuinely none, and then say why in the body.

## Assessment findings (`assessment/*.md`)

The assessment describes where the project stands: symptoms and diagnosis only. No remedies, no recommendations, no "should". Remediation is written later, in separate files, when the user asks for it.

```
### REPO-01 · The CI workflow has never passed on main
- area: Delivery process
- severity: high
- confidence: verified
- evidence: `gh run list --branch main` (88 runs, 0 success); `.github/workflows/ci.yml`
- seen: 2027-03-02
- source: codebase/repo_hygiene_ci.md

**Symptom.** What is observed, with numbers.

**Diagnosis.** Why it is so, as far as the evidence shows. Say what is not known.

**Why it matters.** The consequence for delivery or for the client.
```

- `id`: a prefix of two to six capital letters, a hyphen and a number: `REPO-01`. One prefix per file; the prefix and the file are listed in `assessment/README.md`. Suggested prefixes: `REPO` repository and delivery process, `OPS` release, hosting and operations, `SEC` security, `ARCH` architecture and code, `DATA` data and schema, `TEST` testing, `UI` frontend, `DOC` documentation versus reality.
- `area`: a short free-text sub-area inside the file, used for filtering.
- `severity`: `critical`, `high`, `medium`, `low`. Severity is about risk to delivery and to the client, not about style.
- `confidence`: `verified` (we read the lines or ran the command), `inferred` (concluded from what was read, not confirmed directly), `reported` (stated by a document or a person, not checked).
- `evidence`: paths with line numbers, commands, run ids. Never a secret value.
- `seen`: the date the evidence was read.
- `source`: the review file the finding came from, or `—`.
- Body: the three bold labels `**Symptom.**`, `**Diagnosis.**`, `**Why it matters.**`, each a paragraph, in that order.

## Roadmap (`roadmap.md`, optional)

Milestones and outcomes above the calendar. The calendar stays the only list of activities; an outcome points at the ones that deliver it. A brain without this file is complete.

```
### MS-01 · Pilot open to users
- date: 2027-05-31
- stated-as: End of month 3
- source: project plan, section 5

### RM-02 · The test suite runs on any machine
- kind: foundation
- milestone: MS-01
- status: planned
- delivers: W2
- owner: Lead
- depends: RM-01
- activities: 5, 7
- to-start: permission to work in the clone
- to-finish: Q5

**Done when.** One or two sentences that can be checked.
```

Milestones (`MS-01`, `MS-02`, ...):

- `date`: for sorting. `—` until one is set.
- `stated-as`: what the source really says ("End of month 3"), so an approximate date is not read as a firm one.
- `source`: who set it and where, or the document and section.

Outcomes (`RM-01`, `RM-02`, ...):

- `kind`: optional. `foundation` (the thinnest version that runs end to end; others stand on it) or `build` (can be handed over or slip).
- `milestone`: one `MS` ID.
- `status`: `planned`, `in-progress`, `done`, `parked`. Never write "blocked", "ready" or "waiting": they are computed.
- `delivers`: work-package codes from `mandate.md`.
- `owner`: who answers for it.
- `depends`: outcomes that must be done first.
- `activities`: calendar numbers. Every calendar activity belongs to exactly one outcome.
- `to-start`: without it work cannot begin, so the outcome is blocked while it is open.
- `to-finish`: work can begin, usually on a fallback, but not end.
- `to-start` and `to-finish` take `Q` and `D` IDs, whose status is read from their own files, or short text, which counts as open until it is taken off the line.

An outcome that is `planned` is **blocked** while something in `to-start` is open, **waiting** while an outcome it depends on is not done, and **ready** otherwise. `scripts/check.py` reports every place where the roadmap contradicts the calendar, the questions or the dependencies. `RM` and `MS` are reserved: do not use them as finding prefixes.

## Other files

- **Front matter.** Every node other than the index and the item files' items starts with a small block:

  ```
  ---
  updated: 2027-03-04
  sources: where the content came from
  status: draft | v1 | ... (optional)
  ---
  ```

- **`decisions.md`.** Append-only, one line per decision, newest at the bottom: `- YYYY-MM-DD. Text, with the reason. By whom.` A later decision that changes an earlier one is a new line; mark the old one with a trailing `**Amended YYYY-MM-DD.**`.
- **`calendar.md`.** `## Stage N. Name` headings with numbered activities (`1.`, `2.`, ... numbered across the whole file, never restarted). An activity that depends on something ends with `Waits for: ...`, listing activity numbers, `Q` and `D` IDs, finding IDs, or short text. An activity that is finished says `Done` (`*Done 2027-03-04.*`); one in progress says `under way`. Activities and order, not hours.
- **Daily log (`log/YYYY-MM-DD.md`).** One file per worked day. `## Prompt N (<who>, verbatim)` sections quoted with `>`, then `## Done`, `## Decided today`, `## Open at end of day`. The folder name is set by `log_dir` in `brain.json`; `bitacora/` is accepted as an alias.
- **`brain.json`.** The brain's settings, read by the scripts and the app: `title`, `subtitle`, `owner` (how the user is named in the log), `client`, `dependencies_file`, `dependencies_label`, `log_dir`, `log_label`, `people` (the names allowed in a question's `for`).
- **`00_INDEX.md`.** One line per node: `- [path](path): what is in it.` Update the line when a node changes.
