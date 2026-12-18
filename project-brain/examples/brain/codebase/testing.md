---
updated: 2027-03-01
sources: read-only review of `main` at 4f2a9c1
---

# Testing review

Written by a read-only review agent; kept as written. Recommendations here are the reviewer's, not yet the project's.

## What exists

- 182 test functions in 21 files. 140 cover the telemetry parsers; 14 call a live server (TEST-01); the rest cover the database models.
- No pytest configuration file; no markers.

## What it cannot tell

- Whether the API behaves: 3 of 19 routes have any HTTP test.
- Which model is served (TEST-02).

## Recommendations (the reviewer's)

1. Add a pytest configuration with a marker for live tests, deselected by default.
2. Start the application in process for HTTP tests.
3. Replace the copied depot export with generated data.
