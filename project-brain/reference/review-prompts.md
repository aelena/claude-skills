# Briefs for parallel read-only codebase reviews

Four briefs for agents that review the product repository in parallel, each writing one file in `brain/codebase/`. Start them in one message so they run at the same time. Fill the placeholders before sending: `<REPO>` (absolute path of the clone), `<COMMIT>` (short hash read), `<BRAIN>` (absolute path of the brain), `<MANDATE>` (two or three lines from `mandate.md`, or the path to it), `<PRIOR>` (paths of earlier audits to re-check, or "none").

Each agent knows only what its brief says. Do not give it your conclusions; give it the code and the questions.

## The rules every brief carries

Paste this block at the top of each brief.

```
Strict rules. This review is read-only.
- Do not modify, create, move or delete anything in <REPO>. No edits, no formatting,
  no git commit, checkout, switch, reset, stash, pull, merge, rebase, push or branch
  changes. No installs into the repository, no lock-file updates.
- Do not run the application, its tests, its scripts, its build, its migrations or
  any training. Do not load pickles or model files. Do not contact deployed systems,
  databases or cloud consoles.
- Allowed: reading files; read-only git (log, show, diff, ls-files, ls-tree, grep,
  blame, branch -a, rev-parse, for-each-ref); text search; static analysis that only
  reads (AST walks, counting). GitHub or similar only through read-only GET requests.
- Write exactly one file: <BRAIN>/codebase/<FILE>. Nothing else anywhere.
- Never copy a secret value into the report. Name the variable, file and line.
- Every claim carries evidence: path:line, a command and its result, or a run id.
  Mark what you inferred rather than read. Say what you did not look at.
- Repository at commit <COMMIT>. Record it at the top of your file.
```

## 1. Code quality and performance (`quality_performance.md`)

```
Goal: an honest reading of the code's quality, maintainability and performance,
for someone who will own it for the next months. Mandate context: <MANDATE>.
Earlier audits to re-check one by one, saying which still hold and at which
lines: <PRIOR>.

Cover:
- Structure: modules and their responsibilities, where business logic lives,
  duplicated code, dead code, scripts that form a parallel codebase.
- Error handling: broad exception handlers (count them), silent failures,
  inconsistent error responses.
- Configuration: settings read ad hoc, hard-coded paths, hosts, names or IDs
  that should be data.
- Performance: the hot request paths and batch jobs; blocking work in async
  handlers; caches and how they are invalidated; queries in loops; work
  repeated per request that could be done once. Read, do not run.
- Language practice: typing, packaging, dependency declaration and pinning,
  version of the runtime.
- Parts never reviewed before.

Write: a summary of ten lines; then findings by theme, each with evidence; then
what is in good shape; then, clearly separated at the end, the ten changes you
would make first, in order, with why. (Recommendations are allowed in this file;
the brain's assessment will take only the facts.)
```

## 2. Repository hygiene and CI (`repo_hygiene_ci.md`)

```
Goal: how code gets from a developer to production today, and what the
repository holds.

Cover:
- Branches: every remote branch, last commit date, ahead/behind main, what it
  holds, whether it looks abandoned. Tags and releases.
- History: commits to main per month, direct pushes versus merges, pull
  requests ever opened and reviewed (read-only API), authors.
- CI: every workflow, what it runs, its run history (count runs and successes;
  the last green run; why the recent ones fail, from the logs), runners
  (hosted or self-hosted, online or not), plan or billing limits visible in run
  annotations. Branch protection on main.
- Deploy: how production is updated today, from the workflows and scripts;
  rollback; environment configuration and where secrets are referenced.
- What is tracked that should not be: data, model files, build output,
  notebooks with output, credentials or hostnames in tracked files (names and
  lines only). Total tracked size against the size of the source.
- What needs an organisation owner to change (plan, protection rules, runners).

Write: summary; findings with evidence; a table of branches; the CI history in
numbers; then, separated at the end, the steps you would take to a green CI.
```

## 3. Testing (`testing.md`)

```
Goal: what the test suite really covers and how far its results can be trusted,
read as a very experienced tester would.

Cover:
- Inventory: files, test functions, parametrised cases, by kind (pure unit,
  HTTP through an in-process client, database, end-to-end, needs a live server
  or network). Count with an AST walk, not by eye.
- Reach: which modules, routes and screens no test references; the most
  important code paths with no test.
- Quality: assertions that cannot fail, tests that skip silently, tests that
  depend on order, on the developer's machine, on real customer data or on the
  clock; mocks that replace the thing under test.
- Configuration: test runner config, markers, fixtures, how test data is made,
  whether tests write into the repository.
- Frontend and browser tests, if any, and whether they still match the UI.
- Claims elsewhere (handover, README, status pages) about test counts or pass
  rates, compared with what you counted. You cannot run the suite; say so.

Write: summary; the inventory table; findings with evidence; then, separated at
the end, a testing strategy and a "first ten" list in order: harness and
configuration, shared fixtures, synthetic data, isolation and contract tests,
browser tests.
```

## 4. Feature fit and deployable units (`feature_fit.md`)

```
Goal: how each planned piece of work fits the current code, and how the system
should be cut into units that can be built, tested and deployed on their own.
The planned work: <MANDATE> (work packages W1..Wn).

Cover, for each work package:
- Where it lands in the code today; what exists, what is missing.
- What it assumes that the code does not provide (for example a key that
  does not exist, a context the requests do not carry, a single-instance
  assumption).
- Risks and unknowns, and the question that would settle each, with who can
  answer it.

Then, across all of them:
- The foundations several packages need first, in order.
- Candidate deployable units (API, batch pipeline, frontend, model serving)
  and whether each would benefit from its own lifecycle and CI/CD.
- Dependencies on the client or third parties that the work packages reveal.

Write: summary; one section per work package; foundations in order; deployable
units; questions grouped by who can answer them.
```

## After the reviews

- Record each review in `codebase/README.md`: file, scope, commit, date.
- Consolidate facts into `assessment/` as findings (symptoms and diagnosis only); keep the reviews as written.
- Questions the reviews raise go into `questions.md` with an owner; client inputs into the dependency register.
- A review that contradicts the handover or an earlier audit is not settled by argument: record both, mark confidence, and make it a `DOC` finding or a question.
