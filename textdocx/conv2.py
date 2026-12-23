#!/usr/bin/env python3
"""DOCX -> tv/nav/text untuk kitab teks-saja (umum, dikonfigurasi per kitab). Teks tidak diubah."""
import docx, re, json, html, sys
from docx.oxml.ns import qn
AR = '٠١٢٣٤٥٦٧٨٩'
def ar2i(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))
def iar(n): return ''.join(AR[int(c)] for c in str(n))
HAR = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
def norm(s):
    s = HAR.sub('', re.sub('<[^>]+>', ' ', s)); s = re.sub('[أإآٱ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', s)).strip()
def g(e, tag):
    x = e.find('.//' + qn(tag)); return x.get(qn('w:val')) if x is not None else '-'
def ptxt(p):
    out = []
    for e in p.iter(qn('w:t'), qn('w:br'), qn('w:tab'), qn('w:cr')):
        if e.tag == qn('w:t'): out.append(e.text or '')
        elif e.get(qn('w:type')) == 'page': continue
        else: out.append(' ')
    return re.sub(r' {2,}', ' ', ''.join(out)).replace('&nbsp;', '\xa0')
def esc(s): return html.escape(s, quote=False)
DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆]*$')
def inline(t):
    t = esc(t)
    return re.sub(r'﴿[^﴾]*﴾', lambda m: f'<span class="q">{m.group(0)}</span>', t)

# Isolated ta'liq markers such as (١) or a truncated (١ at the end of a heading.
# They must not be wrapped as matn even when they share the matn colour.
FN_ONLY = re.compile(r'^\s*\(([٠-٩]{1,3}|[0-9]{1,3})\)?\s*$')

def _run_text(r):
    bits = []
    for e in r.iter(qn('w:t'), qn('w:br'), qn('w:tab'), qn('w:cr')):
        if e.tag == qn('w:t'):
            bits.append(e.text or '')
        elif e.get(qn('w:type')) == 'page':
            continue
        else:
            bits.append(' ')
    return ''.join(bits)

def _run_color(r):
    rpr = r.find(qn('w:rPr'))
    if rpr is None:
        return ''
    col = rpr.find(qn('w:color'))
    return (col.get(qn('w:val')) or '').upper() if col is not None else ''

def _para_size(p):
    rpr = None
    r = p.find(qn('w:r'))
    if r is not None:
        rpr = r.find(qn('w:rPr'))
    if rpr is not None:
        sz = rpr.find(qn('w:sz'))
        if sz is not None and sz.get(qn('w:val')):
            try:
                return int(sz.get(qn('w:val')))
            except ValueError:
                return None
    return None

def para_html(p, cfg):
    """Escape paragraph text, wrap Quran, wrap matn-coloured runs in <span class="m">,
    and wrap hasyiah lemma runs (قوله) in <span class="qawl">. Wording is unchanged."""
    matn_cols = {c.upper() for c in (cfg.get('matn_col') or [])}
    lemma_cols = {c.upper() for c in (cfg.get('lemma_col') or [])}
    matn_sz = set(cfg['matn_sz']) if cfg.get('matn_sz') else None
    lemma_sz = set(cfg['lemma_sz']) if cfg.get('lemma_sz') else None
    raw = ptxt(p)
    stripped = raw.strip()
    if not stripped:
        return ''
    # Zone labels such as ﴿ الْمَتْنُ: فَصْلٌ ﴾ or ﴿ الْحَاشِيَةُ: … ﴾ use Quran
    # braces typographically but are not Quran.
    if stripped.startswith('﴿') and re.search(r'الْ?مَ?تْ?ن|الْ?حَاشِيَة|تَتِمَّةُ الْحَاش', stripped[:60]):
        return esc(stripped)
    para_sz = _para_size(p)
    if not matn_cols and not lemma_cols:
        return inline(stripped)

    def span_for(col, run_text):
        if not (col and run_text.strip()) or FN_ONLY.match(run_text):
            return None
        if col in matn_cols and (matn_sz is None or para_sz in matn_sz):
            return 'm'
        if col in lemma_cols and (lemma_sz is None or para_sz in lemma_sz):
            return 'qawl'
        return None

    parts = []  # (span_class_or_None, text)
    for r in p.iter(qn('w:r')):
        rt = _run_text(r)
        if not rt:
            continue
        cls = span_for(_run_color(r), rt)
        if parts and parts[-1][0] == cls:
            parts[-1] = (cls, parts[-1][1] + rt)
        else:
            parts.append([cls, rt])
    if not parts:
        return inline(stripped)
    if parts[0][1][:1].isspace():
        parts[0][1] = parts[0][1].lstrip()
        if not parts[0][1]:
            parts.pop(0)
    if parts and parts[-1][1][-1:].isspace():
        parts[-1][1] = parts[-1][1].rstrip()
        if not parts[-1][1]:
            parts.pop()
    out = []
    for cls, text in parts:
        text = re.sub(r' {2,}', ' ', text).replace('&nbsp;', '\xa0')
        frag = inline(text)
        if cls:
            out.append(f'<span class="{cls}">{frag}</span>')
        else:
            out.append(frag)
    return ''.join(out)

