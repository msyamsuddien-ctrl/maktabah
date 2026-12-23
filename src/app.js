'use strict';
const $ = (s, r = document) => r.querySelector(s);
const app = $('#app');
const AR = n => num(n);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const LS = { get: (k, d) => { try { const v = localStorage.getItem('mk_' + k); return v == null ? d : JSON.parse(v); } catch { return d; } }, set: (k, v) => localStorage.setItem('mk_' + k, JSON.stringify(v)) };
let CAT, BOOK = {}, NAV = {}, TEXT = {}, NORM = {};

// ---------- normalisasi Arab (sama dengan build.py) ----------
const HAR = /[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u08d3-\u08ff]/;
function nch(c) {
  if (HAR.test(c)) return '';
  if ('أإآٱٲٳ'.includes(c)) return 'ا';
  if ("'’‘`ʼʻʿʾ".includes(c)) return '';
  if (/[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]/.test(c)) { const d = c.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); return (d[0] || c).toLowerCase(); }
  if (c === 'ة') return 'ه'; if (c === 'ى') return 'ي'; if (c === 'ؤ') return 'و'; if (c === 'ئ') return 'ي';
  const d = '٠١٢٣٤٥٦٧٨٩'.indexOf(c); if (d >= 0) return String(d);
  const e = '۰۱۲۳۴۵۶۷۸۹'.indexOf(c); if (e >= 0) return String(e);
  if (/[\p{L}\p{N}]/u.test(c)) return c;
  return ' ';
}
function normMap(s) { // returns {n: normalized, m: index map n->s}
  let n = '', m = [], sp = true;
  for (let i = 0; i < s.length; i++) {
    const o = nch(s[i]);
    if (!o) continue;
    if (o === ' ') { if (!sp) { n += ' '; m.push(i); sp = true; } continue; }
    n += o; m.push(i); sp = false;
  }
  return { n, m };
}
const norm = s => normMap(s).n.trim();
// ---------- data ----------
async function J(u) { const r = await fetch(u); if (!r.ok) throw new Error(u); return r.json(); }
async function nav(id) { return NAV[id] || (NAV[id] = await J(`/data/${id}.nav.json?v=${BOOK[id].v}`)); }
async function text(id) { return TEXT[id] || (TEXT[id] = await J(`/data/${id}.text.json?v=${BOOK[id].v}`)); }
async function normd(id) { if (!NORM[id]) { const t = await text(id); NORM[id] = t.map(normMap); } return NORM[id]; }
const lab = (b, p) => { if (b.textOnly && !(R && R.id === b.id && R.mode === 'p' && b.hasPdf)) return ''; const o = b.labelOffset || 0; return o && p > o ? AR(p - o) : AR(p); };
const plab = (b, p, pdf) => (pdf || (R && R.id === b.id && R.mode === 'p' && b.hasPdf)) ? t('page', { n: AR(p) }) : (b.textOnly ? t('section_n', { n: AR(p) }) : (b.labelOffset ? t('page', { n: lab(b, p) }) + (p - b.labelOffset > 0 ? '' : t('front', { n: AR(p) })) : t('page', { n: AR(p) })));
const readUrl = (id, p, q, m) => { const sp = new URLSearchParams(); if (q) sp.set('q', q); if (m) sp.set('m', m); const qs = sp.toString(); return `#/read/${id}/${p}` + (qs ? '?' + qs : ''); };
const pdfModeOf = () => !!(R && R.mode === 'p' && BOOK[R.id] && BOOK[R.id].textOnly && BOOK[R.id].hasPdf);
const pageMax = (b, mode) => (mode === 'p' && b.hasPdf && b.pdfPages) ? b.pdfPages : b.pages;
const modeParam = () => pdfModeOf() ? 'p' : '';
function toast(msg, ms) { const d = document.createElement('div'); d.className = 'toast'; d.textContent = msg; document.body.append(d); setTimeout(() => d.remove(), ms || 2600); }
// ---------- settings ----------
function applySettings() {
  const s = LS.get('set', {});
  const keep = ['reading', 'has-tabs'].filter(c => document.body.classList.contains(c));
  document.body.className = s.theme || '';
  keep.forEach(c => document.body.classList.add(c));
  document.documentElement.style.setProperty('--fs', (s.fs || 20) + 'px');
  document.documentElement.style.setProperty('--sn', s.sn || 1);
  $('meta[name=theme-color]').content = s.theme === 'dark' ? '#0b3a2c' : '#0f4d3a';
  if (typeof applyLangChrome === 'function') applyLangChrome();
}
// ---------- history / marks ----------
function remember(id, p) {
  if (pdfModeOf() && R.id === id) { const pp = LS.get('perPdf', {}); pp[id] = p; LS.set('perPdf', pp); return; }
  LS.set('last', { id, p, t: Date.now() });
  const h = LS.get('hist', []).filter(x => !(x.id === id && x.p === p)); h.unshift({ id, p, t: Date.now() }); LS.set('hist', h.slice(0, 60));
  const per = LS.get('per', {}); per[id] = p; LS.set('per', per);
}
const marks = () => LS.get('marks', []);
// ---------- views ----------
// ---------- katalog: entri (kitab utuh + karya di dalam majmu + مجموعات الأجزاء) ----------
const FOLDER = '<svg class="fold" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 6.5A2.5 2.5 0 0 1 4.5 4h4.6l2 2.2h8.4A2.5 2.5 0 0 1 22 8.7v8.8a2.5 2.5 0 0 1-2.5 2.5h-15A2.5 2.5 0 0 1 2 17.5z"/></svg>';
const JUZ_ORD = ['', 'الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع', 'العاشر'];
let ENT = null;
function onLangChange() { ENT = null; if (typeof renderTabbar === 'function') renderTabbar(); }
const groupMeta = gid => (CAT.groups || []).find(g => g.id === gid);
const volsOf = gid => CAT.books.filter(b => b.group === gid).sort((a, b) => (a.volume || 0) - (b.volume || 0));
function volLabelOf(b) {
  if (b.volLabel) return b.volLabel;
  if (b.volKind === 'fihris') return t('fihris_vol');
  if (b.volume && LANG === 'ar' && b.volume < JUZ_ORD.length) return 'الجزء ' + JUZ_ORD[b.volume];
  if (b.volume) return t('vol_n', { n: AR(b.volume) });
  return b.short;
}
function groupBadge(vols) {
  const parts = vols.filter(v => v.volKind !== 'fihris');
  const hasF = vols.some(v => v.volKind === 'fihris');
  const n = parts.length || vols.length;
  if (parts.length && parts.every(v => v.volKind === 'qism')) return n === 2 ? t('n_qism_2') : t('n_qism', { n: AR(n) });
  if (parts.length && parts.every(v => v.volKind === 'mujallad')) return n === 2 ? t('n_mujallad_2') : t('n_mujallad', { n: AR(n) });
  if (hasF) return n === 2 ? t('n_ajza_2_fihris') : t('n_ajza_fihris', { n: AR(n) });
  return n === 2 ? t('n_ajza_2') : t('n_ajza', { n: AR(n) });
}
function bookHref(b) {
  const per = LS.get('per', {});
  if (b.pdfOnly && !b.hasToc) return readUrl(b.id, per[b.id] || 1);
  return `#/book/${b.id}`;
}
function entries() {
  if (ENT) return ENT; ENT = [];
  const seen = new Set();
  for (const b of CAT.books) {
    if (b.group) {
      if (seen.has(b.group)) continue;
      seen.add(b.group);
      const g = groupMeta(b.group) || { id: b.group, title: b.title, short: b.short };
      const vols = volsOf(b.group);
      const head = vols[0] || b;
      const badge = groupBadge(vols);
      const filter = [g.title, g.short, head.author, ...vols.map(v => [v.title, v.short, volLabelOf(v)].join(' '))].join(' ');
      for (const au of (head.authors && head.authors.length ? head.authors : [head.author || ''])) ENT.push({ b: head, groupId: g.id, isGroup: true, badge, filter, title: g.title, author: au, authors: head.authors || [head.author || ''], qism: head.qism || '', branch: head.branch || '', href: `#/group/${g.id}`, meta: badge });
      continue;
    }
    const ws = b.works || [];
    if (!ws.length || b.whole) for (const au of (b.authors && b.authors.length ? b.authors : [b.author || ''])) ENT.push({ b, title: b.title, author: au, authors: b.authors || [b.author || ''], qism: b.qism || '', branch: b.branch || '', href: bookHref(b), meta: (b.note ? b.note + ' · ' : '') + (b.textOnly ? (b.hasPdf ? t('text_pdf') : t('text_only')) : t('n_pages', { n: AR(b.pages) })) });
    for (const w of ws) ENT.push({ b, w, title: w.title, author: w.author || b.author || '', qism: w.qism || b.qism || '', branch: w.branch || b.branch || '', href: `#/book/${b.id}?w=${w.no}`, meta: t('within', { title: b.short, from: lab(b, w.from), to: lab(b, w.to) }) });
  }
  return ENT;
}
const skey = t => norm(t).replace(/^ال/, '');
const byTitle = (x, y) => skey(x.title).localeCompare(skey(y.title), 'ar');
const isTr = e => (e.b || e).lang === 'id';
const TRH = () => `<div class="let trh">${t('translations')}</div>`;
const erow = (e, sub) => {
  const badge = e.badge ? `<span class="cnt">${esc(e.badge)}</span>` : '';
  const title = `<span class="etl"><span class="et">${esc(e.title)}</span>${badge}</span><span class="em">${esc(sub(e))}</span>`;
  const filt = e.filter ? ` data-filter="${esc(e.filter)}"` : '';
  return e.b.cover && !e.w ? `<a class="erow th${e.isGroup ? ' grp' : ''}" href="${e.href}"${filt}><img src="/covers/${e.b.id}.jpg?v=${e.b.v}" alt="" loading="lazy"><span>${title}</span></a>` : `<a class="erow${e.isGroup ? ' grp' : ''}" href="${e.href}"${filt}>${title}</a>`;
};
const frow = (href, name, n, sub = '') => `<a class="frow" href="${href}">${FOLDER}<span class="ft"><b>${esc(name)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}</span><span class="cnt">${AR(n)}</span></a>`;
const uniq = L => { const s = new Set(); return L.filter(e => !s.has(e.href) && s.add(e.href)); };
const AUS = e => (e.authors || [e.author]).filter(Boolean).join(t('comma'));
function group(list, k) { const m = new Map(); for (const e of list) { const v = e[k] || '—'; if (!m.has(v)) m.set(v, []); m.get(v).push(e); } return m; }
function home(qp) {
  const tab = qp.get('tab') || 'all', E = entries();
  const last = LS.get('last'); let h = '';
  h += `<div class="hlogo"><img src="/icons/logo.png" alt="${esc(t('brand'))}" width="480" height="358"></div>`;
  h += `<form class="sbar card" id="qs"><input type="search" name="q" placeholder="${esc(t('search_ph'))}"><button class="btn">${esc(t('search_btn'))}</button></form>`;
  if (last && BOOK[last.id]) h += `<div class="resume"><div><div class="muted">${esc(t('continue_reading'))}</div><b>${esc(BOOK[last.id].short)}</b> — ${plab(BOOK[last.id], last.p)}</div><a class="btn" href="${readUrl(last.id, last.p)}">${esc(t('continue_btn'))}</a></div>`;
  h += `<div class="tabs htabs">${[['all', t('all')], ['au', t('authors')], ['qs', t('sections')]].map(([k, lab]) => `<a href="#/?tab=${k}" class="${k === tab ? 'on' : ''}">${esc(lab)}</a>`).join('')}</div>`;
  if (tab === 'au') {
    const g = group(E, 'author');
    h += `<div class="sbar"><input type="search" id="hf" placeholder="${esc(t('filter_authors'))}"></div><div class="list" id="hl">` + [...g].sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0], 'ar')).map(([a, l]) => frow(`#/author/${encodeURIComponent(a)}`, a, l.length)).join('') + '</div>';
  } else if (tab === 'qs') {
    const g = group(uniq(E), 'qism'), order = CAT.aqsam || [];
    const ks = [...g.keys()].sort((x, y) => ((order.indexOf(x) + 1) || 99) - ((order.indexOf(y) + 1) || 99));
    h += `<div class="list" id="hl">` + ks.map(q => frow(`#/qism/${encodeURIComponent(q)}`, qismLabel(q), g.get(q).length, [...group(g.get(q), 'branch').keys()].map(qismLabel).join(t('comma')))).join('') + '</div>';
  } else {
    const L0 = uniq(E).sort(byTitle), L = L0.filter(e => !isTr(e)), LT = L0.filter(isTr); let cur = '', body = '', letters = [];
    for (const e of L) { const c = skey(e.title)[0] || '#'; if (c !== cur) { cur = c; letters.push(c); body += `<div class="let" id="L-${c}">${c}</div>`; } body += erow(e, x => [AUS(x), qismLabel(x.qism)].filter(Boolean).join(' · ')); }
    if (LT.length) body += TRH() + LT.map(e => erow(e, x => [AUS(x), qismLabel(x.qism)].filter(Boolean).join(' · '))).join('');
    h += `<div class="sbar"><input type="search" id="hf" placeholder="${esc(t('filter_titles'))}"><span class="muted">${t('n_books', { n: AR(L0.length) })}</span></div><div class="az">${letters.map(c => `<a data-l="${c}">${c}</a>`).join('')}</div><div class="list" id="hl">${body}</div>`;
  }
  app.innerHTML = h;
  $('#qs').onsubmit = e => { e.preventDefault(); location.hash = '#/search?q=' + encodeURIComponent(e.target.q.value); };
  app.querySelectorAll('.az a').forEach(a => a.onclick = () => { const t = document.getElementById('L-' + a.dataset.l); if (t) window.scrollTo(0, t.getBoundingClientRect().top + scrollY - 60); });
  const hf = $('#hf'); if (hf) hf.oninput = () => { const q = norm(hf.value); app.querySelectorAll('#hl > a').forEach(x => { const hay = x.getAttribute('data-filter') || x.textContent; x.style.display = !q || norm(hay).includes(q) ? '' : 'none'; }); app.querySelectorAll('#hl .let').forEach(x => x.style.display = q ? 'none' : ''); };
}
function listPage(kind, name, qp) {
  const E = uniq(entries().filter(e => e[kind] === name)).sort((x, y) => (!!(y.b.pin && !y.w) - !!(x.b.pin && !x.w)) || ((x.b.pin && !x.w && y.b.pin && !y.w) ? (x.b.no || 0) - (y.b.no || 0) : 0) || byTitle(x, y));
  const sub = qp.get('s') || '', fk = kind === 'author' ? 'qism' : 'branch';
  const g = group(E, fk);
  let h = `<p><a href="#/?tab=${kind === 'author' ? 'au' : 'qs'}" class="muted">› ${kind === 'author' ? t('authors') : t('sections')}</a></p><div class="card"><h1>${FOLDER} ${esc(kind === 'qism' ? qismLabel(name) : name)}</h1><div class="muted">${t('n_books_risala', { n: AR(E.length) })}</div></div>`;
  if (g.size > 1 || kind === 'qism') h += `<div class="chips"><a class="ch ${sub ? '' : 'on'}" href="#/${kind}/${encodeURIComponent(name)}">${t('all')}</a>${[...g].map(([k, l]) => `<a class="ch ${sub === k ? 'on' : ''}" href="#/${kind}/${encodeURIComponent(name)}?s=${encodeURIComponent(k)}">${esc(qismLabel(k))} (${AR(l.length)})</a>`).join('')}</div>`;
  h += '<div class="list">';
  const rw = e => erow(e, x => (kind === 'author' ? [x.branch, x.isGroup ? '' : x.meta] : [AUS(x), x.isGroup ? '' : x.meta]).filter(Boolean).join(' · ')); const TL = [];
  for (const [k, l] of g) { if (sub && sub !== k) continue; const la = l.filter(e => !isTr(e)); TL.push(...l.filter(isTr)); if (la.length) h += `<div class="let">${esc(qismLabel(k))}</div>` + la.map(rw).join(''); }
  if (TL.length) h += TRH() + TL.map(rw).join('');
  app.innerHTML = h + '</div>';
}
function tocTree(b, toc, range) {
  let items = toc.map((e, i) => ({ l: e[0], t: e[1], p: e[2], a: e[3], i }));
  if (range) items = items.filter(e => e.p >= range.from && e.p <= range.to);
  const root = { kids: [], l: 0 }; const st = [root];
  for (const e of items) { e.kids = []; while (st.length > 1 && st[st.length - 1].l >= e.l) st.pop(); st[st.length - 1].kids.push(e); st.push(e); }
  const r = n => `<ul class="toc">${n.kids.map(e => `<li class="l${e.l}">${''}<a class="e" href="${readUrl(b.id, e.p)}${e.a ? (b.textOnly ? '?a=' : '&a=') + e.a : ''}">${e.kids.length ? `<span class="tw" data-tw>▾</span>` : '<span class="tw"></span>'}<span class="tt">${esc(e.t)}</span><span class="pg">${lab(b, e.p)}</span></a>${e.kids.length ? r(e) : ''}</li>`).join('')}</ul>`;
  return r(root);
}
async function book(id, qp) {
  const b = BOOK[id]; if (!b) return home(new URLSearchParams());
  const w = qp.get('w') && b.works.find(x => x.no == qp.get('w'));
  const n = await nav(id); const per = LS.get('per', {});
  // PDF-only books: open the functional PDF viewer by default unless a tab was requested.
  if (b.pdfOnly && !b.hasToc && !qp.get('t') && !qp.get('w')) { location.replace(readUrl(id, per[id] || 1)); return; }
  const tabs = [['toc', t('toc')]].concat(n.fihris.map((f, i) => ['f' + i, f.title.replace(/^فهرس /, '')])).concat([['in', t('search_in_book')], ['mk', t('my_marks')]]);
  const tab = qp.get('t') || 'toc';
  const start = w ? w.from : 1;
  let h = `<div class="card">${b.cover && !w ? `<img class="bcov" src="/covers/${b.id}.jpg?v=${b.v}" alt="">` : ''}<h1>${esc(w ? w.title : b.title)}</h1>
   <div class="muted">${w ? t('within', { title: b.title, from: lab(b, w.from), to: lab(b, w.to) }) : `${b.textOnly ? t('text_edition') + (b.hasPdf ? t('pdf_also', { n: AR(b.pdfPages) }) : '') : t('n_pages', { n: AR(b.pages) })}${b.note ? ' · ' + esc(b.note) : ''}`}</div>
   <p><a class="btn" href="${readUrl(id, start)}">${esc(t('read_start'))}</a> ${per[id] ? `<a class="btn" href="${readUrl(id, per[id])}">${esc(t('continue_from', { where: plab(b, per[id]) }))}</a>` : ''}
   <button class="btn sec" id="off">${esc(t('save_offline'))}</button>
   ${w ? `<a class="btn sec" href="#/book/${id}">${esc(t('whole_collection'))}</a>` : ''}${b.group && !w ? `<a class="btn sec" href="#/group/${b.group}">${esc(t('all_volumes'))}</a>` : ''}</p></div>
   <div class="tabs">${tabs.map(([k, t]) => `<button data-t="${k}" class="${k === tab ? 'on' : ''}">${esc(t)}</button>`).join('')}</div><div id="tb"></div>`;
  app.innerHTML = h;
  app.querySelectorAll('.tabs button').forEach(x => x.onclick = () => { qp.set('t', x.dataset.t); history.replaceState(null, '', `#/book/${id}?${qp}`); book(id, qp); });
  $('#off').onclick = () => saveOffline(id);
  const tb = $('#tb');
  if (tab === 'toc') {
    if (!n.toc.length) {
      tb.innerHTML = `<div class="card"><p>${esc(t('pdf_only_toc'))}</p>
       <p class="muted">${esc(b.note || t('open_to_read'))}</p>
       <p><a class="btn" href="${readUrl(id, start)}">${esc(t('open_pdf'))}</a></p></div>`;
    } else {
      tb.innerHTML = `<div class="sbar"><input type="search" id="tf" placeholder="${esc(t('filter_titles'))}"><button class="btn sec" id="fold">${esc(t('fold'))}</button></div><div id="tt">${tocTree(b, n.toc, w)}</div>`;
      tb.addEventListener('click', e => { if (e.target.dataset.tw !== undefined) { e.preventDefault(); e.target.closest('li').classList.toggle('closed'); e.target.textContent = e.target.closest('li').classList.contains('closed') ? '◂' : '▾'; } });
      let folded = false; $('#fold').onclick = () => { folded = !folded; tb.querySelectorAll('.toc li.l1').forEach(li => li.querySelector('ul') && li.classList.toggle('closed', folded)); };
      $('#tf').oninput = e => { const q = norm(e.target.value); tb.querySelectorAll('.toc li').forEach(li => { li.style.display = !q || norm(li.textContent).includes(q) ? '' : 'none'; if (q) li.classList.remove('closed'); }); };
    }
  } else if (tab[0] === 'f') {
    const f = n.fihris[+tab.slice(1)];
    const its = w ? f.items.filter(it => it[1].some(p => p >= w.from && p <= w.to)) : f.items;
    const render = q => { let g = null, o = ''; for (const it of its) { if (q && !norm(it[0] + ' ' + it[2]).includes(q)) continue; if (it[2] !== g) { g = it[2]; if (g) o += `<div class="fgroup">${esc(g)}</div>`; } o += `<div class="row"><span>${esc(it[0])}</span><span class="pills">${it[1].map(p => `<a href="${readUrl(id, p)}">${lab(b, p)}</a>`).join('')}</span></div>`; } return o || `<p class="muted">${esc(t('nothing'))}</p>`; };
    tb.innerHTML = `<div class="sbar"><input type="search" id="ff" placeholder="${esc(t('filter'))}"></div><p class="muted">${t('n_entries', { n: AR(its.length) })}</p><div id="fl">${render('')}</div>`;
    $('#ff').oninput = e => $('#fl').innerHTML = render(norm(e.target.value));
  } else if (tab === 'in') {
    tb.innerHTML = `<form class="sbar" id="iq"><input type="search" name="q" placeholder="${esc(t('search_this_book'))}"><button class="btn">${esc(t('search_btn'))}</button></form>`;
    $('#iq').onsubmit = e => { e.preventDefault(); location.hash = `#/search?b=${id}&q=` + encodeURIComponent(e.target.q.value); };
  } else {
    const m = marks().filter(x => x.id === id);
    tb.innerHTML = m.length ? m.map(x => `<a class="res" href="${readUrl(id, x.p, '', x.pdf ? 'p' : '')}"><div class="h"><span>${plab(b, x.p, x.pdf)}</span><span>${new Date(x.t).toLocaleDateString(t('locale'))}</span></div>${x.note ? `<div>${esc(x.note)}</div>` : ''}</a>`).join('') : `<p class="muted">${esc(t('no_marks_book'))}</p>`;
  }
}
function groupPage(gid) {
  const g = groupMeta(gid), vols = volsOf(gid);
  if (!g || !vols.length) return home(new URLSearchParams());
  const head = vols[0], per = LS.get('per', {});
  let h = `<p><a href="#/" class="muted">› ${esc(t('all'))}</a></p><div class="card"><h1>${esc(g.title)}</h1><div class="muted">${esc([head.author, qismLabel(head.qism), groupBadge(vols)].filter(Boolean).join(' · '))}</div></div><div class="list" id="vols">`;
  for (const v of vols) {
    const pages = v.textOnly ? (v.hasPdf ? t('text_pdf') : t('text_only')) : t('n_pages', { n: AR(v.pages) });
    const prog = per[v.id] ? ' · ' + t('continue_from', { where: plab(v, per[v.id]) }) : '';
    h += `<a class="erow" href="${bookHref(v)}" data-id="${esc(v.id)}"><span class="et">${esc(volLabelOf(v))}</span><span class="em">${esc(pages + prog)}</span></a>`;
  }
  app.innerHTML = h + '</div>';
}
// ---------- search ----------
function snippet(orig, nm, at, len) {
  const s = nm.m[at], e = nm.m[Math.min(at + len - 1, nm.m.length - 1)] + 1;
  let a = Math.max(0, s - 90), z = Math.min(orig.length, e + 90);
  while (a > 0 && !/\s/.test(orig[a - 1])) a--; while (z < orig.length && !/\s/.test(orig[z])) z++;
  return (a > 0 ? '… ' : '') + esc(orig.slice(a, s)) + '<mark>' + esc(orig.slice(s, e)) + '</mark>' + esc(orig.slice(e, z)) + (z < orig.length ? ' …' : '');
}
let SEARCH_TOKEN = 0;
async function search(qp) {
  const q = qp.get('q') || '', bsel = qp.get('b') || '', mode = qp.get('m') || 'n';
  const opts = `<option value="">${esc(t('all_books'))}</option>` + [...new Set(entries().map(e => e.author).filter(Boolean))].map(a => `<option value="au:${esc(a)}" ${bsel === 'au:' + a ? 'selected' : ''}>${esc(t('author_opt', { name: a }))}</option>`).join('') + [...CAT.books].sort((x, y) => isTr(x) - isTr(y)).map(b => `<option value="${b.id}" ${bsel === b.id ? 'selected' : ''}>${esc(b.short)}</option>`).join('');
  app.innerHTML = `<form class="card sbar" id="sf"><input type="search" name="q" value="${esc(q)}" placeholder="${esc(t('word_or_phrase'))}" autofocus>
   <select name="b">${opts}</select>
   <select name="m"><option value="n" ${mode === 'n' ? 'selected' : ''}>${esc(t('match_flex'))}</option><option value="a" ${mode === 'a' ? 'selected' : ''}>${esc(t('match_all'))}</option><option value="x" ${mode === 'x' ? 'selected' : ''}>${esc(t('match_exact'))}</option></select>
   <button class="btn">${esc(t('search_btn'))}</button></form><div id="sr"></div>`;
  $('#sf').onsubmit = e => { e.preventDefault(); const f = new FormData(e.target); location.hash = '#/search?' + new URLSearchParams([...f].filter(x => x[1])); };
  if (!q.trim()) { $('#sr').innerHTML = `<p class="muted">${esc(t('search_hint'))}</p>`; return; }
  const tok = ++SEARCH_TOKEN, sr = $('#sr');
  const books = [...CAT.books].sort((x, y) => isTr(x) - isTr(y)).filter(b => !bsel || b.id === bsel || (bsel.startsWith('au:') && entries().some(e => e.b === b && e.author === bsel.slice(3))));
  sr.innerHTML = `<div class="loading">${esc(t('searching'))}</div>`;
  const nq = norm(q), words = nq.split(' ').filter(Boolean);
  let titleHits = [], hits = [], total = 0;
  for (const b of books) {
    const n = await nav(b.id);
    const tmatch = t => mode === 'x' ? t.includes(q) : (mode === 'a' ? words.every(w => norm(t).includes(w)) : norm(t).includes(nq));
    for (const e of n.toc) if (tmatch(e[1])) titleHits.push([b, e[2], t('heading'), e[1]]);
    for (const f of n.fihris) for (const it of f.items) if (tmatch(it[0])) titleHits.push([b, it[1][0], f.title, it[0], it[1]]);
    const T = await text(b.id); const N = mode === 'x' ? null : await normd(b.id);
    if (tok !== SEARCH_TOKEN) return;
    for (let p = 0; p < T.length; p++) {
      if (mode === 'x') { const i = T[p].indexOf(q); if (i < 0) continue; let c = 0, j = i; while (j >= 0) { c++; j = T[p].indexOf(q, j + 1); } total += c; const a = Math.max(0, i - 90); hits.push([b, p + 1, c, (a ? '… ' : '') + esc(T[p].slice(a, i)) + '<mark>' + esc(q) + '</mark>' + esc(T[p].slice(i + q.length, i + q.length + 90)) + ' …']); continue; }
      const nm = N[p];
      if (mode === 'a') { if (!words.every(w => nm.n.includes(w))) continue; const i = nm.n.indexOf(words[0]); total++; hits.push([b, p + 1, 1, snippet(T[p], nm, i, words[0].length)]); continue; }
      let i = nm.n.indexOf(nq); if (i < 0) continue; let c = 0, first = i; while (i >= 0) { c++; i = nm.n.indexOf(nq, i + 1); } total += c;
      hits.push([b, p + 1, c, snippet(T[p], nm, first, nq.length)]);
    }
  }
  const qenc = mode === 'x' ? q : q;
  let h = `<p class="muted">${t('n_pages_hits', { pages: AR(hits.length), total: AR(total) })}${titleHits.length ? t('in_titles_n', { n: AR(titleHits.length) }) : ''}</p>`;
  if (titleHits.length) h += `<details ${titleHits.length < 40 ? 'open' : ''} class="card"><summary><b>${esc(t('in_titles'))}</b></summary>${titleHits.slice(0, 300).map(([b, p, k, tit, ps]) => `<a class="res" href="${readUrl(b.id, p, qenc)}"><div class="h"><span>${esc(b.short)} · ${esc(k)}</span><span>${ps ? ps.map(x => lab(b, x)).join(t('comma')) : plab(b, p)}</span></div><div class="s">${esc(tit)}</div></a>`).join('')}</details>`;
  const per = {}; hits.forEach(x => per[x[0].id] = (per[x[0].id] || 0) + 1);
  if (Object.keys(per).length > 1) h += `<p class="muted">${Object.entries(per).map(([id, c]) => `<a href="#/search?${new URLSearchParams({ q, b: id, m: mode })}"><u>${esc(BOOK[id].short)}</u></a> ${AR(c)}`).join(' · ')}</p>`;
  const LIM = 400;
  h += hits.slice(0, LIM).map(([b, p, c, s]) => `<a class="res" href="${readUrl(b.id, p, qenc)}"><div class="h"><span>${esc(b.short)} — ${plab(b, p)}</span><span>${c > 1 ? t('n_places', { n: AR(c) }) : ''}</span></div><div class="s">${s}</div></a>`).join('');
  if (hits.length > LIM) h += `<p class="muted">${esc(t('first_results', { n: AR(LIM) }))}</p>`;
  if (!hits.length && !titleHits.length) h += `<p class="muted">${esc(t('no_results'))}</p>`;
  sr.innerHTML = h;
}
// ---------- reader ----------
const $p = s => (R && R.el) ? $(s, R.el) : null;
const TAB_CAP = 8;
let R = null;
let TABS = [];
let TAB_ACTIVE = null;
const PANES = {};
const STATE = {};

