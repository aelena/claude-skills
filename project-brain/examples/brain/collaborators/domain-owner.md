---
updated: 2027-03-02
sources: sources/PROJECT_PLAN_2027-02-26.txt, section 2; conversation with the Domain owner on 2027-03-01
---

# Working with the Domain owner

Owns the anomaly-detection models. A statistician who writes Python; not an experienced software engineer. Changes that could affect model behaviour are agreed with them first.

## What they hand over

- Each new model file with its training record, for activity 10.
- The feature definitions the API computes before scoring.

## What they need from the Lead

- A way for their code to reach `main` safely: pull requests, CI that runs their tests, review they can learn from.
- A record of which model is live (Q4).

## Strengths

Careful with data leakage; their notebooks record seeds and parameters.

## Guidance backlog

1. Short-lived branches and small pull requests.
2. Paths and settings from configuration, not from the machine.
3. What belongs in git and what does not (data, model files).

## Open

- Agree how they prefer to work together: review comments, pairing or written guides.
