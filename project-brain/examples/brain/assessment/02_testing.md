---
updated: 2027-03-02
sources: codebase/testing.md
status: assessment only (symptoms and diagnosis). No test was run.
---

# 02 · Testing

## High

### TEST-01 · Fourteen tests need a running server and a network
- area: Test isolation
- severity: high
- confidence: verified
- evidence: `tests/integration/test_live_api.py` (14 tests calling `http://localhost:8000`); no fixture starts the server
- seen: 2027-03-01
- source: codebase/testing.md

**Symptom.** Fourteen tests call the API over HTTP at a fixed local address. Nothing in the suite starts the application first.

**Diagnosis.** They were written to be run by hand against a server already running on the developer's machine. On any other machine they fail or hang, depending on the port.

**Why it matters.** The suite cannot run in CI or on a new machine as it stands, so its pass count is not a reliable measure (Q5).

## Medium

### TEST-02 · The model-loading path has no test
- area: Coverage
- severity: medium
- confidence: verified
- evidence: `app/models/loader.py` (no reference from `tests/`); `grep -rn loader tests/` returns nothing
- seen: 2027-03-01
- source: codebase/testing.md

**Symptom.** The code that picks which model file to serve is not referenced by any test.

**Diagnosis.** The loader was added late, alongside the first model, and tested by starting the API and looking at the output.

**Why it matters.** Which model is live depends on file names in a folder (Q4), and no test would notice if that changed.

## Low

### TEST-03 · Test data includes a real depot export
- area: Test data
- severity: low
- confidence: inferred
- evidence: `tests/data/depot_sample.csv` (2,400 rows; column names match the production export)
- seen: 2027-03-01
- source: codebase/testing.md

**Symptom.** One test fixture is a CSV whose columns and value ranges match the production export.

**Diagnosis.** It looks like a slice of real data copied in for convenience. Whether it holds anything sensitive is not known; it was not opened beyond the header.

**Why it matters.** Real data in a repository travels wherever the repository does.
