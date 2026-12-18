---
updated: 2027-03-01
---

# 01 · Repository and delivery process

Preamble of the file.

## Critical

### REPO-01 · CI has never produced a green run
- area: Delivery process
- severity: critical
- confidence: verified
- evidence: `gh run list` (120 runs, 0 success); `.github/workflows/ci.yml`
- seen: 2027-03-01
- source: codebase/testing.md

**Symptom.** The workflow ran 120 times and never succeeded. Second sentence.

**Diagnosis.** Two causes, see REPO-02.

**Why it matters.** Nothing on `main` was ever validated.

## Medium

### REPO-02 · No pinned dependencies
- area: Dependencies
- severity: medium
- confidence: inferred
- evidence: requirements.txt
- seen: 2027-03-01
- source: —

**Symptom.** Ranges only.

**Diagnosis.** Never locked.

**Why it matters.** Builds are not repeatable.
