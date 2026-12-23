# Brain index

One line per node. Read this first, then only the nodes the task needs. Updated {{DATE}}.

## Core

- [mandate.md](mandate.md): what {{OWNER}} is responsible for, the deliverables behind it, what is out of scope.
- [people.md](people.md): who is who, who decides what, which team owns which input.
- [decisions.md](decisions.md): dated, append-only, with the reason for each.
- [questions.md](questions.md): open questions, each routed to who can answer it, with status and priority.
- [{{DEPENDENCIES_FILE}}]({{DEPENDENCIES_FILE}}): everything that must come from {{CLIENT}} or a third party, with needed-by, what it blocks and our fallback.
<!-- if:roadmap -->
- [roadmap.md](roadmap.md): milestones and outcomes above the calendar, what each depends on and needs from others.
<!-- end -->
- [calendar.md](calendar.md): activities in order with what each waits for. Activities, not hours.
- [FORMAT.md](FORMAT.md): the fixed item formats for questions, dependencies and findings.

<!-- if:assessment -->
## Assessment (`assessment/`)

Where the project stands: symptoms and diagnosis only, no remedies.

- [assessment/README.md](assessment/README.md): method and limits, severity and confidence scales, files and counts.

## Codebase (`codebase/`)

Read-only reviews of the product repository, one file per review, as written.

- [codebase/README.md](codebase/README.md): state of knowledge of the code: clone, commit read, what is reviewed and what is not.

<!-- end -->
## Collaborators (`collaborators/`)

- [collaborators/README.md](collaborators/README.md): one file per person {{OWNER}} works closely with: what they hand over, what they need, guidance backlog.

## Log and sources

- `{{LOG_DIR}}/YYYY-MM-DD.md`: one file per worked day. Directional prompts verbatim, then what was done, decided and left open. See [{{LOG_DIR}}/README.md]({{LOG_DIR}}/README.md).
- `sources/`: text extracts of the plan documents, so nobody re-reads the originals. See [sources/README.md](sources/README.md).
