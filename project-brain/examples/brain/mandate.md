---
updated: 2027-03-01
sources: sources/PROJECT_PLAN_2027-02-26.txt
status: claimed by the plan; not yet checked against code
---

# Mandate

The Lead takes over the fleet-telemetry platform from its previous developer and owns everything that is not analytics modelling: ingestion, API, the operator dashboard, hosting, release and access control. Second role, not in the plan: guide the Domain owner on software engineering (see [collaborators/domain-owner.md](collaborators/domain-owner.md)).

## Goal for this window

Before the review gate (stage 3 of the [calendar](calendar.md)): a release path that does not depend on one person, a test suite that runs anywhere, single sign-on, and a second depot onboarded as configuration rather than code.

## Work packages

- **W1 Delivery path.** CI green on pull requests, tagged releases, rollback to the previous tag.
- **W2 Test foundation.** Fixtures and synthetic telemetry so the suite runs without customer data.
- **W3 Access.** Single sign-on through Acme's identity provider (needs D1).
- **W4 Second depot.** Onboarding a depot becomes a registry entry (needs D3).

## Out of scope

Model design and training belong to the Domain owner. Commercial terms belong to the Sponsor.

## Commitments already made to Acme

- At kickoff (2027-02-26): a staging environment Acme can log in to by month 1. Source: sources/PROJECT_PLAN_2027-02-26.txt, section 4.
