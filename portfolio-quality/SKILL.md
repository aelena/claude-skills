---
name: portfolio-quality
description: Holds a software or AI project to an evidence-based quality bar, scaled to whether it is an experiment, a portfolio piece or a production candidate. Writes or updates SPECS.md, checks twelve baseline gates plus extra gates for models and agents, records each as PASS, FAIL, NOT TESTED or NOT APPLICABLE with its evidence in QUALITY.md, and drafts an honest case-study README. Use when the user asks to make a repo portfolio-ready, review a project's quality or production readiness, write a spec before building, prepare a repo for employers or clients, or says "apply portfolio-quality".
argument-hint: "[spec|review|case-study] [path]"
license: MIT
compatibility: Any agent that can read and write files. Running the project's own checks needs a shell. The helper script is optional and needs bash.
metadata:
  author: aelena
  version: "1.1.0"
---

# portfolio-quality

Build software that shows judgment, reproducibility, business value and engineering depth, not only working features. Every quality claim rests on evidence: a file, a command and its outcome, or a dated result. Apply this skill alongside the repository's own instructions, not instead of them.

Do not use it for throwaway experiments the user has called disposable, or for trivial utilities.

## Modes

In Claude Code the command is `/portfolio-quality`; elsewhere the user asks in plain language.

| Argument | Behavior |
|---|---|
| *(none)* | `review` when the project already has code, otherwise `spec` |
| `spec` | Create or update `SPECS.md` before material implementation |
| `review` | Check the gates against the actual repository and write `QUALITY.md` with a verdict |
| `case-study` | Write or revise the README or a case study so it reports outcomes with their evidence |

A path argument scopes the work to that directory (one project inside a monorepo).

## Ground rules

These hold in every mode.

- **Evidence or nothing.** Never write a result you did not observe. Never invent clients, outcomes, certifications, compliance, benchmark figures, test results or production deployments. Label a fictional scenario as fictional.
- **Say what kind of number it is.** Each figure is measured, simulated, estimated or a target, and is labelled as such.
- **Keep the user's scope.** Do not turn a small tool into an enterprise platform. Do not change scope, architecture or dependencies to satisfy a gate; report the gap instead.
- **Do not move the goalposts.** Never quietly redefine an acceptance criterion or a release threshold so that a check passes. If one changes, record the change and the reason.
- **Ask before writing.** Show `SPECS.md`, `QUALITY.md` or README changes and get a yes before writing them. If the repository already has an equivalent file under another name, use that file.
- **Running checks runs code.** A build, an install or a test suite executes whatever the repository contains. In a repository the user did not write (a candidate's, a vendor's, a download), ask before installing dependencies or running anything, and record a declined check as NOT TESTED.
- **Passing is not certification.** Never call a project production-ready because it passed this skill.

## Step 1 in every mode: read, then classify

Read the existing requirements, repository instructions, architecture, implementation, tests and deployment configuration before proposing anything. Then classify the work, and say which class you chose and why. If it is unclear, ask once.

| Class | What it is | What applies |
|---|---|---|
| **Experiment** | Narrow exploratory work | Document the question, setup, results, limitations and how to reproduce. Gates other than Reproducibility, Correctness and Documentation are NOT APPLICABLE unless the user wants them |
| **Portfolio-grade** | A substantive project meant for professional demonstration | Every applicable baseline gate, plus the AI gates when models or agents materially affect behavior |
| **Production-candidate** | Software meant for real operational use | All of the above, plus environment-specific validation, operational ownership, a threat assessment, recovery, and independent review |

## Helper script (optional)

`scripts/inventory.sh [repo-root]` lists which evidence files exist (spec, ADRs, tests, lockfiles, CI, runbook and so on), grouped by gate. When this skill is installed on disk, run it with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/inventory.sh"`). Without the script or a shell, look for the same files with your own tools; the gate table says what to look for. Either way, a file that exists is a place to look, not a pass.

## `spec`

Create or update `SPECS.md` before material implementation. Start from `templates/SPECS.md` when there is no spec yet. Cover:

1. The buyer's or user's problem, the target users, constraints, assumptions and measurable desired outcomes.
2. Scope, non-goals, realistic use cases, and acceptance criteria with stable identifiers (`AC-001`).
3. Alternatives, including doing nothing, conventional automation, and build, buy or partner, and why the chosen approach fits.
4. Architecture: context, components and data flows, boundaries, integration contracts, deployment topology and key decisions.
5. Security, privacy, data handling, reliability, performance and cost requirements, in proportion to the risk.
6. Testing and evaluation strategy: the baseline, representative fixtures, failure modes, and a reproducible demo.
7. Delivery milestones, unresolved decisions, dependencies and explicit limitations.

Keep requirements separate from hypotheses. Record consequential trade-offs as architecture decision records. On an existing project, write the spec from what the code and the user say; mark anything you inferred as an assumption for the user to confirm. Afterwards keep implementation, tests and spec aligned.

## `review`

Run a review at specification review, after a major architecture change, and before a portfolio release.

When a `QUALITY.md` already exists, it is the previous record, not evidence. Read it for what was claimed and at which commit, then check every gate again against the current code: no status is carried forward. In the summary, say which statuses changed since that record and why.

