# Quality record: invoice-triage

> This is a worked example for the `portfolio-quality` skill. The project, its files and every figure in it are fictional.

Reviewed: 2026-11-28 · Commit: `3f9c2ab` · Class: portfolio-grade

**Verdict: CONDITIONAL**

The classifier beats the keyword baseline on the versioned evaluation set and the run is reproducible from a clean clone. The verdict is conditional because prompt-injection behavior was not tested and cost was estimated, not measured.

## Checks run

| Command | Outcome |
|---|---|
| `uv sync --frozen` | exit 0 |
| `uv run ruff check .` | exit 0, no findings |
| `uv run pytest -q` | exit 0, 47 passed, 2 skipped (2026-11-28) |
| `uv run python -m triage.eval --set evals/v3.jsonl --runs 3` | exit 0, results in `evals/results/2026-11-28.json` |

Not run, and why: the two skipped tests call the live mail API and need credentials that this environment does not have.

## Baseline gates

| Gate | Status | Evidence or reason |
|---|---|---|
| Business relevance | PASS | `SPECS.md` §1 names the accounts-payable clerk and a target of under 5% misrouted invoices; the keyword router in `baseline/rules.py` is the baseline |
| Architecture | PASS | `docs/architecture.md` (context and component diagrams), `docs/adr/0001` to `0004` |
| Engineering quality | PASS | ruff and pytest above; `triage/` is four modules with typed interfaces |
| Reproducibility | PASS | `uv.lock`, `.env.example`, `fixtures/sample_invoices/`; the README quickstart was followed from a clean clone |
| Correctness | PASS | `tests/test_acceptance.py` maps AC-001 to AC-009 by name; AC-006 covers the malformed-PDF case |
| Security and privacy | FAIL | No threat model. `SPECS.md` §5 says invoice text may contain bank details, and nothing states where the provider stores it |
| Reliability | PASS | `tests/test_retry.py` covers timeout, retry with backoff and duplicate delivery |
| Operability | NOT APPLICABLE | A local demo with no deployed service; `SPECS.md` §2 lists deployment as a non-goal |
| Performance and cost | NOT TESTED | Latency was measured (below). Cost per invoice in the README is an estimate from list prices, not a measurement |
| Delivery | PASS | `.github/workflows/ci.yml` runs lint and tests on every push; the last run on `main` was green |
| Documentation | PASS | README, `SPECS.md`, `docs/architecture.md`, MIT `LICENSE`, limitations section in the README |
| Executive relevance | PASS | README "What this shows" section: value, risks, what is unproven |

## AI and agent gates

| Gate | Status | Evidence or reason |
|---|---|---|
| Experiment record | PASS | `evals/results/2026-11-28.json` records the model id, prompt hash, temperature and dataset version |
| Evaluation set | PASS | `evals/v3.jsonl`, 240 synthetic invoices: 150 normal, 40 ambiguous, 30 edge, 20 adversarial |
| Measurement | PASS | 3 runs: accuracy 93.3%, 94.2%, 93.8%; p50 latency 1.1 s, p95 2.9 s. Measured on this machine against the hosted API |
| Baseline and judging | PASS | Keyword baseline: 81.7% on the same set. Scoring is exact match on the routing label; no model judge |
| Regression control | PASS | `evals/thresholds.yaml` (accuracy at least 92%), committed before the v3 run; CI fails below it |
| Tracing and limits | PASS | `triage/trace.py` writes one JSON line per call with bank details redacted; 20 s timeout, no loops |
| Untrusted content | NOT TESTED | The 20 adversarial cases are misleading layouts. None contains an instruction aimed at the model |
| Authority outside the model | PASS | The model returns a label only; `triage/router.py` validates it against the allowed set and does the routing |
| Side-effect testing | PASS | Mail delivery is mocked in `tests/conftest.py`; no test sends mail |
| Operations | NOT APPLICABLE | No deployed service |

## Material gaps

| # | Gap | Gate | Severity | Effort | Owner or next step |
|---|---|---|---|---|---|
| 1 | No statement of where invoice text goes or how long the provider keeps it | Security and privacy | High | Small | Add a data-boundary section to `SPECS.md` §5 and a one-page threat model |
| 2 | No prompt-injection cases in the evaluation set | Untrusted content | Medium | Small | Add 10 invoices with embedded instructions to `evals/v4.jsonl`; record the result whatever it is |
| 3 | Cost per invoice is an estimate presented without a label | Performance and cost | Low | Small | Log token counts in the eval run and replace the estimate, or label it as one |

## Unverified assumptions

- That synthetic invoices resemble real ones closely enough for the accuracy figure to transfer. Verifying this needs authorized real data.
