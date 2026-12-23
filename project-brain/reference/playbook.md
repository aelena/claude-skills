# Playbook: running a multi-week engagement with a project brain

How to use the brain from the first day to the handover. Load this file when setting up a brain, when planning the next stage, or when unsure how something is usually done. The item formats are in `FORMAT.md`; the review briefs in `review-prompts.md`.

## The situation it is built for

One person, the user, takes on a piece of work that lasts weeks: often a technical lead inheriting a codebase someone else built, for a client who owns the infrastructure and the data. There is a plan written by someone else, a handover that is partly right, people who hold knowledge the code does not show, and inputs that must come from the client before work can move. Claude works with the user across dozens of sessions and remembers none of them.

The brain is the shared memory. It works because it is small per node, honest about what is known, and boring in format.

## The working folder

```
<engagement>/                  the working folder; its own private git repository
  CLAUDE.md                    standing rules (the project-brain block between markers)
  README.md                    what this repository is
  .gitignore                   allow-list: brain/, app/, CLAUDE.md, README.md
  _memoria.md                  session handover, if memoria is used (untracked)
  brain/                       the brain
  app/                         the companion app, if installed
  <client documents>           plan, decks, contracts, data: untracked on purpose
```

The product repository is cloned somewhere else, never inside this folder. Two repositories keep two histories apart: the product's history stays clean of notes, and the brain can be shared with a colleague without sharing the product, or the reverse.

The `.gitignore` is an allow-list (`/*` then `!/brain/` and so on) because the working folder usually also holds client documents. A deny-list would track every new file by default; an allow-list tracks nothing by default.

## The first day

Do these in order, with the user, one at a time. Each ends with something written in the brain.

1. **Scaffold.** `init`, with the answers to the one round of questions. Write the first log file with the user's opening prompt verbatim: it is the best statement of intent the project will ever have.
2. **Read the plan documents, once.** Extract each to plain text in `sources/` (name, date, where the original lives). From then on read the extracts. Large HTML and slide decks cost a whole context per read.
3. **Write the mandate.** What the user owns, the work packages with short codes (`W1`..), what is out of scope and who owns it, what was already promised to the client and when. Mark it `status: claimed by documents; not yet checked against code`.
4. **Rescue prior notes.** Earlier audits, notes in an old clone, a previous phase's documents. Copy them into `baseline_YYYY-MM/` with a README saying what they were, and freeze them. Do not edit a baseline; cite it.
5. **People.** Roles first, then names. For the client, teams rather than people: a team is a better owner for a dependency. Write the names that will answer questions into `brain.json` `people`.
6. **Start the parallel read-only reviews.** Check the clone is current (`git fetch`, fast-forward only). Start four agents with the briefs in `review-prompts.md`, each writing one file in `codebase/`. Record the commit they read in `codebase/README.md`.
7. **Assessment.** When the reviews land, consolidate their facts into `assessment/`, one file per area, findings in the fixed shape. Deduplicate across reviews; keep the reviews as written. Write `assessment/README.md`: method and limits, what was not run, the scales, the counts, five lines in brief, and what is in good shape.
8. **Dependency register.** Everything that must come from the client or a third party: identity registration, access to environments, data exports, sign-offs. Each with team, needed-by, what it blocks, and a fallback. Statuses stay `unknown` until a person confirms them.
9. **Calendar.** Stages and numbered activities, each with what it waits for. Foundations before features: if every feature needs the same missing piece (a test harness, a request context, a site key), that piece is the first activity of the build. No hours.
10. **Question batches.** Route every open question to who can answer it, with priority. Draft one batch per person with `ask`. The user sends them.
11. **Commit.** `check`, then commit the brain. Close the log file with Open at end of day.

The first day often takes two or three sessions. That is fine: everything after it is faster.

## Every day after

