/* trans.js — «اضغط على الفقرة لتظهر ترجمتها». Static translation stored with the book (d.tr), no AI, no network calls. */
(function () {
  const AD = '٠١٢٣٤٥٦٧٨٩', AR = n => String(n).replace(/\d/g, c => AD[c]);
  const ICON = {
    globe: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/></svg>',
    x: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    chev: '<svg viewBox="0 0 24 24"><path d="M5 9l7 7 7-7"/></svg>',
    up: '<svg viewBox="0 0 24 24"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
    down: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12l7 7 7-7"/></svg>'
  };
  const SCOPES = [['para', 'فقرة'], ['page', 'صفحة'], ['bab', 'باب'], ['fasl', 'فصل'], ['kitab', 'الكتاب كله']];
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  window.mkTrans = function (box, tvt, d) {
    const U = d.tr.units; if (!U || !U.length) return;
    const blocks = d.blocks, b2u = {};
    U.forEach((u, k) => u.a.forEach(b => { b2u[b] = k; }));
    // headings: level 1 = باب, level 2 = فصل (level 3 stays inside its فصل)
    let babN = 0, faslN = 0; const babAt = [], faslAt = [];
    blocks.forEach((b, i) => { if (b[0] === 'h') { const l = +b[1][0]; if (l === 1) { babN++; faslN++; } else if (l === 2) faslN++; } babAt[i] = babN; faslAt[i] = faslN; });
    const keyOf = {
      para: (u, k) => k,
      page: u => (d.pages ? d.pages[u.a[0]] : null),
      bab: u => babAt[u.a[u.a.length - 1]],
      fasl: u => faslAt[u.a[u.a.length - 1]],
      kitab: () => 0
    };
    const groupsFor = sc => {
      const g = [], of = []; let last = Symbol();
      U.forEach((u, k) => { const key = keyOf[sc](u, k); if (key !== last || !g.length) { g.push([]); last = key; } g[g.length - 1].push(k); of[k] = g.length - 1; });
      return { g, of };
    };
    const cache = {}; const grp = sc => cache[sc] || (cache[sc] = groupsFor(sc));
    const avail = sc => sc === 'para' || sc === 'kitab' || (sc === 'page' ? !!d.pages && grp('page').g.length > 1 : sc === 'bab' ? babN >= 1 && grp('bab').g.length > 1 : grp('fasl').g.length > 1);
    let scope = localStorage.getItem('mk_trscope') || 'para'; if (!SCOPES.some(s => s[0] === scope) || !avail(scope)) scope = 'para';
    let cur = null, tb = null, sheet = null, tapped = null;

    const blockEl = i => tvt.querySelector('[data-i="' + i + '"]');
    const clearHl = () => tvt.querySelectorAll('.trsel').forEach(x => x.classList.remove('trsel'));
    const curGroup = () => grp(scope).g[grp(scope).of[cur]];
    function highlight() {
      clearHl(); if (cur == null) return;
      curGroup().forEach(k => { U[k].a.forEach(b => { const el = blockEl(b); if (el) el.classList.add('trsel'); }); const tx = tvt.querySelector('.trtx[data-u="' + k + '"]'); if (tx) tx.classList.add('trsel'); });
    }
    function placeToolbar(el) {
      if (!tb) { tb = document.createElement('div'); tb.className = 'trtb';
        tb.innerHTML = '<button class="trg" title="الترجمة">' + ICON.globe + '</button><button class="trx" title="إغلاق">' + ICON.x + '</button>';
        tb.onclick = e => { e.stopPropagation(); if (e.target.closest('.trg')) openSheet(); else if (e.target.closest('.trx')) closeAll(); };
        tvt.appendChild(tb); }
      let top = el.offsetTop - 46; if (top < tvt.scrollTop + 4) top = Math.max(el.offsetTop + 4, tvt.scrollTop + 4);
      tb.style.top = top + 'px';
    }
    function closeAll() { closeSheet(); clearHl(); cur = null; tapped = null; if (tb) { tb.remove(); tb = null; } }
    function closeSheet() { if (sheet) { sheet.remove(); sheet = null; } box.classList.remove('tr-open'); }
    function scrollToCur() {
      const first = blockEl(U[curGroup()[0]].a[0]); if (!first) return;
      tvt.scrollTo({ top: Math.max(0, first.offsetTop - 14), behavior: 'smooth' });
    }
    function fill() {
      if (!sheet) return; const G = curGroup(), many = G.length > 1 || scope !== 'para';
      const first = U[G[0]].n, last = U[G[G.length - 1]].n;
      sheet.querySelector('.trnum').textContent = first === last ? AR(first) : AR(first) + '–' + AR(last);
      const h3 = sheet.querySelector('.trh3'); h3.style.display = scope === 'kitab' ? '' : 'none'; h3.innerHTML = scope === 'kitab' ? langBtns() : '';
      const body = sheet.querySelector('.trbody');
      body.innerHTML = G.map(k => '<div class="trun' + (k === cur && many ? ' cur' : '') + '" data-u="' + k + '">' + (many ? '<span class="trn">' + AR(U[k].n) + '</span>' : '') +
        '<div class="trt">' + U[k].t.map(t => '<p>' + esc(t) + '</p>').join('') + '</div></div>').join('');
      body.scrollTop = 0;
      const gi = grp(scope).of[cur], N = grp(scope).g.length;
      sheet.querySelector('.trprev').disabled = gi <= 0; sheet.querySelector('.trnext').disabled = gi >= N - 1;
      sheet.querySelector('.trcnt').textContent = N > 1 ? AR(gi + 1) + '/' + AR(N) : '';
    }
    function openSheet() {
      if (cur == null) return;
      if (!sheet) {
        sheet = document.createElement('div'); sheet.className = 'trsheet'; sheet.setAttribute('dir', 'ltr');
        sheet.innerHTML = '<div class="trh1"><button class="trtab on" title="الترجمة">' + ICON.globe + '</button><span class="trsp"></span><button class="trcol" title="طيّ">' + ICON.chev + '</button></div>' +
          '<div class="trh2"><span class="trlab" dir="rtl">الترجمة</span><select class="trsel2" dir="rtl">' + SCOPES.map(s => '<option value="' + s[0] + '"' + (avail(s[0]) ? '' : ' disabled') + (s[0] === scope ? ' selected' : '') + '>' + s[1] + '</option>').join('') + '</select><span class="trcnt"></span><span class="trnum"></span></div>' +
          '<div class="trh3" style="display:none"></div><div class="trbody" dir="ltr"></div>' +
          '<button class="trnav trnext" title="التالي">' + ICON.down + '</button><button class="trnav trprev" title="السابق">' + ICON.up + '</button>';
        sheet.onclick = e => { e.stopPropagation(); const b = e.target.closest('[data-l]'); if (b) { setLang(b.dataset.l); if (lang !== 'ar') closeSheet(); else fill(); } };
        sheet.querySelector('.trcol').onclick = closeSheet;
        sheet.querySelector('.trsel2').onchange = e => { scope = e.target.value; localStorage.setItem('mk_trscope', scope); highlight(); fill(); scrollToCur(); };
        sheet.querySelector('.trnext').onclick = () => go(1); sheet.querySelector('.trprev').onclick = () => go(-1);
        sheet.querySelector('.trbody').onclick = e => { const u = e.target.closest('.trun'); if (u && scope !== 'para') { cur = +u.dataset.u; sheet.querySelectorAll('.trun.cur').forEach(x => x.classList.remove('cur')); u.classList.add('cur'); } };
        box.appendChild(sheet); box.classList.add('tr-open');
      }
      fill(); scrollToCur();
    }
    function go(dir) {
      const { g, of } = grp(scope), gi = of[cur] + dir; if (gi < 0 || gi >= g.length) return;
      cur = g[gi][0]; highlight(); fill(); scrollToCur();
      const el = blockEl(U[cur].a[0]); if (el) placeToolbar(el);
    }
    // ---- reading language: ar (normal) | id (translation only) | both (Arabic + translation per paragraph) ----
    const LANGS = [['ar', 'العربية'], ['id', 'Indonesia'], ['both', 'العربية + Indonesia']];
    let lang = localStorage.getItem('mk_trlang') || 'ar'; if (!LANGS.some(l => l[0] === lang)) lang = 'ar';
    const langBtns = () => '<div class="trlsw">' + LANGS.map(l => '<button data-l="' + l[0] + '" class="' + (l[0] === lang ? 'on' : '') + '">' + l[1] + '</button>').join('') + '</div>';
    U.forEach((u, k) => {
      const last = blockEl(u.a[u.a.length - 1]); if (!last) return;
      u.a.forEach(b => { const e = blockEl(b); if (e) e.classList.add('trpair'); });
      const div = document.createElement('div'); div.className = 'trtx'; div.dataset.u = k; div.setAttribute('dir', 'ltr'); div.setAttribute('lang', 'id');
      div.innerHTML = u.t.map(t => '<p>' + esc(t) + '</p>').join(''); last.after(div);
    });
    const bar = document.createElement('div'); bar.className = 'trlangbar'; bar.innerHTML = langBtns(); box.insertBefore(bar, tvt);
    bar.onclick = e => { const b = e.target.closest('[data-l]'); if (b) setLang(b.dataset.l); };
    const firstVisible = () => { const top = tvt.scrollTop; for (const e of tvt.querySelectorAll('[data-i],.trtx,.th')) if (e.offsetParent && e.offsetTop + e.offsetHeight > top + 4) return e; return null; };
    function setLang(l) {
      const a = firstVisible(); let k = null;
      if (a) k = a.classList.contains('trtx') ? +a.dataset.u : (a.dataset.i !== undefined ? b2u[+a.dataset.i] : null);
      lang = l; localStorage.setItem('mk_trlang', l);
      tvt.classList.remove('lang-ar', 'lang-id', 'lang-both'); tvt.classList.add('lang-' + l);
      if (l === 'id') closeAll();
      document.querySelectorAll('.trlangbar [data-l],.trh3 [data-l]').forEach(b => b.classList.toggle('on', b.dataset.l === l));
      let t = a && !a.classList.contains('trtx') && a.dataset.i === undefined ? a : null;
      if (k != null && k !== undefined) t = l === 'id' ? tvt.querySelector('.trtx[data-u="' + k + '"]') : blockEl(U[k].a[0]);
      if (t) tvt.scrollTop = Math.max(0, t.offsetTop - 8);
    }
    tvt.classList.add('lang-' + lang);
    tvt.addEventListener('click', e => {
      if (lang === 'id') return;
      if (e.target.closest('button,sup.fn,a,.trtb,.trsheet')) return;
      const sel = window.getSelection && String(window.getSelection()); if (sel) return;
      const tx = e.target.closest('.trtx'); let el = e.target.closest('[data-i]'); let k = el ? b2u[+el.dataset.i] : undefined;
      if (tx) { k = +tx.dataset.u; el = blockEl(U[k].a[0]); }
      if (k === undefined) { if (!sheet) closeAll(); return; }
      if (cur === k && tapped === el && !sheet) { closeAll(); return; }
      cur = k; tapped = el; highlight(); placeToolbar(el); if (sheet) { fill(); scrollToCur(); }
    });
  };
})();
