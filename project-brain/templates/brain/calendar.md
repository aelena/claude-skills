---
updated: {{DATE}}
status: v0. Nothing here is agreed with anyone yet.
---

# Work calendar

Activities and their order, not hours. Each activity says what it waits for: activity numbers, `Q` items in [questions.md](questions.md), `D` items in [{{DEPENDENCIES_FILE}}]({{DEPENDENCIES_FILE}}), or short text. Numbers run across the whole file and are never reused.

## Stage 0. Ground

1. Brain set up; plan documents read and extracted to `sources/`; mandate, people and decisions written.
<!-- if:assessment -->
2. Read-only reviews of the product repository, one file each under `codebase/`. Waits for: 1.
3. Assessment v1: findings in `assessment/`, symptoms and diagnosis only. Waits for: 2.
4. Dependency register v1 and the first calendar revision. Waits for: 1, 2.
5. First question batches drafted per person. Waits for: 3, 4, {{OWNER}}'s go-ahead to send.
<!-- else -->
2. Dependency register v1 and the first calendar revision. Waits for: 1.
3. First question batches drafted per person. Waits for: 2, {{OWNER}}'s go-ahead to send.
<!-- end -->

## Stage 1. Foundations

## Stage 2. Build

## Stage 3. Close
