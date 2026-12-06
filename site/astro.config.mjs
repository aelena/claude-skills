import { defineConfig } from 'astro/config';

// aelena.com is the custom domain of the aelena.github.io user site, so this
// repo's Pages site is served at https://aelena.com/claude-skills/.
export default defineConfig({
  site: 'https://aelena.com',
  base: '/claude-skills',
  trailingSlash: 'always',
  markdown: { syntaxHighlight: false },
});