- Start: index, latest log, the nodes the task needs. One line on where things stand.
- Directional prompts go into the log verbatim. Decisions get a dated line with a reason. Unknowns become questions with an owner.
- When an answer arrives, close the question in place, record the decision, and revisit the calendar activities that waited for it.
- If there is a roadmap, look at it after each of these: an activity that finishes, an answer that arrives or an input that slips may start, finish or hold an outcome. `check` reports where the roadmap and the calendar disagree.
- When a dependency slips, update `status` and `last-checked`, add a dated note to its body, and switch the blocked activities to the fallback.
- End: Open at end of day, `check`, commit. Update memoria if used.

## Questions, batches and the go-ahead

- **Ask the right person.** The plan document's author, the previous developer, the client's operations team and the domain specialist know different things. A question to the wrong person costs a week.
- **Word it so it can be answered in one reply.** Give the evidence that raised it in a sentence, the options if there are any, and what it unblocks.
- **Batch per person.** One message with five questions is answered; five messages are not.
- **Nothing goes out without the user.** Claude drafts; the user edits and sends. Status changes to `asked` only after the user says it was sent, so the brain never claims a question was asked when it was not.
- **Claude's own questions** (`for: Claude`) are the ones settled by reading or running something. Do them rather than ask.
- **Client batches** go to the client's coordinator, not to each team, unless the user says otherwise. Pair each request with what to send up front (redirect addresses, formats, a sample) so it comes back complete.

## Assessment: writing findings neutrally

The previous owner may read the assessment, and they may be the client's favourite engineer or the person who hired the user. The assessment's job is to establish the starting point so that nobody argues about it later. It cannot do that if it reads as blame.

- **Facts, numbers, evidence.** "209 of 212 commits on main since September were pushed directly", not "no discipline around branching".
- **Diagnosis explains, it does not judge.** "With one developer, review had no second person to go to." Most states of a codebase follow from its history: built fast, by one person, to prove an idea. Say so in the README, once.
- **Say what is not known.** "Whether the plan or a spending limit is the cause is not known (Q1)." An honest gap is better than a confident guess.
- **Severity is risk to delivery and to the client.** Not style, not taste.
- **No remedies, no "should".** A finding with a fix attached invites an argument about the fix before the problem is agreed. Remediation is written later, in separate files, finding by finding, when the user asks.
- **Name what is in good shape.** An assessment that only lists faults is read as an attack.
- **Confidential.** Security findings carry file and line. The brain repository stays private, and the assessment is shared only as the user decides.

## Working with a less experienced collaborator

Often someone on the team is expert in the domain (a scientist, an analyst) and writes code without being a software engineer, and the user is asked to guide them. `collaborators/<name>.md` holds what that takes.

- **Separate domain from engineering.** Their domain code is theirs; changes that could affect it are agreed with them first. Guidance is about how the code is built, never about what it computes.
- **Start from strengths.** Record what they already do well, and say it before anything else.
- **A guidance backlog, not a lecture.** Numbered items, each a short concrete session or a one-page guide: short-lived branches, settings from configuration, what belongs in git, a run record for experiments, tests that run anywhere.
- **Give them a safe path to main.** Pull requests, CI that runs their tests, review they can learn from. That does more than any guide.
- **Write contracts at each seam** (file formats, field names, what "as of" means) before either side builds.
- **Ask how they prefer to work**: comments, pairing, written notes. Record the answer.
- **Keep the file factual and kind.** They may read it.

## The calendar

- Activities and order, not hours. Dates are loose; dependencies are what make a plan real.
- Number activities across the whole file and never reuse a number; questions, dependencies and the app refer to them.
- `Waits for:` lists activity numbers, `Q` and `D` IDs, finding IDs, or short text ("the user's go-ahead"). An activity is waiting while any of those is open.
- Revise it after each round of answers. Note the revision in the front matter.
- If several features need the same foundation, the foundation comes first and gets a test that would catch its regression.

## The roadmap (optional)

