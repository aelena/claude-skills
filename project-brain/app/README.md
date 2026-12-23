# Brain companion app

A small local web app for reading a project brain beside a terminal. It shows the questions, the dependencies, the assessment findings, the calendar, the roadmap if there is one, the decisions, the daily log and every other Markdown file, with links between them.

It is read-only. The Markdown files are the single source of truth; the app has no database and never writes to the brain.

## Run

From the working folder (the one that holds `brain/` and `app/`):

```
python app/server.py --open
```

Then use http://127.0.0.1:8765/ . Or double-click `app/run.cmd` (Windows) or run `app/run.sh`, which start the server and open the browser.

| Option | Meaning |
|---|---|
| `--port 8800` | Port on 127.0.0.1. Default 8765. |
| `--brain <path>` | Brain folder. Default `../brain` next to the app. |
| `--open` | Open the browser when the server is up. |
| `--verbose` | Log every request. |

Needs Python 3.9 or later and nothing else: no install, no build, no network. Stop it with Ctrl+C.

## Settings: `brain/brain.json`

The title, labels and a few file names come from `brain.json`, written by `init`:

```json
{
  "title": "Acme fleet-telemetry",
  "subtitle": "Project brain",
  "owner": "Lead",
  "client": "Acme",
  "dependencies_file": "dependencies.md",
  "dependencies_label": "Acme dependencies",
  "log_dir": "log",
  "log_label": "Log",
  "people": ["Lead", "Sponsor", "Domain owner", "Acme", "Claude"]
}
```

Every key is optional. Without the file, the title is the name of the folder that holds the brain, the dependency register is `dependencies.md`, and the log folder is `log/`, or `bitacora/` if that is the one that exists. `people` sets the order of the groups in the Questions view; names in a question's `for` that are not in the list are shown as written. A change to `brain.json` is picked up on the next refresh.

## Views

1. **Today.** What needs attention: questions by person and status, open or ready questions marked high, dependencies that are late or unconfirmed (soonest needed first), findings by severity, the current calendar stage with its next activities and what each waits for, the latest log day, the last five decisions, recently modified files.
2. **Calendar.** Stages as sections, activities as cards. Each "Waits for" reference is a chip that links to the question, dependency or activity and shows its status in words and colour. An activity is `waiting` while any of those is unresolved, `clear` otherwise, or `done` / `under way` when its own text says so.
3. **Questions.** Grouped by who must answer. Filters for person, status, priority and free text. Click a row for the body. "Copy as message" per person puts the ticked questions (or, with none ticked, all `open` and `ready` ones) on the clipboard as numbered plain text with IDs, and shows the text so it can be checked before sending.
4. **Dependencies.** Grouped by the file's `##` sections, with team, needed, blocks, status and fallback. The same "Copy as message" for a batch to the client.
5. **Assessment.** Findings from every file in `assessment/`, with filters for severity, confidence, file, area and text. Click a row for Symptom, Diagnosis, Why it matters, the evidence and a link to the source review. "Report view" renders the whole assessment as one page with a print stylesheet.
6. **Decisions.** Newest first, with a text filter.
7. **Log.** Days newest first. Prompts are shown as marked blocks, apart from the rest.
8. **Library.** Every `.md` and `.txt` file as a tree, rendered when clicked, with front matter, last-modified time and a table of contents for long files.

If the brain has a `roadmap.md`, a **Roadmap** view follows Today in the sidebar, and Today gets a card for it. Without the file neither appears. It shows outcomes by milestone, each with its state and what holds it, what holds the most, the longest chain, and any disagreement with the calendar, the questions or the dependencies. Filters for kind (if used), state and text; "Board" groups by state, "Dependency map" draws what each depends on.

Also:

- **Search** (the box in the sidebar): case-insensitive, every word must be on the same line; results link to the item or to the file and heading.
- **Cross links.** `Q12`, `D4`, `REPO-03` and the like become links wherever they appear, when such an item exists. Relative Markdown links and bare `path/file.md` mentions become links into the Library when the file exists. Links that point outside the brain are shown dashed, not as links.
- **URLs.** Every view and filter is in the address, for example `#/questions/Q5`, `#/questions?who=Sponsor&status=open`, `#/calendar/12`, `#/assessment?severity=critical`, `#/assessment/report`, `#/library/codebase/testing.md?h=summary`.
- **Keyboard.** `/` focuses search. `g` then `t` Today, `c` Calendar, `q` Questions, `d` Dependencies, `a` Assessment, `e` Decisions, `j` Log, `l` Library, `r` Roadmap (if there is one). `?` shows the list.
- **Refresh.** The page asks `/api/version` every four seconds and reloads the current view in place when any brain file changed. Scroll position, open rows and filters are kept.
- **Theme.** Follows the system; the button in the sidebar switches between auto, light and dark.