function saveTabs() {
  const list = TABS.map(tb => {
    const st = STATE[tb.id];
    return { id: tb.id, p: st ? st.p : tb.p, mode: st && st.mode ? st.mode : (tb.mode || ''), q: st && st.q != null ? st.q : (tb.q || '') };
  });
  LS.set('rtabs', { list, active: TAB_ACTIVE });
}
function loadTabs() {
  const d = LS.get('rtabs', { list: [], active: null }) || { list: [], active: null };
  TABS = (d.list || []).filter(x => x && x.id && BOOK[x.id]).slice(0, TAB_CAP);
  TABS.forEach((tb, i) => { if (!tb.ts) tb.ts = Date.now() - (TABS.length - i); });
  TAB_ACTIVE = TABS.some(x => x.id === d.active) ? d.active : (TABS[0] ? TABS[0].id : null);
  if (TABS.length) { ensureChrome(); renderTabbar(); }
}
function ensureChrome() {
  if (!$('#tabbar')) { const b = document.createElement('div'); b.id = 'tabbar'; document.body.append(b); }
  if (!$('#readers')) { const rs = document.createElement('div'); rs.id = 'readers'; document.body.append(rs); }
}
function syncTabh() {
  const b = $('#tabbar');
  if (b && document.body.classList.contains('reading')) document.documentElement.style.setProperty('--tabh', b.offsetHeight + 'px');
}
function renderTabbar() {
  ensureChrome();
  const bar = $('#tabbar');
  if (!TABS.length) {
    bar.className = ''; bar.innerHTML = '';
    document.body.classList.remove('has-tabs');
    return;
  }
  document.body.classList.add('has-tabs');
  const reading = document.body.classList.contains('reading');
  bar.className = 'on ' + (reading ? 'in-reader' : 'in-lib');
  bar.innerHTML = `<button type="button" class="tab-home ib" title="${esc(t('tabs_home'))}" aria-label="${esc(t('tabs_home'))}">+</button>
    <div class="tabstrip" role="tablist">${TABS.map(tb => {
      const b = BOOK[tb.id]; if (!b) return '';
      const on = reading && TAB_ACTIVE === tb.id;
      return `<button type="button" class="tab${on ? ' on' : ''}" role="tab" data-id="${esc(tb.id)}" title="${esc(b.short)}"><span class="tt">${esc(b.short)}</span><span class="tx" data-close="${esc(tb.id)}" title="${esc(t('tab_close'))}" aria-label="${esc(t('tab_close'))}">×</span></button>`;
    }).join('')}</div>`;
  bar.querySelector('.tab-home').onclick = () => { location.hash = '#/'; };
  bar.querySelectorAll('.tab').forEach(btn => {
    btn.onclick = e => {
      if (e.target.closest('[data-close]')) return;
      const id = btn.dataset.id;
      const st = STATE[id];
      const tb = TABS.find(x => x.id === id);
      const p = (st && st.p) || (tb && tb.p) || 1;
      const mode = (st && st.mode) || (tb && tb.mode) || '';
      const q = (st && st.q) || (tb && tb.q) || '';
      location.hash = readUrl(id, p, q, mode === 'p' ? 'p' : '');
    };
  });
  bar.querySelectorAll('[data-close]').forEach(x => {
    x.onclick = e => { e.preventDefault(); e.stopPropagation(); closeTab(x.dataset.close); };
  });
  const on = bar.querySelector('.tab.on');
  if (on) on.scrollIntoView({ inline: 'nearest', block: 'nearest' });
  syncTabh();
}
function evictIfNeeded(keepId) {
  while (TABS.length >= TAB_CAP && !TABS.some(x => x.id === keepId)) {
    const oldest = TABS.slice().sort((a, b) => (a.ts || 0) - (b.ts || 0))[0];
    if (!oldest || oldest.id === keepId) break;
    const title = (BOOK[oldest.id] || {}).short || oldest.id;
    toast(t('tab_evicted', { title, n: AR(TAB_CAP) }), 4200);
    destroyPane(oldest.id);
    TABS = TABS.filter(x => x.id !== oldest.id);
    if (TAB_ACTIVE === oldest.id) TAB_ACTIVE = null;
  }
}
function destroyPane(id) {
  const el = PANES[id];
  if (el) { el.remove(); delete PANES[id]; }
  delete STATE[id];
  if (R && R.id === id) R = null;
}
function upsertTab(id, p, mode, q) {
  evictIfNeeded(id);
  let tb = TABS.find(x => x.id === id);
  if (!tb) { tb = { id, p, mode: mode || '', q: q || '', ts: Date.now() }; TABS.push(tb); }
  else { tb.p = p; if (mode != null) tb.mode = mode; if (q != null) tb.q = q; tb.ts = Date.now(); }
  TAB_ACTIVE = id;
  saveTabs();
  renderTabbar();
}
function closeTab(id) {
  const was = TAB_ACTIVE === id;
  const reading = document.body.classList.contains('reading') && was;
  destroyPane(id);
  TABS = TABS.filter(x => x.id !== id);
  if (TAB_ACTIVE === id) TAB_ACTIVE = TABS.slice().sort((a, b) => (b.ts || 0) - (a.ts || 0))[0]?.id || null;
  saveTabs();
  renderTabbar();
  if (reading) {
    if (TAB_ACTIVE) {
      const st = STATE[TAB_ACTIVE];
      const tb = TABS.find(x => x.id === TAB_ACTIVE);
      const p = (st && st.p) || (tb && tb.p) || 1;
      const mode = (st && st.mode) || (tb && tb.mode) || '';
      const q = (st && st.q) || (tb && tb.q) || '';
      location.hash = readUrl(TAB_ACTIVE, p, q, mode === 'p' ? 'p' : '');
    } else location.hash = '#/';
  }
}
function hideReaders() {
  document.body.classList.remove('reading');
  document.body.style.overflow = '';
  renderTabbar();
}
function showReaders() {
  document.body.classList.add('reading');
  document.body.style.overflow = 'hidden';
  renderTabbar();
  syncTabh();
}
function activatePane(id) {
  Object.keys(PANES).forEach(k => PANES[k].classList.toggle('on', k === id));
  R = STATE[id] || null;
  TAB_ACTIVE = id;
  showReaders();
}
function bindPdf(fr, st) {
  fr.onload = () => {
    const poll = setInterval(() => {
      const A = fr.contentWindow && fr.contentWindow.PDFViewerApplication;
      if (!A || !A.eventBus || !A.pdfDocument) return;
      clearInterval(poll);
      st.A = A;
      A.eventBus.on('pagechanging', ev => {
        if (st.mode === 't' && BOOK[st.id] && BOOK[st.id].textOnly) return;
        st.p = ev.pageNumber;
        if (R === st && document.body.classList.contains('reading')) onPage();
      });
      if (!(st.mode === 't' && BOOK[st.id] && BOOK[st.id].textOnly) && A.page !== st.p) A.page = st.p;
      if (R === st && !(st.mode === 't' && BOOK[st.id] && BOOK[st.id].textOnly)) onPage();
    }, 200);
  };
}
function bindChrome(id, b) {
  const el = PANES[id];
  $('.rx', el).onclick = () => { location.hash = '#/'; };
  const prev = $('.rprev', el), next = $('.rnext', el), rp = $('.rp', el);
  if (prev) prev.onclick = () => { if (R && R.id === id) goPage(R.p - 1); };
  if (next) next.onclick = () => { if (R && R.id === id) goPage(R.p + 1); };
  if (rp) rp.onchange = e => { if (R && R.id === id) goPage(+e.target.value); };
  const rmk = $('.rmk', el);
  if (rmk) rmk.onclick = toggleMark;
  const rtoc = $('.rtoc', el);
  rtoc.onclick = async () => {
    if (!R || R.id !== id) return;
    if (R.mode === 't') return tvToc();
    const pn = $p('.panel'); if (!pn) return;
    if (pn.classList.toggle('on')) {
      const n = await nav(id);
      let toc = (b.textOnly ? (n.pdfToc || []) : n.toc) || [];
      if (!toc.length) { pn.innerHTML = '<p class="loading">…</p>'; toc = await pdfOutline(id); }
      pn.innerHTML = toc.length ? tocTree(b, toc) : `<p class="muted">${esc(t('no_toc'))}</p>`;
      pn.onclick = e => { const a = e.target.closest('a.e'); if (a) { e.preventDefault(); pn.classList.remove('on'); goPage(+a.getAttribute('href').split('/')[3]); } };
    }
  };
}
function paneHtml(b, opts) {
  const hideNav = opts.hideNav ? ' style="visibility:hidden"' : '';
  const modeBtn = opts.modeLabel != null ? `<button class="ib mode rmode" title="PDF / ${esc(t('mode_text'))}">${esc(opts.modeLabel)}</button>` : '';
  return `<div class="rbar"><button class="ib rx" title="${esc(t('tabs_home'))}">${LANG === 'ar' ? '→' : '←'}</button><span class="t">${esc(b.short)}</span>
   <button class="ib rprev" title="${esc(t('prev'))}"${hideNav}>›</button><input type="number" class="rp" min="1" max="${opts.max}"${hideNav}><button class="ib rnext" title="${esc(t('next'))}"${hideNav}>‹</button>
   <button class="ib rtoc" title="${esc(t('toc_short'))}">☰</button><button class="ib rmk" title="${esc(t('mark'))}"${hideNav}>✧</button><a class="ib" href="#/search?b=${b.id}" title="${esc(t('search'))}">⌕</a>${modeBtn}</div>
   <div class="hitbar" style="display:none"></div><div style="position:relative;flex:1;display:flex;min-height:0"><iframe class="pv" title="${esc(b.title)}" allow="fullscreen"${opts.hidePdf ? ' style="display:none"' : ''}></iframe><div class="tv"${opts.hideTv ? ' style="display:none"' : ''}></div><div class="panel"></div></div>`;
}
function mountPane(id, html) {
  ensureChrome();
  evictIfNeeded(id);
  let el = PANES[id];
  if (!el) {
    el = document.createElement('div');
    el.className = 'rpan';
    el.dataset.id = id;
    el.innerHTML = html;
    $('#readers').append(el);
    PANES[id] = el;
  }
  return el;
}

