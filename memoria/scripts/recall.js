#!/usr/bin/env node
// memoria recall — find what was actually said in this project's past sessions.
//
//   node recall.js [options] <text>
//
//   --dir <path>     project folder (default: git toplevel of the current one)
//   --not <id>       skip a session, normally the current one
//   --session <id>   search only this session (a prefix is enough)
//   --since <date>   YYYY-MM-DD
//   --limit <n>      passages to print (default 8)
//
// Plain-text search over Claude Code transcripts: sessions started in the project
// folder or below it, and the messages sent from inside it in sessions started
// higher up. Tries the exact phrase, then passages containing
// every word. Newest first. Reads only; no network, no dependencies.
//
// Exit codes: 0 found, 1 no match, 2 could not search.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const WIDTH = 600;   // characters shown per passage

// Passages can hold credentials that were pasted into a session: never print them.
const SECRETS = [
  /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)/g,
  /\b(AKIA|ASIA)[0-9A-Z]{16}\b/g,
  /\bgh[pousr]_[A-Za-z0-9]{36,}/g,
  /\bgithub_pat_[A-Za-z0-9_]{40,}/g,
  /\bglpat-[A-Za-z0-9_-]{20,}/g,
  /\bsk-[A-Za-z0-9_-]{24,}/g,
  /\b[sr]k_live_[A-Za-z0-9]{20,}/g,
  /\bxox[abprs]-[A-Za-z0-9-]{20,}/g,
  /\bAIza[A-Za-z0-9_-]{35}/g,
  /\bhf_[A-Za-z0-9]{30,}/g,
  /\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+/g,
];
const URL_PASSWORD = /(:\/\/[^\s:/@]+:)[^\s@/]{6,}(@)/g;
const ASSIGNED = /((?:password|passwd|secret|token|api[_-]?key)["']?\s*[=:]\s*["']?)[^\s"'`,;]{8,}/gi;

function redact(text) {
  for (const re of SECRETS) text = text.replace(re, '[redacted]');
  return text.replace(URL_PASSWORD, '$1[redacted]$2').replace(ASSIGNED, '$1[redacted]');
}

function stop(message) { console.error("recall: " + message); process.exit(2); }

const opt = { limit: 8 };
const words = [];
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const m = /^--(dir|not|session|since|limit)$/.exec(argv[i]);
  if (!m) { words.push(argv[i]); continue; }
  if (argv[i + 1] === undefined) stop(argv[i] + ' needs a value');
  opt[m[1]] = argv[++i];
}
const query = words.join(' ').replace(/\s+/g, ' ').trim();
if (!query) stop('nothing to look for. Usage: node recall.js [--not <session-id>] <text>');
opt.limit = Number(opt.limit);
if (!Number.isInteger(opt.limit) || opt.limit < 1) stop('--limit must be a whole number above 0');
if (opt.since && !/^\d{4}-\d{2}-\d{2}$/.test(opt.since)) stop('--since must be YYYY-MM-DD');

const norm = p => {
  p = path.resolve(p).replace(/\\/g, '/').replace(/\/+$/, '');
  return process.platform === 'win32' ? p.toLowerCase() : p;
};
let root = opt.dir || process.cwd();
if (!opt.dir) {
  try {
    root = execFileSync('git', ['rev-parse', '--show-toplevel'],
      { stdio: ['ignore', 'pipe', 'ignore'], encoding: 'utf8' }).trim() || root;
  } catch { /* not a repository: the current folder is the project */ }
}
root = norm(root);

const store = path.join(process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude'), 'projects');
if (!fs.existsSync(store)) stop(`no transcripts folder at ${store}. Recall needs Claude Code's local transcripts.`);

// Transcript folders are named after the folder a session started in. The name
// narrows the candidates; the cwd recorded with each message decides.
const slug = root.replace(/[^A-Za-z0-9]/g, '-').toLowerCase();
const inProject = cwd => { const c = norm(cwd); return c === root || c.startsWith(root + '/'); };

const files = [];
for (const d of fs.readdirSync(store, { withFileTypes: true })) {
  // Claude Code shortens very long names, so compare only the common length.
  const name = d.name.toLowerCase();
  if (!d.isDirectory() || !(name.startsWith(slug.slice(0, 150)) || slug.startsWith(name.replace(/-*$/, '-')))) continue;
  for (const f of fs.readdirSync(path.join(store, d.name))) {
    if (!f.endsWith('.jsonl')) continue;
    const id = f.slice(0, -6);
    if (id === opt.not || (opt.session && !id.startsWith(opt.session))) continue;
    files.push({ id, file: path.join(store, d.name, f), own: name === slug });
  }
}

const clean = t => t
  .replace(/<system-reminder>[\s\S]*?(<\/system-reminder>|$)/g, ' ')
  .replace(/\s+/g, ' ').trim();

let sessions = 0, unreadable = 0, oldest = '';
const passages = [];
for (const { id, file } of files) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); } catch { unreadable++; continue; }
  let whole = null;    // started inside the project?
  let here = false;    // is the current message from inside it?
  const found = [];
  for (const raw of text.split('\n')) {
    if (!raw) continue;
    let o;
    try { o = JSON.parse(raw); } catch { continue; }
    if (typeof o.cwd === 'string') { here = inProject(o.cwd); if (whole === null) whole = here; }
    if (!whole && !here) continue;
    if ((o.type !== 'user' && o.type !== 'assistant') || o.isMeta || o.isCompactSummary) continue;
    const c = o.message && o.message.content;
    const said = typeof c === 'string' ? [c]
      : Array.isArray(c) ? c.filter(b => b && b.type === 'text' && typeof b.text === 'string').map(b => b.text) : [];
    for (const s of said) {
      const t = clean(s);
      if (t) found.push({ id, who: o.type, when: o.timestamp || '', text: t });
    }
  }
  if (!whole && !found.length) continue;
  sessions++;
  for (const p of found) {
    if (p.when && (!oldest || p.when < oldest)) oldest = p.when;
    passages.push(p);
  }
}

