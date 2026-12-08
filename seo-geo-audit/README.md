# seo-geo-audit

A [Claude Code](https://code.claude.com/docs/en/skills) skill that audits a frontend codebase for both **classical SEO** (meta tags, semantic HTML, structured data, sitemaps) and **GEO** — Generative Engine Optimization.

**What is GEO?** The things *language models* care about when they read your content. As AI-powered search (ChatGPT, Perplexity, Google AI Overviews) increasingly surfaces web content, your site needs to be readable not just by crawlers but by LLMs. GEO checks whether your content is easy for a model to extract, cite, and reason about — structured data, clear headings, `llms.txt`, FAQ schemas, and more.

**And AEO?** Answer engine optimization means shaping pages so an engine can lift a direct answer: featured snippets, People Also Ask, voice assistants. It overlaps GEO almost entirely, and the sources disagree on where one ends, so it is covered by the GEO checks rather than scored twice. The answer-extraction checks (FAQ and HowTo schema, question-shaped headings with a direct answer, definition openings, real lists and tables) are marked `· AEO` in the report, and asking for an "AEO audit" leads with them. The list is in `checks/geo.md`.

The novel value here is GEO. Classical SEO scanners have existed for years. But "is my site LLM-friendly?" is a question only Claude can really answer — because Claude is the consumer. The skill outputs a markdown report card with severities, `file:line` citations, and concrete fixes.

## What it produces

This is an example:

---

# Audit report — example.dev

## Score

| Category | Grade | Score | Findings |
|---|---|---|---|
| SEO  | A   | 92/100 | 0 high · 2 medium · 4 low |
| GEO  | A-  | 88/100 | 0 high · 3 medium · 2 low |

## Top fixes (highest leverage first)

### 1. GEO-008 — FAQ pages lack `FAQPage` schema  · *medium*
**Where:** `src/pages/faq.astro:1`
**What's wrong:** The FAQ page renders questions and answers as plain markdown headings...
**Fix:** [concrete code snippet]
...

---

See `examples/good-site-report.md` and `examples/bad-site-report.md` for full sample outputs.

## Install

From a clone of [claude-skills](https://github.com/aelena/claude-skills):

```bash
./install.sh seo-geo-audit              # macOS / Linux: symlinks the skill
```

```powershell
.\install.ps1 -Skills seo-geo-audit     # Windows: copies the skill
```

Or copy this directory to `~/.claude/skills/seo-geo-audit/`. Restart Claude Code, then from inside any frontend repo:

```
/seo-geo-audit
```

…or say "audit this site for SEO" / "is this LLM-friendly".

## Invocation cheatsheet

`/seo-geo-audit` is the only slash command; Claude Code takes it from the skill's
directory name. Elsewhere, ask in plain language: "audit this site for SEO", "is
this LLM-friendly".

The argument is a **mode**, not a target. The skill reads source from disk and
audits the current directory unless you give it a path. A bare domain name is
not a valid argument; only `live <domain>` reaches the network.

| You say | What happens |
|---|---|
| `/seo-geo-audit` | Standard audit of the current repo: SEO + GEO |
| `/seo-geo-audit deep` | Walk all routes/pages |
| `/seo-geo-audit seo` | Classical SEO only |
| `/seo-geo-audit geo` | GEO only |
| `/seo-geo-audit fix` | Audit, then propose concrete file edits |
| `/seo-geo-audit report.md` | Write the report to a file |
| `/seo-geo-audit ../other-site` | Audit that path instead of the current directory |
| `/seo-geo-audit json` | Also write the canonical machine-readable result |
| `/seo-geo-audit csv` | Also write a flat CSV, one row per occurrence |
| `/seo-geo-audit sarif` | Also write SARIF for GitHub code scanning |
| `/seo-geo-audit live example.com` | Also check whether answer engines cite the domain today (needs host-provided answer-engine tools) |

Modes combine: `/seo-geo-audit deep geo report.md`, or
`/seo-geo-audit deep json csv sarif`.

## Machine-readable output

The markdown report is always produced. Any combination of `json`, `csv` and
`sarif` can be requested alongside it.

**JSON is the only authored artifact.** CSV and SARIF are derived from it by
`scripts/render-formats.py`, so the three cannot drift apart — a report that
says B+ while the data says 71 is not a possible state. The shape is pinned in
`schema/audit-result.schema.json`.

| Format | Shape | Good for |
|---|---|---|
| `json` | Scores with denominators, findings with `file:line`, plus `unverified` and `not_applicable` | Diffing runs, comparing sites, feeding anything else |
| `csv` | One row per occurrence, with grade and score denormalized onto each row | Pivot tables, sharing with people who want a spreadsheet |
| `sarif` | SARIF 2.1.0 | GitHub code scanning — findings appear in the Security tab and as PR annotations |

SARIF has no concept of a category score, so grades are mirrored into run
properties and the JSON stays authoritative. Unverified checks ship as SARIF
notes, never as errors: they are not failures, and should not gate a merge.

The renderer validates before it writes, and refuses on failure:

```
$ python scripts/render-formats.py audit.json --csv --sarif
render-formats: audit.json failed validation (2 problems):
  - SEO-007: deduction -3 does not match the ladder -- severity high
    with 1 occurrence(s) is -8 (see checks/scoring.md)
  - seo score is 71 but its findings sum to -40, giving 60

Nothing was written.
```

That check enforces `checks/scoring.md` mechanically rather than trusting the
model to have applied it: a check ID charged more than once, a deduction off
the severity ladder, a grade outside its band, a score that does not reproduce
from its own findings, or a check listed as both a finding and not-applicable.

## What it audits

The skill auto-detects the framework from `package.json` and finds the right files:

- **Next.js** (App Router and Pages Router)
- **Astro**
- **Nuxt**
- **SvelteKit**
- **Remix**
- **Gatsby**
- **Vue (vanilla)**
- **Plain HTML**

Then it runs:

- **30 classical SEO checks** (titles, descriptions, canonicals, viewport, semantic landmarks, alt text, robots, sitemaps, OG/Twitter tags, anti-patterns)
- **37 GEO checks** (llms.txt, JSON-LD coverage, FAQ/HowTo/Article schema, content scannability, citation density, code-as-screenshots, server-side rendering, ...)

See `checks/seo.md` and `checks/geo.md` for the full lists.

## What's in the box

```
seo-geo-audit/
├── SKILL.md
├── checks/
│   ├── seo.md            ← classical SEO checklist
│   ├── geo.md            ← GEO checklist (the novel checks)
│   ├── citability.md     ← five-dimension rubric for content blocks
│   ├── ai-crawlers.md    ← AI crawlers by tier, for robots.txt
│   └── scoring.md        ← severity-to-points rubric
├── templates/
│   └── report-card.md    ← markdown report template
├── scripts/
│   ├── discover.sh       ← framework-aware file discovery
│   ├── extract-head.sh   ← pull <head> content
│   ├── find-jsonld.sh    ← extract JSON-LD blocks
│   ├── check-ai-files.sh ← llms.txt, llms-full.txt, ai.txt, ai-plugin.json
│   └── render-formats.py ← derive CSV and SARIF from the JSON result
├── schema/               ← JSON-LD templates for fix mode, and the result schema
└── examples/
    ├── good-site-report.md
    └── bad-site-report.md
```

## Safety

- **Read-only** by default. `fix` mode previews every edit and asks before applying.
- **Source repo only.** Rendering, performance and Core Web Vitals are Lighthouse territory. Only `live` reaches the network, and only through tools the host provides.
- **Never modifies** `robots.txt`, `noai` meta, or `llms.txt` without explicit user request.

## Part of claude-skills

One of nine skills in [aelena/claude-skills](https://github.com/aelena/claude-skills). This one has its own page, with examples, at [aelena.com/claude-skills/skills/seo-geo-audit](https://aelena.com/claude-skills/skills/seo-geo-audit/) ([en español](https://aelena.com/claude-skills/es/skills/seo-geo-audit/)); the [website](https://aelena.com/claude-skills/) covers all nine and builds the install command for any subset.
