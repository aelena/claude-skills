import type { Lang } from '../i18n/ui';

// Long-form pages: src/content/<lang>/<slug>.md. A skill gets a dedicated page
// only when both languages exist; otherwise its card links to GitHub.
const modules = import.meta.glob<{ Content: any; frontmatter: Record<string, string> }>(
  '../content/*/*.md',
  { eager: true },
);

export function getPage(lang: Lang, slug: string) {
  return modules[`../content/${lang}/${slug}.md`];
}

export function hasPage(slug: string): boolean {
  return Boolean(getPage('en', slug) && getPage('es', slug));
}
