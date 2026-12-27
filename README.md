# claude-skills

<!-- badges-start -->
[![Claude Code skills](https://img.shields.io/badge/claude%20code-skills-cc785c?style=flat-square&logo=anthropic&logoColor=white)](https://code.claude.com/docs/en/skills) [![License](https://img.shields.io/github/license/aelena/claude-skills?style=flat-square)](https://github.com/aelena/claude-skills/blob/main/LICENSE) [![Top language](https://img.shields.io/github/languages/top/aelena/claude-skills?style=flat-square)](https://github.com/aelena/claude-skills) [![Platform](https://img.shields.io/badge/platform-macos%20%7C%20linux%20%7C%20windows-lightgrey?style=flat-square)](#install)
<!-- badges-end -->

Ten [Claude Code](https://claude.com/claude-code) skills. Each one exists because I hit the problem it solves and got tired of re-explaining it.

**Website: [aelena.com/claude-skills](https://aelena.com/claude-skills/)** ([en español](https://aelena.com/claude-skills/es/)). It has a page per skill with examples, and a picker that writes the install command for the skills you choose.

They share a shape: a `SKILL.md` that tells Claude when to engage and how to think about the task, a playbook of domain knowledge it can load on demand, worked examples, and scripts for the parts that should be deterministic rather than inferred. No skill here asks Claude to guess at something a script can establish.

## Install

Skills live in `~/.claude/skills/`. Clone and link, or copy:

```bash
git clone https://github.com/aelena/claude-skills.git
cd claude-skills
./install.sh            # macOS / Linux — symlinks each skill
```

```powershell
git clone https://github.com/aelena/claude-skills.git
cd claude-skills
.\install.ps1           # Windows — copies each skill
```

To install only some of them, pass their names: `./install.sh memoria llms-txt` or `.\install.ps1 -Skills memoria,llms-txt`. The [install picker](https://aelena.com/claude-skills/#install) on the website builds that command for you.

Or just copy the directory of the one you want into `~/.claude/skills/`. There are no dependencies between them.

Restart Claude Code, and each skill becomes available by name or by its trigger phrases.

## The skills

### [`seo-geo-audit`](seo-geo-audit/)
Audits a frontend for classical SEO *and* for GEO — how easily a language model can extract, cite and reason about the page. Reads HTML, JSX, TSX, MDX, Astro, Vue and Svelte, and returns a report card with `file:line` citations and concrete fixes. Ships JSON-LD templates for the schema types that actually move the needle.

The GEO half is the interesting half: it scores citability, answer-shaped structure, and whether AI crawlers are even allowed in. AEO, answer engine optimization, is covered there too: the checks for direct-answer shapes are marked in the report rather than scored twice.

**Try:** `/seo-geo-audit`

[More about `seo-geo-audit`](https://aelena.com/claude-skills/skills/seo-geo-audit/)

### [`vibeasfunc`](vibeasfunc/)
Translates legacy VBA — Excel macros, Word automation, Access modules — into idiomatic functional C# on .NET 10, or on .NET 8 where a deployment is pinned. Imperative loops become LINQ, error codes become `Result` types, mutable state becomes immutable records, and side effects get pushed to the boundary.

Written for the specific misery of inheriting a spreadsheet that runs a department.

**Try:** `/vibeasfunc`, `/vibeasfunc analyze Module1.bas`

[More about `vibeasfunc`](https://aelena.com/claude-skills/skills/vibeasfunc/)

### [`bpmnemonic`](bpmnemonic/)
Turns BPMN 2.0 diagrams into documents people will read: a technical spec for engineers, a PRD for stakeholders, or both. Extracts actors from pools and lanes, narrates the happy path, captures alternative flows from gateways, and surfaces error and timer events as exception flows.

The playbook includes the pitfalls — a parallel gateway narrated as a sequence is the classic one.

**Try:** `/bpmnemonic`, `/bpmnemonic spec process.bpmn`

[More about `bpmnemonic`](https://aelena.com/claude-skills/skills/bpmnemonic/)

### [`repo-badges`](repo-badges/)
Detects what a repository actually is — CI, package manager, language, framework, licence, coverage, quality tooling — and adds the shields.io badges that correspond to reality. Seven detector modules, a catalogue of endpoints, and layout templates so the badge block does not turn into a wall.

**Try:** `/repo-badges`

[More about `repo-badges`](https://aelena.com/claude-skills/skills/repo-badges/)

### [`llms-txt`](llms-txt/)
Generates or updates an `llms.txt` at the repository root following the [llmstxt.org](https://llmstxt.org) spec, so a language model can navigate the project instead of grepping it. Also validates an existing one.

**Try:** `/llms-txt`, `/llms-txt validate`

[More about `llms-txt`](https://aelena.com/claude-skills/skills/llms-txt/)

### [`portfolio-quality`](portfolio-quality/)
Holds a project to an evidence-based quality bar, scaled to whether it is an experiment, a portfolio piece or a production candidate. It writes the spec before the code, checks twelve baseline gates (and ten more when a model or an agent drives the behavior), and records each one as PASS, FAIL, NOT TESTED or NOT APPLICABLE in a `QUALITY.md`, next to the file, command or dated result that backs it.

The rule underneath is that a claim without evidence does not get written down: no invented benchmarks, clients or deployments, and a passing review is never called production certification. The verdict can be CONDITIONAL, and often should be.

**Try:** `/portfolio-quality`, `/portfolio-quality spec`, `/portfolio-quality case-study`, "is this repo portfolio-ready?"

[More about `portfolio-quality`](https://aelena.com/claude-skills/skills/portfolio-quality/)

### [`project-brain`](project-brain/)
Keeps the durable context of an engagement that runs for weeks in a `brain/` folder of small linked Markdown nodes, in its own private repository beside the product code: the mandate, the people, decisions with their reasons, questions routed to whoever can answer them, what must come from the client and what you do if it slips, an assessment of the inherited code (symptoms and diagnosis, no remedies), a calendar of activities and a log file per worked day.

Questions, dependencies and findings have a fixed shape, so four standard-library Python scripts scaffold, validate and summarise the brain, and an optional read-only local app browses it. Built for taking over a codebase for a client; `init --no-assessment` fits it to a new build or internal work. Pairs with `memoria`, which stays the short handover note that points into it.

**Try:** `/project-brain init`, `/project-brain status`, `/project-brain ask <person>`, "where are we on the project"

[More about `project-brain`](https://aelena.com/claude-skills/skills/project-brain/)

### [`memoria`](memoria/)
Gives every project a working memory between sessions: a local, never-committed `_memoria.md` with how to resume, what is half-done, what was decided and why, open questions, and what comes next. A `SessionStart` hook loads it into context and stamps the current session id, so `claude --resume <id>` is always the right one; a `SessionEnd` hook logs any session that changed things without updating it. `/memoria recall` searches past sessions for what was actually said.

It exists because I kept typing the same instruction into every project. CLAUDE.md holds facts that stay true for months and `--resume` holds a transcript behind an id nobody remembers; neither says where we left off.

**Try:** `/memoria init`, `/memoria save`, `/memoria recall <text>`, "where did we leave off"

[More about `memoria`](https://aelena.com/claude-skills/skills/memoria/)

### [`break-time`](break-time/)
Tracks wall-clock time across a session and nudges you to stand up at configurable intervals. Implemented as a `UserPromptSubmit` hook, which means the reminder arrives inside the next response rather than in a notification you will ignore.

Bundled with [`HOOKS-101.md`](break-time/HOOKS-101.md), which is the document I wanted when I first tried to write a hook — the schema is nested twice and nobody explains why.

**Try:** `/break-time`, `/break-time snooze 60`, "when's my next break?"

[More about `break-time`](https://aelena.com/claude-skills/skills/break-time/)

### [`poet-commit`](poet-commit/)
Commit messages as Japanese short-form poetry — haiku, senryū, tanka, renga — with the form auto-selected by diff size. Entirely unserious, and the only skill here I would not defend on utility grounds.

**Try:** `/poet-commit`

[More about `poet-commit`](https://aelena.com/claude-skills/skills/poet-commit/)

## Writing your own

The structure that has worked for me:

```
skill-name/
  SKILL.md          # when to engage, how to think, what "done" means
  playbook/         # domain knowledge, loaded on demand
  templates/        # skeletons for the files the skill writes
  examples/         # worked examples — the highest-leverage file
  scripts/          # anything that should be deterministic
  README.md         # for humans browsing GitHub
```

Two things I would pass on. Put the trigger phrases in the `description` frontmatter, explicitly and generously — that field is how the skill gets found, and a vague one means the skill never fires. And push everything mechanical into `scripts/`: parsing, detection, file discovery. A skill that asks the model to infer what a script could establish is a skill that will be wrong occasionally and expensively.

## Licence

[MIT](LICENSE).

---

Built by [Antonio Elena](https://aelena.com). Advisory work at [sig-intent.com](https://sig-intent.com).

## Changelog

### 2026-12-27: `memoria` 1.1.3, recall, secret warnings and safer compaction

- **`/memoria recall <text>`** searches the project's past Claude Code sessions and prints dated passages with their session id, masking recognised credentials. It needs Node, and reaches as far back as Claude Code keeps transcripts (30 days by default).
- **A secret warning at session start** gives the line numbers in `_memoria.md` that look like a key, a token or a URL with a password, never the value. Logins for a database on your own machine are ignored.
- **A new `PreCompact` hook** asks the compaction summary to keep decisions, questions and next steps not yet saved. To use it, add its entry from [`memoria/example-settings.json`](memoria/example-settings.json) to your settings.

### 2026-12-27: `memoria` 1.1.2, decisions with a history

- **Decisions carry their date and session id**, so a later session can go back to the conversation behind them.
- **Changed decisions are kept.** The new one goes on top and says what it replaces; the old one stays, marked `[replaced <date>]`, because its reason answers "why did we stop doing that?".
- **Claude checks before it claims.** Before saying something was never discussed or is still pending, it looks in the whole file, git and past sessions, and says where it looked.

### 2026-12-27: `memoria` 1.1.1, a Resume block you can trust

- **Dead sessions are dropped.** Claude Code deletes transcripts after 30 days by default, and the list of earlier sessions kept ids that could no longer be resumed.
- **The start folder is recorded**, as in ``(started in `src/backend/`)``. The old text said to run the command from the project folder, but `claude --resume <id>` works from any folder.

### 2026-12-27: `memoria` 1.1.0 loads long files properly

- **The bug:** Claude Code replaces hook output over 10,000 characters with a 2,000-character preview. The hook's limit was 400 lines, so a longer `_memoria.md` lost most of its content, usually including Decisions, Open questions and Next, and nothing told Claude to read the rest.
- **The fix:** a file up to about 9 KB loads whole. A longer one loads as an excerpt within the limit: Now, Next, Open questions and Decisions first, then the latest Done entry, then what fits. It lists what was cut short or left out and tells Claude to read those sections before relying on them.
- **`MEMORIA_MAX_CHARS`** (default 9700) replaces `MEMORIA_MAX_LINES`, which is no longer read.

### 2026-12-20: `project-brain`, the tenth skill

A structured, version-controlled memory for work that lasts weeks, kept apart from the product code.

- **A brain of small nodes with an index**, so a session reads the index and only what the task needs: mandate, people, decisions, questions, dependencies, calendar, assessment, a log file per day.
- **Fixed item shapes.** Questions (`Q5`), dependencies (`D1`) and findings (`REPO-01`) are a heading plus `- key: value` fields. `check.py` validates them (fields, allowed values, real dates, duplicate IDs, references that resolve, broken links) and `status.py` summarises them in fifteen lines.
- **Nothing is sent without you.** `ask <person>` drafts one message per person; a question becomes `asked` only when you say it went out.
- **Assessment before remediation.** Findings carry symptom, diagnosis, severity, confidence and evidence, and no fixes.
- **`init` protects the product repository.** It refuses a folder that is inside another repository or already tracks other files, and writes an allow-list `.gitignore` so client documents in the working folder stay untracked.
- **`init --no-assessment`** for a new build, research or internal work with no inherited code.
- **An optional companion app**: a read-only local web view on 127.0.0.1, standard-library Python and plain JavaScript, no build.
- **105 tests** across the scripts and the app, standard library only.

Also in this release, `portfolio-quality` 1.1.0: "material gate" is defined, an existing `QUALITY.md` is treated as the previous record with every gate checked again, the skill asks before running code in a repository you did not write, and `inventory.sh` says when it was pointed at a subdirectory of a larger repository.

### 2026-12-08: `seo-geo-audit` recognises AEO

AEO, answer engine optimization, is the newer name for shaping pages so an engine can lift a direct answer. It overlaps GEO almost entirely, so it is not a third scored category.

- **Asking for an "AEO audit" triggers the skill**, and the audit leads with the answer-extraction findings.
- **Those checks are marked `· AEO` in the report**: FAQ and HowTo schema, self-contained and question-shaped headings with a direct answer, definition openings, lists and tables. `checks/geo.md` lists them and says why. Scores do not change.
- **The skill READMEs are current.** They install from this repository and link to the website instead of the old standalone repos.

### 2026-12-06: a website

The skills have a site at [aelena.com/claude-skills](https://aelena.com/claude-skills/), in English and Spanish, with light and dark themes.

- **A page per skill**: why it exists, a sample of what it produces, its modes and what it will not do.
- **An install picker** that writes the `install.sh` or `install.ps1 -Skills` command for the skills you tick, and points to the hook block for `memoria` and `break-time`.
- **Built with Astro from `site/`** and deployed to GitHub Pages by `.github/workflows/site.yml`. The skills are listed in `site/src/data/skills.ts`; `site/README.md` says how to add one.

### 2026-12-05: `portfolio-quality`, the ninth skill

A quality bar for projects meant to be shown to someone: a spec first, gates checked against the actual repository, and a verdict that says what was not tested.

- **Three modes.** `spec` writes or updates `SPECS.md`, `review` checks the gates and writes `QUALITY.md`, and `case-study` writes the README from results that have evidence. With no argument it reviews a project that has code and specifies one that does not.
- **Rigor follows the class.** An experiment only has to document its question, setup, results, limitations and reproduction. A portfolio piece gets every applicable gate. A production candidate gets a list of what real deployment still needs, and is never called production-ready.
- **Four statuses, each defined.** PASS needs evidence inspected in the review or a dated result that still matches the code. NOT TESTED and NOT APPLICABLE both need a reason, so "could not check" and "does not apply" stay apart.
- **The AI and agent gates load on demand** from `playbook/ai-gates.md`, only when a model materially affects behavior.
- **`scripts/inventory.sh`** lists which evidence files exist per gate, names the manifests that pull in a model SDK, and warns about secret-like files that git would track. It reports presence, not passes.
- **Templates and a worked example** for `SPECS.md` and `QUALITY.md`; the example is a fictional project that ends in CONDITIONAL.

### 2026-11-13: the skills work without a local install

A review of all eight skills for agents other than Claude Code and for marketplaces that deliver a skill over MCP, where the skill's files are not on the user's disk and nothing can be installed.

- **Scripts are accelerators, not requirements.** Every SKILL.md used to say "run `scripts/x.sh`" and stop. Each workflow step now says what to collect, so an agent with no shell, or without the skill's files on disk, does the step with its own tools. With a local install the scripts run as before through `${CLAUDE_SKILL_DIR}`.
- **Descriptions say what the skill does and when to use it, and nothing else.** They no longer list slash commands, including `/audit` and `/seo-geo`, which `seo-geo-audit` still advertised although they never existed. All are under 600 characters.
- **Standard frontmatter.** `license`, `compatibility` and `metadata.version` from the Agent Skills format, next to Claude Code's `argument-hint`. `memoria` gains the `argument-hint` it lacked.
- **The `` !`command` `` lines are now ordinary first steps.** Outside Claude Code the syntax is noise, and in Claude Code on Windows it was already delivered as "run this first". The 2026-10-26 entry below describes the earlier choice.
- **SKILL.md files carry instructions only.** The "Why this exists" pitches and the file inventories moved out; what remains of the inventory is a short list saying when to read each reference file. Every skill now states its output format.
- **`memoria` works without its hooks.** Reading the file at the start of a session and the `init` routine are written out as steps. The hooks remain an optional Claude Code upgrade, and the skill asks before touching settings.
- **`break-time` states its requirements first.** It is a local hook and does nothing without one, so it says so instead of pretending to keep time.
- **`poet-commit` commits with `git commit -F -`** when its script is not on disk, and the token report is limited to Claude Code with a local install.
- **`seo-geo-audit` gains an optional `live <domain>` mode.** Where the host provides answer-engine tools (ChatGPT or Perplexity answers, Google AI Overviews), it checks whether the site is cited today and ties each gap to an audit finding. The results are reported and not scored.
- **`package.ps1`** builds one zip per skill into `dist/`: a single top-level folder, text files only, with frontmatter checks.

### 2026-10-26: the older skills catch up with Claude Code

A review of the seven skills that predate `memoria`, against what skills and hooks can do now.

- **Slash commands that never existed are gone.** Claude Code creates one slash command per skill, named after its directory. `/vba2csharp`, `/bpmn-to-spec`, `/flow-to-doc`, `/llms-txt-gen`, `/poet`, `/break`, `/snooze`, `/break-next`, `/break-reset` and `/badges` were documented as commands, and none of them ever autocompleted. They are now arguments to the real command (`/break-time snooze 60`) or plain-language triggers. `seo-geo-audit` already said this; the others now do too.
- **Scripts are found from anywhere.** The SKILL.md files said `scripts/discover.sh`, which resolves against the user's project rather than the skill. They now use `${CLAUDE_SKILL_DIR}`, which Claude Code replaces with the skill's own directory, whether `install.sh` symlinked it or `install.ps1` copied it.
- **`argument-hint` on every skill that takes modes**, so autocomplete shows `[spec|prd|both|analyze] [path]` instead of nothing.
- **The facts each skill needs first are named up front.** With the `` !`command` `` syntax, a skill declares a command whose output it needs before anything else: `poet-commit` the `git status` and staged stat, `break-time` its current state, `repo-badges` the origin remote. The docs describe it as running when the skill loads. In practice, on Claude Code for Windows in October 2026, the command reached Claude as "run this first" for a typed `/break-time` and for a skill Claude invoked itself, so it costs one tool call instead of none. That is still better than leaving Claude to work out what to look at. Each command ends in `|| true`, because a failing injection aborts the whole skill.
- **`poet-commit` reports tokens for the right session.** It used to guess the transcript from the working directory and take the newest file. Its slug rule was wrong for paths with a drive letter or a space, so it only worked through a loose fallback that could land on another project. It now takes `${CLAUDE_SESSION_ID}` and opens that exact transcript, with a corrected slug as the fallback.
- **`break-time` no longer fakes `<system-reminder>` tags.** For `UserPromptSubmit`, the harness adds plain stdout to the context and labels it as hook output, so hand-made tags were redundant and imitated a format that belongs to the harness. The snooze hint now names `/break-time snooze 60` instead of a hard-coded `~/.claude/skills/...` path. [`HOOKS-101.md`](break-time/HOOKS-101.md) follows suit and gains a note on hooks declared in skill frontmatter (`hooks:` and `once: true`), including why `break-time` does not use them: those hooks register only when the skill is invoked, and a break reminder has to run in every session.

Considered and left alone:

- **`context: fork` for `seo-geo-audit`.** It would keep a large audit out of the main conversation, but `fix` mode asks before every edit, and a forked run cannot ask.
- **`allowed-tools` to pre-approve the read-only scripts.** The rule has to match the exact command string, and with a substituted absolute path that can contain spaces, that is brittle. A permission prompt is better than a rule that silently never matches.

### 2026-10-26: `vibeasfunc` targets .NET 10

.NET 8 support ends on 10 November 2026, and .NET 10 is the current LTS. `vibeasfunc` now translates for .NET 10 by default and still supports .NET 8.

- **`scaffold-csproj.sh --framework net10.0|net8.0`.** Without the flag it picks .NET 10 when a 10.x SDK is installed, else .NET 8, and refuses a framework the installed SDK cannot build. It no longer assumes the solution file is `.sln`, since the .NET 10 SDK writes `.slnx`.
- **The skill picks the target first.** It reads `<TargetFramework>` or `global.json` when they exist, asks once when they don't, and never puts a .NET 10-only API into a .NET 8 translation.
- **A new playbook section (`patterns.md` §11) pairs each .NET 10 idiom with its .NET 8 form.** `CountBy` and `AggregateBy` replace the `Scripting.Dictionary` accumulator, `LeftJoin` replaces a `VLOOKUP` that tolerates a miss, and `Index`, extension properties, the `field` keyword and null-conditional assignment cover the rest. Both columns were compiled on their targets, and the .NET 10 column was confirmed to fail on .NET 8.
