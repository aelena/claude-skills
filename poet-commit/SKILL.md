---
name: poet-commit
description: Composes git commit messages as Japanese short-form poems (haiku, senryu, tanka, renga), by default appended to a conventional commit subject line and grounded in the staged diff. Picks the form from the size of the change, previews before committing and never stages, amends or pushes. Use when the user asks for a poetic or haiku commit message, says "commit as a haiku", "make this commit a poem" or "tanka commit".
argument-hint: "[haiku|senryu|tanka|renga] [pure] [free|grounded] [--no-commit] [--yolo]"
license: MIT
compatibility: Needs git and a shell. The token usage report works only in Claude Code with the skill installed on disk.
metadata:
  author: aelena
  version: "1.0.0"
---

# poet-commit

Turn a `git commit` into a small poem without losing the information a commit message owes its readers.

## Modes

In Claude Code the command is `/poet-commit`; elsewhere the user asks in plain language. Arguments combine: `tanka grounded`, `renga pure`.

| Argument | Behavior |
|---|---|
| *(none)* | Form chosen by diff size, hybrid message, grounded, preview before commit |
| `haiku` · `senryu` · `tanka` · `renga` | Force that form |
| `pure` | Poem only: its first line is the subject, the rest is the body |
| `grounded` | The poem's imagery comes from the diff (default) |
| `free` | Written from the mood of the change, not its content |
| `--no-commit` | Print the message; do not commit |
| `--yolo` | Random form, random grounded or free, random pure or hybrid, and commit without a preview |

"stop poet", "normal commits" or "no more poems" turns the skill off for the rest of the session.

### Form by diff size

Count the files in `git diff --staged --name-only`:

| Files | Form |
|---|---|
| 1 | haiku (5-7-5), or senryu when the change is a bug fix or about human error |
| 2 to 4 | tanka (5-7-5-7-7) |
| 5 or more | renga: one 5-7-5 stanza per logical concern, then a closing 7-7 |

## Workflow

1. **Read the change.** Run `git status --short`, `git diff --staged --stat`, then `git diff --staged`. If nothing is staged, do not commit: say so, and offer to print a poem for the unstaged diff. If there is no diff at all, stop.
2. **Check for secrets** (see Guardrails) before writing anything.
3. **Summarise** the change to yourself in one sentence and pick a *kigo*: one concrete technical motif from the diff (cache, retry, boundary, migration) to anchor the poem.
4. **Pick form and mode** from the arguments, else from the table. With `--yolo`, randomise.
5. **Write the poem** by the rules in `forms.md`. Count the syllables of every line and revise until they are right.
6. **Assemble the message.**
   - Hybrid (default): a conventional subject line `type(scope): summary`, a blank line, `---`, a blank line, the poem.
   - Pure: the poem alone.
7. **Preview and confirm.** Show the message and wait for a yes. Only `--yolo` skips this.
8. **Commit** with the message passed on stdin, so no quoting can mangle it:

   ```bash
   git commit -F - <<'EOF'
   <message>
   EOF
   ```

   When the skill is installed on disk, `scripts/commit.sh` does the same and reads the message from stdin (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/commit.sh"`).
9. **Report** the short hash and subject. In Claude Code with the skill on disk, also run `bash "${CLAUDE_SKILL_DIR}/scripts/token_report.sh" ${CLAUDE_SESSION_ID}` and print its one line; it reads this session's own usage record. Anywhere else, skip the token report without comment.

## The poem

- Syllable counts are exact, in natural English syllables rather than Japanese morae.
- One concrete image per stanza. "Code" and "system" are abstractions; use them only if they earn the place.
- Include a turn (*kireji*): a dash, a colon or a line break on which the poem pivots.
- No emojis, no Markdown and no quotation marks inside the poem.
- Grounded: the kigo comes from the diff, and the poem claims nothing technical the diff does not show.
- Free: anything, as long as the tone fits the change. No love poem for a security patch.

Example (hybrid, grounded haiku for a retry fix):

```
fix(api): clamp retry backoff to 30s ceiling

---

exponential dusk
the server, patient at last
counts to thirty, sleeps
```

More, including poems that fail and why, are in `examples.md`.

## Guardrails

- **The user owns the index.** Never stage files.
- **Commits only.** Never `--amend`, `--no-verify` or `git push`, in any mode. `--yolo` is reckless about form, not about git.
- **Secrets end the poetry.** If the staged diff touches `.env*`, `*.pem`, `*key*`, `credentials*` or `*.secret`, or contains a line matching `(api[_-]?key|secret|password|token)\s*[:=]` (case-insensitive), warn the user and offer a plain conventional message instead, still with confirmation. This applies under `--yolo` too.
- **A failing pre-commit hook is a result, not an obstacle.** Report its output and stop.

## Reference files

- `forms.md`: syllable and structure rules for each form. Read it before writing any form other than haiku.
- `examples.md`: good and bad poetic commits
