# {{PROJECT}}: project brain

Private working repository of {{OWNER}}. It holds the persistent context for the engagement: what has to be delivered, what is known so far, what is waiting on whom, and a log of how the work moved day by day.

It is not the product. The product code is kept separately ({{PRODUCT_REPO}}). Nothing here is deployed anywhere.

**Confidential.** It holds working notes about {{CLIENT}} and other people, and an assessment may name security weaknesses with file and line. Keep the repository private.

## What is in here

```
CLAUDE.md     Standing rules for the Claude Code sessions that maintain this brain
brain/        The brain: small linked Markdown nodes, one topic each
app/          Companion web app to browse the brain (local, read-only), if installed
```

The folder this repository sits in may also hold client documents, data and archives. Those are deliberately not tracked; see `.gitignore`.

## The brain

Start at `brain/00_INDEX.md`. Item formats are in `brain/FORMAT.md`; settings in `brain/brain.json`.

## Companion app

If `app/` is present: `python app/server.py --open`, then http://127.0.0.1:8765/. Read-only; standard library only.

Created {{DATE}} with the `project-brain` skill.
