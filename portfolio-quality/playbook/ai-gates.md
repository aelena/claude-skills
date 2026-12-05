# AI and agent gates

Apply these when models or agents materially affect the project's behavior. A project that calls a model once to format a string does not qualify; a project whose output quality depends on a model does.

Give each gate a status (PASS, FAIL, NOT TESTED, NOT APPLICABLE) with its evidence, exactly as for the baseline gates.

| Gate | Evidence to inspect or produce |
|---|---|
| Experiment record | Provider, model and version; prompts; retrieval and tool configuration; inference settings; dataset version; experiment conditions. Stochastic variation recorded, with repeat runs where useful |
| Evaluation set | Representative, versioned cases: normal, ambiguous, adversarial, edge and failure. Kept separate from prompt development where practical. Synthetic or authorized data |
| Measurement | As applicable: task success, accuracy, grounding, false accept and false reject rates, latency including tail latency, inference and end-to-end cost, human review burden. Uncertainty and sample limitations stated |
| Baseline and judging | A comparison with the simplest credible baseline. Deterministic validation where possible. Model judges calibrated against human or labeled evidence, with their limitations disclosed |
| Regression control | Task-specific release thresholds and versioned results |
| Tracing and limits | Traces of model and tool calls, failures, retrieval and decisions, without secrets or sensitive data. Budgets, timeouts, and limits on loops and resource use |
| Untrusted content | Model output, retrieved content and tool results treated as untrusted. Tests for prompt injection, unauthorized data access and malformed output at the relevant boundaries |
| Authority outside the model | Identity, tenant separation, authorization and policy enforced in code, not in the prompt. Write tools least-privileged, with confirmation or approval requirements, idempotency, durable state, retry policy, reconciliation, and rollback or compensation specified |
| Side-effect testing | Agents with external side effects tested against isolated fixtures, mocks or sandboxes |
| Operations | Output review, escalation and incident handling; model or provider rollback; drift monitoring; ongoing ownership, as appropriate |

## Rules that go with them

- **Thresholds come first.** Do not choose a release threshold after seeing the candidate's results. If one changes, record the old value, the new value and the reason.
- **Never run destructive tests against a live service** without explicit authorization.
- **A model judge is not ground truth.** Report how it agrees with human or labeled evidence, on how many cases.
- **One run is an anecdote.** Where output varies between runs, report the number of runs and the spread, or say that it was a single run.
- **The simplest baseline may win.** If a rule, a regex or a lookup table matches the model on the evaluation set, say so. That is a finding, not a failure of the project.
