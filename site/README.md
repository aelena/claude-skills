# site

The website for these skills, built with [Astro](https://astro.build) and published to GitHub Pages by `.github/workflows/site.yml` at <https://aelena.com/claude-skills/>. English at `/`, Spanish at `/es/`.

```bash
cd site
npm install
npm run dev        # http://localhost:4321/claude-skills/
npm run build      # static output in site/dist
```

## Adding a skill

1. Add an entry to `src/data/skills.ts`: the slug, three things to try, a short example and the text in both languages. The card, the install picker and the skill count all follow from it.
2. Run `npm run og` to render its link-preview image into `public/og/` (needs Chrome or Edge on the machine; the PNGs are committed), and commit the result. Run it too after changing a tagline.
3. Optional: give it a dedicated page by adding `src/content/en/<slug>.md` and `src/content/es/<slug>.md`. A skill with both files gets `/skills/<slug>/`, and its card links there instead of to GitHub.

## Where things are

| Path | What |
|---|---|
| `src/data/skills.ts` | The skills, in display order |
| `src/i18n/ui.ts` | Every other string, in English and Spanish |
| `src/content/<lang>/` | Long-form skill pages, in Markdown |
| `src/components/Picker.astro` | The install picker |
| `src/styles/global.css` | Colours, type and layout; light and dark themes |
| `astro.config.mjs` | `site` and `base`, which must match where Pages serves the repo |