Ticked rows, the theme and collapsed Library groups are kept in the browser's localStorage only.

## Formats it relies on

The shapes are defined in `brain/FORMAT.md`. The app is lenient where `scripts/check.py` is strict:

- The separator after the ID may be `·`, `-`, `:`, `.` or nothing. Field keys may be in any case. One blank line between the heading and the fields is accepted.
- A status, priority or severity outside the lists in FORMAT.md is shown as written and filed under `other`. Text after the keyword is allowed (`late (slipped 2027-04-10)`).
- `—`, `-`, `?`, `n/a` and `TBD` all mean "unknown".
- A `### ` heading inside a fenced code block is not an item.
- Text in an item file that belongs to no item is kept and shown as notes.
- Files are read as UTF-8; a BOM and CRLF line endings are accepted. A file that vanishes or is half-written during a read counts as empty for that request; the next refresh picks it up.

Known limits of the reference matching:

- `Q1` to `Q4` are also calendar quarters. "Q4 results" links to question Q4 if it exists.
- In "Waits for", a bare number is an activity. References are split at commas outside brackets. Anything that is not an ID or a number is shown as a text chip and counts as open.
- A roadmap need written as text ("scores from the analyst") has no status anywhere and counts as open until it is taken off the line.
- An activity counts as `done` only if its own text says "Done" at the start of a sentence; the format has no status field for activities.
- "Needed" values are ordered by how soon they bite: now or kickoff, week N, month N, an ISO date, a month name (the next such month), then anything else.

## Layout

```
app/
  server.py        HTTP server and JSON API (127.0.0.1 only, GET and HEAD only)
  brain.py         Brain: reads the folder and brain.json, resolves references, builds each payload
  roadmap.py       outcome states, blockers, longest chain, disagreements; also prints the roadmap in the terminal
  parsers.py       pure parsers: items, calendar, decisions, sections, path checks
  mdrender.py      Markdown to HTML renderer
  static/          index.html, app.js, app.css
  tests/           unittest suites and a fictional fixture brain
  run.cmd, run.sh
```

API, all GET, all JSON: `/api/version`, `/api/config`, `/api/refs`, `/api/overview`, `/api/roadmap`, `/api/calendar`, `/api/questions`, `/api/dependencies`, `/api/assessment`, `/api/assessment/report`, `/api/decisions`, `/api/log`, `/api/library`, `/api/file?path=`, `/api/search?q=`.

## Tests

From the skill folder (or the working folder, if the tests were copied there):

```
python -m unittest discover -s app/tests
```

They cover the parsers (items, findings, "Waits for" references, decisions, front matter, path traversal), the settings and the `bitacora/` fallback, the roadmap (states, and each disagreement provoked on purpose), the renderer (nested lists, tables, code fences holding Markdown, HTML escaping, link schemes) and the server end to end against `tests/fixtures/brain`. The browser side has no automated tests.

## Design decisions

- **Read-only.** Editing happens in the Markdown files, by hand or in the terminal session. The app cannot corrupt the brain, and the brain's git history stays the only history.
- **No dependencies.** Python standard library on the server; plain HTML, CSS and JavaScript on the client; no CDN, no npm, no build step. It runs offline and will still run at the end of the engagement.
- **Markdown is rendered on the server**, in `mdrender.py`, so the renderer is unit-tested and the client only inserts HTML the server has escaped. Raw HTML in a Markdown file is shown as text, never executed. Links are limited to `http`, `https`, `mailto` and files inside the brain.
- **Local only.** The server binds to 127.0.0.1, refuses requests whose Host header is not local, serves only `.md` and `.txt` files under the brain root, rejects `..`, absolute paths and drive letters, and sends a Content-Security-Policy that allows only its own scripts and styles.
- **No cache to go stale.** Each request compares file times and sizes with the last one and re-parses when anything changed.
- **Status is never colour alone.** Every badge and chip carries the word.
