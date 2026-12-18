---
updated: 2027-03-02
status: v1, after the reviews of 2027-03-01. Not yet agreed with the Sponsor.
---

# Work calendar

Activities and order, not hours. `Q` = [questions.md](questions.md), `D` = [dependencies.md](dependencies.md).

## Stage 0. Ground

1. Brain set up; plan extracted to `sources/`; mandate, people and decisions written. *Done 2027-03-01.*
2. Four read-only reviews of the product repository, one file each in `codebase/`. *Done 2027-03-01.*
3. Assessment v1 for the repository and testing areas. Under way.
4. First question batches drafted per person. Waits for: 3, the Lead's go-ahead to send.

## Stage 1. Foundations

5. Test suite run on a clean machine: first real pass, fail and skip numbers. Waits for: Q5, permission to work in the clone.
6. CI green on pull requests with a locked dependency set. Waits for: Q1, 5.
7. Shared test fixtures and a synthetic telemetry generator. Waits for: 5.
8. Pull-request path and merge convention agreed with the Sponsor. Waits for: Q3.

## Stage 2. Build

9. Staging rebuilt from the repository, reachable by Acme. Waits for: D2, Q2.
10. Served model version made explicit and recorded at start-up. Waits for: Q4, 7.
11. Single sign-on against a test directory, then Acme's. Waits for: 7, D1.
12. Second depot onboarded as configuration. Waits for: 10, D3.

## Stage 3. Close

13. Review gate with Acme. Waits for: 9, 11, 12, D4.
