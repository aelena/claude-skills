---
updated: 2027-03-02
sources: sources/PROJECT_PLAN_2027-02-26.txt, sections 4 and 6
status: v1. D2 confirmed late with Acme on 2027-03-02; the others are as the plan states them.
---

# What must come from Acme

Ordered by how soon each can block the work. "Fallback" is what we do if it slips, so work never waits idle.

## Blocks the work in this window

### D2 · Read access to the staging database
- team: Acme Platform operations
- needed: Week 2
- blocks: 9
- status: late
- last-checked: 2027-03-02
- fallback: Take the schema from the migration files and work against a local copy.

A read-only account on the staging database, so the schema in the repository can be compared with the live one. Promised at kickoff for week 1. Question: Q2.

### D1 · Single sign-on app registration
- team: Acme IT / Identity
- needed: Month 1
- blocks: 11
- status: requested
- last-checked: 2027-03-02
- fallback: Build and test the sign-in flow against a test directory; only configuration is missing at the end.

Client id, tenant id, a certificate, and approval of the redirect address. Send them the redirect address and the claims needed up front, so the answer comes back complete.

### D3 · Sample telemetry export from the second depot
- team: Acme Depot operations
- needed: Month 1
- blocks: 12
- status: unknown
- last-checked: —
- fallback: A synthetic second depot generated from the first depot's data shape.

One week of raw export in the same format the first depot sends.

## Needed for the review gate

### D4 · Acceptance criteria for the review gate
- team: Acme Product
- needed: Month 2
- blocks: 13
- status: not-requested
- last-checked: —
- fallback: Draft the criteria ourselves and ask Acme Product to sign them off.

Not yet requested: wait until the assessment is shared, so the criteria can refer to it.