The calendar says what to do next. Once it passes about fifteen activities it stops answering what a sponsor asks: what will exist by when, and what is holding it. `roadmap.md` answers that, in outcomes above the calendar. Shape in `FORMAT.md`; add the file with `init --with-roadmap`, on a new or an existing brain.

**When.** After the first calendar revision, when the work has a few milestones and more than one line of work. Not on the first day, and not for a brain with a dozen activities: the calendar is enough.

**How.**

1. Milestones first, from the documents. `date` is for sorting; `stated-as` keeps the source's own words, so "month 3" is not later quoted as the 31st. `source` says who set it. If nobody has, ask, and leave `date` as a dash.
2. Outcomes, not tasks: something that is true at the end and was not before ("Users sign in with their own account"), with a **Done when** that someone else could check. Between five and thirty; if one takes a single activity it may be too small, if it takes ten it is probably two.
3. Point each calendar activity at exactly one outcome. Do not copy its text: the calendar stays the only list of activities.
4. For each open need, ask whether work can begin without it. If not, it goes in `to-start`; if the work can begin on a fallback and only the end depends on it, in `to-finish`. Most client inputs are `to-finish`, because each dependency has a fallback. A long `to-start` list usually means the fallbacks have not been thought through.
5. `depends` only where one outcome really cannot be done before the other. An order that is only a preference belongs in the calendar.
6. If the time is short or someone else will finish the work, mark `kind`: `foundation` for the thinnest version that runs end to end and that others stand on, `build` for what can be handed over or slip.
7. Write only `planned`, `in-progress`, `done` or `parked`. Ready, blocked and waiting are computed from the other files, so they cannot go stale.

**After every change** to the roadmap, the calendar, a question or a dependency, run `check`. It lists what contradicts what: an activity in no outcome or in two, an outcome marked done with activities open, a wait in the calendar that the outcome does not list, an outcome due before one it depends on. Fix the file that is wrong, which is not always the roadmap.

**Reading it.** The useful line is what holds the most: the open question or input with the most outcomes behind it is the next thing to ask for. The longest chain counts steps, not days; do not present it as a duration.

## Context economy

- The index is the map. Read it, then only what the task needs.
- One topic per node. When a node passes a few hundred lines, split it and update the index.
- Long reviews stay in `codebase/`; the assessment is their consolidated reading. Answer from the assessment, go to a review only for detail.
- One log file per day keeps old prompts out of today's context. Read yesterday's only when today's points there.
- Sources are read once and extracted.

## Version control

- Commit at the end of every session, after `check`. A short message: what changed in the brain.
- Remote: private, and only when the user gives one. Push only when asked.
- Never commit secret values. `check` cannot detect them; name variables, not values.

## Synced folders

Working folders often live in OneDrive, Dropbox, Google Drive or iCloud so that documents follow the user between machines. Git and file-on-demand sync interact badly: the sync client may turn files under `.git` into online-only placeholders, and git then fails to write them. Symptoms: `git commit` or `git pull` fails with "cannot write" or "unable to append" errors under `.git`; HEAD does not move after a reset; the index and HEAD disagree after a pull.

- **Check (Windows, OneDrive).** `attrib .git\HEAD`. An `O` (offline) flag, or `U` (unpinned) without `P`, means a placeholder.
- **Fix (Windows, OneDrive).** Pin the repository so it is always kept on the device: `attrib +P -U .git /S /D` from the working folder. Run it once after `git init`, and again if the symptoms return.
- **Other clients.** Mark the `.git` folder "always keep on this device" (Dropbox: "Make available offline"; Google Drive: "Available offline"), or keep the brain repository outside the synced folder and the client documents inside it.
- **Never** keep the product repository clone inside a synced folder; build output and dependency folders make it worse.

## Ending the engagement

- Close or drop every question; set every dependency to its final status.
- Write the remediation files the user asks for, each pointing to the findings it addresses.
- Add a final log day and a final decision line.
- Decide with the user what is handed over (often the assessment and the decisions) and what stays private.
