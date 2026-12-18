---
updated: {{DATE}}
sources: —
status: v0. Assessment only. Remediation is deliberately absent and is written separately, when {{OWNER}} asks for it.
---

# Assessment: where {{PROJECT}} stands

This folder is the first part of a report on the software as it was handed over. It records what is observed and, as far as the evidence shows, why it is so. It contains no recommendations, no proposed fixes and no target state.

The purpose is to know the starting point precisely, not to judge how it was reached. Write every finding so that the person who built it could read it without being blamed: what is there, what follows from it, what is not known.

## Method and limits

- **What was read.** Repository, branch, commit, date; which reviews (see [../codebase/README.md](../codebase/README.md)).
- **What was run.** Say plainly if nothing was executed. Every statement about what "would" happen is then read from code.
- **Not assessed.** Areas outside the mandate or not yet reviewed.

### Confidence

- `verified`: the cited lines were read, or the cited command was run, by us.
- `inferred`: concluded from what was read, not confirmed directly.
- `reported`: stated by a document or a person, not checked.

### Severity

Severity is about risk to delivery and to {{CLIENT}}, not about code style.

- `critical`: exposes client data or integrity now, or blocks every deliverable in the window.
- `high`: blocks or endangers a named deliverable, or removes a control a client-facing product is expected to have.
- `medium`: raises the cost or risk of the work without blocking it.
- `low`: worth knowing; little effect by itself.

## Files and counts

One file per area, one ID prefix per file. Run `scripts/check.py` from the skill to validate, and `scripts/status.py` for the counts.

| File | Prefix | Findings | Critical | High | Medium | Low |
|---|---|---|---|---|---|---|

## In brief

Five lines on the state of the project, written once the files exist.

## What is in good shape

Name it. An assessment that only lists faults is read as an attack.
