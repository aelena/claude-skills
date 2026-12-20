// Renders the link-preview images (Open Graph, 1200x627) into public/og/.
//
//   npm run og
//
// One image per skill and one for the front page, in each language, drawn
// from src/data/skills.ts with the site's own fonts by a headless Chrome or
// Edge. The PNGs are committed, so the build and the Pages workflow need no
// browser. Run it again after adding a skill or changing a tagline.
// Set CHROME to the browser's path if it is not found.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { skills } from '../src/data/skills.ts';

const site = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(site, 'public', 'og');

const browser = [
  process.env.CHROME,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].find((p) => p && existsSync(p));
if (!browser) {
  console.error('og: no Chrome or Edge found; set CHROME to its path');
  process.exit(1);
}

const font = (pkg, file) =>
  `data:font/woff2;base64,${readFileSync(join(site, 'node_modules', pkg, 'files', file)).toString('base64')}`;
const fraunces = font('@fontsource-variable/fraunces', 'fraunces-latin-wght-normal.woff2');
const plex = font('@fontsource/ibm-plex-mono', 'ibm-plex-mono-latin-400-normal.woff2');

const NUMBERS = {
  en: ['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten',
    'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen', 'Twenty'],
  es: ['Cero', 'Una', 'Dos', 'Tres', 'Cuatro', 'Cinco', 'Seis', 'Siete', 'Ocho', 'Nueve', 'Diez',
    'Once', 'Doce', 'Trece', 'Catorce', 'Quince', 'Dieciséis', 'Diecisiete', 'Dieciocho', 'Diecinueve', 'Veinte'],
};
const n = skills.length;
const home = {
  en: { crumb: '', title: `${NUMBERS.en[n] ?? n} skills for Claude Code.`, foot: skills.map((s) => s.slug).join(' · ') },
  es: { crumb: '', title: `${NUMBERS.es[n] ?? n} skills para Claude Code.`, foot: skills.map((s) => s.slug).join(' · ') },
};

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function page({ crumb, title, foot }) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: Fraunces; src: url(${fraunces}) format('woff2'); font-weight: 100 900; }
@font-face { font-family: Plex; src: url(${plex}) format('woff2'); }
* { box-sizing: border-box; margin: 0; }
html, body { width: 1200px; height: 627px; background: #0f0f0e; overflow: hidden; }
body { padding: 64px 76px; display: flex; flex-direction: column; color: #ededeb;
  border-left: 14px solid #d4835f; }
.crumb { font: 400 30px Plex, monospace; color: #8f8e88; }
.crumb b { font-weight: 400; color: #d4835f; }
.crumb i { font-style: normal; color: #ededeb; }
h1 { font: 500 ${title.length > 46 ? 68 : 82}px/1.08 Fraunces, Georgia, serif; letter-spacing: -0.02em;
  margin: auto 0; max-width: 1000px; text-wrap: balance; }
.foot { font: 400 24px/1.5 Plex, monospace; color: #8f8e88; display: flex; justify-content: space-between;
  gap: 40px; align-items: flex-end; }
.foot span:last-child { color: #b8b7b2; white-space: nowrap; }
</style></head><body>
<div class="crumb"><b>&gt;</b> ~/claude-skills${crumb ? `/<i>${esc(crumb)}</i>` : ''}</div>
<h1>${esc(title)}</h1>
<div class="foot"><span>${foot.split(' · ').map((w) => `<nobr>${esc(w)}</nobr>`).join(' · ')}</span><span>aelena.com/claude-skills</span></div>
</body></html>`;
}

const work = mkdtempSync(join(tmpdir(), 'og-'));
let count = 0;
function render(lang, name, card) {
  const html = join(work, `${lang}-${name}.html`);
  const png = join(out, lang, `${name}.png`);
  mkdirSync(dirname(png), { recursive: true });
  writeFileSync(html, page(card));
  execFileSync(browser, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
    '--window-size=1200,627', `--user-data-dir=${join(work, 'profile')}`, `--screenshot=${png}`,
    pathToFileURL(html).href], { stdio: 'ignore' });
  if (!existsSync(png)) throw new Error(`og: the browser did not write ${png}`);
  count += 1;
}

try {
  for (const lang of ['en', 'es']) {
    render(lang, 'home', home[lang]);
    for (const skill of skills) {
      render(lang, skill.slug, { crumb: skill.slug, title: skill.text[lang].tagline, foot: skill.try[0] });
    }
  }
} finally {
  rmSync(work, { recursive: true, force: true });
}
console.log(`og: ${count} images in ${out}`);