def match_rule(rules, jc, sz, col, txt):
    for r in rules:
        rj, rs, rc = r[:3]
        if (rj in (None, jc)) and (rs is None or (sz != '-' and (int(sz) in rs if isinstance(rs, (set, list, tuple, range)) else int(sz) == rs))) and (rc in (None, col)):
            if len(r) > 4 and r[4] and not re.search(r[4], norm(txt)): continue
            return r[3]
    return None

def tbl_bordered(c):
    b = c.find('.//' + qn('w:tblBorders'))
    if b is not None and any(x.get(qn('w:val')) not in ('none', 'nil') for x in b): return True
    return False

BAIT_MID = re.compile(r'^[۞❁❖٭*●○✦✿❀☆★◆\|│¦/]+$|^﴿?\s*[٠-٩]+\s*﴾?$')
def looks_like_bait(c, rows=None):
    """3-col shadr / separator / 'ajuz (possibly bordered). Not fihris or data tables."""
    rows = rows if rows is not None else c.findall(qn('w:tr'))
    if not rows: return False
    ok = n = 0
    for r in rows[:12]:
        cells = [ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
        cells = [x for x in cells if x and x != '__MERGED__']
        if not cells: continue
        n += 1
        if len(cells) == 3 and (BAIT_MID.match(cells[1].strip()) or (len(cells[1]) <= 3 and re.fullmatch(r'[۞❁❖٭*●○✦✿❀﴿﴾٠-٩\s]+', cells[1]))):
            ok += 1
        elif len(cells) != 3:
            return False
    if n and ok >= max(1, int(n * 0.6)):
        head = ' '.join(ptxt(tc).strip() for tc in rows[0].findall(qn('w:tc')))
        if re.search(r'الموضوع|الصفحة|الماضي|المضارع|مغرب|عشاء', re.sub('[ؐ-ًؚ-ٰٟۖ-ۭـ]', '', head)):
            return False
        return True
    return False

def convert(path, cfg):
    d = docx.Document(path); body = list(d.element.body)
    end = cfg.get('body_end', len(body)); start = cfg.get('body_start', 0)
    blocks = []; notes = []; issues = []; pending = []; hostnotes = {}; lasthost = [0]; boxtarget = [None]; future = []
    REF = re.compile(cfg.get('ref_re', r'\(([٠-٩]+)\)'))
    src = cfg.setdefault('_src', []); cur = [0]
    def add(b, raw):
        if '{{fn:' in b[2]:
            # catatan sebaris {{fn:…}} sisa penyuntingan di DOCX -> ta'liq biasa (nomor lanjutan dalam blok)
            have = [ar2i(x) for x in REF.findall(raw)]
            k = max(have) if have else 0
            def rf(m):
                nonlocal k
                k += 1; notes.append(m.group(1).strip()); gid = len(notes)
                inl.append(f'<p id="fn{gid}"><b class="fnn">{iar(k)}</b> {m.group(1).strip()}</p>')
                return f'<sup class="fn" data-n="{gid}">{iar(k)}</sup>'
            inl = []
            b[2] = re.sub(r'\{\{fn:(.*?)\}\}', rf, b[2]); raw = re.sub(r'\{\{fn:(.*?)\}\}', '', raw)
            issues.append(f"info: {len(inl)} catatan sebaris {{{{fn:…}}}} diubah menjadi ta'liq (body #{cur[0]})")
            hostnotes.setdefault(len(blocks), []).extend(inl)
        blocks.append(b); src.append(cur[0]); refs = [ar2i(x) for x in REF.findall(raw)]
        if refs: pending.append([len(blocks) - 1, refs])
        # notes that appeared before their host paragraph
        if refs and future:
            bi = len(blocks) - 1
            keep = []
            for item in future:
                n, txt, gi, nh = item
                if n in refs:
                    refs.remove(n)
                    if pending and pending[-1][0] == bi and n in pending[-1][1]:
                        pending[-1][1].remove(n)
                    bk = blocks[bi]
                    newh = bk[2]
                    for mm in REF.finditer(bk[2]):
                        if mm.group(1) == iar(n):
                            a0 = mm.start()
                            while a0 > 0 and bk[2][a0-1] in ' \xa0': a0 -= 1
                            newh = bk[2][:a0] + f'<sup class="fn" data-n="{gi}">{iar(n)}</sup>' + bk[2][mm.end():]
                            break
                    if newh == bk[2]:
                        issues.append(f'penanda ({n}) tak tergantikan di blok {bi} (catatan lebih dulu)')
                    bk[2] = newh
                    hostnotes.setdefault(bi, []).append(nh)
                    lasthost[0] = bi
                else:
                    keep.append(item)
            future[:] = keep
    def note(n, txt, i):
        host = next((pb for pb in pending if n in pb[1] and pb[0] >= lasthost[0]), None)
        if host is None:
            host = next((pb for pb in reversed(pending) if n in pb[1] and pb[0] >= len(blocks) - cfg.get('back_window', 40)), None)
            if host is not None: issues.append(f"catatan: ta'liq ({n}) dipasang ke blok sebelum ta'liq sebelumnya (body #{i})")
        notes.append(txt); gid = len(notes)
        nh = f'<p id="fn{gid}"><b class="fnn">{iar(n)}</b> {inline(txt)}</p>'
        if host is None:
            future.append([n, txt, gid, nh])
            return
        lasthost[0] = host[0]
        host[1].remove(n); bi = host[0]; bk = blocks[bi]
        if len(blocks) - bi > cfg.get('gap_warn', 25): issues.append(f"jarak: ta'liq ({n}) body #{i} jauh dari rujukannya ({len(blocks)-bi} blok)")
        new = bk[2]
        for mm in REF.finditer(bk[2]):
            if mm.group(1) == iar(n):
                a0 = mm.start()
                while a0 > 0 and bk[2][a0-1] in ' \xa0': a0 -= 1
                new = bk[2][:a0] + f'<sup class="fn" data-n="{gid}">{iar(n)}</sup>' + bk[2][mm.end():]; break
        if new == bk[2]: issues.append(f'penanda ({n}) tak tergantikan di blok {bi}')
        bk[2] = new; hostnotes.setdefault(bi, []).append(nh)
    def note_cont(txt):
        if not notes: return False
        gid = len(notes); notes[-1] += ' ' + txt
        # tambahkan ke html catatan terakhir (di hostnotes atau blok 'n')
        for k in sorted(hostnotes, reverse=True):
            if hostnotes[k] and f'id="fn{gid}"' in hostnotes[k][-1]:
                hostnotes[k][-1] = hostnotes[k][-1][:-4] + '<br>' + inline(txt) + '</p>'; return True
        for b in reversed(blocks):
            if b[0] == 'n' and f'id="fn{gid}"' in b[2]:
                b[2] = b[2][:-4] + '<br>' + inline(txt) + '</p>'; return True
        return False
    def para(c, i, boxed=False):
        t = ptxt(c)
        if not t.strip(): return
        if boxed == 'note':
            t = t.strip()
            ms = [m for m in re.finditer(r'\(([٠-٩]+)\)', t)
                  if m.start() == 0 or re.search(r'[.۔:؛»)\]]\s*$', t[:m.start()])]
            ms2 = []; last = 0
            for m in ms:
                v = ar2i(m.group(1))
                if m.start() == 0 or v > last: ms2.append(m); last = v
            msh = re.match(r'([٠-٩]+)\s*—\s*', t)
            if msh and not ms2:
                # ta'liq atas syahid bernomor (mis. «١٤٢ — هذا البيت…»): blok catatan tersendiri di bawah bait
                blocks.append(['n', '', f'<p class="shn"><b class="fnn">{msh.group(1)} —</b> {inline(t[msh.end():])}</p>'])
                boxtarget[0] = len(blocks) - 1; return
            if not ms2 or ms2[0].start() != 0:
                pre = t[:ms2[0].start()] if ms2 else t
                if boxtarget[0] is not None and boxtarget[0] < len(blocks) and blocks[boxtarget[0]][0] == 'n' and 'class="shn"' in blocks[boxtarget[0]][2]:
                    bb = blocks[boxtarget[0]]; bb[2] = bb[2][:-4] + '<br>' + inline(pre.strip()) + '</p>'
                elif not note_cont(pre.strip()): issues.append(f'isi kotak catatan tanpa nomor (body #{i}): {pre[:50]}'); add(['p', 'fx', inline(pre.strip())], '')
            if ms2: boxtarget[0] = None
            for k, m in enumerate(ms2):
                seg = t[m.end():ms2[k + 1].start() if k + 1 < len(ms2) else len(t)].strip()
                note(ar2i(m.group(1)), seg, i)
            return
        jc, sz, col = g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color')
        if DECOR.match(t):
            if '❁' in t or '❖' in t or '⁂' in t: blocks.append(['p', 'sep', '❁ ❁ ❁'])
            return
        if cfg.get('skip_re') and re.search(cfg['skip_re'], t): return
        if re.fullmatch(r'\s*\(([٠-٩]+)\)\s*', t) and blocks and blocks[-1][0] == 'h':
            blocks[-1][2] += t.strip(); n0 = ar2i(t.strip()[1:-1])
            if pending and pending[-1][0] == len(blocks) - 1: pending[-1][1].append(n0)
            else: pending.append([len(blocks) - 1, [n0]])
            issues.append(f'info: penanda {t.strip()} yang terpisah digabung ke judul sebelumnya (body #{i})'); return
        # continuation of previous ta'liq (e.g. «• حاشية: = …»)
        if cfg.get('note_cont_re') and notes and re.match(cfg['note_cont_re'], t):
            rest = re.sub(cfg['note_cont_re'], '', t).strip()
            if rest:
                if not note_cont(rest): issues.append(f'lanjutan ta\'liq tak tertambat (body #{i}): {rest[:50]}')
            return
        note_re = cfg.get('note_re', r'\s*\(([٠-٩]+)\)\s*')
        m = re.match(note_re, t)
        if m and sz != '-' and int(sz) in cfg['note_sz']:
            txt = t[m.end():].strip()
            if cfg.get('strip_note_brack') and txt.endswith(']'): txt = txt[:-1].strip()
            if cfg.get('split_notes'):
                ms = [mm for mm in re.finditer(r'\(([٠-٩]+)\)', t)
                      if mm.start() == m.start() or re.search(r'[.۔:؛»)\]]\s*$', t[:mm.start()])]
                if len(ms) > 1:
                    for k, mm in enumerate(ms):
                        seg = t[mm.end():ms[k+1].start() if k+1 < len(ms) else len(t)].strip()
                        if cfg.get('strip_note_brack') and seg.endswith(']'): seg = seg[:-1].strip()
                        note(ar2i(mm.group(1)), seg, i)
                    return
            note(ar2i(m.group(1)), txt, i); return
        if i < cfg.get('cover_end', 0) or i >= cfg.get('plain_from', 10**9):
            add(['p', 'c' if jc == 'center' else '', inline(t.strip())], t); return
        lvl = match_rule(cfg.get('h', []), jc, sz, col, t)
        if lvl and cfg.get('not_h') and re.search(cfg['not_h'], norm(t)): lvl = None
        if lvl:
            add(['h', str(lvl), inline(t.strip())], t); return
        cls = match_rule(cfg.get('cls', []), jc, sz, col, t) or ''
        if boxed and cfg.get('box_cls'): cls = (cls + ' ' + cfg['box_cls']).strip()
        html_t = para_html(c, cfg) if (cfg.get('matn_col') or cfg.get('lemma_col')) else inline(t.strip())
        add(['p', cls, html_t], t)
    for i in range(start, end):
        c = body[i]; tag = c.tag.split('}')[1]; cur[0] = i
        while len(src) < len(blocks): src.append(i)
        if tag == 'tbl':
            rows = c.findall(qn('w:tr'))
            ncol = max(len(r.findall(qn('w:tc'))) for r in rows) if rows else 0
            if ncol == 1 and cfg.get('box_tables'):
                sh = c.find('.//' + qn('w:shd')); fill = sh.get(qn('w:fill')) if sh is not None else '-'
                mode = 'note' if fill in cfg.get('note_box', ()) else True
                for r in rows:
                    for tc in r.findall(qn('w:tc')):
                        for p in tc.findall(qn('w:p')): para(p, i, mode)
                continue
            if ncol == 1:
                # banner / section titles stored as a one-cell table: treat inner paras as body, not a poetry row
                for r in rows:
                    for tc in r.findall(qn('w:tc')):
                        for p in tc.findall(qn('w:p')): para(p, i)
                continue
            if looks_like_bait(c, rows):
                for r in rows:
                    cells = [ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
                    cells = [x for x in cells if x and x != '__MERGED__' and not DECOR.match(x) and x != '***']
                    if not cells: continue
                    raw = ' '.join(cells)
                    add(['v', '', ''.join(f'<span>{inline(x)}</span>' for x in cells)], raw)
                continue
            ncol_eff = 0
            for r in rows:
                gc = 0
                for tc in r.findall(qn('w:tc')):
                    tcp = tc.find(qn('w:tcPr'))
                    gs = tcp.find(qn('w:gridSpan')) if tcp is not None else None
                    gc += int(gs.get(qn('w:val'))) if gs is not None else 1
                ncol_eff = max(ncol_eff, gc)
            if tbl_bordered(c) or cfg.get('all_tables_data') or (cfg.get('data_min_cols') and ncol_eff >= cfg['data_min_cols']):
                h = ['<table>']; raw = []
                grid = []  # per baris: list (gcol, tc, span, vm)
                for r in rows:
                    gc = 0; rr = []
                    for tc in r.findall(qn('w:tc')):
                        tcp = tc.find(qn('w:tcPr'))
                        gs = tcp.find(qn('w:gridSpan')) if tcp is not None else None
                        sp = int(gs.get(qn('w:val'))) if gs is not None else 1
                        vm = tcp.find(qn('w:vMerge')) if tcp is not None else None
                        vmv = None if vm is None else (vm.get(qn('w:val')) or 'continue')
                        rr.append((gc, tc, sp, vmv)); gc += sp
                    grid.append(rr)
                for ri, rr in enumerate(grid):
                    h.append('<tr>')
                    for gc, tc, sp, vmv in rr:
                        if vmv == 'continue': continue
                        attr = f' colspan="{sp}"' if sp > 1 else ''
                        if vmv == 'restart':
                            k = ri + 1
                            while k < len(grid) and any(x[0] == gc and x[3] == 'continue' for x in grid[k]): k += 1
                            if k - ri > 1: attr += f' rowspan="{k-ri}"'
                        ps = [ptxt(p).strip() for p in tc.findall(qn('w:p'))]
                        ps = [x for x in ps if x and x != '__MERGED__']
                        raw.append(' '.join(ps))
                        h.append(f'<td{attr}>' + '<br>'.join(inline(x) for x in ps) + '</td>')
                    h.append('</tr>')
                h.append('</table>')
                add(['t', '', ''.join(h)], ' '.join(raw)); continue
            for r in rows:
                cells = [ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
                cells = [x for x in cells if x and x != '__MERGED__' and not DECOR.match(x) and x != '***']
                if not cells: continue
                raw = ' '.join(cells)
                add(['v', '', ''.join(f'<span>{inline(x)}</span>' for x in cells)], raw)
            continue
        if tag == 'p': para(c, i)
        while len(src) < len(blocks): src.append(i)
    for item in future:
        n, txt, gi, nh = item
        issues.append(f"ta'liq ({n}) tanpa rujukan: {txt[:60]}")
        blocks.append(['n', '', nh])
    for pb in pending:
        for n in pb[1]:
            issues.append(f"rujukan ({n}) tanpa ta'liq: {norm(blocks[pb[0]][2])[:60]}")
    while len(src) < len(blocks): src.append(end)
    out = []; osrc = cfg.setdefault('_src_out', [])
    for k, b in enumerate(blocks):
        out.append(b); osrc.append(src[k])
        if k in hostnotes: out.append(['n', '', ''.join(hostnotes[k])]); osrc.append(src[k])
    return out, notes, issues, body

# ---------- fihris (bagian belakang): judul fihris jadi h1, nomor halaman dibuang ----------
PAGECOL = re.compile(r'^(الصفحة|الصفحات|الصَّفْحَةُ|ص|رقم الصفحة|الصَّفْحَة)$')
def back_matter(body, a, z, cfg):
    outb = []; cur_drop = False
    for c in body[a:z]:
        tag = c.tag.split('}')[1]; 
        if tag == 'p':
            t = ptxt(c).strip()
            if not t or DECOR.match(t): continue
            if match_rule(cfg.get('fh_head', []), g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color'), t):
                cur_drop = bool(re.search(cfg.get('fh_drop', r'الموضوعات|فهرس الكتاب|فهرست'), norm(t)))
                if not cur_drop: outb.append(['h', '1', inline(t)])
                continue
            if cur_drop: continue
            if match_rule(cfg.get('fh_sub', []), g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color'), t):
                outb.append(['p', 'sh', inline(t)]); continue
            t = re.sub(r'\s*(?:\.{3,})?\s*\[\s*ص\s*:[^\]]*\]\s*$', '', t)
            t2 = re.sub(r'(\s*[—\-–:\.…]+)?[\s،,٠-٩0-9\-–]*$', '', t) if cfg.get('strip_pages') and re.search(r'[٠-٩]\s*$|—[\s،,]*$', t) else t
            t2 = re.sub(r"<span class='quran'>(.*?)</span>", r'\1', t2)
            outb.append(['p', 'fx', inline(t2)])
        elif tag == 'tbl':
            if cur_drop: continue
            rows = c.findall(qn('w:tr'))
            if not rows: continue
            hdr = [ptxt(tc).strip() for tc in rows[0].findall(qn('w:tc'))]
            dropcols = {j for j, h in enumerate(hdr) if PAGECOL.match(HAR.sub('', h)) or PAGECOL.match(h)}
            for ri, r in enumerate(rows):
                cells = [ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
                keep = [x for j, x in enumerate(cells) if j not in dropcols and x]
                if not keep: continue
                outb.append(['p', 'fx' + (' fxh' if ri == 0 else ''), ' — '.join(inline(x) for x in keep)])
    return outb

def finalize(blocks, back):
    """Bagi menjadi 'halaman' (= bagian per judul tingkat 1), bangun toc."""
    from collections import Counter
    out = []; toc = []; texts = ['']; sec = 1; started = False
    cnt = Counter(norm(b[2]) for b in blocks + back if b[0] == 'h')
    for b in blocks + back:
        if b[0] == 'h':
            lv = int(b[1])
            if lv == 1 and started: sec += 1; texts.append('')
            aid = f's{sec}' if lv == 1 else f'h{len(out)}'
            b = b[:3] + [aid]
            title = re.sub(r'\s+', ' ', html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2]))).strip()
            title = re.sub('<[^>]+>', '', title).strip('❧☙◆ ')
            if cnt[norm(b[2])] < 3 or lv == 1: toc.append([min(lv, 3), title, sec, aid])
        if b[0] != 'n' or True: started = True
        out.append(b)
        texts[-1] += ' ' + html.unescape(re.sub('<[^>]+>', ' ', b[2]))
    texts = [re.sub(r'\s+', ' ', x).strip() for x in texts]
    return out, toc, texts

def save(out, toc, texts, notes, out_prefix):
    # beri id sN pada judul tingkat-1 pertama tiap bagian (untuk lompat per bagian)
    sec_first = {}
    for l, t, p, a in toc:
        sec_first.setdefault(p, a)
    tv = {'blocks': out, 'notes': notes, 'toc': [[l, t, a] for l, t, p, a in toc], 'fnInline': True, 'secAnchors': sec_first}
    nav = {'toc': [[l, t, p, a] for l, t, p, a in toc], 'fihris': []}
    json.dump(tv, open(out_prefix + '.tv.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(nav, open(out_prefix + '.nav.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(texts, open(out_prefix + '.text.json', 'w'), ensure_ascii=False, separators=(',', ':'))