const changed = 'Claude Code may have changed its transcript format; search the files by hand.';
if (!sessions && files.some(f => f.own)) stop(`found transcripts for ${root} but could not read them. ${changed}`);
if (!sessions) stop(`no transcripts to search for ${root}. Claude Code deletes them after 30 days by default (cleanupPeriodDays).`);
if (!passages.length) stop(`${sessions} transcript(s) found but no messages in them. ${changed}`);

const pool = opt.since ? passages.filter(p => p.when.slice(0, 10) >= opt.since) : passages;
const q = query.toLowerCase();
const terms = q.split(' ');
let how = 'the exact phrase';
let hits = pool.map(p => ({ ...p, at: p.text.toLowerCase().indexOf(q) })).filter(p => p.at >= 0);
if (!hits.length && terms.length > 1) {
  how = 'every word';
  hits = pool.filter(p => { const t = p.text.toLowerCase(); return terms.every(w => t.includes(w)); })
    .map(p => {
      const t = p.text.toLowerCase();
      // Centre on the rarest-looking (longest) word.
      return { ...p, at: t.indexOf(terms.slice().sort((a, b) => b.length - a.length)[0]) };
    });
}
hits.sort((a, b) => (a.when < b.when ? 1 : a.when > b.when ? -1 : 0));

const scope = `${sessions} session(s) since ${(opt.since && opt.since > oldest ? opt.since : oldest).slice(0, 10) || 'an unknown date'}`
  + (unreadable ? `; ${unreadable} could not be read` : '');
if (!hits.length) {
  console.log(`No match for "${redact(query)}" in ${scope}. Older sessions are not covered, and other wording may be.`);
  process.exit(1);
}
console.log(`${hits.length} passage(s) with ${how}, newest first, from ${scope}.`);
for (const h of hits.slice(0, opt.limit)) {
  // Redact before cutting, so a secret is never cut into something unrecognisable.
  const safe = redact(h.text);
  let at = safe === h.text ? h.at : safe.toLowerCase().indexOf(how === 'every word' ? terms.slice().sort((a, b) => b.length - a.length)[0] : q);
  if (at < 0) at = 0;
  const from = Math.max(0, at - WIDTH / 3), to = Math.min(safe.length, from + WIDTH);
  console.log(`\n[${h.when.slice(0, 16).replace('T', ' ')}] ${h.who} · session ${h.id.slice(0, 8)}`);
  console.log((from ? '…' : '') + safe.slice(from, to) + (to < safe.length ? '…' : ''));
}
if (hits.length > opt.limit) console.log(`\n${hits.length - opt.limit} more; raise --limit, or narrow with --since or more words.`);
