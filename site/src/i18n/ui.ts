export type Lang = 'en' | 'es';
export const LANGS: Lang[] = ['en', 'es'];

export const REPO = 'https://github.com/aelena/claude-skills';

const base = import.meta.env.BASE_URL.replace(/\/$/, '');

/** Site-relative link for a language. `path` starts and ends with a slash. */
export function href(lang: Lang, path = '/'): string {
  return `${base}${lang === 'es' ? '/es' : ''}${path}`;
}

const NUMBERS: Record<Lang, string[]> = {
  en: ['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten',
    'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen', 'Twenty'],
  es: ['Cero', 'Una', 'Dos', 'Tres', 'Cuatro', 'Cinco', 'Seis', 'Siete', 'Ocho', 'Nueve', 'Diez',
    'Once', 'Doce', 'Trece', 'Catorce', 'Quince', 'Dieciséis', 'Diecisiete', 'Dieciocho', 'Diecinueve', 'Veinte'],
};

/** The skill count as a word, so the copy follows the data. */
export function countWord(lang: Lang, n: number): string {
  return NUMBERS[lang][n] ?? String(n);
}

/** Escapes HTML and turns `code` spans into <code>. For short strings in the data files. */
export function inline(text: string): string {
  const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return escaped.replace(/`([^`]+)`/g, '<code>$1</code>');
}

export const ui = {
  en: {
    siteTitle: 'claude-skills',
    metaTitle: (n: string) => `${n} skills for Claude Code · Antonio Elena`,
    metaDescription:
      'Open-source skills for Claude Code: SEO and GEO audits, VBA to functional C#, BPMN to specs, README badges, llms.txt, a project quality bar, session memory, break reminders and haiku commits. Install all of them or pick a few.',
    nav: { skills: 'skills', install: 'install', write: 'write your own', github: 'github' },
    theme: { toDark: '> dark', toLight: '> light', aria: 'Toggle dark mode' },
    langAria: 'Language',
    hero: {
      eyebrow: 'open source · MIT · no dependencies between them',
      h1: (n: string) => `${n} skills for Claude Code.`,
      lead: 'Each one exists because I hit the problem it solves and got tired of re-explaining it.',
      body: 'They share a shape: a `SKILL.md` that tells Claude when to engage and how to think about the task, a playbook it loads on demand, worked examples, and scripts for the parts that should be deterministic. No skill here asks Claude to guess at something a script can establish.',
      ctaInstall: 'install',
      ctaBrowse: 'browse the skills',
    },
    skills: {
      eyebrow: 'the skills',
      h2: 'What each one does, with a real example.',
      try: 'Try',
      more: 'Read more',
      source: 'Source on GitHub',
      hookRequired: 'needs a local hook',
      hookOptional: 'optional hooks',
    },
    install: {
      eyebrow: 'install',
      h2: 'All of them, or only the ones you want.',
      lead: 'Skills live in `~/.claude/skills/`. Tick what you want and copy the command. There are no dependencies between them, so any subset works.',
      pick: 'Pick skills',
      all: 'all',
      none: 'none',
      unix: 'macOS / Linux',
      windows: 'Windows',
      copy: 'copy',
      copied: 'copied',
      empty: '# Tick at least one skill.',
      unixNote: 'Symlinks each skill, so `git pull` updates the installed copies.',
      windowsNote: 'Copies each skill. Re-run it after a `git pull`.',
      restart: 'Restart Claude Code, and each skill is available by name or by its trigger phrases.',
      hooksTitle: 'One more step',
      hookRequired: (name: string) => `\`${name}\` runs from a hook. Merge its example block into \`~/.claude/settings.json\`:`,
      hookOptional: (name: string) => `\`${name}\` works without hooks, and better with them. The block to merge into \`~/.claude/settings.json\`:`,
      manual: 'Prefer to do it by hand? Copy the directory of the skill you want into `~/.claude/skills/`.',
    },
    write: {
      eyebrow: 'write your own',
      h2: 'The structure that has worked for me.',
      tips: [
        'Put the trigger phrases in the `description` frontmatter, explicitly and generously. That field is how the skill gets found, and a vague one means the skill never fires.',
        'Push everything mechanical into `scripts/`: parsing, detection, file discovery. A skill that asks the model to infer what a script could establish will be wrong occasionally and expensively.',
      ],
      tree: [
        ['SKILL.md', 'when to engage, how to think, what "done" means'],
        ['playbook/', 'domain knowledge, loaded on demand'],
        ['templates/', 'skeletons for the files the skill writes'],
        ['examples/', 'worked examples, the highest-leverage file'],
        ['scripts/', 'anything that should be deterministic'],
        ['README.md', 'for humans browsing GitHub'],
      ],
    },
    footer: {
      built: 'Built by',
      advisory: 'Advisory work at',
      licence: 'MIT licence',
    },
    page: {
      back: 'all skills',
      install: 'Install, from the repo root',
      try: 'Try',
      source: 'Source on GitHub',
      other: 'Other skills',
    },
  },
  es: {
    siteTitle: 'claude-skills',
    metaTitle: (n: string) => `${n} skills para Claude Code · Antonio Elena`,
    metaDescription:
      'Skills de código abierto para Claude Code: auditorías de SEO y GEO, VBA a C# funcional, BPMN a especificaciones, badges para el README, llms.txt, un listón de calidad, memoria entre sesiones, avisos de descanso y commits en haiku. Instálalas todas o elige unas pocas.',
    nav: { skills: 'skills', install: 'instalar', write: 'escribe la tuya', github: 'github' },
    theme: { toDark: '> oscuro', toLight: '> claro', aria: 'Cambiar entre tema claro y oscuro' },
    langAria: 'Idioma',
    hero: {
      eyebrow: 'código abierto · MIT · sin dependencias entre ellas',
      h1: (n: string) => `${n} skills para Claude Code.`,
      lead: 'Cada una existe porque me topé con el problema que resuelve y me cansé de explicarlo una y otra vez.',
      body: 'Todas tienen la misma forma: un `SKILL.md` que le dice a Claude cuándo intervenir y cómo pensar la tarea, un playbook que carga cuando lo necesita, ejemplos resueltos y scripts para lo que debe ser determinista. Ninguna le pide a Claude que adivine algo que un script puede comprobar.',
      ctaInstall: 'instalar',
      ctaBrowse: 'ver las skills',
    },
    skills: {
      eyebrow: 'las skills',
      h2: 'Qué hace cada una, con un ejemplo real.',
      try: 'Prueba',
      more: 'Leer más',
      source: 'Código en GitHub',
      hookRequired: 'necesita un hook local',
      hookOptional: 'hooks opcionales',
    },
    install: {
      eyebrow: 'instalar',
      h2: 'Todas, o solo las que te interesen.',
      lead: 'Las skills viven en `~/.claude/skills/`. Marca las que quieras y copia el comando. No dependen unas de otras, así que cualquier combinación funciona.',
      pick: 'Elige skills',
      all: 'todas',
      none: 'ninguna',
      unix: 'macOS / Linux',
      windows: 'Windows',
      copy: 'copiar',
      copied: 'copiado',
      empty: '# Marca al menos una skill.',
      unixNote: 'Crea un enlace simbólico por skill, así que un `git pull` actualiza las instaladas.',
      windowsNote: 'Copia cada skill. Vuelve a ejecutarlo después de un `git pull`.',
      restart: 'Reinicia Claude Code y cada skill estará disponible por su nombre o por sus frases de activación.',
      hooksTitle: 'Un paso más',
      hookRequired: (name: string) => `\`${name}\` funciona mediante un hook. Añade su bloque de ejemplo a \`~/.claude/settings.json\`:`,
      hookOptional: (name: string) => `\`${name}\` funciona sin hooks, y mejor con ellos. El bloque que hay que añadir a \`~/.claude/settings.json\`:`,
      manual: '¿Prefieres hacerlo a mano? Copia el directorio de la skill que quieras en `~/.claude/skills/`.',
    },
    write: {
      eyebrow: 'escribe la tuya',
      h2: 'La estructura que a mí me ha funcionado.',
      tips: [
        'Pon las frases de activación en el campo `description` del frontmatter, de forma explícita y generosa. Por ese campo se encuentra la skill, y si es vago no se activa nunca.',
        'Lleva todo lo mecánico a `scripts/`: análisis, detección, búsqueda de ficheros. Una skill que le pide al modelo que deduzca lo que un script podría comprobar se equivocará de vez en cuando, y saldrá caro.',
      ],
      tree: [
        ['SKILL.md', 'cuándo intervenir, cómo pensar, qué significa «hecho»'],
        ['playbook/', 'conocimiento del dominio, cargado bajo demanda'],
        ['templates/', 'esqueletos de los ficheros que escribe la skill'],
        ['examples/', 'ejemplos resueltos, lo que más rinde'],
        ['scripts/', 'todo lo que deba ser determinista'],
        ['README.md', 'para quien llega desde GitHub'],
      ],
    },
    footer: {
      built: 'Hecho por',
      advisory: 'Consultoría en',
      licence: 'Licencia MIT',
    },
    page: {
      back: 'todas las skills',
      install: 'Instalar, desde la raíz del repo',
      try: 'Prueba',
      source: 'Código en GitHub',
      other: 'Otras skills',
    },
  },
} as const;
