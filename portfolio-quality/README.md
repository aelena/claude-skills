# portfolio-quality

A skill that holds a project to an evidence-based quality bar, scaled to what the project is: an experiment, a portfolio piece, or a production candidate.

It does three things:

- **`spec`** writes or updates `SPECS.md` before material implementation: problem, scope, acceptance criteria with stable ids, alternatives, architecture, quality requirements, evaluation strategy.
- **`review`** checks twelve baseline gates (and ten more when models or agents drive behavior) against the actual repository. Each gets PASS, FAIL, NOT TESTED or NOT APPLICABLE with the evidence behind it, recorded in `QUALITY.md`, and the review ends in one verdict: EXPERIMENT, PORTFOLIO-READY, CONDITIONAL or NOT READY.
- **`case-study`** writes the README so that it reports the problem, the baseline, measured results, a failure scenario and the limitations, using only figures that have evidence.

The rule underneath all three: a claim without evidence is not written down. No invented clients, benchmarks, certifications or deployments, and a passing review is never called production certification.

## Use

```
/portfolio-quality                 # review if there is code, spec if not
/portfolio-quality spec
/portfolio-quality review
/portfolio-quality case-study
/portfolio-quality review services/api    # one project in a monorepo
```

Or in plain language: "apply portfolio-quality to this release", "is this repo portfolio-ready?".

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | The instructions: modes, ground rules, gates, verdicts |
| `playbook/ai-gates.md` | The gates for projects driven by models or agents |
| `templates/SPECS.md` | Skeleton for a new spec |
| `templates/QUALITY.md` | Skeleton for the quality record |
| `examples/QUALITY.md` | A filled-in record for a fictional project |
| `scripts/inventory.sh` | Lists which evidence files exist, per gate. Optional; needs bash |

## Install

For Claude Code, from the repository root:

```bash
./install.sh portfolio-quality              # macOS / Linux
```

```powershell
.\install.ps1 -Skills portfolio-quality     # Windows
```

To scope it to one repository instead, copy this directory to `.claude/skills/portfolio-quality/` in that repository. Other assistants that discover skills use their own path, such as `.agents/skills/portfolio-quality/`. For an assistant without skill discovery, reference `SKILL.md` from `AGENTS.md` or the equivalent instructions file and trigger it explicitly: "apply portfolio-quality to this specification".

## What it will not do

- Turn a small tool into an enterprise platform to satisfy a checklist.
- Change scope, architecture or dependencies without asking.
- Write `SPECS.md`, `QUALITY.md` or the README without showing the change first.
- Run destructive tests against a live service.

## Part of claude-skills

One of nine skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). This one has its own page, with examples, at [aelena.com/claude-skills/skills/portfolio-quality](https://aelena.com/claude-skills/skills/portfolio-quality/) ([en español](https://aelena.com/claude-skills/es/skills/portfolio-quality/)); the [website](https://aelena.com/claude-skills/) covers all nine and builds the install command for any subset.
