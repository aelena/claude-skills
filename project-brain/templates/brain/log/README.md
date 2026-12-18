# Daily log

One file per worked day, named `YYYY-MM-DD.md`. It keeps the context of each day small without losing the history: a session reads today's file and, if needed, yesterday's; nothing older unless a task points there.

Each file:

```
# Log YYYY-MM-DD (Weekday)

## Prompt 1 ({{OWNER}}, verbatim)

> The prompt exactly as written, typos included.

**Response:** one line on what Claude did with it.

## Done

## Decided today

## Open at end of day
```

- **Prompts verbatim.** Only the directional ones: long prompts, prompts that change scope, priorities or rules. Short operational requests ("run the tests") are not logged.
- **Done.** Past tense and specific, with paths and commit hashes.
- **Decided today.** One line each, or a pointer to the rows dated today in `decisions.md`; the decision itself lives there.
- **Open at end of day.** What the next session should pick up first.

`scripts/new_day.py` creates today's file and appends a prompt with the next number.
