---
updated: 2027-03-02
sources: codebase/README.md
status: assessment only (symptoms and diagnosis)
---

# 01 · Repository and delivery process

## High

### REPO-01 · The CI workflow has not completed a job since January
- area: Continuous integration
- severity: high
- confidence: verified
- evidence: `gh run list --branch main --limit 100` (64 runs since 2027-01-09, all cancelled before the first step); `.github/workflows/ci.yml`
- seen: 2027-03-01
- source: codebase/README.md

**Symptom.** Every run since 2027-01-09 ends as cancelled before the first step. The last run that executed tests is from 2027-01-08 and failed in the lint step.

**Diagnosis.** The cancellation message is the one shown when the organisation's included minutes are exhausted. Whether the plan or a spending limit is the cause is not known (Q1).

**Why it matters.** No change merged in the last two months was checked by anything but its author.

## Medium

### REPO-02 · Changes reach main without a pull request
- area: Branching
- severity: medium
- confidence: verified
- evidence: `git log --first-parent main --since 2026-09-01` (212 commits, 3 merge commits); repository settings: no branch protection on `main`
- seen: 2027-03-01
- source: codebase/README.md

**Symptom.** Since September, 209 of 212 commits on `main` were pushed directly.

**Diagnosis.** With one developer, review had no second person to go to. The habit outlived that situation.

**Why it matters.** Once more than one person commits, a direct push is the only path a defect needs to reach production.
