---
name: llms-txt
description: Generates, updates and validates an llms.txt file at the root of a repository following the llmstxt.org format, a curated index that tells language models which docs matter and in what order. Can also build llms-full.txt with the linked docs concatenated. Use when the user asks to create an llms.txt, make a repo LLM-friendly, generate an LLM index, or check or refresh an existing llms.txt.
argument-hint: "[full|validate|update]"
license: MIT
compatibility: Any agent that can read and write files. The helper scripts are optional and need bash.
metadata:
  author: aelena
  version: "1.0.0"
---

# llms-txt

Create a high-quality `llms.txt` at the root of a repository, following the [llmstxt.org](https://llmstxt.org/) proposal: the project name, a one-sentence summary, and the canonical docs in priority order, small enough to fit in a model's context.

## Modes

In Claude Code the command is `/llms-txt`; elsewhere the user asks in plain language.

| Argument | Behavior |
|---|---|
| *(none)* | Generate `llms.txt` at the repo root |
| `full` | Also generate `llms-full.txt`: the full text of every linked local doc |
| `validate` | Check an existing `llms.txt` and report problems; change nothing |
| `update` | Refresh an existing `llms.txt` from the current repo, keeping manual edits |

## Helper scripts (optional)

`scripts/discover.sh` lists candidate files and `scripts/validate.sh` lints a finished `llms.txt`. When this skill is installed on disk, run them with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/discover.sh"`). When the skill was loaded without its files on disk, or there is no shell, do the same steps with your own file tools; the workflow says what each one covers.

## Workflow

1. **Discover candidates.**
   - metadata: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Gemfile`, `*.csproj` and similar
   - root documents: `README*`, `CHANGELOG*`, `CONTRIBUTING*`, `ARCHITECTURE*`, `LICENSE`
   - everything under `docs/` (`.md`, `.mdx`, `.rst`)
   - other Markdown two or three levels deep

   Skip `.git/`, `node_modules/`, `vendor/`, `target/`, `build/`, `dist/`, anything gitignored, and anything that looks like a secret (`.env*`, `*.pem`, `*key*`, `credentials*`, `*.secret`). Mention skipped secret-like files to the user.

2. **Read and synthesise.** From the README and the main metadata file take:
   - the project name (manifest `name`, else the README H1)
   - a one-sentence summary (manifest `description`, else the README's first paragraph)
   - one or two paragraphs of context with no headings

3. **Categorise** the candidates into H2 sections. Defaults:
   - **Docs**: primary user-facing documentation
   - **Examples**: samples, tutorials, quickstarts
   - **API Reference**: generated or hand-written API docs
   - **Optional**: changelog, contributing guide, RFCs, internal notes

   `## Optional` has a defined meaning in the format: a model short on context may skip it. Put everything non-essential there and nothing essential.

4. **Write the draft** in exactly this shape (the full rules are in `format.md`):

   ```markdown
   # Project Name

   > One-sentence summary.

   One or two paragraphs of context, no headings.

   ## Docs
   - [Title](docs/getting-started.md): why a model should read this

   ## Optional
   - [Changelog](CHANGELOG.md): release history
   ```

5. **Validate.** Check: exactly one H1 and it is the first line; a blockquote summary directly after it; no heading deeper than H2; every list item is `- [Title](url)` or `- [Title](url): description`; every relative link resolves to a file that exists; no duplicate links. Fix and re-check until clean.

6. **Preview, then write.** Show the file and ask before writing `./llms.txt`. If one exists, show a diff and ask before replacing it.

7. **`full` only:** write `llms-full.txt` with the content of each linked local file in order, each preceded by `# File: <path>`. Report its size; if it exceeds roughly 100k tokens, say so and suggest trimming the Optional section from it.

### `update`

Treat the existing file as curated. Keep its section names, order and hand-written descriptions. Add links for new docs, remove links whose target no longer exists, and refresh the summary only if the README's changed. Show the diff before writing.

### `validate`

Run the checks in step 5 against the existing file and report each problem with its line number and a fix. End with one line: valid, or the number of errors.

## Style of the generated file

- The H1 is the project name and nothing else.
- The summary is one factual sentence in the present tense, with no marketing language.
- Each description is one line of about twelve words that says why the file matters, not what it literally contains.
- Order within a section is by importance, because a model may stop reading partway.
- No emojis, no nested lists, no decorative Markdown.
- Relative paths for files in the repo; absolute URLs only for external resources.

## Guardrails

- Link only to files that exist in the repo or URLs already written in the README or manifest. Never guess a homepage or docs URL.
- Never index a secret-like, gitignored or build-output file.
- Never replace an existing `llms.txt` without showing the diff and getting a yes.

## Reference files

- `format.md`: the llmstxt.org format in detail, with edge cases. Read it before generating if the repo is unusual (monorepo, docs site, no README).
