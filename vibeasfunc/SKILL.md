---
name: vibeasfunc
description: Translates legacy VBA (Excel macros, Word automation, Access modules) into idiomatic functional C# on .NET 10, or .NET 8 when the deployment is pinned. Separates a pure, testable core from the I/O boundary, replacing loops with LINQ, error codes with Result types and mutable state with immutable records. Use when the user asks to modernize VBA, convert an Excel macro to C#, port an .xlsm to a .NET app, rewrite a Sub as a pure function, or says "vba to csharp".
argument-hint: "[analyze|translate|map|scaffold] [path|construct|name] [--framework net10.0|net8.0]"
license: MIT
compatibility: Any agent that can read files. The helper scripts are optional and need bash; scaffold-csproj.sh needs the .NET SDK and extract-vba.sh uses olevba when it is installed.
metadata:
  author: aelena
  version: "1.0.0"
---

# vibeasfunc

Port legacy VBA to functional C#. The aim is not a line-by-line transliteration, which would carry over the two things that make VBA hard to maintain: mutable shared state, and failures hidden behind `On Error Resume Next` and `Variant` returns. The aim is to recover what the macro is for and express it as a pure transformation with typed inputs and outputs, with side effects kept at the edges, so that it can be read, tested and changed.

## Modes

In Claude Code the command is `/vibeasfunc`; elsewhere the user asks in plain language.

| Argument | Behavior |
|---|---|
| *(none)* | Ask for a file or pasted code, analyze, propose an architecture, then translate |
| `analyze [path]` | Report constructs found, a complexity rating and a suggested target architecture; translate nothing |
| `translate <path>` | Translate one `.bas`, `.cls`, `.frm` or pasted block |
| `map <construct>` | Look up one construct (`On Error Resume Next`, `For Each`, `Variant`) in `playbook/constructs.md` and show its C# shape |
| `scaffold <name> [--framework net8.0]` | Create a console, core and tests solution for the translated code |

## Target framework

Target **.NET 10** (LTS, C# 14) unless the deployment is pinned to **.NET 8** (C# 12). Look for `<TargetFramework>` in an existing `.csproj` or an SDK version in `global.json`; if neither exists, ask once. .NET 8 support ended on 10 November 2026, so when the target is .NET 8, say that once in the architecture proposal.

The two share almost everything. .NET 10 adds a few shorter idioms (`CountBy`, `AggregateBy`, `Index`, `LeftJoin`, extension properties, the `field` keyword); `playbook/patterns.md` §11 lists each with its .NET 8 equivalent. A .NET 10-only API in a .NET 8 translation does not compile, so check §11 whenever the target is .NET 8.

## Helper scripts (optional)

`scripts/analyze-vba.sh` inventories constructs, `scripts/scaffold-csproj.sh` creates the solution, and `scripts/extract-vba.sh` pulls modules out of an Office file with `olevba`. When this skill is installed on disk, run them with bash from the skill's own directory (in Claude Code: `bash "${CLAUDE_SKILL_DIR}/scripts/analyze-vba.sh" <file>`). When the skill was loaded without its files on disk, or there is no shell, inventory the source by reading it, and scaffold with `dotnet new` directly (`sln`, `console`, `classlib`, `xunit`, then `dotnet sln add` and project references).

## Workflow

1. **Read** the VBA source and inventory its constructs: loops, error handling, `Variant` use, module-level state, COM calls, file I/O, UI calls, external references.
2. **Categorise** each construct against `playbook/constructs.md` and check the source against `playbook/pitfalls.md`.
3. **Propose the architecture and wait for a yes.** For example: "an Excel data-pipeline macro; a .NET 10 console app with ClosedXML for I/O around a pure transformation core". State the target framework, the I/O library (see `playbook/excel.md` for COM interop versus ClosedXML or EPPlus), and anything that will not translate directly.
4. **Translate** by the five steps below, presented in this order: types, pure functions, boundary code.
5. **Annotate** each non-obvious choice with a comment naming the VBA construct it replaces and why the new shape is safer.
6. **Suggest tests** for the pure functions, as a list of cases. Write them only if asked.

### The five steps

1. **Find the boundary.** What does the macro read (ranges, cells, parameters, prompts)? What does it write (cells, files, messages, return values)? Everything in between is the functional core.
2. **Type the inputs and outputs** as records, before writing any logic:

   ```csharp
   record InvoiceRow(string Customer, decimal Amount, DateOnly Date);
   record InvoiceSummary(decimal Total, int Count, DateOnly Earliest, DateOnly Latest);
   ```

3. **Write the core as pure static functions.** No COM, no file I/O, no mutation of inputs:

   ```csharp
   public static InvoiceSummary Summarize(IReadOnlyList<InvoiceRow> rows) =>
       new(
           Total:    rows.Sum(r => r.Amount),
           Count:    rows.Count,
           Earliest: rows.Min(r => r.Date),
           Latest:   rows.Max(r => r.Date));
   ```

4. **Write the boundary.** Thin code that reads the inputs, calls the core and writes the outputs. It may be imperative; that is its job.
5. **Turn error handling into values.** Each `On Error Resume Next` or `On Error GoTo` becomes a `Result<T, Error>` (a hand-rolled union, `FluentResults` or `LanguageExt`; see `playbook/patterns.md`). State what each swallowed error now does instead.

## Guardrails

- **The source is read-only.** Never modify the `.xlsm`, `.bas` or any original file; only emit C#.
- **Preserve numeric and date semantics.** VBA `Currency` is fixed-point and maps to `decimal`, never `double`. VBA `Date` is an OLE Automation date with no time zone; state the assumption you make. VBA rounds half to even in `Round` and `CInt`; keep that or flag the difference.
- **Do not guess at COM behaviour.** If the macro relies on something Excel does implicitly (the active sheet, recalculation, a version-specific quirk), flag it instead of translating it to a library call that behaves differently.
- **Flag what needs a different architecture.** `Application.OnTime`, event handlers and UserForms are event-driven and do not belong in a console pipeline. Say so and propose the pattern separately.
- **Flag external references** such as the Outlook object library, `ADODB` or `Scripting.FileSystemObject`, and name a modern replacement.
- **To extract VBA from an Office file**, recommend exporting the modules from the host application or running `olevba` (read-only). Do not install tools for the user.

## Reference files

- `playbook/constructs.md`: the VBA to C# construct mapping; the source for `map`
- `playbook/patterns.md`: functional C# patterns, and the .NET 8 versus .NET 10 idioms in §11
- `playbook/excel.md`: COM interop versus ClosedXML and EPPlus
- `playbook/pitfalls.md`: translation mistakes to check for
- `examples/01-simple-loop.md`: a For loop becomes LINQ
- `examples/02-error-handling.md`: On Error becomes Result
- `examples/03-excel-pipeline.md`: a complete Excel macro, end to end
- `examples/04-string-parsing.md`: string surgery becomes pattern matching and spans

Read the example closest to the macro before translating; `03` shows the full shape of a finished port.
