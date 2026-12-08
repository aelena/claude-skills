---
name: seo-geo-audit
description: Audits a frontend codebase for classical SEO (titles, meta tags, semantic HTML, structured data, sitemaps) and for GEO, Generative Engine Optimization, meaning how easily language models can extract, cite and reason about the content. Reads HTML, JSX, TSX, MDX, Astro, Vue and Svelte source and produces a graded report card with file:line citations and concrete fixes, optionally as JSON, CSV or SARIF. Use when the user asks for an SEO audit, a GEO, AEO (answer engine optimization) or AI-visibility audit, an LLM-friendliness check, or a structured data review of a site's source code.
argument-hint: "[deep] [seo|geo] [fix] [path] [report.md] [json] [csv] [sarif] [live <domain>]"
license: MIT
compatibility: Any agent that can read files. The helper scripts are optional and need bash; CSV and SARIF export needs Python 3.8+. The live mode needs answer-engine tools supplied by the host.
metadata:
  author: aelena
  version: "1.1.0"
---

# seo-geo-audit

Audit a frontend repository for **classical SEO**, what a search crawler needs, and **GEO**, what a language model needs in order to extract, cite and reason about the content. The output is a report card with a grade per category, severities, `file:line` citations and a concrete fix for each finding.

**AEO**, answer engine optimization, is covered by the GEO checks rather than scored separately. The term usually means shaping pages so an engine can lift a direct answer (featured snippets, People Also Ask, voice assistants), and the sources disagree on where it ends and GEO begins. `checks/geo.md` lists the checks that serve it. When the user asks for an AEO audit, run the GEO half as usual and lead the summary with those findings.

Most checks here are judgement, not pattern matching. A scanner can tell that a meta description exists; this audit says whether it is a good one, and whether a paragraph could be quoted by an answer engine without its surrounding page.

## Modes

In Claude Code the command is `/seo-geo-audit`; elsewhere the user asks in plain language. The audit reads source from disk in the current working directory.

| Argument | Behavior |
|---|---|
| *(none)* | SEO and GEO over root-level files and key routes, about 30 files |
| `deep` | Every route and page discoverable in the repo |
| `seo` · `geo` | That half only |
| `fix` | After the audit, propose an edit for each high-severity finding and ask before each one |
| `<path>` | Audit that directory instead of the cwd |
| `<name>.md` | Write the report to that file instead of showing it inline |
| `json` | Also write `seo-geo-audit.json`, the canonical machine-readable result |
| `csv` | Also write `seo-geo-audit.csv`, one row per occurrence (implies `json`) |
| `sarif` | Also write `seo-geo-audit.sarif` for GitHub code scanning (implies `json`) |
| `live <domain>` | Add the live answer-engine check described below |

Arguments combine: `deep geo report.md`, `deep json csv sarif`. The Markdown report is always produced; the other formats are additions.

An argument that is neither a known mode nor an existing directory is an error. Say so and stop. In particular a bare domain name is not a target: without `live`, this skill audits source code and fetches nothing, and quietly auditing the cwd instead would look like a successful run over the wrong site.

## Helper scripts (optional)

The scripts in `scripts/` speed up discovery and extraction. When this skill is installed on disk, run them with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/discover.sh" <framework> [repo-root]`); each accepts the repo root as its last argument. When the skill was loaded without its files on disk, or there is no shell, do the same steps with your own search and read tools; the workflow says what each one collects.

## Workflow