async function reader(id, p, qp) {
  const b = BOOK[id]; if (!b) return home(new URLSearchParams());
  const wantPdf = !!(b.textOnly && b.hasPdf && qp.get('m') === 'p');
  p = Math.max(1, Math.min(wantPdf ? (b.pdfPages || b.pages) : b.pages, p | 0 || 1));
  const q = qp.get('q') || '';
  ensureChrome();
  if (STATE[id] && PANES[id]) {
    activatePane(id);
    R.q = q;
    upsertTab(id, p, wantPdf ? 'p' : (R.mode || ''), q);
    if (b.textOnly) {
      if (wantPdf) { if (R.mode !== 'p') return setMode('p', p); goPage(p); return; }
      if (R.mode === 'p') return setMode('t', p).then(() => tvGo(p, qp.get('a')));
      tvGo(p, qp.get('a')); return;
    }
    goPage(p); return;
  }
  evictIfNeeded(id);
  if (b.textOnly) await textReader(id, p, qp);
  else await pdfReader(id, p, qp);
  upsertTab(id, p, wantPdf ? 'p' : (STATE[id] && STATE[id].mode) || '', q);
  activatePane(id);
}
async function pdfReader(id, p, qp) {
  const b = BOOK[id];
  const el = mountPane(id, paneHtml(b, { max: b.pages, hideTv: true, modeLabel: b.tv ? t('mode_text') : null }));
  const st = { id, p, q: qp.get('q') || '', el };
  STATE[id] = st; R = st;
  bindChrome(id, b);
  if (b.tv) $('.rmode', el).onclick = () => { if (R && R.id === id) setMode(R.mode === 't' ? 'p' : 't'); };
  const fr = $('.pv', el);
  bindPdf(fr, st);
  fr.src = `/pdfjs/web/viewer.html?file=${encodeURIComponent(`/pdf/${id}.pdf?v=${b.v}`)}#page=${p}&zoom=page-width&pagemode=none`;
  syncBar(); showHits(); remember(id, p);
  cacheBook(id, true);
  const pm = qp.get('m') || (LS.get('mode', {})[id]); if (b.tv && pm === 't') setMode('t');
}

