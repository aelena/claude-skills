---
name: repo-badges
description: Detects a repository's CI, package registry, language, license, code quality, docs and community setup, then builds a grouped set of shields.io badges and inserts them into the README inside a managed block. Every badge is justified by a file in the repo, and dynamic badges are checked for a valid response. Use when the user asks to add badges or shields to a README, refresh or remove existing badges, or "badge up" a repo.
argument-hint: "[preview|minimal|full|update|remove] [--style <style>]"
license: MIT
compatibility: Any agent that can read and write files. Verifying badges needs network access to img.shields.io. The helper script is optional and needs bash.
metadata:
  author: aelena
  version: "1.0.0"
---

# repo-badges

Scan a repository, work out which shields.io badges it has earned, and insert them into the README as a grouped block. Prefer dynamic badges, which update themselves from the live service, and use static ones only where no live endpoint exists.

## Modes

In Claude Code the command is `/repo-badges`; elsewhere the user asks in plain language.

| Argument | Behavior |
|---|---|
| *(none)* | Detect and insert priority 1 and 2 badges |
| `preview` | Show the badge Markdown; change no file |
| `minimal` | Priority 1 only: build status, version, license |
| `full` | Every applicable badge, including activity metrics |
| `update` | Re-detect and refresh the managed block, leaving manual badges alone |
| `remove` | Delete the managed block |
| `--style <style>` | `flat` (default), `flat-square`, `plastic`, `for-the-badge`, `social` |

## Helper script (optional)

`scripts/detect.sh` lists the config files and manifests that the detectors look for. When this skill is installed on disk, run it with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/detect.sh"`). Otherwise find the same files with your own file tools, guided by the detector files.

## Workflow

1. **Read the README** (`README.md`, `readme.md`, `README.rst` or `README`). If there is none, ask whether to create one. Note any existing badges: a block between `<!-- badges-start -->` and `<!-- badges-end -->`, or consecutive image links near the top.

2. **Establish `owner/repo`.** Run `git remote get-url origin`. If that gives nothing, use the `repository` field of the manifest, then links already in the README, then ask. Most dynamic badges need it, so do not continue on a guess.

3. **Detect.** Work through the detectors, reading each file as you reach its category:

   | Priority | Category | Detector | Looks for |
   |---|---|---|---|
   | 1 | Status | `detectors/ci.md` | GitHub Actions, GitLab CI, CircleCI, Travis, Jenkins, Azure Pipelines |
   | 1 | Package | `detectors/package.md` | npm, PyPI, crates.io, Maven, NuGet, RubyGems, Go, Packagist, Hex, pub.dev |
   | 1 | Meta | `detectors/meta.md` | license, top language, repo size, last commit |
   | 2 | Quality | `detectors/quality.md` | Codecov, Coveralls, Codacy, Code Climate, SonarCloud, linters |
   | 2 | Community | `detectors/community.md` | Discord, Slack, discussions, contributors |
   | 2 | Docs | `detectors/docs.md` | docs site, API docs, Storybook |
   | 3 | Activity | `detectors/activity.md` | stars, forks, issues, PRs, commit activity, downloads |

   For each badge record its category, priority, image URL, link target and the file that justifies it.

4. **Filter by mode** and **apply the style.** If existing badges share a style and the user named none, match it.

5. **Compose the block** using the grouping and ordering in `templates/layout.md`, wrapped in the markers:

   ```markdown
   <!-- badges-start -->
   [![CI](https://img.shields.io/github/actions/workflow/status/owner/repo/ci.yml?style=flat)](https://github.com/owner/repo/actions)
   <!-- badges-end -->
   ```

6. **Preview.** Show the block and a summary table of badge, category and the evidence for it. In `preview` mode stop here.

7. **Insert.** Show the diff before writing.
   - Markers present: replace what is between them.
   - Unmarked badges at the top: ask before replacing them.
   - Neither: insert after the first H1.

8. **Verify.** For each dynamic badge (an `img.shields.io` URL that is not `/badge/...`), fetch the same URL with `.json` appended to the path and read its `message` field. Report badge and message in a table. This is the only network access the skill makes; if the host has no network access, say verification was skipped.
   - `invalid` or `not found` on a repo or `LICENSE` pushed within the last hour is usually the shields.io cache, which clears by itself. Do not rewrite a correct URL because of it.
   - Exception: when the `LICENSE` file is uncommitted or arrived in the latest commit, use the static license badge from `detectors/meta.md` so it renders now, and note that `update` can switch it to the dynamic one later.
   - Any other failure means wrong parameters: fix them or drop the badge.

## Badge URL rules

- Base is `https://img.shields.io/`. Endpoint patterns are in `catalog/shields-endpoints.md`.
- Static form: `https://img.shields.io/badge/{label}-{message}-{color}`. In label and message, encode a space as `%20`, a hyphen as `--` and an underscore as `__`.
- Always set `?style=` so the row is uniform, and always wrap the image in a link: `[![alt](image-url)](target-url)`.
- Add `logo=` where a Simple Icons slug exists.
- Colours: `brightgreen`, `green`, `yellow`, `orange`, `red`, `blue`, `lightgrey`, or hex without `#`.

## Guardrails

- **Every badge needs evidence**: a config file, a manifest entry or an explicit request. No badge for a service the repo does not use.
- **Read names, never guess them.** The package name comes from the manifest and the workflow filename from `.github/workflows/`.
- **No hard-coded values** such as a version number where a dynamic endpoint exists.
- **Skip what you cannot resolve** and list it in the summary instead of inserting a dead badge.
- **Touch only the managed block.** Badges and content outside the markers belong to the user; change them only after an explicit yes.

## Reference files

- `detectors/*.md`: per-category detection rules and badge definitions
- `catalog/shields-endpoints.md`: shields.io endpoint reference
- `templates/layout.md`: grouping and ordering
- `examples/minimal-badges.md`, `examples/full-badges.md`: expected output
