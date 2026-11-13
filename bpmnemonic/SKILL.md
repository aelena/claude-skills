---
name: bpmnemonic
description: Translates BPMN 2.0 process diagrams (.bpmn, .bpmn20.xml) into Markdown, as a technical spec (specs.md) for engineers, a product requirements doc (prd.md) for stakeholders, or both. Covers actors, the happy path, alternative flows, exception flows and integration points, each traced back to its BPMN element ID. Use when the user asks to convert BPMN to a spec, generate a PRD from a process diagram, document a workflow from a .bpmn file, or says "bpmn to spec" or "flow to doc".
argument-hint: "[spec|prd|both|analyze] [path]"
license: MIT
compatibility: Any agent that can read files. The helper scripts are optional and need bash; parse-bpmn.sh uses xmlstarlet when it is installed.
metadata:
  author: aelena
  version: "1.0.0"
---

# bpmnemonic

Turn a BPMN 2.0 diagram into prose that matches it exactly: a `specs.md` for engineers, a `prd.md` for stakeholders, or both. The two come from the same diagram and differ in audience, vocabulary and which elements they emphasise.

## Modes

In Claude Code the command is `/bpmnemonic`; elsewhere the user asks in plain language. The first word selects the mode.

| Argument | Behavior |
|---|---|
| *(none)* | Inventory the file, recommend a format, confirm, then generate |
| `spec [path]` | Generate `specs.md` |
| `prd [path]` | Generate `prd.md` |
| `both [path]` | Generate both; each links to the other |
| `analyze [path]` | Report the element inventory and a complexity rating only; write nothing |

If no path is given and the project has exactly one `.bpmn` or `.bpmn20.xml` file, use it. If it has several, list them and ask.

## Helper scripts (optional)

`scripts/analyze-bpmn.sh` counts elements and rates complexity; `scripts/parse-bpmn.sh` extracts a structured listing. They save reading time on large diagrams and are never required. When this skill is installed on disk, run them with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/analyze-bpmn.sh" <file>`). When the skill was loaded without its files on disk, or there is no shell, read the XML directly; the steps below say what to collect.

## Workflow

1. **Read** the `.bpmn` file. It is XML. For tag names, attributes and how to follow flows, read `playbook/extraction.md`; for what an unfamiliar element means, `playbook/elements.md`.
2. **Inventory** the diagram:
   - process name, id and documentation
   - participants (pools), which become actors or external systems
   - lanes, which become roles
   - tasks of every type (user, service, send, receive, script, business rule, manual), which become numbered steps
   - events (start, end, intermediate, boundary), which become triggers, outcomes, timeouts and error catches
   - gateways (exclusive, parallel, inclusive, event-based), which become branch points
   - sequence flows and their condition expressions
   - message flows between pools, which become integration points
   - data objects, subprocesses and call activities
3. **Choose the format** if the user did not, using the table below, and confirm it.
4. **Walk the happy path.** From each start event to an end event, follow at every gateway the default flow, or else the branch whose condition reads as success. Write it as numbered steps, each naming the actor (lane) and the action (task name). If no branch is identifiably the success path, do not pick one silently: ask, or record it as an open question.
5. **Branch out.** Every other outgoing branch of a gateway on the happy path becomes an alternative flow (spec) or an edge case (PRD), numbered after the main flow and stating its condition.
6. **Catch exceptions.** Boundary events attached to tasks (error, timer, escalation) become exception flows. PRDs often omit them; specs must not.
7. **List integration points.** Each message flow between pools is an external contract in the spec and a dependency in the PRD.
8. **Render** from the matching template in `playbook/templates.md`. Check the draft against `playbook/pitfalls.md` before showing it.
9. **Preview, then write.** Show the document and ask before writing `./specs.md` or `./prd.md`. If the file exists, show a diff and ask before replacing it, since it may hold hand-written additions.

### Choosing the format

| Diagram has | Recommend |
|---|---|
| One pool, mostly user tasks, fewer than 10 elements | PRD |
| Several pools, message flows or error events | Spec |
| Subprocesses or call activities | Spec, and suggest translating each subprocess separately |
| A business rule task backed by a DMN table | Both: the PRD states the rule, the spec holds the table |
| Unclear | Both |

## Output rules

- **Trace every statement.** After each step, flow and integration point, add the source as an HTML comment: `<!-- bpmn:userTask id="UserTask_1a2b3c" -->`. This is what lets the document be updated when the diagram changes.
- **Never invent a flow.** If the diagram shows no path, write none. Put ambiguity in an "Open questions" section instead of resolving it by guesswork.
- **Flag unnamed elements.** A task with no `name` is a diagram defect. Write `[unnamed task: needs label]`, keep its id, and list it under open questions.
- **Summarise large DMN tables** and recommend a separate decision-table document; inline only the trivially small ones.
- **The `.bpmn` file is read-only.** This skill only writes Markdown.

For `analyze`, report: counts per element type, number of pools and lanes, number of gateways and boundary events, unnamed elements, a complexity rating (low, medium, high) with the reason, and the recommended format.

## Reference files

- `playbook/extraction.md`: reading BPMN XML and following flows
- `playbook/elements.md`: what each BPMN element means
- `playbook/templates.md`: the structure of `specs.md` and `prd.md`
- `playbook/pitfalls.md`: common mistakes when narrating a diagram
- `examples/01-approval.md`: a small approval flow rendered as both documents
- `examples/02-loan.md`: several lanes and gateways rendered as a spec
- `examples/03-errors.md`: timer and error events rendered as a spec

Read an example when the diagram resembles it; they show the expected level of detail.