// فهرس احتياطي وقت التشغيل: يقرأ علامات PDF (outline) عبر PDF.js إن لم تُستخرج عند البناء
const OUTL = {};
async function pdfOutline(id) {
  if (OUTL[id]) return OUTL[id];
  for (let i = 0; i < 50 && !(R && R.A && R.A.pdfDocument); i++) await new Promise(r => setTimeout(r, 200));
  const D = R && R.id === id && R.A && R.A.pdfDocument; if (!D) return [];
  const out = [];
  try {
    const ol = await D.getOutline();
    const pageOf = async dest => {
      try {
        if (typeof dest === 'string') dest = await D.getDestination(dest);
        if (!Array.isArray(dest) || dest[0] == null) return 0;
        const r = dest[0]; return (typeof r === 'object' ? await D.getPageIndex(r) : r | 0) + 1;
      } catch { return 0; }
    };
    const walk = async (items, l) => { for (const it of items || []) { const t = String(it.title || '').replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim(); const p = it.dest ? await pageOf(it.dest) : 0; if (t && p >= 1 && p <= D.numPages) out.push([Math.min(l, 3), t, p]); await walk(it.items, l + 1); } };
    await walk(ol, 1);
  } catch (e) { console.warn('outline', e); }
  return (OUTL[id] = out);
}
function goPage(p) {
  const b = BOOK[R.id]; p = Math.max(1, Math.min(pageMax(b, R.mode), p | 0)); R.p = p;
  if (location.hash.startsWith('#/read/')) history.replaceState(null, '', readUrl(R.id, p, R.q, modeParam()));
  if (R.A) R.A.page = p; else { const fr = $p('.pv'); if (fr && fr.contentWindow) fr.contentWindow.location.hash = `#page=${p}&zoom=page-width&pagemode=none`; }
  onPage();
}
function onPage() {
  syncBar(); showHits(); remember(R.id, R.p);
  const tb = TABS.find(x => x.id === R.id); if (tb) { tb.p = R.p; if (R.mode) tb.mode = R.mode; }
  saveTabs();
  if (location.hash.startsWith('#/read/')) history.replaceState(null, '', readUrl(R.id, R.p, R.q, modeParam()));
}
function syncBar() { if (!$p('.rp')) return; $p('.rp').value = R.p; $p('.rp').title = plab(BOOK[R.id], R.p); const pdfm = pdfModeOf(); const m = marks().some(x => x.id === R.id && x.p === R.p && !!x.pdf === pdfm); if ($p('.rmk')) { $p('.rmk').textContent = m ? '✦' : '✧'; $p('.rmk').style.color = m ? 'var(--gold2)' : ''; } }
async function showHits() {
  const hb = $p('.hitbar'); if (!hb) return; if (pdfModeOf() || !R.q) { hb.style.display = 'none'; return; }
  const T = await text(R.id), N = await normd(R.id), nq = norm(R.q); const nm = N[R.p - 1];
  let i = nm.n.indexOf(nq), out = [];
  while (i >= 0 && out.length < 5) { out.push(snippet(T[R.p - 1], nm, i, nq.length)); i = nm.n.indexOf(nq, i + 1); }
  if (!out.length) { const w = nq.split(' ')[0]; let j = nm.n.indexOf(w); if (j >= 0) out.push(snippet(T[R.p - 1], nm, j, w.length)); }
  hb.style.display = ''; hb.innerHTML = `<span class="x hx">✕</span><b>«${esc(R.q)}»</b> ${out.length ? esc(t('in_this_page')) + '<br>' + out.join('<br>') : `<span class="muted">${esc(t('not_on_page'))}</span>`}`;
  $('.hx', R.el).onclick = () => { R.q = ''; hb.style.display = 'none'; if (location.hash.startsWith('#/read/')) history.replaceState(null, '', readUrl(R.id, R.p)); saveTabs(); };
}