1. **Detect the framework** from `package.json`: `next`, `astro`, `nuxt`, `@sveltejs/kit`, `@remix-run/*`, `gatsby`, `vue`, `vite`, else plain HTML. The framework decides where pages live (`app/`, `pages/`, `src/routes/`, `src/pages/`, `content/`), and the same folder name means different things in different frameworks, so do not assume.
2. **Discover** the content sources (`scripts/discover.sh`): pages, layouts, content collections, `robots.txt`, sitemaps. Skip build output: `dist/`, `build/`, `.next/`, `out/`, `.nuxt/`.
3. **Extract** head content and structured data (`scripts/extract-head.sh`, `scripts/find-jsonld.sh`). In component frameworks look for `<Head>`, `<Helmet>`, Next.js `metadata` and `generateMetadata` exports, Astro frontmatter and Nuxt `useHead`. Check for AI-discovery files (`scripts/check-ai-files.sh`): `llms.txt`, `llms-full.txt`, `ai.txt`, `ai-plugin.json`.
4. **Run the checks** in `checks/seo.md` and `checks/geo.md` over what you extracted. Each check has an ID, a severity and a pass condition. Record every occurrence with its `file:line`.
5. **Score citability** for 3 to 5 representative content blocks per audited route with the rubric in `checks/citability.md`. Report the median and the per-block scores.
6. **Rate `robots.txt` against the AI crawler tiers** in `checks/ai-crawlers.md` (finding GEO-003).
7. **Score each category** by the rules in `checks/scoring.md`: a 0 to 100 score and a letter grade, where the score must be reproducible from the listed findings.
8. **Render** the report from `templates/report-card.md`.
9. **Other formats.** Write the canonical JSON first, conforming to `schema/audit-result.schema.json`, then derive the rest: `python "${CLAUDE_SKILL_DIR}/scripts/render-formats.py" seo-geo-audit.json --csv --sarif`. Never write CSV or SARIF by hand; deriving them keeps the three files in agreement. The script validates the scoring first. If it refuses, the audit is wrong (a deduction that is not on the ladder, a score that does not follow from its findings), so correct the JSON instead of passing `--no-validate`. Without Python, write the JSON only and say the other formats need it.
10. **`fix` mode.** For each high-severity finding show the proposed edit and apply it only after a yes. For missing JSON-LD, start from the matching template in `schema/`, fill every placeholder from the page source, and never leave a `{{PLACEHOLDER}}` in inserted code. If a value cannot be found in the source, ask for it.

## Report format

Follow `templates/report-card.md`. Every report has, in order: a summary with the overall grade and the three fixes that matter most; a grade and score per category; findings grouped by category and sorted by severity, each with its ID, severity, deduction, `file:line` occurrences and the fix; the citability scores; and what was not audited and why. Mark each finding whose ID is in the AEO list in `checks/geo.md` with `· AEO` after its title; the marker is for readers and changes no score. `examples/good-site-report.md` and `examples/bad-site-report.md` show the expected depth.

## Live answer-engine check (`live <domain>`, optional)

The source audit predicts how answer engines will treat the site. This mode checks what they do today. Run it only when the user asks for it and the host provides tools that return answer-engine data: ChatGPT or Perplexity answers, or Google AI Overviews. On Agensi these are hosted tools that the user approves and pays for per call.

1. Agree on 3 to 5 questions a customer would put to an answer engine. Propose them from the site's page titles and headings and let the user edit the list.
2. Say which tools you will call, how many calls that is, and that each may be charged. Proceed after a yes.
3. For each question and engine, record whether the domain is cited, which other domains are, and what the cited pages have in common (a direct answer near the top, a table, a dated statistic, schema markup).
4. Add a **Live visibility** section to the report after the scored categories, tying each gap to the audit finding that would close it.

Live results are evidence and are not scored: leave the category scores and the JSON result as the source audit produced them. If the host has no such tool, say so and skip the section. Do not scrape the engines directly and do not estimate what they would answer.

## Guardrails

- **Read-only unless `fix` is given**, and then one confirmed edit at a time.
- **Audit source, not the live site.** Rendering, performance and Core Web Vitals belong to Lighthouse and PageSpeed. Only the `live` mode reaches the network, and only through host-provided tools.
- **Leave policy files alone.** `robots.txt`, `noai` directives and `llms.txt` record decisions that belong to the site's owners. Report on them; change them only on an explicit request.
- **Cap deep audits** at about 500 files. Beyond that, report the count and ask before continuing.
- **Recommend only what exists.** If the `llms-txt` skill is available and `llms.txt` is missing, suggest it. Do not point to companion audits (accessibility, performance) that this skill does not provide.

## Reference files

- `checks/seo.md`: the classical SEO checks with IDs and severities
- `checks/geo.md`: the GEO checks
- `checks/citability.md`: the five-dimension rubric for content blocks
- `checks/ai-crawlers.md`: AI crawlers by tier, with allow and block rationale
- `checks/scoring.md`: how findings become scores and grades
- `templates/report-card.md`: the report template
- `schema/*.json`: JSON-LD templates for `fix` mode; `schema/audit-result.schema.json` is the JSON result shape and `schema/README.md` explains both
- `examples/`: a report on a well-optimised site and one on a typical new site
