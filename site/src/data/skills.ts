import type { Lang } from '../i18n/ui';

/**
 * One entry per skill, in display order. The front page, the install picker
 * and the per-skill pages are all generated from this list.
 *
 * To add a skill: add an entry here. To give it a dedicated page, also add
 * src/content/en/<slug>.md and src/content/es/<slug>.md.
 */
export interface Skill {
  /** Directory name in the repo, which is also the slash command. */
  slug: string;
  /** 'required': does nothing without a hook. 'optional': better with one. */
  hook?: 'required' | 'optional';
  /** Repo-relative path of the settings block to merge, when there is a hook. */
  hookFile?: string;
  /** Commands or phrases to try. */
  try: string[];
  /** A short, real sample of what the skill produces. */
  example: { label: string; code: string };
  text: Record<Lang, { tagline: string; body: string }>;
}

export const skills: Skill[] = [
  {
    slug: 'seo-geo-audit',
    try: ['/seo-geo-audit', '/seo-geo-audit deep geo', '/seo-geo-audit fix'],
    example: {
      label: 'audit report',
      code: `Audit report: greenfield-startup.io
Framework: Next.js (App Router) · 12 files scanned

  SEO   F   23/100   4 high · 3 medium · 2 low
  GEO   F    1/100   6 high · 4 medium · 1 low

1. SEO-024  noindex left in production    high   -8
   app/dashboard/page.tsx:3

2. SEO-001  Missing <title>               high  -16
   app/layout.tsx:1 (cascades to 10 pages)`,
    },
    text: {
      en: {
        tagline: 'Can search engines and language models both read your site?',
        body: 'Audits a frontend\'s source for classical SEO and for GEO: how easily a language model can extract, cite and reason about the page, which covers AEO too. Reads HTML, JSX, TSX, MDX, Astro, Vue and Svelte and returns a graded report card with `file:line` citations and concrete fixes. 30 SEO checks, 37 GEO checks, and optional JSON, CSV and SARIF output.',
      },
      es: {
        tagline: '¿Pueden leer tu web tanto los buscadores como los modelos de lenguaje?',
        body: 'Audita el código de un frontend en SEO clásico y en GEO: lo fácil que le resulta a un modelo de lenguaje extraer, citar y razonar sobre la página, lo que incluye el AEO. Lee HTML, JSX, TSX, MDX, Astro, Vue y Svelte y devuelve un boletín de notas con citas `fichero:línea` y correcciones concretas. 30 comprobaciones de SEO, 37 de GEO y salida opcional en JSON, CSV y SARIF.',
      },
    },
  },
  {
    slug: 'vibeasfunc',
    try: ['/vibeasfunc', '/vibeasfunc analyze Module1.bas', '/vibeasfunc scaffold MyApp'],
    example: {
      label: 'Module1.bas → OrderAnalysis.cs',
      code: `' before
For i = 2 To lastRow
    If Cells(i, 2).Value > 1000 Then
        total = total + Cells(i, 2).Value
    End If
Next i

// after
public static decimal SumLargeOrders(
    IEnumerable<Order> orders, decimal threshold) =>
    orders.Where(o => o.Amount > threshold)
          .Sum(o => o.Amount);`,
    },
    text: {
      en: {
        tagline: 'Legacy VBA, rewritten as functional C#.',
        body: 'Translates Excel macros, Word automation and Access modules into idiomatic C# on .NET 10, or .NET 8 where a deployment is pinned. Loops become LINQ, error codes become `Result` types, mutable state becomes immutable records, and I/O moves to the boundary. Written for the specific misery of inheriting a spreadsheet that runs a department.',
      },
      es: {
        tagline: 'VBA heredado, reescrito como C# funcional.',
        body: 'Traduce macros de Excel, automatizaciones de Word y módulos de Access a C# idiomático sobre .NET 10, o .NET 8 si el despliegue está fijado ahí. Los bucles pasan a LINQ, los códigos de error a tipos `Result`, el estado mutable a records inmutables, y la E/S se queda en la frontera. Escrita para esa desgracia tan concreta de heredar una hoja de cálculo que sostiene un departamento.',
      },
    },
  },
  {
    slug: 'bpmnemonic',
    try: ['/bpmnemonic', '/bpmnemonic spec process.bpmn', '/bpmnemonic both process.bpmn'],
    example: {
      label: 'specs.md',
      code: `## 4. Main flow (happy path)

1. Applicant submits the application.
2. Intake Officer pulls the credit report.
3. Underwriter reviews credit and risk.

## 6. Exception flows

6.1 Underwriter review timeout (5 business days)
    A boundary timer event fires...

## 11. Open questions

- What counts as "acceptable risk"? The gateway
  condition is not formalized in the diagram.`,
    },
    text: {
      en: {
        tagline: 'BPMN diagrams turned into documents people will read.',
        body: 'Reads a BPMN 2.0 file and writes a technical spec for engineers, a PRD for stakeholders, or both. Actors come from pools and lanes, alternative flows from gateways, exception flows from error and timer events. Gaps in the diagram become open questions, and nothing is invented.',
      },
      es: {
        tagline: 'Diagramas BPMN convertidos en documentos que la gente sí lee.',
        body: 'Lee un fichero BPMN 2.0 y escribe una especificación técnica para ingeniería, un PRD para negocio, o ambos. Los actores salen de los pools y lanes, los flujos alternativos de los gateways y los de excepción de los eventos de error y de temporizador. Los huecos del diagrama pasan a preguntas abiertas, y no se inventa nada.',
      },
    },
  },
  {
    slug: 'repo-badges',
    try: ['/repo-badges', '/repo-badges preview', '/repo-badges minimal'],
    example: {
      label: '/repo-badges minimal',
      code: `Badge Detection Summary: 3 badges, 3 categories

Category | Badge       | Source
---------|-------------|--------------------------
Build    | CI          | .github/workflows/ci.yml
Package  | npm version | package.json
Meta     | License     | LICENSE (MIT)

Inserted between <!-- badges-start --> and
<!-- badges-end --> in README.md`,
    },
    text: {
      en: {
        tagline: 'Badges that match what the repository actually is.',
        body: 'Detects CI, package registry, language, licence, coverage and quality tooling, then inserts the matching shields.io badges into the README inside a managed block. Every badge is justified by a file in the repo, and dynamic ones are checked for a valid response.',
      },
      es: {
        tagline: 'Badges que corresponden a lo que el repositorio es de verdad.',
        body: 'Detecta CI, registro de paquetes, lenguaje, licencia, cobertura y herramientas de calidad, e inserta en el README los badges de shields.io que correspondan, dentro de un bloque gestionado. Cada badge se justifica con un fichero del repo, y los dinámicos se comprueban antes de darlos por buenos.',
      },
    },
  },
  {
    slug: 'llms-txt',
    try: ['/llms-txt', '/llms-txt validate', '/llms-txt full'],
    example: {
      label: 'llms.txt',
      code: `# acme-cli

> Command-line client for the Acme API, with
> offline mode and shell completions.

## Docs
- [Getting started](docs/getting-started.md):
  install, auth, first request
- [Configuration](docs/config.md): config file
  format and environment variables

## Optional
- [Changelog](CHANGELOG.md): release history`,
    },
    text: {
      en: {
        tagline: 'A table of contents for language models.',
        body: 'Generates, updates or validates an `llms.txt` at the repository root following the llmstxt.org format, so a model can navigate the project instead of grepping it. Curated, not exhaustive: the point of the file is restraint.',
      },
      es: {
        tagline: 'Un índice pensado para modelos de lenguaje.',
        body: 'Genera, actualiza o valida un `llms.txt` en la raíz del repositorio según el formato de llmstxt.org, para que un modelo pueda orientarse en el proyecto sin recorrerlo a base de grep. Selecciona, no enumera: la gracia del fichero está en lo que deja fuera.',
      },
    },
  },
  {
    slug: 'portfolio-quality',
    try: ['/portfolio-quality', '/portfolio-quality spec', '/portfolio-quality case-study'],
    example: {
      label: 'QUALITY.md',
      code: `Verdict: CONDITIONAL

Gate                 | Status     | Evidence or reason
---------------------|------------|---------------------
Reproducibility      | PASS       | uv.lock, quickstart
                     |            | run from a clean clone
Security and privacy | FAIL       | No threat model
Performance and cost | NOT TESTED | Cost is an estimate,
                     |            | not a measurement
Operability          | N/A        | Local demo; deploy
                     |            | is a stated non-goal`,
    },
    text: {
      en: {
        tagline: 'A quality bar where every claim needs evidence.',
        body: 'Holds a project to a bar scaled to what it is: an experiment, a portfolio piece or a production candidate. It writes the spec before the code, checks twelve baseline gates (ten more when a model drives behavior), and records each as PASS, FAIL, NOT TESTED or NOT APPLICABLE next to the file, command or dated result that backs it.',
      },
      es: {
        tagline: 'Un listón de calidad en el que cada afirmación necesita pruebas.',
        body: 'Mide un proyecto con un listón proporcional a lo que es: un experimento, una pieza de portfolio o un candidato a producción. Escribe la especificación antes que el código, comprueba doce criterios básicos (diez más cuando un modelo dirige el comportamiento) y anota cada uno como PASS, FAIL, NOT TESTED o NOT APPLICABLE junto al fichero, comando o resultado fechado que lo respalda.',
      },
    },
  },
  {
    slug: 'project-brain',
    try: ['/project-brain init', '/project-brain status', '/project-brain ask Sponsor', '"where are we on the project"'],
    example: {
      label: '/project-brain status',
      code: `Acme fleet-telemetry
Questions: 6 · open 2 · ready 1 · asked 1 · answered 1
  Sponsor: 1 ready · Domain owner: 1 open
  High priority, not yet asked: Q1, Q5
Dependencies: 4 · requested 1 · late 1
  At risk: D2 late (needed Week 2),
           D3 unknown (needed Month 1)
Findings: 5 in 2 file(s) · high 2 · medium 2 · low 1
Calendar: Stage 0. Ground · 2/4 done
  3. Assessment v1 …             [under way]
  4. First question batches …    [waiting]
Log: latest 2027-03-01 · 2 open at end of day`,
    },
    text: {
      en: {
        tagline: 'The memory of a project that lasts weeks.',
        body: 'Keeps a `brain/` folder of small linked Markdown nodes beside the product code, in its own private repository: the mandate, the people, decisions with their reasons, questions routed to whoever can answer them, what you are waiting for from the client and what you do if it slips, findings about the code you inherited, a calendar of activities and a log per day. Every tracked item has a fixed shape, so scripts validate and summarise it and an optional local app browses it.',
      },
      es: {
        tagline: 'La memoria de un proyecto que dura semanas.',
        body: 'Mantiene una carpeta `brain/` de nodos Markdown pequeños y enlazados junto al código del producto, en su propio repositorio privado: el encargo, las personas, las decisiones con sus motivos, las preguntas dirigidas a quien puede responderlas, lo que esperas del cliente y qué haces si se retrasa, los hallazgos sobre el código heredado, un calendario de actividades y una bitácora por día. Cada elemento tiene una forma fija, de modo que unos scripts lo validan y resumen y una aplicación local opcional permite recorrerlo.',
      },
    },
  },
  {
    slug: 'memoria',
    hook: 'optional',
    hookFile: 'memoria/example-settings.json',
    try: ['/memoria init', '/memoria save', '"where did we leave off"'],
    example: {
      label: '_memoria.md',
      code: `## Resume
- Resume with: claude --resume 7f3c2a91-4b6e-…

## Now
Nothing in flight; everything committed and
pushed (last: c4098d2, AI triage).

## Decisions
- Never build scrapers for LinkedIn or Reddit (ToS)

## Next
1. Scheduler + alerts: Postgres-backed job runner
2. Per-project quotas on SerpAPI/Perplexity calls`,
    },
    text: {
      en: {
        tagline: 'Working memory between sessions.',
        body: 'Keeps a local, never-committed `_memoria.md` per project: how to resume, what is half-done, what was decided and why, open questions, what comes next. A `SessionStart` hook loads it and stamps the session id, so the first reply of every session starts with where you left off.',
      },
      es: {
        tagline: 'Memoria de trabajo entre sesiones.',
        body: 'Mantiene un `_memoria.md` local por proyecto, que nunca se sube al repositorio: cómo retomar, qué está a medias, qué se decidió y por qué, preguntas abiertas y qué viene después. Un hook de `SessionStart` lo carga y apunta el id de sesión, de modo que la primera respuesta de cada sesión empieza por dónde lo dejaste.',
      },
    },
  },
  {
    slug: 'break-time',
    hook: 'required',
    hookFile: 'break-time/example-settings.json',
    try: ['/break-time', '/break-time snooze 60', '"when\'s my next break?"'],
    example: {
      label: 'UserPromptSubmit hook',
      code: `> fix the flaky retry test

break-time: 90 minutes deep. Stand up. Walk for
five. Your brain needs the reset more than the
next prompt.

# or, with STYLE=poetic

break-time: ninety in the chair
the river outside is moving
so should you, briefly`,
    },
    text: {
      en: {
        tagline: 'A nudge to stand up, delivered where you will read it.',
        body: 'Tracks active time in a session and suggests a break at 45, 90 and 120 minutes. It runs from a `UserPromptSubmit` hook, so the reminder arrives inside Claude\'s next reply and not in a notification you will ignore. Ships with HOOKS-101, the guide to hooks I wanted when I wrote my first one.',
      },
      es: {
        tagline: 'Un aviso para levantarte, donde sí lo vas a leer.',
        body: 'Mide el tiempo activo de una sesión y propone un descanso a los 45, 90 y 120 minutos. Funciona con un hook de `UserPromptSubmit`, así que el aviso llega dentro de la siguiente respuesta de Claude y no en una notificación que vas a ignorar. Incluye HOOKS-101, la guía de hooks que me habría gustado tener al escribir el primero.',
      },
    },
  },
  {
    slug: 'poet-commit',
    try: ['/poet-commit', '/poet-commit tanka', '/poet-commit --no-commit'],
    example: {
      label: 'git log -1',
      code: `fix(api): clamp retry backoff to 30s ceiling

---

exponential dusk
the server, patient at last
counts to thirty, sleeps`,
    },
    text: {
      en: {
        tagline: 'Commit messages as haiku.',
        body: 'Haiku, senryū, tanka or renga, chosen by the size of the diff and appended to a conventional subject line so `git log --oneline` stays useful. Entirely unserious, and the only skill here I would not defend on utility grounds.',
      },
      es: {
        tagline: 'Mensajes de commit en forma de haiku.',
        body: 'Haiku, senryū, tanka o renga, según el tamaño del diff, añadido a una línea de asunto convencional para que `git log --oneline` siga sirviendo. Nada serio, y la única skill de aquí que no defendería por su utilidad.',
      },
    },
  },
];

export const bySlug = (slug: string) => skills.find((s) => s.slug === slug);