1. **Inspect the actual artifacts and run the applicable checks** in the available environment: build, lint, type checks, tests, the documented local run path. Record each exact command and its outcome.
2. **Give every baseline gate a status and its evidence.**

   | Gate | Evidence to inspect or produce |
   |---|---|
   | Business relevance | Problem, intended buyer, measurable success criteria, a manual or deterministic baseline where applicable |
   | Architecture | Context and component diagrams, boundaries and interfaces, key ADRs with rationale, constraints and trade-offs |
   | Engineering quality | Readable code, appropriate modularity, dependency management, lint and type checks, meaningful automated tests |
   | Reproducibility | Documented prerequisites, pinned or recorded versions, a configuration example without secrets, seed or sample data, one clear local run path |
   | Correctness | Acceptance criteria mapped to actual tests; negative cases, boundaries and representative data |
   | Security and privacy | A proportionate threat model, secret handling, least privilege, dependency checks, input validation, explicit data boundaries |
   | Reliability | Timeout, retry and idempotency behavior where relevant; error handling; recovery and partial-failure tests |
   | Operability | Structured logs, health checks, metrics or traces where useful, deployment instructions, a runbook, a rollback or recovery strategy |
   | Performance and cost | Relevant latency, throughput, resource use and operating cost, with method, workload, hardware or provider, limitations, and a baseline comparison where possible |
   | Delivery | Automated build and test checks; CI and a release or versioning strategy in proportion to the project; a safe deployment and migration plan |
   | Documentation | A clear README, specs, architecture, demo, known limitations, license and attribution, contribution instructions where relevant |
   | Executive relevance | A concise value proposition, business implications, risk and ownership, next steps, and what remains unproven |

   | Status | Meaning |
   |---|---|
   | PASS | You inspected or produced the evidence in this review, or the repository holds a dated result that still matches the code |
   | FAIL | You checked, and the gate is not met |
   | NOT TESTED | You could not check it here. Say why: missing credentials, no runtime, no access |
   | NOT APPLICABLE | The gate does not apply to this project or class. Say why |

   Use deterministic checks for deterministic requirements. A claim in the README is not evidence for itself.
3. **Apply the AI and agent gates** when models or agents materially affect behavior. Read `playbook/ai-gates.md` and give each of its gates a status the same way.
4. **Flag** skipped tests, missing credentials, access limits and unverified assumptions.
5. **Write or refresh `QUALITY.md`** from `templates/QUALITY.md`: the classification, each gate's status with its evidence path, command or dated result, the material gaps ordered by severity, impact and effort, and an owner or recommended next step for each. Link to existing files; do not duplicate them.
6. **Fix what is in scope and authorized.** Disclose the rest. Re-check a gate after fixing it.
7. **Conclude with exactly one verdict.**

   | Verdict | When |
   |---|---|
   | EXPERIMENT | Classified as an experiment, and its question, setup, results, limitations and reproduction steps are documented |
   | PORTFOLIO-READY | Every applicable baseline gate passes or has a justified exclusion |
   | CONDITIONAL | No material gate fails, but at least one is NOT TESTED or has a minor gap. List what would close each |
   | NOT READY | A material gate fails, or an experiment lacks its documentation |

   A gate is **material** when a reader relying on the verdict would be misled if it failed. Reproducibility, Correctness, and Security and privacy are always material when they apply; so is any gate behind a claim the README or case study makes (a project that advertises low latency makes Performance and cost material). Treat the others as material too unless you can say in the record why a gap there is minor for this project.

   A failed or untested material gate rules out an unconditional ready claim. For a production candidate, add the list of what real deployment still needs. PORTFOLIO-READY is not production certification.

## `case-study`

Write a concise professional README or case study that states:

1. The problem, and whose problem it is.
2. Why the common or simple solution is or is not enough.
3. The architecture and the most consequential decisions.
4. How to reproduce the demonstration.
5. Measured results, compared with the baseline.
6. At least one meaningful failure scenario and what was observed.
7. Business implications, trade-offs and limitations.
8. What a real enterprise deployment would still need.

Add a short demo script (three to five minutes), screenshots only if they are real, and sanitized traces or benchmark reports where they exist. Take every figure from `QUALITY.md` or from a result in the repository. If a section has no evidence behind it yet, say what is missing instead of filling it in.

## Output format

- `spec`: the `SPECS.md` draft or diff, then a list of the assumptions and open decisions the user must confirm.
- `review`: the gate table with statuses and evidence, the commands run with their outcomes, the prioritized gaps, and the verdict as the last line: `Verdict: CONDITIONAL`.
- `case-study`: the README draft or diff, then a list of the claims left out for lack of evidence.

## Principles

Prefer a small, working, defensible system over a broad, shallow architecture. Add AI only where it demonstrably contributes. Keep the evidence of failures and trade-offs: an honest negative result is a useful professional outcome.

## Reference files

- `playbook/ai-gates.md`: the gates for projects where models or agents materially affect behavior. Read it in `review` for any such project, and in `spec` when planning one.
- `templates/SPECS.md`: the skeleton for a new spec.
- `templates/QUALITY.md`: the skeleton for the quality record.
- `examples/QUALITY.md`: a filled-in quality record for a fictional project, ending in CONDITIONAL. Read it when unsure how much evidence a status needs.