function toggleMark() {
  let m = marks(); const pdfm = pdfModeOf(); const i = m.findIndex(x => x.id === R.id && x.p === R.p && !!x.pdf === pdfm);
  if (i >= 0) { const nt = prompt(t('edit_note'), m[i].note || ''); if (nt === null) return; if (nt.trim() === '' && confirm(t('delete_mark'))) m.splice(i, 1); else m[i].note = nt; }
  else { const nt = prompt(t('add_note'), ''); if (nt === null) return; m.unshift({ id: R.id, p: R.p, note: nt, t: Date.now(), ...(pdfm ? { pdf: true } : {}) }); }
  LS.set('marks', m); syncBar(); toast(t('saved'));
}
function marksView() {
  const m = marks(), h = LS.get('hist', []);
  app.innerHTML = `<h2>${esc(t('marks_comments'))}</h2>${m.length ? m.map(x => BOOK[x.id] ? `<a class="res" href="${readUrl(x.id, x.p, '', x.pdf ? 'p' : '')}"><div class="h"><span>${esc(BOOK[x.id].short)} — ${plab(BOOK[x.id], x.p, x.pdf)}</span><span>${new Date(x.t).toLocaleDateString(t('locale'))}</span></div>${x.note ? `<div>${esc(x.note)}</div>` : ''}</a>` : '').join('') : `<p class="muted">${esc(t('no_marks'))}</p>`}
   <h2>${esc(t('reading_log'))}</h2>${h.length ? h.slice(0, 40).map(x => BOOK[x.id] ? `<a class="row" href="${readUrl(x.id, x.p)}"><span>${esc(BOOK[x.id].short)} — ${plab(BOOK[x.id], x.p)}</span><span class="muted">${new Date(x.t).toLocaleString(t('locale'))}</span></a>` : '').join('') + `<p><button class="btn sec" id="ch">${esc(t('clear_log'))}</button></p>` : `<p class="muted">${esc(t('none'))}</p>`}
   <p><button class="btn sec" id="exp">${esc(t('export_marks'))}</button> <label class="btn sec">${esc(t('import'))}<input type="file" id="imp" accept=".json" hidden></label></p>`;
  const ch = $('#ch'); if (ch) ch.onclick = () => { LS.set('hist', []); marksView(); };
  $('#exp').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({ marks: marks(), hist: LS.get('hist', []), per: LS.get('per', {}) })], { type: 'application/json' })); a.download = 'maktabah-alamat.json'; a.click(); };
  $('#imp').onchange = async e => { try { const d = JSON.parse(await e.target.files[0].text()); const m = marks(); for (const x of d.marks || []) if (!m.some(y => y.id === x.id && y.p === x.p)) m.push(x); LS.set('marks', m); toast(t('imported')); marksView(); } catch { toast(t('bad_file')); } };
}
// ---------- offline ----------
async function isCached(id) { if (!('caches' in window)) return false; const b = BOOK[id]; if (b.textOnly) { const c = await caches.open('mk-data'); const ok = !!(await c.match(`/data/${id}.tv.json?v=${b.v}`)); if (!ok || !b.hasPdf) return ok; const c2 = await caches.open('mk-pdf'); return !!(await c2.match(`/pdf/${id}.pdf?v=${b.v}`)); } const c = await caches.open('mk-pdf'); return !!(await c.match(`/pdf/${id}.pdf?v=${b.v}`)); }
async function cacheBook(id, quiet) {
  if (!('caches' in window)) return; const b = BOOK[id];
  try {
    if ((!b.textOnly || b.hasPdf) && !(await caches.open('mk-pdf').then(c => c.match(`/pdf/${id}.pdf?v=${b.v}`)))) { if (!quiet) toast(t('saving')); const c = await caches.open('mk-pdf'); const r = await fetch(`/pdf/${id}.pdf?v=${b.v}`, { cache: 'no-store' }); if (r.ok && r.status === 200) await c.put(`/pdf/${id}.pdf?v=${b.v}`, r); }
    const c2 = await caches.open('mk-data'); for (const k of ['nav', 'text'].concat(b.tv ? ['tv'] : [])) { const u = `/data/${id}.${k}.json?v=${b.v}`; if (!(await c2.match(u))) await c2.add(u); }
    if (!quiet) toast(t('saved_book', { title: b.short }));
  } catch (e) { if (!quiet) toast(t('save_fail')); }
}
const saveOffline = id => cacheBook(id, false);
async function settings() {
  const s = LS.get('set', {});
  let st = ''; for (const b of CAT.books) st += `<div class="row"><span>${esc(b.short)}</span><span>${(await isCached(b.id)) ? esc(t('cached')) : `<span class="muted">${esc(t('not_cached'))}</span>`}</span></div>`;
  let est = ''; try { const e = await navigator.storage.estimate(); est = t('mb_used', { n: num((e.usage / 1048576).toFixed(0)) }); } catch { }
  app.innerHTML = `<h2>${esc(t('settings'))}</h2><div class="card">
   <div class="row"><span>${esc(t('language'))}</span><div class="langswitch"><button type="button" data-lang="ar" class="${LANG === 'ar' ? 'on' : ''}">العربية</button><button type="button" data-lang="en" class="${LANG === 'en' ? 'on' : ''}">English</button><button type="button" data-lang="id" class="${LANG === 'id' ? 'on' : ''}">Indonesia</button></div></div>
   <div class="row"><span>${esc(t('appearance'))}</span><select id="th"><option value="">${esc(t('light'))}</option><option value="sepia">${esc(t('sepia'))}</option><option value="dark">${esc(t('dark'))}</option></select></div>
   <div class="row"><span>${esc(t('font_size'))}</span><input type="number" id="fs" min="14" max="30" value="${s.fs || 20}"></div>
   <div class="row"><span>${esc(t('excerpt_size'))}</span><select id="sn"><option value="0.85">${esc(t('small'))}</option><option value="1">${esc(t('medium'))}</option><option value="1.2">${esc(t('large'))}</option><option value="1.45">${esc(t('xlarge'))}</option></select></div></div>
   <h2>${esc(t('about'))}</h2><div class="card muted">${esc(t('about_body', { v: CAT.version }))}<div class="site-credit">${esc(t('credit'))}</div></div>
   <h2>${esc(t('offline_reading'))}</h2><div class="card">${st}<p><button class="btn" id="all">${esc(t('save_all', { n: num(33) }))}</button> <button class="btn sec" id="clr">${esc(t('clear_saved'))}</button></p><p class="muted">${est}${est ? '. ' : ''}${esc(t('auto_save'))}</p></div>`;
  $('#th').value = s.theme || ''; $('#sn').value = String(s.sn || 1);
  const sv = () => { LS.set('set', { theme: $('#th').value, fs: +$('#fs').value || 20, sn: +$('#sn').value }); applySettings(); };
  $('#th').onchange = sv; $('#fs').onchange = sv; $('#sn').onchange = sv;
  $('#all').onclick = async () => { for (const b of CAT.books) await cacheBook(b.id, true); toast(t('all_saved')); settings(); };
  $('#clr').onclick = async () => { await caches.delete('mk-pdf'); toast(t('cleared')); settings(); };
}
// ---------- text view ----------
const CPI = '<svg viewBox="0 0 24 24"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/></svg>';
async function tvData(id) { return TEXT['tv:' + id] || (TEXT['tv:' + id] = await J(`/data/${id}.tv.json?v=${BOOK[id].v}`)); }
async function setMode(m, p0) {
  const b = BOOK[R.id];
  R.mode = m;
  if (!(b.textOnly && b.hasPdf)) { const md = LS.get('mode', {}); md[R.id] = m; LS.set('mode', md); }
  const isT = m === 't'; $p('.pv').style.display = isT ? 'none' : ''; $p('.tv').style.display = isT ? '' : 'none';
  if ($p('.rmode')) $p('.rmode').textContent = isT ? 'PDF' : t('mode_text');
  ['rprev', 'rnext', 'rp', 'rmk'].forEach(x => { const el = $p('.' + x); if (el) el.style.visibility = isT ? 'hidden' : ''; });
  if (isT && $p('.tv') && !$p('.tv').dataset.ok) await tvRender();
  if (b.textOnly && b.hasPdf) {
    if (m === 'p') { R.p = p0 || LS.get('perPdf', {})[R.id] || 1; if (R.A) R.A.page = R.p; onPage(); }
    else { const tp = p0 || LS.get('per', {})[R.id] || 1; R.p = tp; if (location.hash.startsWith('#/read/')) history.replaceState(null, '', readUrl(R.id, tp, R.q)); }
  }
  const tb = TABS.find(x => x.id === R.id); if (tb) { tb.mode = m; tb.p = R.p; saveTabs(); }
}
async function tvRender() {
  const box = $p('.tv'), id = R.id; box.innerHTML = '<p class="loading">…</p>';
  let d; try { d = await tvData(id); } catch (e) { box.innerHTML = `<p class="muted">${esc(t('text_fail'))}</p>`; return; }
  const pp = b => { const n = +b[4]; return (n >= 1) ? ` data-pp="${n}"` : ''; };
  const hl = b => b[1][0] === '1' ? 2 : b[1][0] === '2' ? 3 : 4;
  const body = d.blocks.map((b, i) => b[0] === 'h' ? `<h${hl(b)} id="${b[3]}" class="th" dir="auto"${pp(b)}>${b[2]}</h${hl(b)}>`
    : b[0] === 'v' ? `<div class="tvb" dir="rtl" data-i="${i}"${b[3] ? ` id="${b[3]}"` : ''}${pp(b)}>${b[2]}<button class="cp" title="${esc(t('copy'))}">${CPI}</button></div>`
    : b[0] === 'n' ? `<div class="tn" dir="rtl"${pp(b)}>${b[2]}</div>`
    : b[0] === 't' ? `<div class="tvtab" dir="rtl" data-i="${i}"${b[3] ? ` id="${b[3]}"` : ''}${pp(b)}>${b[2]}</div>`
    : `<p dir="auto" class="tp ${b[1]}" data-i="${i}"${b[3] ? ` id="${b[3]}"` : ''}${pp(b)}>${b[2]}${b[1] === 'sep' ? '' : `<button class="cp" title="${esc(t('copy'))}">${CPI}</button>`}</p>`).join('');
  box.innerHTML = `<div class="tvbar"><button class="ib fsm" title="${esc(t('shrink'))}">A−</button><button class="ib fsp" title="${esc(t('enlarge'))}">A+</button>
   <form class="tvq"><input type="search" name="q" placeholder="${esc(t('search_text'))}"></form><span class="tvn muted"></span><button class="ib tvup">▲</button><button class="ib tvdn">▼</button></div>
   <div class="tvt${d.fnInline ? ' fnin' : ''}" dir="rtl">${body}</div><div class="fnp" style="display:none"></div>`;
  box.dataset.ok = 1; const tvt = $('.tvt', box); if (d.tr && window.mkTrans) window.mkTrans(box, tvt, d);
  let fs = LS.get('tvfs', 21); const setFs = v => { fs = Math.max(14, Math.min(40, v)); LS.set('tvfs', fs); tvt.style.fontSize = fs + 'px'; }; setFs(fs);
  $('.fsm', box).onclick = () => setFs(fs - 2); $('.fsp', box).onclick = () => setFs(fs + 2);
  tvt.onclick = e => {
    const fn = e.target.closest('sup.fn'); const fp = $('.fnp', box);
    if (fn && d.fnInline) { const tnote = $('[id="fn' + fn.dataset.n + '"]', box); if (tnote) { tvt.querySelectorAll('.tn p.on').forEach(x => x.classList.remove('on')); tnote.classList.add('on'); tnote.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } return; }
    if (fn) { const n = +fn.dataset.n; fp.innerHTML = `<span class="x">✕</span><b>${AR(n)}.</b> <span dir="auto">${d.notes[n - 1]}</span>`; fp.style.display = ''; fp.onclick = ev => { if (ev.target.classList.contains('x')) fp.style.display = 'none'; }; return; }
    const cp = e.target.closest('button.cp');
    if (cp) { const el = cp.parentElement.cloneNode(true); el.querySelectorAll('button,sup').forEach(x => x.remove()); el.querySelectorAll('.tvb span').forEach(x => x.after(' ')); const tx = el.textContent.replace(/\s+/g, ' ').trim();
      (navigator.clipboard ? navigator.clipboard.writeText(tx) : Promise.reject()).then(() => toast(t('copied')), () => { const ta = document.createElement('textarea'); ta.value = tx; document.body.append(ta); ta.select(); document.execCommand('copy'); ta.remove(); toast(t('copied')); }); return; }
    fp.style.display = 'none';
  };
  let hits = [], hi = -1; const els = [...tvt.querySelectorAll('[data-i],.th')];
  const show = () => { tvt.querySelectorAll('.hit,.hit2').forEach(x => x.classList.remove('hit', 'hit2')); hits.forEach(x => x.classList.add('hit')); $('.tvn', box).textContent = hits.length ? `${AR(hi + 1)}/${AR(hits.length)}` : (hits.q ? t('no_results') : ''); if (hi >= 0) { hits[hi].classList.add('hit2'); hits[hi].scrollIntoView({ block: 'center' }); } };
  $('.tvq', box).onsubmit = e => { e.preventDefault(); const q = norm(e.target.q.value); hits = q ? els.filter(x => norm(x.textContent).includes(q)) : []; hits.q = q; hi = hits.length ? 0 : -1; show(); e.target.q.blur(); };
  $('.tvup', box).onclick = () => { if (hits.length) { hi = (hi - 1 + hits.length) % hits.length; show(); } };
  $('.tvdn', box).onclick = () => { if (hits.length) { hi = (hi + 1) % hits.length; show(); } };
  if (R.q) { $('.tvq', box).q.value = R.q; $('.tvq', box).onsubmit({ preventDefault() { }, target: $('.tvq', box) }); }
  if (d.fnInline) tvt.addEventListener('scroll', () => { if (!BOOK[id].textOnly || (R && R.mode !== 't')) return; clearTimeout(tvt._st); tvt._st = setTimeout(() => { if (!R || R.id !== id || R.mode !== 't') return; const hs = [...tvt.querySelectorAll('h2.th[id^="s"]')]; let cur = 1; for (const h of hs) { if (h.offsetTop - tvt.offsetTop <= tvt.scrollTop + 40) cur = +h.id.slice(1); else break; } if (cur !== R.p) { R.p = cur; remember(id, cur); if (location.hash.startsWith('#/read/')) history.replaceState(null, '', readUrl(id, cur)); saveTabs(); } }, 250); });
}
async function textReader(id, p, qp) {
  const b = BOOK[id];
  const wantPdf = !!(b.hasPdf && qp.get('m') === 'p');
  const el = mountPane(id, paneHtml(b, { max: b.pdfPages || b.pages, hideNav: true, hidePdf: true, modeLabel: b.hasPdf ? 'PDF' : null }));
  const st = { id, p, q: qp.get('q') || '', mode: 't', textOnly: true, el };
  STATE[id] = st; R = st;
  bindChrome(id, b);
  if (b.hasPdf) {
    $('.rmode', el).onclick = () => {
      if (!R || R.id !== id) return;
      if (R.mode === 't') {
        const tvt = $p('.tvt');
        let pg = 0;
        if (tvt) {
          const top = tvt.scrollTop + 48;
          for (const node of tvt.querySelectorAll('[data-pp]')) {
            const y = node.offsetTop - tvt.offsetTop;
            const n = +node.getAttribute('data-pp');
            if (y <= top && n) pg = n; else if (y > top) break;
          }
        }
        setMode('p', pg || undefined);
      } else setMode('t');
    };
    const fr = $('.pv', el);
    bindPdf(fr, st);
    fr.src = `/pdfjs/web/viewer.html?file=${encodeURIComponent(`/pdf/${id}.pdf?v=${b.v}`)}#page=${wantPdf ? p : 1}&zoom=page-width&pagemode=none`;
  }
  if (!wantPdf) remember(id, p);
  cacheBook(id, true);
  await tvRender();
  if (!wantPdf && !R.q) tvGo(p, qp.get('a'));
  if (wantPdf) await setMode('p', p);
}
function tvGo(p, a) {
  const root = R.el;
  const el = (a && $('[id="' + a.replace(/"/g, '') + '"]', root)) || $('[id="s' + p + '"]', root);
  if (el) { el.scrollIntoView({ block: 'start' }); if (a) { el.classList.add('hit2'); setTimeout(() => el.classList.remove('hit2'), 1800); } }
  R.p = p; remember(R.id, p);
  const tb = TABS.find(x => x.id === R.id); if (tb) { tb.p = p; saveTabs(); }
}
async function tvToc() {
  const pn = $p('.panel'); if (!pn.classList.toggle('on')) return; const d = await tvData(R.id);
  pn.innerHTML = `<ul class="toc">${d.toc.map(e => `<li class="l${e[0]}"><a class="e" href="#${e[2]}" data-a="${e[2]}"><span class="tw"></span><span class="tt" dir="auto">${esc(e[1])}</span></a></li>`).join('')}</ul>`;
  pn.onclick = e => { const a = e.target.closest('a.e'); if (a) { e.preventDefault(); pn.classList.remove('on'); const h = $('[id="' + a.dataset.a.replace(/"/g, '') + '"]', R.el); if (h) { h.scrollIntoView({ block: 'start' }); if (R.textOnly) { h.classList.add('hit2'); setTimeout(() => h.classList.remove('hit2'), 1800); } } } };
}

// ---------- router ----------
async function route() {
  const hs = location.hash.slice(1) || '/'; const [path, qs] = hs.split('?'); const qp = new URLSearchParams(qs || ''); const seg = path.split('/').filter(Boolean);
  $('#back').style.visibility = seg.length ? 'visible' : 'hidden';
  try {
    if (seg[0] === 'read') return await reader(seg[1], +seg[2], qp);
    hideReaders();
    if (seg[0] === 'book') await book(seg[1], qp);
    else if (seg[0] === 'group') groupPage(decodeURIComponent(seg[1]));
    else if (seg[0] === 'search') await search(qp);
    else if (seg[0] === 'marks') marksView();
    else if (seg[0] === 'settings') await settings();
    else if (seg[0] === 'author') listPage('author', decodeURIComponent(seg[1]), qp);
    else if (seg[0] === 'qism') listPage('qism', decodeURIComponent(seg[1]), qp);
    else home(qp);
    if (!qp.get('t')) window.scrollTo(0, 0);
  } catch (e) { console.error(e); app.innerHTML = `<p class="muted">${esc(t('load_fail', { msg: e.message }))}</p>`; }
}

$('#back').onclick = () => history.back();
window.addEventListener('hashchange', route);
(async () => {
  applySettings();
  try { CAT = await J('/data/books.json'); LS.set('cat', CAT); } catch { CAT = LS.get('cat'); }
  if (!CAT) { app.innerHTML = `<p class="loading">${esc(t('no_connection'))}</p>`; return; }
  CAT.books.forEach(b => BOOK[b.id] = b);
  loadTabs();
  route();
  if ('serviceWorker' in navigator) {
    const reg = await navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' });
    setTimeout(() => sessionStorage.removeItem('mkrl'), 10000);
    reg.update().catch(() => 0); document.addEventListener('visibilitychange', () => { if (!document.hidden) reg.update().catch(() => 0); });
    reg.addEventListener('updatefound', () => { const w = reg.installing; w && w.addEventListener('statechange', () => { if (w.state === 'installed' && navigator.serviceWorker.controller) toast(t('library_updated')); }); });
    let rl = false; const had = !!navigator.serviceWorker.controller; navigator.serviceWorker.addEventListener('controllerchange', () => { if (!rl && !sessionStorage.getItem('mkrl')) { rl = true; sessionStorage.setItem('mkrl', '1'); location.reload(); } });
  }
})();
