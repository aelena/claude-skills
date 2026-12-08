# poet-commit

A skill for coding agents that writes git commit messages as Japanese short-form poems: haiku, senryu, tanka and renga.

By default the poem is appended to a conventional commit subject line, so `git log --oneline` stays useful:

```
fix(api): clamp retry backoff to 30s ceiling

---

exponential dusk
the server, patient at last
counts to thirty, sleeps
```

## Use

In Claude Code: `/poet-commit`. In any agent: "commit this as a haiku".

| Argument | Effect |
|---|---|
| `haiku` · `senryu` · `tanka` · `renga` | Force a form. Otherwise it follows the number of files changed |
| `pure` | Poem only, no conventional subject line |
| `free` | Written from the mood of the change instead of its content |
| `--no-commit` | Print the message without committing |
| `--yolo` | Random form and mode, committed without a preview |

## What it will not do

- Stage files, amend, push or skip hooks, in any mode.
- Write a poem over a diff that looks like it contains secrets. It warns and offers a plain message.
- Commit without showing you the message first, unless you pass `--yolo`.

## Requirements

git and a shell. The token usage line after a commit appears only in Claude Code with the skill installed locally.

## Files

- `SKILL.md`: the instructions
- `forms.md`: syllable and structure rules per form
- `examples.md`: good and bad poetic commits
- `scripts/commit.sh`, `scripts/token_report.sh`: optional helpers

## Part of claude-skills

One of nine skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). This one has its own page, with examples, at [aelena.com/claude-skills/skills/poet-commit](https://aelena.com/claude-skills/skills/poet-commit/) ([en español](https://aelena.com/claude-skills/es/skills/poet-commit/)); the [website](https://aelena.com/claude-skills/) covers all nine and builds the install command for any subset.

## License

MIT
