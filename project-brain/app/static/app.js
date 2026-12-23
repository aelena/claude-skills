/* Companion app for the project brain. Plain JavaScript, no dependencies.
 *
 * The server renders Markdown and escapes it; fields ending in `_html` (and
 * `html`) are the only strings inserted as HTML. Everything else goes in as
 * text. The app never writes to the brain: selections and the theme live in
 * localStorage only.
 */
'use strict';
(() => {
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  /** Build a DOM element. `html` is reserved for server-rendered fragments. */
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value == null || value === false) continue;
      if (key === 'class') el.className = value;
      else if (key === 'html') el.innerHTML = value;
      else if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
      else if (value === true) el.setAttribute(key, '');
      else el.setAttribute(key, value);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid == null || kid === false || kid === '') continue;
      el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }

  const store = {
    get(key, fallback) {
      try { const raw = localStorage.getItem('brain.' + key); return raw == null ? fallback : JSON.parse(raw); }
      catch { return fallback; }
    },
    set(key, value) { try { localStorage.setItem('brain.' + key, JSON.stringify(value)); } catch { /* private mode */ } },
  };

  async function api(path) {
    const res = await fetch(path, { cache: 'no-store' });
    let body = null;
    try { body = await res.json(); } catch { /* not JSON */ }
    if (!res.ok) throw new Error((body && body.error) || `${res.status} ${res.statusText}`);
    return body;
  }

  const state = { version: null, refs: {}, nav: {}, route: null, data: null, open: {}, seq: 0, shown: null };
  /** Title and labels; replaced by /api/config (the brain's brain.json) at start-up. */
  const cfg = {
    title: 'Project brain', subtitle: '', client: 'the client', dependencies_file: 'dependencies.md',
    dependencies_label: 'Dependencies', log_dir: 'log', log_label: 'Log', people: [],
    roadmap: false,
  };
  const cssKey = (s) => String(s || 'none').toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  const plural = (n, word, many) => `${n} ${n === 1 ? word : (many || word + 's')}`;
  const openSet = (view) => (state.open[view] = state.open[view] || new Set());
  const libHref = (path, slug) => '#/library/' + path.split('/').map(encodeURIComponent).join('/') + (slug ? '?h=' + encodeURIComponent(slug) : '');

  // ---------------------------------------------------------------- routing

  function parseHash(hash = location.hash) {
    const raw = hash.replace(/^#\/?/, '');
    const cut = raw.indexOf('?');
    const pathPart = cut < 0 ? raw : raw.slice(0, cut);
    const segs = pathPart.split('/').filter(Boolean).map((s) => { try { return decodeURIComponent(s); } catch { return s; } });
    const view = VIEWS[segs[0]] ? segs[0] : 'today';
    const params = Object.fromEntries(new URLSearchParams(cut < 0 ? '' : raw.slice(cut + 1)));
    return { view, arg: segs.slice(1).join('/'), params };
  }

  function makeHash(view, arg, params) {
    const query = new URLSearchParams(Object.entries(params || {}).filter(([, v]) => v !== '' && v != null)).toString();
    const path = arg ? '/' + arg.split('/').map(encodeURIComponent).join('/') : '';
    return `#/${view}${path}${query ? '?' + query : ''}`;
  }

  /** Change filter parameters without a reload: update the URL, redraw from cached data. */
  function setParams(patch) {
    const route = state.route;
    Object.assign(route.params, patch);
    for (const key of Object.keys(route.params)) if (!route.params[key]) delete route.params[key];
    history.replaceState(null, '', makeHash(route.view, route.arg, route.params));
    state.shown = location.hash;
    draw(true);
  }

  const paramSet = (name) => new Set((state.route.params[name] || '').split(',').filter(Boolean));

  /** Load and draw the view named by the URL. `keep` asks for an in-place refresh
   *  (scroll and focus kept); it only applies if that same URL is already on screen. */
  async function navigate(keep = false) {
    keep = keep && state.shown === location.hash;
    const route = parseHash();
    const seq = ++state.seq;
    const main = $('#main');
    state.route = route;
    markNav(route.view);
    const search = $('#search-input');
    if (route.view !== 'search' && document.activeElement !== search) search.value = '';
    if (!keep) {
      if (route.arg && VIEWS[route.view].expands) openSet(route.view).add(route.arg);
      main.setAttribute('aria-busy', 'true');
    }
    let data;
    try {
      data = await VIEWS[route.view].load(route);
    } catch (err) {
      if (seq !== state.seq) return;
      main.removeAttribute('aria-busy');
      if (keep) return; // keep showing the last good state during a refresh
      main.replaceChildren(h('div', { class: 'empty error' },
        h('h1', {}, 'Could not load this view'), h('p', {}, err.message),
        h('p', {}, h('a', { href: '#/today' }, 'Back to Today'))));
      return;
    }
    if (seq !== state.seq) return;
    main.removeAttribute('aria-busy');
    state.data = data;
    state.shown = location.hash;
    draw(keep);
  }

  function draw(keep) {
    const main = $('#main');
    const route = state.route;
    const scrollY = window.scrollY;
    const active = document.activeElement;
    const focus = active && active.id && main.contains(active)
      ? { id: active.id, start: active.selectionStart, end: active.selectionEnd } : null;
    const frag = document.createDocumentFragment();
    VIEWS[route.view].render(frag, state.data, route);
    main.replaceChildren(frag);
    decorate(main);
    document.title = `${VIEWS[route.view].title} · ${cfg.title}`;
    if (keep) {
      window.scrollTo(0, scrollY);
      const el = focus && document.getElementById(focus.id);
      if (el) {
        el.focus({ preventScroll: true });
        try { el.setSelectionRange(focus.start, focus.end); } catch { /* not a text field */ }
      }
      return;
    }
    const target = route.params.h ? document.getElementById('h-' + route.params.h) : $('[data-target]', main);
    if (target) {
      target.scrollIntoView({ block: route.params.h ? 'start' : 'center' });
      target.classList.add('flash');
    } else {
      window.scrollTo(0, 0);
    }
  }

  /** Give inline references (Q5, D1, REPO-01) a tooltip with title and status. */
  function decorate(root) {
    for (const a of $$('a.ref[data-ref]', root)) {
      const ref = state.refs[a.dataset.ref];
      if (ref) a.title = `${a.dataset.ref} · ${ref.title} · ${ref.kind === 'finding' ? 'severity' : 'status'}: ${ref.status}`;
    }
  }

  // ---------------------------------------------------------------- pieces

  const badge = (value, label, extra) =>
    h('span', { class: `badge t-${cssKey(value)}${extra ? ' ' + extra : ''}` }, label || value);

  /** A reference chip: id, status word and colour; a link when the target is known. */
  function refChip(chip) {
    const cls = `chip k-${chip.kind}${chip.status ? ' t-' + cssKey(chip.status) : ''}`;
    const tip = [chip.title, chip.text && chip.text !== chip.label ? chip.text : ''].filter(Boolean).join(' · ');
    const inner = [h('span', { class: 'chip-id' }, chip.label), chip.status ? h('span', { class: 'chip-st' }, chip.status) : null];
    const el = chip.href ? h('a', { class: cls, href: chip.href, title: tip || null }, inner)
      : h('span', { class: cls, title: tip || null }, inner);
    if (!chip.text || chip.text === chip.label) return el;
    return h('span', { class: 'chip-wrap' }, el, h('span', { class: 'chip-text' }, chip.text));
  }

  const itemChip = (kind, item, status) => refChip({
    kind, label: item.id, status: status || item.status, title: item.title,
    href: `#/${kind === 'finding' ? 'assessment' : kind === 'question' ? 'questions' : 'dependencies'}/${item.id}`,
  });

  function pageHead(title, sub, ...actions) {
    return h('header', { class: 'page-head' },
      h('div', {}, h('h1', {}, title), sub ? h('p', { class: 'sub' }, sub) : null),
      actions.length ? h('div', { class: 'head-actions no-print' }, actions) : null);
  }

  /** Multi-select filter pills bound to a URL parameter. None pressed means "all". */
  function pills(label, param, values, countOf) {
    const chosen = paramSet(param);
    return h('div', { class: 'pills', role: 'group', 'aria-label': label },
      h('span', { class: 'pills-label' }, label),
      values.map((value) => h('button', {
        type: 'button', class: `pill t-${cssKey(value)}`, 'aria-pressed': chosen.has(value) ? 'true' : 'false',
        onclick: () => {
          chosen.has(value) ? chosen.delete(value) : chosen.add(value);
          setParams({ [param]: [...chosen].join(',') });
        },
      }, value, countOf ? h('span', { class: 'pill-n' }, countOf(value)) : null)));
  }

  function textFilter(id, placeholder) {
    return h('input', {
      id, type: 'search', class: 'filter', placeholder, value: state.route.params.q || '',
      'aria-label': placeholder, oninput: (e) => setParams({ q: e.target.value }),
    });
  }

  function selectFilter(id, label, param, options) {
    const current = state.route.params[param] || '';
    return h('label', { class: 'select' }, h('span', {}, label),
      h('select', { id, onchange: (e) => setParams({ [param]: e.target.value }) },
        h('option', { value: '' }, 'All'),
        options.map((o) => h('option', { value: o.value, selected: o.value === current }, o.label))));
  }

  const matchesText = (query, ...fields) => {
    const terms = (query || '').toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return true;
    const hay = fields.join(' \n ').toLowerCase();
    return terms.every((t) => hay.includes(t));
  };
  const inSet = (set, value) => !set.size || set.has(value);

  /** A table of expandable items. Columns: {head, cls, cell(item)}. */
  function itemTable({ view, items, columns, detail, selection }) {
    const open = openSet(view);
    const target = state.route.arg;
    const body = h('tbody');
    for (const item of items) {
      const isOpen = open.has(item.id);
      const toggle = () => { isOpen ? open.delete(item.id) : open.add(item.id); draw(true); };
      const row = h('tr', {
        class: 'row' + (isOpen ? ' open' : ''), id: `row-${view}-${item.id}`,
        'data-target': item.id === target ? '1' : null,
        onclick: (e) => { if (!e.target.closest('a, input, button, label') && !String(getSelection())) toggle(); },
      });
      if (selection) {
        row.append(h('td', { class: 'c-sel' }, h('input', {
          type: 'checkbox', checked: selection.has(item.id), 'aria-label': `Select ${item.id}`,
          onchange: (e) => { selection.toggle(item.id, e.target.checked); draw(true); },
        })));
      }
      row.append(h('td', { class: 'c-id' }, h('button', {
        type: 'button', class: 'id-btn', 'aria-expanded': isOpen ? 'true' : 'false', onclick: toggle,
      }, item.id)));
      for (const col of columns) row.append(h('td', { class: col.cls || null, 'data-label': col.head }, col.cell(item)));
      body.append(row);
      if (isOpen) {
        body.append(h('tr', { class: 'detail' },
          h('td', { colspan: columns.length + (selection ? 2 : 1) }, detail(item))));
      }
    }
    return h('div', { class: 'table-wrap' }, h('table', { class: 'items' },
      h('thead', {}, h('tr', {}, selection ? h('th', { class: 'c-sel' }, '') : null, h('th', { class: 'c-id' }, 'ID'),
        columns.map((col) => h('th', { class: col.cls || null }, col.head)))), body));
  }

  /** A selection of item ids kept in localStorage. */
  function makeSelection(key) {
    const ids = new Set(store.get(key, []));
    return {
      has: (id) => ids.has(id),
      toggle(id, on) { on ? ids.add(id) : ids.delete(id); store.set(key, [...ids]); },
      clear() { ids.clear(); store.set(key, []); },
      get size() { return ids.size; },
      prune(valid) { let changed = false; for (const id of [...ids]) if (!valid.has(id)) { ids.delete(id); changed = true; } if (changed) store.set(key, [...ids]); },
    };
  }

  const fieldLine = (pairs) => h('dl', { class: 'fields' }, pairs.filter(([, v]) => v).map(([k, v]) =>
    h('div', {}, h('dt', {}, k), typeof v === 'string' ? h('dd', {}, v) : v)));
  const htmlDd = (fragment) => h('dd', { html: fragment });
  const prose = (fragment, cls) => h('div', { class: 'md' + (cls ? ' ' + cls : ''), html: fragment });

  function notesBlock(notes, label) {
    if (!notes || !notes.length) return null;
    return h('details', { class: 'notes' }, h('summary', {}, label),
      notes.map((n) => h('section', {}, n.group ? h('h3', {}, n.group) : null, prose(n.html))));
  }

  function toast(message) {
    const el = $('#toast');
    el.textContent = message;
    el.classList.add('show');
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => el.classList.remove('show'), 2600);
  }

  /** Copy the contents of a textarea. Tries the async clipboard API (bounded, as a
   *  permission prompt can leave it pending), then the selection-based fallback. */
  async function writeClipboard(area) {
    const viaApi = (async () => {
      try { await navigator.clipboard.writeText(area.value); return true; } catch { return false; }
    })();
    const timeout = new Promise((resolve) => setTimeout(() => resolve(false), 1500));
    if (await Promise.race([viaApi, timeout])) return true;
    area.focus();
    area.select();
    try { return document.execCommand('copy'); } catch { return false; }
  }

  /** Show a message in the dialog and copy it, so what was copied can be checked or edited. */
  async function copyMessage(title, text, count) {
    const area = $('#copy-text');
    const note = $('#copy-note');
    $('#copy-title').textContent = title;
    note.textContent = 'Copying…';
    area.value = text;
    const dialog = $('#copy-dialog');
    if (!dialog.open) dialog.showModal();
    const ok = await writeClipboard(area);
    note.textContent = ok
      ? `${plural(count, 'item')} copied to the clipboard as plain text. Edit below and copy again if needed.`
      : 'The browser did not allow clipboard access. The text is selected below: copy it with Ctrl+C.';
    if (ok) toast(`Copied ${plural(count, 'item')}`);
  }

  const indent = (text) => text.split('\n').map((line) => (line ? '   ' + line : '')).join('\n');

  function questionMessage(person, items) {
    const lines = [`Questions for ${person} (${cfg.title}), ${today()}`, ''];
    items.forEach((q, i) => {
      lines.push(`${i + 1}. [${q.id}] ${q.title}${q.priority === 'high' ? ' (high priority)' : ''}`);
      if (q.body.trim()) lines.push('', indent(q.body.trim()));
      lines.push('');
    });
    return lines.join('\n').trimEnd() + '\n';
  }

  function dependencyMessage(items) {
    const lines = [`Inputs needed from ${cfg.client} (${cfg.title}), ${today()}`, ''];
    items.forEach((d, i) => {
      lines.push(`${i + 1}. [${d.id}] ${d.title}`);
      const facts = [['Team', d.team], ['Needed', d.needed], ['Blocks', d.blocks], ['Status on our side', d.status_raw || d.status]]
        .filter(([, v]) => v).map(([k, v]) => `${k}: ${v}`);
      if (facts.length) lines.push('   ' + facts.join(' | '));
      if (d.body.trim()) lines.push('', indent(d.body.trim()));
      lines.push('');
    });
    return lines.join('\n').trimEnd() + '\n';
  }

  // ---------------------------------------------------------------- views

  const VIEWS = {};

  // Today ----------------------------------------------------------------
  VIEWS.today = {
    title: 'Today', key: 't',
    load: () => api('/api/overview'),
    render(root, d) {
      const q = d.questions, dep = d.dependencies, as = d.assessment, cal = d.calendar;
      root.append(pageHead('Today', `What needs attention. Read from ${d.brain}`));
      if (!d.exists) root.append(h('p', { class: 'callout' }, 'The brain folder does not exist.'));
      const highOpen = q.high_open.length;
      root.append(h('div', { class: 'stats' },
        stat('#/questions?status=open,ready', q.open, 'questions not closed', highOpen ? `${highOpen} open and high priority` : 'none marked high'),
        stat('#/dependencies', dep.attention_total, 'dependencies late or unconfirmed', `${dep.counts.late || 0} late, ${dep.counts.unknown || 0} unknown`),
        stat('#/assessment', as.total, 'assessment findings', `${as.counts.critical || 0} critical, ${as.counts.high || 0} high`),
        stat('#/calendar', cal.stage ? `${cal.done}/${cal.total}` : 'none', cal.stage ? `done in stage ${cal.stage.number}` : 'no calendar stage', cal.stage ? cal.stage.title : '')));

      const grid = h('div', { class: 'cards' });
      root.append(grid);

      const rm = d.roadmap;
      if (rm) {
        grid.append(card(`Roadmap: next is ${[rm.milestone.title, rm.milestone.stated || rm.milestone.date].filter(Boolean).join(', ')}`, '#/roadmap',
          h('p', { class: 'muted' }, `${rm.done} of ${rm.total} outcomes done`, rm.problems ? ` · ${plural(rm.problems, 'disagreement')} with the calendar` : ''),
          h('h3', {}, 'Can move now'),
          rm.movable.length ? itemList(rm.movable.map((o) => [rmChip(o), ` ${o.title}`])) : empty('Everything waits for something.'),
          rm.blockers.length ? [h('h3', {}, 'Holds the most outcomes'),
            itemList(rm.blockers.map((b) => [refChip({ ...b.chip, text: '' }), ` ${b.chip.title || b.chip.text || ''} `,
              h('span', { class: 'muted' }, plural(b.reach, 'outcome'))]))] : null));
      }

      grid.append(card('Questions by who must answer', '#/questions',
        q.by_person.length ? h('div', { class: 'table-wrap' }, h('table', { class: 'mini' },
          h('thead', {}, h('tr', {}, h('th', {}, 'For'), q.statuses.map((s) => h('th', { class: 'num' }, s)), h('th', { class: 'num' }, 'open + high'))),
          h('tbody', {}, q.by_person.map((p) => h('tr', {},
            h('td', {}, h('a', { href: '#/questions?who=' + encodeURIComponent(p.person) }, p.person)),
            q.statuses.map((s) => h('td', { class: 'num' + (p.counts[s] ? '' : ' zero') }, p.counts[s] || 0)),
            h('td', { class: 'num' + (p.high_open ? ' strong' : ' zero') }, p.high_open)))))) : empty('No questions parsed.'),
        h('h3', {}, 'Open or ready, high priority'),
        q.high_open.length ? itemList(q.high_open.map((x) => [itemChip('question', x), ` ${x.title} `, h('span', { class: 'muted' }, 'for ' + x.for.join(', '))]))
          : empty('Nothing is marked high priority.'),
        q.waiting.length ? [h('h3', {}, 'Asked, waiting for an answer'),
          itemList(q.waiting.map((x) => [itemChip('question', x), ` ${x.title} `, h('span', { class: 'muted' }, 'for ' + x.for.join(', '))]))] : null));

      grid.append(card(cal.stage ? `Calendar: ${cal.stage.title}` : 'Calendar', '#/calendar',
        cal.next.length ? h('ol', { class: 'acts' }, cal.next.map((a) => h('li', {},
          h('div', { class: 'act-line' }, h('a', { class: 'act-n', href: `#/calendar/${a.number}` }, a.number),
            h('span', { class: 'act-title', html: a.html }), badge(a.state)),
          a.waits.length ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, 'Waits for'), a.waits.map(refChip)) : null)))
          : empty('No activity is pending in a stage.')));

      grid.append(card(`${cfg.dependencies_label}: late or unconfirmed, soonest first`, '#/dependencies',
        h('p', { class: 'counts' }, Object.entries(dep.counts).filter(([, n]) => n).map(([s, n]) => badge(s, `${s} ${n}`))),
        dep.attention.length ? itemList(dep.attention.map((x) => [itemChip('dependency', x), ` ${x.title} `,
          h('span', { class: 'muted' }, [x.needed && `needed ${x.needed}`, x.team].filter(Boolean).join(' · '))]))
          : empty('Nothing is late or unconfirmed.'),
        dep.attention_total > dep.attention.length ? h('p', { class: 'muted' }, `and ${dep.attention_total - dep.attention.length} more`) : null));

      grid.append(card('Assessment findings by severity', '#/assessment',
        as.total ? [h('p', { class: 'counts' }, Object.entries(as.counts).filter(([, n]) => n).map(([s, n]) =>
          h('a', { href: '#/assessment?severity=' + s, class: `badge t-${cssKey(s)}` }, `${s} ${n}`)),
          h('span', { class: 'muted' }, ` in ${plural(as.files, 'file')}`)),
          itemList(as.top.map((x) => [itemChip('finding', x, x.severity), ` ${x.title} `, h('span', { class: 'muted' }, x.area)]))]
          : empty('No findings yet: assessment/ is empty.')));

      const b = d.log;
      grid.append(card(b ? `Latest ${cfg.log_label.toLowerCase()} day: ${b.date}` : cfg.log_label, b ? `#/log/${b.date}` : '#/log',
        b ? [h('p', { class: 'muted' }, `${plural(b.prompts, 'prompt')} · modified ${b.modified} · ${b.sections.join(' · ')}`),
          b.open_html ? [h('h3', {}, b.open_title), prose(b.open_html)] : null] : empty(`No file in ${cfg.log_dir}/ yet.`)));

      grid.append(card('Last decisions', '#/decisions',
        d.decisions.length ? h('ul', { class: 'plain decisions' }, d.decisions.map((x) => h('li', {},
          h('span', { class: 'date' }, x.date), ' ', h('span', { html: x.html }), x.by ? h('span', { class: 'muted' }, ` ${x.by}`) : null)))
          : empty('No decisions parsed.')));

      grid.append(card('Recently modified', '#/library',
        h('ul', { class: 'plain recent' }, d.recent.map((f) => h('li', {},
          h('a', { href: libHref(f.path) }, f.path), ' ', h('span', { class: 'muted' }, f.modified))))));
    },
  };

  const stat = (href, value, label, detail) => h('a', { class: 'stat', href },
    h('span', { class: 'stat-n' }, value), h('span', { class: 'stat-l' }, label), detail ? h('span', { class: 'stat-d' }, detail) : null);
  const card = (title, href, ...content) => h('section', { class: 'card' },
    h('h2', {}, href ? h('a', { href }, title) : title), content);
  const empty = (text) => h('p', { class: 'empty-line' }, text);
  const itemList = (rows) => h('ul', { class: 'plain item-list' }, rows.map((row) => h('li', {}, row)));

  // Roadmap --------------------------------------------------------------
  const RM_WORDS = { 'in-progress': 'in progress', waiting: 'waits for earlier' };
  const rmBadge = (state) => badge(state, RM_WORDS[state] || state, state === 'ready' ? 'rm-ready' : '');
  const rmHref = (id) => '#/roadmap/' + id;
  const rmChip = (o) => refChip({ kind: 'roadmap', label: o.id, status: RM_WORDS[o.state] || o.state, title: o.title, href: rmHref(o.id) });
  const kindTag = (o) => (o.kind ? h('span', { class: `kind kind-${cssKey(o.kind)}` }, o.kind) : null);
  const chipLine = (label, chips) => (chips.length
    ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, label), chips.map(refChip)) : null);

  VIEWS.roadmap = {
    title: 'Roadmap', key: 'r', expands: true,
    load: () => api('/api/roadmap'),
    render(root, d, route) {
      const mode = ['board', 'map'].includes(route.params.view) && !route.arg ? route.params.view : 'list';
      const byId = Object.fromEntries(d.items.map((o) => [o.id, o]));
      const modeBtn = (key, label) => h('button', {
        type: 'button', class: 'btn', 'aria-pressed': mode === key ? 'true' : 'false',
        onclick: () => { location.hash = makeHash('roadmap', '', { view: key === 'list' ? '' : key }); },
      }, label);
      root.append(pageHead(d.title, 'Outcomes above the calendar. Whether each can start, and what holds it, is computed from the calendar, the questions and the dependencies.',
        modeBtn('list', 'By milestone'), modeBtn('board', 'Board'), modeBtn('map', 'Dependency map'),
        h('a', { class: 'btn', href: libHref(d.path) }, 'Open roadmap.md')));
      if (!d.items.length) {
        root.append(empty(cfg.roadmap ? 'No "### RM-01 · title" outcomes were found in roadmap.md.' : 'This brain has no roadmap.md. It is optional; FORMAT.md describes it.'));
        return;
      }
      if (d.problems.length) {
        root.append(h('details', { class: 'notes drift', open: true },
          h('summary', {}, `${plural(d.problems.length, 'disagreement')} between the roadmap and the other files`),
          h('ul', {}, d.problems.map((p) => h('li', {}, p.text)))));
      }
      if (mode === 'board') return roadmapBoard(root, d);
      if (mode === 'map') return roadmapMap(root, d, byId);

      root.append(h('div', { class: 'cards rm-top' },
        card('Can move now', null, itemList(d.items.filter((o) => ['in-progress', 'ready'].includes(o.state))
          .map((o) => [rmChip(o), ` ${o.title} `, h('span', { class: 'muted' }, `unlocks ${o.unlocks}`)]))),
        card('Answers and inputs that hold the most', null, d.blockers.length ? [
          h('p', { class: 'muted' }, 'Counted in outcomes that cannot finish without it, directly or further down the line.'),
          itemList(d.blockers.slice(0, 8).map((b) => [refChip({ ...b.chip, text: '' }), ` ${b.chip.title || b.chip.text || ''} `,
            h('span', { class: 'muted' }, plural(b.reach, 'outcome'))]))] : empty('Nothing is held by others.')),
        card('Longest chain', null, h('p', { class: 'muted' }, 'The most outcomes that must follow one another, counted in steps, not in days.'),
          h('ol', { class: 'rm-chain' }, d.chain.map((id) => h('li', {}, h('a', { class: 'ref', href: rmHref(id) }, id), ' ', byId[id].title))))));

      const chosen = paramSet('state'), kindSet = paramSet('kind');
      const kinds = [...new Set(d.items.map((o) => o.kind).filter(Boolean))];
      root.append(h('div', { class: 'toolbar no-print' },
        kinds.length ? pills('Kind', 'kind', kinds, (k) => d.items.filter((o) => o.kind === k).length) : null,
        pills('State', 'state', d.states, (s) => d.items.filter((o) => o.state === s).length),
        textFilter('r-filter', 'Filter outcomes')));
      const known = new Set(d.milestones.map((m) => m.id));
      const loose = d.items.some((o) => !known.has(o.milestone)) ? [{ id: '', title: 'No milestone', stated: '', source: '' }] : [];
      let any = false;
      for (const m of d.milestones.concat(loose)) {
        const mine = d.items.filter((o) => (m.id ? o.milestone === m.id : !known.has(o.milestone)));
        const rows = mine.filter((o) => inSet(chosen, o.state) && inSet(kindSet, o.kind) && matchesText(route.params.q, o.id, o.title, o.body, o.delivers, o.owner));
        if (!rows.length) continue;
        any = true;
        root.append(h('section', { class: 'group' },
          h('div', { class: 'group-head' },
            h('h2', {}, m.stated || m.date, m.stated || m.date ? ' · ' : null, m.title,
              h('span', { class: 'muted count' }, `${mine.filter((o) => o.state === 'done').length}/${mine.length} done`)),
            m.source ? h('span', { class: 'muted count' }, `Source: ${m.source}`) : null),
          itemTable({
            view: 'roadmap', items: rows,
            columns: [
              { head: 'Outcome', cls: 'c-title', cell: (o) => [o.title, ' ', kindTag(o)] },
              { head: 'State', cell: (o) => rmBadge(o.state) },
              { head: 'Held by', cls: 'c-long', cell: (o) => heldBy(o, byId) },
              { head: 'Delivers', cls: 'wide-only', cell: (o) => o.delivers },
              { head: 'Activities', cls: 'wide-only nowrap', cell: (o) => (o.activities.length ? `${o.done_activities}/${o.activities.length} done` : '') },
              { head: 'Unlocks', cls: 'wide-only num', cell: (o) => o.unlocks || '' },
            ],
            detail: (o) => h('div', {},
              o.body_html ? prose(o.body_html) : null,
              fieldLine([['Owner', o.owner], ['Delivers', o.delivers]]),
              o.depends.length ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, 'Depends on'),
                o.depends.map((id) => (byId[id] ? rmChip(byId[id]) : id))) : null,
              chipLine('Needs to start', o.to_start), chipLine('Needs to finish', o.to_finish),
              chipLine('Calendar activities', o.activity_chips)),
          })));
      }
      if (!any) root.append(empty('No outcome matches the filters.'));
    },
  };

  /** What stands in the way of starting, or, once it can move, of finishing. */
  function heldBy(o, byId) {
    if (['done', 'parked'].includes(o.state)) return '';
    const open = (chips) => chips.filter((c) => c.open).map((c) => refChip({ ...c, text: '' }));
    const start = o.waits_on.map((id) => rmChip(byId[id])).concat(open(o.to_start));
    if (start.length) return h('div', { class: 'chips' }, start);
    const finish = open(o.to_finish);
    return finish.length ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, 'to finish'), finish) : '';
  }

  function roadmapBoard(root, d) {
    const when = Object.fromEntries(d.milestones.map((m) => [m.id, m.stated || m.date]));
    const byId = Object.fromEntries(d.items.map((o) => [o.id, o]));
    root.append(h('div', { class: 'board' }, d.states.filter((s) => s !== 'parked' || d.items.some((o) => o.state === s)).map((s) => {
      const mine = d.items.filter((o) => o.state === s);
      return h('section', { class: 'board-col', 'aria-label': RM_WORDS[s] || s },
        h('h2', {}, rmBadge(s), h('span', { class: 'muted count' }, mine.length)),
        mine.map((o) => h('article', { class: `act t-${cssKey(s)}` },
          h('header', {}, h('a', { class: 'ref', href: rmHref(o.id) }, o.id), h('span', { class: 'muted count' }, when[o.milestone] || '')),
          h('div', { class: 'act-body' }, o.title, ' ', kindTag(o)),
          heldBy(o, byId))),
        mine.length ? null : empty('None'));
    })));
  }

  /** Dependency map: one column per step, an arrow from each outcome to those that need it. */
  function roadmapMap(root, d, byId) {
    const NS = 'http://www.w3.org/2000/svg';
    const s = (tag, attrs, ...kids) => {
      const el = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, v);
      el.append(...kids);
      return el;
    };
    const W = 178, H = 66, GX = 44, GY = 16, PAD = 8;
    const columns = [];
    for (const o of d.items) (columns[o.depth] = columns[o.depth] || []).push(o);
    const tall = Math.max(...columns.map((c) => c.length));
    const at = {};
    columns.forEach((col, x) => {
      const mean = (o) => { const ys = o.map_edges.map((id) => at[id].y); return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : 0; };
      if (x) col.sort((a, b) => mean(a) - mean(b) || a.id.localeCompare(b.id));
      const top = PAD + (tall - col.length) * (H + GY) / 2;
      col.forEach((o, y) => { at[o.id] = { x: PAD + x * (W + GX), y: top + y * (H + GY) }; });
    });
    const width = PAD * 2 + columns.length * (W + GX) - GX, height = PAD * 2 + tall * (H + GY) - GY;
    const svg = s('svg', { class: 'rm-map', width, height, viewBox: `0 0 ${width} ${height}`, role: 'group', 'aria-label': 'Dependency map of the roadmap' });
    svg.append(s('defs', {}, s('marker', { id: 'rm-arrow', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 9, markerHeight: 9, markerUnits: 'userSpaceOnUse', orient: 'auto' },
      s('path', { d: 'M0 0 L8 4 L0 8 z' }))));
    const edges = [], nodes = {};
    for (const o of d.items) for (const dep of o.map_edges) {
      const a = at[dep], b = at[o.id];
      const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x - 2, y2 = b.y + H / 2;
      const step = d.chain.indexOf(o.id);
      const el = s('path', { class: 'rm-edge' + (step > 0 && d.chain[step - 1] === dep ? ' chain' : ''),
        d: `M${x1} ${y1} C${x1 + GX / 2 + 6} ${y1} ${x2 - GX / 2 - 6} ${y2} ${x2} ${y2}`, 'marker-end': 'url(#rm-arrow)' });
      edges.push({ from: dep, to: o.id, el });
      svg.append(el);
    }
    const wrap = (text, max, rows) => {
      const lines = [''];
      for (const word of text.split(' ')) {
        const cur = lines[lines.length - 1];
        if (cur && (cur + ' ' + word).length > max) lines.push(word); else lines[lines.length - 1] = cur ? cur + ' ' + word : word;
      }
      if (lines.length > rows) { lines.length = rows; lines[rows - 1] = lines[rows - 1].slice(0, max - 1) + '…'; }
      return lines;
    };
    const walk = (id, next, seen = new Set()) => { for (const n of next(id)) if (!seen.has(n)) { seen.add(n); walk(n, next, seen); } return seen; };
    const focusOn = (id) => {
      const keep = id && new Set([id, ...walk(id, (i) => edges.filter((e) => e.to === i).map((e) => e.from)),
        ...walk(id, (i) => edges.filter((e) => e.from === i).map((e) => e.to))]);
      for (const [n, el] of Object.entries(nodes)) el.classList.toggle('dim', !!keep && !keep.has(n));
      for (const e of edges) e.el.classList.toggle('dim', !!keep && !(keep.has(e.from) && keep.has(e.to)));
    };
    for (const o of d.items) {
      const { x, y } = at[o.id];
      const lines = wrap(o.title, 27, 3);
      const el = s('a', { href: rmHref(o.id), class: `rm-node s-${o.state}${o.on_chain ? ' chain' : ''}`, 'aria-label': `${o.id} ${o.title}, ${RM_WORDS[o.state] || o.state}` },
        s('title', {}, `${o.id} · ${o.title} · ${RM_WORDS[o.state] || o.state}`),
        s('rect', { x, y, width: W, height: H, rx: 6 }),
        s('text', { x: x + 9, y: y + 15, class: 'rm-id' }, o.id),
        s('text', { x: x + W - 9, y: y + 15, class: 'rm-state', 'text-anchor': 'end' }, RM_WORDS[o.state] || o.state),
        ...lines.map((line, n) => s('text', { x: x + 9, y: y + 30 + n * 13, class: 'rm-title' }, line)));
      for (const [on, id] of [['mouseenter', o.id], ['mouseleave', ''], ['focus', o.id], ['blur', '']]) el.addEventListener(on, () => focusOn(id));
      nodes[o.id] = el;
      svg.append(el);
    }
    root.append(h('p', { class: 'muted' }, 'Left to right: each outcome stands one step after the last one it depends on. Thick lines mark the longest chain. Point at an outcome to see only what leads to it and what it unlocks.'),
      h('div', { class: 'rm-scroll' }, svg));
  }

  // Calendar -------------------------------------------------------------
  VIEWS.calendar = {
    title: 'Calendar', key: 'c',
    load: () => api('/api/calendar'),
    render(root, d, route) {
      const only = paramSet('state');
      const states = ['waiting', 'clear', 'under way', 'done'];
      const all = d.sections.flatMap((s) => s.activities);
      root.append(pageHead(d.title, 'Order and dependencies only. A chip shows what an activity waits for and that item\'s status.',
        h('a', { class: 'btn', href: libHref(d.path) }, 'Open calendar.md')));
      if (d.meta.status) root.append(h('p', { class: 'callout' }, d.meta.status));
      if (!all.length) root.append(empty('No "## Stage N." sections with numbered activities were found in calendar.md.'));
      root.append(h('div', { class: 'toolbar no-print' },
        pills('State', 'state', states, (s) => all.filter((a) => a.state === s).length)));
      for (const s of d.sections) {
        if (s.kind !== 'stage') continue;
        const acts = s.activities.filter((a) => inSet(only, a.state));
        const current = s.number === d.current_stage;
        root.append(h('section', { class: 'stage' + (current ? ' current' : '') },
          h('h2', {}, s.title, current ? badge('current', 'current stage') : null,
            h('span', { class: 'muted count' }, `${s.activities.filter((a) => a.state === 'done').length}/${s.activities.length} done`)),
          acts.length ? h('div', { class: 'act-grid' }, acts.map((a) => activityCard(a, route.arg)))
            : empty(s.activities.length ? 'No activity matches the filter.' : 'No numbered activities.'),
          s.notes_html ? prose(s.notes_html, 'stage-notes') : null));
      }
      const notes = d.sections.filter((s) => s.kind === 'note' && s.notes_html);
      if (d.intro_html || notes.length) {
        root.append(h('section', { class: 'cal-notes' }, h('h2', {}, 'Notes from the calendar file'),
          d.intro_html ? h('details', {}, h('summary', {}, 'Introduction'), prose(d.intro_html)) : null,
          notes.map((s) => h('details', {}, h('summary', {}, s.title), prose(s.notes_html)))));
      }
    },
  };

  function activityCard(a, target) {
    return h('article', {
      class: `act t-${cssKey(a.state)}`, id: `act-${a.number}`, 'data-target': String(a.number) === target ? '1' : null,
    },
      h('header', {}, h('a', { class: 'act-n', href: `#/calendar/${a.number}`, title: 'Link to this activity' }, a.number), badge(a.state)),
      h('div', { class: 'act-body', html: a.html }),
      a.waits.length ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, 'Waits for'), a.waits.map(refChip)) : null,
      a.after_html ? h('div', { class: 'act-after muted', html: a.after_html }) : null,
      a.mentions.length ? h('div', { class: 'chips' }, h('span', { class: 'chips-label' }, 'Mentions'), a.mentions.map(refChip)) : null);
  }

  // Questions ------------------------------------------------------------
  const questionSel = makeSelection('sel.questions');
  VIEWS.questions = {
    title: 'Questions', key: 'q', expands: true,
    load: () => api('/api/questions'),
    render(root, d, route) {
      const st = paramSet('status'), pr = paramSet('priority'), who = paramSet('who');
      questionSel.prune(new Set(d.items.map((q) => q.id)));
      const shown = d.items.filter((q) => inSet(st, q.status) && inSet(pr, q.priority)
        && matchesText(route.params.q, q.id, q.title, q.body, q.affects, q.for.join(' '), q.answer));
      const people = d.people.filter((p) => d.items.some((q) => q.for.includes(p)));
      root.append(pageHead('Questions', `${d.items.length} in questions.md, grouped by who must answer. ${shown.length} match the filters.`,
        h('a', { class: 'btn', href: libHref(d.path) }, 'Open questions.md')));
      root.append(h('div', { class: 'toolbar no-print' },
        pills('For', 'who', people, (p) => d.items.filter((q) => q.for.includes(p)).length),
        pills('Status', 'status', d.statuses, (s) => d.items.filter((q) => q.status === s).length),
        pills('Priority', 'priority', d.priorities, (p) => d.items.filter((q) => q.priority === p).length),
        textFilter('q-filter', 'Filter questions'),
        questionSel.size ? h('button', { type: 'button', class: 'btn small', onclick: () => { questionSel.clear(); draw(true); } },
          `Clear selection (${questionSel.size})`) : null));
      let any = false;
      for (const person of people) {
        if (!inSet(who, person)) continue;
        const mine = d.items.filter((q) => q.for.includes(person));
        const rows = shown.filter((q) => q.for.includes(person));
        if (!rows.length) continue;
        any = true;
        const picked = mine.filter((q) => questionSel.has(q.id));
        const batch = picked.length ? picked : mine.filter((q) => q.status === 'open' || q.status === 'ready');
        const what = picked.length ? `${picked.length} selected` : `${batch.length} open or ready`;
        root.append(h('section', { class: 'group' },
          h('div', { class: 'group-head' },
            h('h2', {}, person, h('span', { class: 'muted count' }, d.statuses.map((s) => [s, mine.filter((q) => q.status === s).length])
              .filter(([, n]) => n).map(([s, n]) => `${n} ${s}`).join(', '))),
            h('button', {
              type: 'button', class: 'btn small no-print', disabled: !batch.length,
              title: 'Tick rows to choose; with none ticked, all open and ready questions for this person are used.',
              onclick: () => copyMessage(`Questions for ${person}`, questionMessage(person, batch), batch.length),
            }, `Copy as message (${what})`)),
          itemTable({
            view: 'questions', items: rows, selection: questionSel,
            columns: [
              { head: 'Question', cls: 'c-title', cell: (q) => q.title },
              { head: 'Status', cell: (q) => badge(q.status, q.status === 'other' ? q.status_raw : q.status) },
              { head: 'Priority', cell: (q) => badge(q.priority, q.priority, 'pr') },
              { head: 'Affects', cls: 'wide-only', cell: (q) => q.affects || '' },
              { head: 'Raised', cls: 'wide-only nowrap', cell: (q) => q.raised || '' },
            ],
            detail: (q) => h('div', {},
              fieldLine([['For', q.for.join(', ')], ['Affects', q.affects], ['Raised', q.raised], ['Asked', q.asked],
                ['Answer', q.answer_html ? htmlDd(q.answer_html) : ''], ['Section in file', q.group]]),
              q.body_html ? prose(q.body_html) : empty('No body text.')),
          })));
      }
      if (!any) root.append(empty(d.items.length ? 'No question matches the filters.' : 'No questions were found in questions.md.'));
      root.append(notesBlock(d.notes, 'Other text in questions.md (not items)') || '');
    },
  };

  // Dependencies ---------------------------------------------------------
  const dependencySel = makeSelection('sel.dependencies');
  VIEWS.dependencies = {
    title: 'Dependencies', key: 'd', expands: true,
    load: () => api('/api/dependencies'),
    render(root, d, route) {
      const st = paramSet('status');
      dependencySel.prune(new Set(d.items.map((x) => x.id)));
      const shown = d.items.filter((x) => inSet(st, x.status)
        && matchesText(route.params.q, x.id, x.title, x.body, x.team, x.blocks, x.fallback, x.needed));
      const picked = d.items.filter((x) => dependencySel.has(x.id));
      const batch = picked.length ? picked : d.items.filter((x) => !['received', 'not-needed'].includes(x.status));
      const what = picked.length ? `${picked.length} selected` : `${batch.length} not yet received`;
      root.append(pageHead(cfg.dependencies_label, `${d.items.length} inputs that must come from ${cfg.client} or a third party. ${shown.length} match the filters.`,
        h('button', {
          type: 'button', class: 'btn', disabled: !batch.length,
          title: 'Tick rows to choose; with none ticked, every input not yet received is used.',
          onclick: () => copyMessage(`Inputs needed from ${cfg.client}`, dependencyMessage(batch), batch.length),
        }, `Copy as message (${what})`),
        h('a', { class: 'btn', href: libHref(d.path) }, `Open ${d.path}`)));
      if (d.meta.status) root.append(h('p', { class: 'callout' }, d.meta.status));
      root.append(h('div', { class: 'toolbar no-print' },
        pills('Status', 'status', d.statuses.concat(d.items.some((x) => x.status === 'other') ? ['other'] : []),
          (s) => d.items.filter((x) => x.status === s).length),
        textFilter('d-filter', 'Filter dependencies'),
        dependencySel.size ? h('button', { type: 'button', class: 'btn small', onclick: () => { dependencySel.clear(); draw(true); } },
          `Clear selection (${dependencySel.size})`) : null));
      const groups = [...new Set(d.items.map((x) => x.group))];
      let any = false;
      for (const group of groups) {
        const rows = shown.filter((x) => x.group === group);
        if (!rows.length) continue;
        any = true;
        root.append(h('section', { class: 'group' },
          h('div', { class: 'group-head' }, h('h2', {}, group || 'Ungrouped', h('span', { class: 'muted count' }, plural(rows.length, 'item')))),
          itemTable({
            view: 'dependencies', items: rows, selection: dependencySel,
            columns: [
              { head: 'Input', cls: 'c-title', cell: (x) => x.title },
              { head: 'Team', cell: (x) => x.team },
              { head: 'Needed', cls: 'nowrap', cell: (x) => x.needed },
              { head: 'Blocks', cls: 'wide-only', cell: (x) => h('span', { html: x.blocks_html }) },
              { head: 'Status', cell: (x) => badge(x.status, x.status === 'other' ? (x.status_raw || 'other').slice(0, 28) : x.status) },
              { head: 'Fallback', cls: 'wide-only c-long', cell: (x) => h('span', { html: x.fallback_html }) },
            ],
            detail: (x) => h('div', {},
              fieldLine([['Team', x.team], ['Needed', x.needed], ['Blocks', x.blocks_html ? htmlDd(x.blocks_html) : ''],
                ['Status', x.status_raw || x.status], ['Last checked', x.last_checked],
                ['Fallback', x.fallback_html ? htmlDd(x.fallback_html) : '']]),
              x.body_html ? prose(x.body_html) : empty('No body text.')),
          })));
      }
      if (!any) root.append(empty(d.items.length ? 'No dependency matches the filters.' : `No dependencies were found in ${d.path}.`));
      root.append(notesBlock(d.notes, `Other text in ${d.path} (not items)`) || '');
    },
  };

  // Assessment -----------------------------------------------------------
  VIEWS.assessment = {
    title: 'Assessment', key: 'a', expands: true,
    load: (route) => api(route.arg === 'report' ? '/api/assessment/report' : '/api/assessment'),
    render(root, d, route) {
      if (route.arg === 'report') return renderReport(root, d);
      const sev = paramSet('severity'), conf = paramSet('confidence');
      const file = route.params.file || '', area = route.params.area || '';
      const shown = d.items.filter((f) => inSet(sev, f.severity) && inSet(conf, f.confidence)
        && (!file || f.file === file) && (!area || f.area === area)
        && matchesText(route.params.q, f.id, f.title, f.body, f.area, f.evidence, f.source));
      root.append(pageHead('Assessment', `Where the project stands: symptoms and diagnosis, no remedies. ${d.items.length} findings in ${plural(d.files.length, 'file')}; ${shown.length} match the filters.`,
        h('a', { class: 'btn', href: '#/assessment/report' }, 'Report view')));
      if (!d.items.length) {
        root.append(empty(d.files.length ? 'The assessment files hold no findings in the "### ID · title" shape yet.' : 'No findings yet: assessment/ is empty.'));
        return;
      }
      const extra = (list, key) => list.concat(d.items.some((f) => f[key] === 'other') ? ['other'] : []);
      root.append(h('div', { class: 'toolbar no-print' },
        pills('Severity', 'severity', extra(d.severities, 'severity'), (s) => d.items.filter((f) => f.severity === s).length),
        pills('Confidence', 'confidence', extra(d.confidences, 'confidence'), (s) => d.items.filter((f) => f.confidence === s).length),
        selectFilter('a-file', 'File', 'file', d.files.map((f) => ({ value: f.path, label: `${f.title} (${f.count})` }))),
        selectFilter('a-area', 'Area', 'area', d.areas.map((a) => ({ value: a, label: a }))),
        textFilter('a-filter', 'Filter findings')));
      for (const f of d.files) {
        const rows = shown.filter((x) => x.file === f.path);
        if (!rows.length) continue;
        root.append(h('section', { class: 'group' },
          h('div', { class: 'group-head' },
            h('h2', {}, f.title, h('span', { class: 'muted count' }, d.severities.map((s) => [s, rows.filter((x) => x.severity === s).length])
              .filter(([, n]) => n).map(([s, n]) => `${n} ${s}`).join(', '))),
            h('a', { class: 'btn small no-print', href: libHref(f.path) }, 'Open file')),
          itemTable({
            view: 'assessment', items: rows,
            columns: [
              { head: 'Finding', cls: 'c-title', cell: (x) => x.title },
              { head: 'Severity', cell: (x) => badge(x.severity, x.severity === 'other' ? (x.severity_raw || 'not set') : x.severity) },
              { head: 'Confidence', cell: (x) => h('span', { class: `conf conf-${cssKey(x.confidence)}` }, x.confidence === 'other' ? 'not set' : x.confidence) },
              { head: 'Area', cls: 'wide-only', cell: (x) => x.area },
              { head: 'Seen', cls: 'wide-only nowrap', cell: (x) => x.seen },
            ],
            detail: (x) => h('div', {},
              x.body_html ? prose(x.body_html) : empty('No body text.'),
              fieldLine([['Evidence', x.evidence_html ? htmlDd(x.evidence_html) : ''],
                ['Source review', x.source ? h('dd', {}, x.source_href ? h('a', { href: x.source_href }, x.source) : x.source) : ''],
                ['Area', x.area], ['Seen', x.seen],
                ['In file', h('dd', {}, h('a', { href: libHref(x.file, null) }, x.file), x.group ? ` · ${x.group}` : '')]])),
          })));
      }
      if (!shown.length) root.append(empty('No finding matches the filters.'));
    },
  };

  function renderReport(root, d) {
    root.append(pageHead('Assessment report', `${plural(d.findings, 'finding')} in ${plural(d.files, 'file')}, in file order. Generated ${d.generated}.`,
      h('a', { class: 'btn', href: '#/assessment' }, 'Back to findings'),
      h('button', { type: 'button', class: 'btn primary', onclick: () => window.print() }, 'Print')));
    root.append(d.html ? h('article', { class: 'md report', html: d.html }) : empty('No assessment files yet.'));
  }

  // Decisions ------------------------------------------------------------
  VIEWS.decisions = {
    title: 'Decisions', key: 'e',
    load: () => api('/api/decisions'),
    render(root, d, route) {
      const shown = d.items.filter((x) => matchesText(route.params.q, x.date, x.raw, x.group));
      root.append(pageHead('Decisions', `${d.items.length} in decisions.md, newest first. ${shown.length} shown.`,
        h('a', { class: 'btn', href: libHref(d.path) }, 'Open decisions.md')));
      root.append(h('div', { class: 'toolbar no-print' }, textFilter('e-filter', 'Filter decisions')));
      if (!shown.length) { root.append(empty(d.items.length ? 'No decision matches the filter.' : 'No "- YYYY-MM-DD. Text. By." lines were found.')); return; }
      const dates = [...new Set(shown.map((x) => x.date))];
      root.append(h('div', { class: 'timeline' }, dates.map((date) => h('section', {},
        h('h2', { class: 'date' }, date),
        h('ul', { class: 'plain' }, shown.filter((x) => x.date === date).map((x) => h('li', { class: 'decision' },
          h('div', { class: 'md', html: x.html }),
          h('div', { class: 'decision-meta muted' }, [x.by && `By ${x.by}`, x.note, x.group].filter(Boolean).join(' · ')))))))));
    },
  };

  // Daily log ------------------------------------------------------------
  VIEWS.log = {
    title: 'Log', key: 'j',
    load: () => api('/api/log'),
    render(root, d, route) {
      root.append(pageHead(d.label, `${plural(d.days.length, 'worked day')}, newest first. Prompts are shown as quoted blocks with a marker.`));
      if (!d.days.length) { root.append(empty(`No ${d.dir}/YYYY-MM-DD.md files yet.`)); return; }
      const day = d.days.find((x) => x.date === route.arg) || d.days[0];
      root.append(h('nav', { class: 'days no-print', 'aria-label': 'Days' }, d.days.map((x) => h('a', {
        href: `#/log/${x.date}`, class: 'pill', 'aria-current': x === day ? 'page' : null,
      }, x.date))));
      root.append(h('article', { class: 'daylog' },
        h('header', { class: 'doc-head' }, h('h2', {}, day.title),
          h('p', { class: 'muted' }, h('a', { href: libHref(day.path) }, day.path), ` · modified ${day.modified}`)),
        day.sections.map((s) => h('section', { class: `bit-section ${s.kind}` },
          s.title ? h('h3', {}, s.kind === 'prompt' ? h('span', { class: 'prompt-tag' }, 'Prompt') : null, s.title) : null,
          prose(s.html)))));
    },
  };

  // Library --------------------------------------------------------------
  VIEWS.library = {
    title: 'Library', key: 'l',
    async load(route) {
      const lib = await api('/api/library');
      const first = lib.groups.length ? lib.groups[0].files[0].path : '';
      const path = route.arg || first;
      let file = null, error = '';
      if (path) {
        try { file = await api('/api/file?path=' + encodeURIComponent(path)); } catch (err) { error = err.message; }
      }
      return { lib, file, error, path };
    },
    render(root, d) {
      const total = d.lib.groups.reduce((n, g) => n + g.files.length, 0);
      root.append(pageHead('Library', `Every Markdown and text file in the brain: ${plural(total, 'file')}.`));
      const collapsed = new Set(store.get('lib.collapsed', []));
      const tree = h('nav', { class: 'tree', 'aria-label': 'Files' }, d.lib.groups.map((g) => {
        const holds = g.files.some((f) => f.path === d.path);
        const details = h('details', { open: holds || !collapsed.has(g.name) },
          h('summary', {}, g.name, h('span', { class: 'muted count' }, g.files.length)),
          h('ul', { class: 'plain' }, g.files.map((f) => {
            const short = g.dir && f.path.startsWith(g.dir + '/') ? f.path.slice(g.dir.length + 1) : f.path;
            return h('li', {}, h('a', {
              href: libHref(f.path), 'aria-current': f.path === d.path ? 'page' : null,
              title: [f.title, f.desc, `modified ${f.modified}`].filter(Boolean).join('\n'),
            }, short));
          })));
        details.addEventListener('toggle', () => {
          details.open ? collapsed.delete(g.name) : collapsed.add(g.name);
          store.set('lib.collapsed', [...collapsed]);
        });
        return details;
      }));
      const doc = h('article', { class: 'doc' });
      if (d.error) {
        doc.append(h('div', { class: 'empty error' }, h('h2', {}, 'Cannot show this file'), h('p', {}, `${d.path}: ${d.error}`)));
      } else if (d.file) {
        const f = d.file;
        const toc = f.toc.filter((t) => t.level <= 3);
        doc.append(h('header', { class: 'doc-head' },
          h('p', { class: 'path' }, f.path),
          h('p', { class: 'muted' }, `Last modified ${f.modified} · ${plural(f.lines, 'line')}`),
          Object.keys(f.meta).length ? h('dl', { class: 'meta' }, Object.entries(f.meta).map(([k, v]) =>
            h('div', {}, h('dt', {}, k), h('dd', { html: v })))) : null,
          toc.length >= 4 ? h('details', { class: 'toc', open: toc.length <= 14 }, h('summary', {}, `Contents (${toc.length})`),
            h('ul', { class: 'plain' }, toc.map((t) => h('li', { class: `l${t.level}` },
              h('a', { href: libHref(f.path, t.slug) }, t.text))))) : null));
        doc.append(prose(f.html));
      } else {
        doc.append(empty('The brain holds no Markdown files.'));
      }
      root.append(h('div', { class: 'library' }, tree, doc));
    },
  };

  // Search ---------------------------------------------------------------
  VIEWS.search = {
    title: 'Search', key: null,
    load: (route) => api('/api/search?q=' + encodeURIComponent(route.params.q || '')),
    render(root, d) {
      const input = $('#search-input');
      if (document.activeElement !== input) input.value = d.query;
      root.append(pageHead('Search', d.query
        ? `${plural(d.total, 'matching line')} in ${plural(d.files.length + (d.more_files || 0), 'file')} for "${d.query}".`
        : 'Type in the search box. Every word must occur on the same line; case is ignored.'));
      if (d.mode === 'any') root.append(h('p', { class: 'callout' }, 'No single line holds every word. Showing lines with any of the words, in files that hold all of them.'));
      if (d.query && !d.files.length) root.append(empty(d.terms.length && d.mode === 'none' ? 'Use at least two characters.' : 'Nothing found.'));
      for (const f of d.files) {
        root.append(h('section', { class: 'hit-file' },
          h('h2', {}, h('a', { href: f.href }, f.title), h('span', { class: 'muted count' }, `${f.path} · ${f.count ? plural(f.count, 'line') : 'file name matches'}`)),
          h('ul', { class: 'plain hits' }, f.hits.map((hit) => h('li', {},
            h('a', { class: 'hit', href: hit.href },
              h('span', { class: 'hit-where' }, [hit.item, hit.heading, `line ${hit.line}`].filter(Boolean).join(' · ')),
              h('span', { class: 'hit-text', html: hit.snippet_html }))))),
          f.count > f.hits.length ? h('p', { class: 'muted' }, `and ${f.count - f.hits.length} more in this file`) : null));
      }
      if (d.more_files) root.append(h('p', { class: 'muted' }, `${d.more_files} more files match; narrow the search.`));
    },
  };

  // ---------------------------------------------------------------- chrome

  const NAV = [
    ['today', 'Today', null], ['roadmap', 'Roadmap', null], ['calendar', 'Calendar', null],
    ['questions', 'Questions', 'questions'], ['dependencies', 'Dependencies', 'dependencies'],
    ['assessment', 'Assessment', 'assessment'], ['decisions', 'Decisions', null], ['log', 'Log', null],
    ['library', 'Library', 'files'],
  ];

  /** Read brain.json through the API and apply the title and labels. */
  async function loadConfig() {
    try { Object.assign(cfg, await api('/api/config')); } catch { /* keep the defaults */ }
    VIEWS.dependencies.title = cfg.dependencies_label;
    VIEWS.log.title = cfg.log_label;
    for (const row of NAV) {
      if (row[0] === 'dependencies') row[1] = cfg.dependencies_label;
      if (row[0] === 'log') row[1] = cfg.log_label;
    }
    $('#brand-title').textContent = cfg.title;
    $('#brand-sub').textContent = cfg.subtitle;
    $('#help-roadmap').hidden = !cfg.roadmap;
    $('#help-dependencies').textContent = cfg.dependencies_label;
    $('#help-log').textContent = cfg.log_label;
    document.title = cfg.title;
  }

  function buildNav() {
    $('#nav').replaceChildren(h('ul', {}, NAV.filter(([view]) => view !== 'roadmap' || cfg.roadmap).map(([view, label, count]) => h('li', {}, h('a', {
      href: `#/${view}`, 'data-view': view, title: `${label} (g then ${VIEWS[view].key})`,
    }, h('span', { class: 'nav-label' }, label),
      count ? h('span', { class: 'nav-n', 'data-count': count }, '') : null,
      h('kbd', {}, VIEWS[view].key))))));
  }

  function markNav(view) {
    for (const a of $$('#nav a')) {
      if (a.dataset.view === view) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    }
  }

  async function loadRefs() {
    try {
      const data = await api('/api/refs');
      state.refs = data.refs;
      state.nav = data.nav;
      for (const el of $$('#nav [data-count]')) el.textContent = data.nav[el.dataset.count] ?? '';
    } catch { /* the sync line already reports a dead server */ }
  }

  function setSync(ok, text) {
    const el = $('#sync');
    el.textContent = text;
    el.classList.toggle('offline', !ok);
  }

  async function poll() {
    if (document.hidden) return;
    let info;
    try { info = await api('/api/version'); } catch {
      setSync(false, 'Server not reachable. Start it with: python app\\server.py');
      return;
    }
    const clock = new Date().toTimeString().slice(0, 8);
    if (state.version === null) {
      state.version = info.version;
    } else if (info.version !== state.version) {
      if ($('dialog[open]')) return; // refresh once the dialog is closed
      state.version = info.version;
      await loadConfig();
      buildNav();
      await loadRefs();
      await navigate(true);
      setSync(true, `Files changed, view refreshed ${clock}`);
      return;
    }
    setSync(true, `Read-only · in sync ${clock}`);
  }

  const THEMES = ['auto', 'light', 'dark'];
  function applyTheme(theme) {
    if (theme === 'auto') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = theme;
    $('#theme-toggle').textContent = `Theme: ${theme}`;
  }

  function bindChrome() {
    let theme = store.get('theme', 'auto');
    if (!THEMES.includes(theme)) theme = 'auto';
    applyTheme(theme);
    $('#theme-toggle').addEventListener('click', () => {
      theme = THEMES[(THEMES.indexOf(theme) + 1) % THEMES.length];
      store.set('theme', theme);
      applyTheme(theme);
    });
    $('#help-toggle').addEventListener('click', () => $('#help-dialog').showModal());
    $('#copy-again').addEventListener('click', async () => {
      const ok = await writeClipboard($('#copy-text'));
      toast(ok ? 'Copied' : 'Clipboard not available: press Ctrl+C');
    });

    const input = $('#search-input');
    let timer = 0;
    const go = (push) => {
      const hash = makeHash('search', '', { q: input.value.trim() });
      if (state.route && state.route.view === 'search' && !push) { history.replaceState(null, '', hash); navigate(); }
      else if (location.hash !== hash) location.hash = hash;
    };
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => go(false), 250); });
    $('#search-form').addEventListener('submit', (e) => { e.preventDefault(); clearTimeout(timer); go(true); });

    let pendingG = 0;
    document.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const el = e.target;
      const typing = el.matches && el.matches('input, textarea, select, [contenteditable]');
      if (e.key === 'Escape' && typing) { el.blur(); return; }
      if (typing || $('dialog[open]')) return;
      if (e.key === '/') { e.preventDefault(); input.focus(); input.select(); return; }
      if (e.key === '?') { e.preventDefault(); $('#help-dialog').showModal(); return; }
      if (pendingG && Date.now() - pendingG < 1500) {
        pendingG = 0;
        const hit = Object.entries(VIEWS).find(([, v]) => v.key === e.key.toLowerCase());
        if (hit && (hit[0] !== 'roadmap' || cfg.roadmap)) { e.preventDefault(); location.hash = `#/${hit[0]}`; }
        return;
      }
      if (e.key === 'g') pendingG = Date.now();
    });

    // A link to a heading of the file already on screen scrolls instead of reloading.
    document.addEventListener('click', (e) => {
      const a = e.target.closest && e.target.closest('a[href^="#/"]');
      if (!a || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const to = parseHash(a.getAttribute('href'));
      const cur = state.route;
      if (!cur || to.view !== cur.view || to.arg !== cur.arg) return;
      const target = to.params.h ? document.getElementById('h-' + to.params.h) : null;
      if (!target) return;
      e.preventDefault();
      history.replaceState(null, '', a.getAttribute('href'));
      state.shown = location.hash;
      cur.params.h = to.params.h;
      target.scrollIntoView({ block: 'start', behavior: 'smooth' });
    });

    window.addEventListener('hashchange', () => navigate());
    document.addEventListener('visibilitychange', poll);
    setInterval(poll, 4000);
  }

  bindChrome();
  loadConfig().then(() => { buildNav(); return loadRefs(); }).then(() => navigate()).then(poll);
})();
