---
updated: 2027-03-02
sources: calendar.md; mandate.md; sources/PROJECT_PLAN_2027-02-26.txt
status: v1. Not yet agreed with the Sponsor.
---

# Roadmap

Outcomes, in the order they can be reached. [calendar.md](calendar.md) holds the activities; each outcome names the ones that deliver it. Ready, blocked and waiting are computed, never written here.

## Milestones

### MS-01 · Staging open to Acme
- date: 2027-03-31
- stated-as: Month 1
- source: project plan, section 4

### MS-02 · Review gate with Acme
- date: 2027-04-30
- stated-as: Month 2
- source: dependencies.md D4 (needed by month 2); no day is set

## By the end of month 1

### RM-01 · The starting point is agreed
- milestone: MS-01
- status: in-progress
- delivers: —
- owner: Lead
- depends: —
- activities: 1, 2, 3, 4
- to-start: —
- to-finish: —

**Done when.** The assessment has been read by the Lead, and the first question batches are sent.

### RM-02 · The test suite runs on any machine
- kind: foundation
- milestone: MS-01
- status: planned
- delivers: W2
- owner: Lead
- depends: —
- activities: 5, 7
- to-start: permission to work in the clone
- to-finish: Q5

**Done when.** The suite runs with one command, without customer data, and its result is recorded.

Everything that touches the code stands on this one, so the permission is the first thing to ask for.

### RM-03 · Changes reach main through a checked pull request
- kind: foundation
- milestone: MS-01
- status: planned
- delivers: W1
- owner: Lead
- depends: RM-02
- activities: 6, 8
- to-start: —
- to-finish: Q1

**Done when.** A pull request gets a green automated check, and the merge rule is written down.

### RM-04 · Acme can log in to staging
- kind: build
- milestone: MS-01
- status: planned
- delivers: W1
- owner: Lead
- depends: —
- activities: 9
- to-start: —
- to-finish: Q2, D2

**Done when.** Staging is rebuilt from the repository and one Acme user has signed in.

Promised at kickoff for month 1. It can start on the fallback of D2, a local copy of the schema.

## By the review gate

### RM-05 · The served model version is known
- kind: foundation
- milestone: MS-02
- status: planned
- delivers: W4
- owner: Lead, with the Domain owner
- depends: RM-02
- activities: 10
- to-start: —
- to-finish: Q4

**Done when.** The version is set explicitly and recorded at start-up.

### RM-06 · Users sign in with their Acme account
- kind: build
- milestone: MS-02
- status: planned
- delivers: W3
- owner: Lead
- depends: RM-02
- activities: 11
- to-start: —
- to-finish: D1

**Done when.** An Acme user signs in through Acme's identity provider. It is built against a test directory first.

### RM-07 · A second depot is configuration, not code
- kind: build
- milestone: MS-02
- status: planned
- delivers: W4
- owner: Lead
- depends: RM-05
- activities: 12
- to-start: —
- to-finish: D3

**Done when.** The second depot is live from a registry entry alone.

### RM-08 · The platform is ready for the review gate
- milestone: MS-02
- status: planned
- delivers: W1, W2, W3, W4
- owner: Lead
- depends: RM-03, RM-04, RM-06, RM-07
- activities: 13
- to-start: —
- to-finish: D4

**Done when.** Acme has checked the platform against criteria agreed beforehand.
