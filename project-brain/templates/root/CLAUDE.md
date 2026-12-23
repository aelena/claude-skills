<!-- project-brain:start -->
## Project brain: {{PROJECT}}

This folder is documentation plus the project brain. It is not the product.

### Where things are

- **Brain:** `brain/`. Start at `brain/00_INDEX.md`; read only the nodes the task needs.
- **Product code:** `{{PRODUCT_REPO}}`. Kept outside this folder on purpose.
- **Session handover:** `_memoria.md` at this folder's root, if the memoria skill is in use. It only points into the brain.

### Standing rules

1. The product repository is read-only until {{OWNER}} says otherwise. Reading, `git` queries and static tools are fine. At session start, `git fetch` there; if the remote is ahead, pull fast-forward only before reading code.
2. Nothing goes to {{CLIENT}} or to anyone else without {{OWNER}}'s go-ahead. Claude drafts; {{OWNER}} sends.
3. Every fact in the brain carries a source and a date, and says whether it was verified (read or run by us), inferred, or reported (claimed by a document or a person).
4. Tracked items (questions, dependencies, findings) keep the fixed shapes in `brain/FORMAT.md`. IDs are never reused or renumbered.
<!-- if:assessment -->
5. Assessment before remediation: `brain/assessment/` holds symptoms and diagnosis only. Remedies are written later, in separate files, when {{OWNER}} asks.
6. The calendar holds activities, order and dependencies. Not hours.
7. No secret values in the brain. Name the variable and where it lives.
<!-- else -->
5. The calendar holds activities, order and dependencies. Not hours.
6. No secret values in the brain. Name the variable and where it lives.
<!-- end -->

### Every working day

- Today's log is `brain/{{LOG_DIR}}/YYYY-MM-DD.md`. Record {{OWNER}}'s directional prompts verbatim, then what was done, decided and left open.
- New decision: a dated line in `brain/decisions.md`, with the reason. New unknown: an item in `brain/questions.md` routed to who can answer it.
- If there is a `brain/roadmap.md`, an activity, question or dependency that changes may start, finish or hold an outcome: update it. `check.py` reports where it disagrees with the calendar.
- When a node changes, update its `updated:` date and its line in `brain/00_INDEX.md`.
- End of session: validate with the project-brain skill's `scripts/check.py`, then commit the brain. Push only to the private remote {{OWNER}} has given, and only when asked.

### Version control

This folder is a git repository covering only `brain/`, `app/`, `CLAUDE.md`, `README.md` and `.gitignore` (an allow-list). Everything else here, client documents included, stays untracked. The remote is private: the brain holds what {{CLIENT}} told {{OWNER}} in confidence, and an assessment may name security weaknesses with file and line.
<!-- project-brain:end -->
