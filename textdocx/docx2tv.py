#!/usr/bin/env python3
"""DOCX (format Kanz: tanpa style Word, ta'liq sebagai paragraf «(n) …» setelah blok) -> data tampilan teks (tv.json)
dengan ta'liq langsung di bawah blok yang dirujuk. Teks tidak diubah."""
import docx, re, json, sys, html, unicodedata
from docx.oxml.ns import qn
AR = '٠١٢٣٤٥٦٧٨٩'
def ar2i(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))
def iar(n): return ''.join(AR[int(c)] for c in str(n))
HAR = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
def norm(s):
    s = HAR.sub('', s); s = re.sub('[أإآٱ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', s)).strip()
def g(e, tag):
    x = e.find('.//' + qn(tag)); return x.get(qn('w:val')) if x is not None else None
def ptxt(p): return ''.join(t.text or '' for t in p.iter(qn('w:t')))
REF = re.compile(r'\(([٠-٩]+)\)')
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'﴿[^﴾]*﴾', lambda m: f'<span class="q">{m.group(0)}</span>', t)
    return t

def convert(path, toc_entries=None, stop_at=None):
    d = docx.Document(path); body = list(d.element.body)
    blocks = []; notes = []; issues = []
    hostnotes = {}
    pending = []   # [(block_index, set(remaining local ref numbers))]
    def add_block(b, raw):
        blocks.append(b); refs = [ar2i(x) for x in REF.findall(raw)]
        if refs: pending.append([len(blocks) - 1, refs])
    for i, c in enumerate(body):
        if stop_at is not None and i >= stop_at: break
        tag = c.tag.split('}')[1]
        if tag == 'tbl':
            rows = c.findall(qn('w:tr'))
            for r in rows:
                cells = [ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
                cells = [x for x in cells if x and x != '__MERGED__']
                if not cells: continue
                raw = ' '.join(cells)
                add_block(['v', '', ''.join(f'<span>{inline(x)}</span>' for x in cells), raw], raw)
            continue
        if tag != 'p': continue
        t = ptxt(c)
        if not t.strip(): continue
        jc, sz, col = g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color')
        m = re.match(r'\s*\(([٠-٩]+)\)\s*', t)
        if sz == '20' and m:   # paragraf ta'liq
            n = ar2i(m.group(1)); txt = t[m.end():].strip()
            host = None
            for pb in pending:
                if n in pb[1]: host = pb; break
            notes.append(txt); gid = len(notes)
            if host is None:
                issues.append(f'ta\'liq ({n}) tanpa rujukan di teks: {txt[:50]}'); 
                blocks.append(['n', '', f'<p id="fn{gid}"><b class="fnn">{iar(n)}</b> {inline(txt)}</p>']); continue
            host[1].remove(n); bi = host[0]
            bk = blocks[bi]
            bk[2] = re.sub(r'\s*\(' + iar(n) + r'\)', f'<sup class="fn" data-n="{gid}">{iar(n)}</sup>', bk[2], count=1)
            hostnotes.setdefault(bi, []).append(f'<p id="fn{gid}"><b class="fnn">{iar(n)}</b> {inline(txt)}</p>')
            continue
        if sz == '20': issues.append(f'paragraf kecil tanpa nomor (body #{i}): {t[:50]}')
        if '❁' in t and len(t.replace('❁', '').strip()) == 0:
            blocks.append(['p', 'sep', '❁ ❁ ❁', '']); continue
        cls = ''
        if jc == 'center': cls = 'c'
        elif jc == 'right' and sz == '27': cls = 'sh'
        b = ['p', cls, inline(t.strip()), t]
        add_block(b, t)
    for pb in pending:
        for n in pb[1]: issues.append(f'rujukan ({n}) tanpa ta\'liq: {norm(blocks[pb[0]][3])[:50]}')
    out = []
    for k, b in enumerate(blocks):
        out.append(b)
        if k in hostnotes: out.append(['n', '', ''.join(hostnotes[k])])
    return out, notes, issues

# ---------------- tingkat kitab: TOC dari «فهرس الموضوعات» DOCX sendiri ----------------
def para_list(path):
    d = docx.Document(path); return list(d.element.body)

def read_toc(body, start, end):
    out = []
    for c in body[start:end]:
        if not c.tag.endswith('}p'): continue
        t = ptxt(c).strip(); m = re.match(r'[٠-٩]+\s*—\s*([۞•])\s*(.*?)\s*—?\s*$', t)
        if m: out.append([1 if m.group(1) == '۞' else 2, m.group(2).strip()])
    return out

STOP = {'ترجمه', 'الحبيب', 'السيد', 'وأولاده', 'واولاده', 'العطاس', 'ونبذه', 'عن', 'المنصب', 'الشيخ'}
def key_tokens(title):
    w = [x for x in norm(title).split() if x not in STOP]
    return w

def build_book(path, cover_end, body_end, fihris_ranges, toc_range, out_prefix):
    body = para_list(path)
    toc_src = read_toc(body, *toc_range)
    blocks, notes, issues = convert(path, stop_at=body_end)
    # fihris tambahan (tanpa nomor halaman — kosong di DOCX)
    fh_blocks = []
    for (a, z) in fihris_ranges:
        for c in body[a:z]:
            if not c.tag.endswith('}p'): continue
            t = ptxt(c).strip()
            if not t: continue
            if g(c, 'w:sz') == '32': fh_blocks.append(['fh', t]); continue
            t2 = re.sub(r'\s*—[\s،,]*$', '', t)          # buang kolom halaman yang kosong
            t2h = html.escape(t2, quote=False)
            t2h = re.sub(r"&lt;span class='quran'&gt;(.*?)&lt;/span&gt;", r'<span class="q">\1</span>', t2h)
            fh_blocks.append(['p', 'fx', t2h])
    FILL = STOP | {'منهم', 'ومنهم', 'هو', 'والحبيب', 'والسيد', 'سيدي', 'سيدنا', 'وهو'}
    def toks(t): return [x for x in norm(re.sub('<[^>]+>', ' ', t)).split() if x not in FILL]
    def key(kt, n=5):
        k = kt[:n]
        while k and k[-1] == 'بن': k = k[:-1]
        return k
    def pmatch(kt, q, n=5):
        k = key(kt, n); bt = toks(blocks[q][2])
        return len(k) >= 2 and bt[:len(k)] == k
    def cmatch(kt, q, n=5, within=30):
        k = key(kt, n); bt = toks(blocks[q][2])
        if len(k) < 3 and n != 3: return False
        for i in range(0, min(within, len(bt) - len(k) + 1)):
            if bt[i:i + len(k)] == k and (i == 0 or bt[i - 1] != 'بن'): return True
        return False
    first = next(i for i, b in enumerate(blocks) if b[1] == 'c' and 'بسم' in norm(b[2]))
    seps = [i for i, b in enumerate(blocks) if b[1] == 'sep']
    cand = [s + 1 for s in seps if s + 1 < len(blocks) and blocks[s + 1][1] != 'sep' and s > first]
    textual = lambda q: blocks[q][0] in ('p', 'v') and blocks[q][1] != 'sep'
    L1 = [i for i, e in enumerate(toc_src) if e[0] == 1 and not e[1].startswith('فهرس')]
    starts = [(L1[0], first, 'awal')]; ci = 0; log = []
    for k in L1[1:]:
        title = toc_src[k][1]; kt = toks(title); prev = starts[-1][1]
        if title.startswith('مصادر'):
            j = next(j for j in range(ci, len(cand)) if re.match(r'\s*١\s*-', blocks[cand[j]][2]))
            starts.append((k, cand[j], 'cand-١')); ci = j + 1; continue
        if ci < len(cand) and pmatch(kt, cand[ci]):
            starts.append((k, cand[ci], 'cand')); ci += 1; continue
        lim = cand[ci] if ci < len(cand) else len(blocks)
        hit = next((q for q in range(prev + 1, lim) if textual(q) and pmatch(kt, q)), None)
        if hit is not None: starts.append((k, hit, 'tanpa-pemisah')); continue
        starts.append((k, cand[ci], 'urutan')); ci += 1
    for k, q, how in starts: log.append(f'{how}\t{toc_src[k][1]}\t=> {norm(re.sub("<[^>]+>"," ",blocks[q][2]))[:70]}')
    bounds = [(k, q, (starts[i + 1][1] if i + 1 < len(starts) else len(blocks))) for i, (k, q, _) in enumerate(starts)]
    out = []; texts = []; toc = []
    for b in blocks[:first]: out.append(b[:3])
    for si, (k, a, z) in enumerate(bounds):
        nk = L1[L1.index(k) + 1] if L1.index(k) + 1 < len(L1) else next((i for i, e in enumerate(toc_src) if e[1].startswith('فهرس')), len(toc_src))
        k2 = [j for j in range(k + 1, nk) if toc_src[j][0] == 2]
        pos = a; found2 = {}
        for j in k2:
            t2 = toc_src[j][1]; inc = re.split(r'(?:مطلعها|أولها|اولها)\s*:', t2)
            kt = toks(re.sub(r'\([^)]*\)', ' ', inc[0]))
            hit = None
            if len(inc) > 1:
                it = toks(inc[1]); how = 'mathla'
                hit = next((q for q in range(a, z) if textual(q) and cmatch(it, q, 3, 999)), None)
            if hit is None:
                how = 'awal-paragraf'; hit = next((q for q in range(pos, z) if textual(q) and pmatch(kt, q)), None)
            if hit is None: hit = next((q for q in range(pos, z) if textual(q) and cmatch(kt, q)), None); how = 'di-dalam'
            if hit is None: hit = next((q for q in range(a, z) if textual(q) and pmatch(kt, q)), None); how = 'awal-paragraf(urutan-lain)'
            if hit is None: issues.append(f'subjudul tanpa posisi pasti (dilewati): {toc_src[j][1]}'); continue
            log.append(f'  {how}\t{toc_src[j][1]}\t=> {norm(re.sub("<[^>]+>"," ",blocks[hit][2]))[:70]}')
            found2.setdefault(hit, []).append(j); pos = max(pos, hit) if how != 'mathla' else pos
        sid = f's{si + 1}'
        out.append(['h', '1', esc(toc_src[k][1]), sid]); toc.append([1, toc_src[k][1], si + 1, sid])
        st = []
        for q in range(a, z):
            b = blocks[q][:3]
            if q in found2:
                aid = f'a{q}'; b = b + [aid]
                for j in found2[q]: toc.append([2, toc_src[j][1], si + 1, aid])
            out.append(b); st.append(re.sub('<[^>]+>', ' ', b[2]))
        texts.append(re.sub(r'\s+', ' ', html.unescape(' '.join(st))).strip())
    secL1 = bounds
    open(out_prefix + '.map.txt', 'w').write('\n'.join(log))
    # fihris
    si = len(secL1)
    cur = None
    for b in fh_blocks:
        if b[0] == 'fh':
            si += 1; sid = f's{si}'; title = re.sub(r'^[٠-٩]+\s*-\s*', '', b[1])
            out.append(['h', '1', esc(b[1]), sid]); toc.append([1, HAR.sub('', title), si, sid]); texts.append(''); continue
        out.append(b); texts[-1] += ' ' + re.sub('<[^>]+>', ' ', html.unescape(b[2]))
    tv = {'blocks': out, 'notes': notes, 'toc': [[l, t, a] for l, t, p, a in toc], 'fnInline': True}
    nav = {'toc': [[l, t, p, a] for l, t, p, a in toc], 'fihris': []}
    json.dump(tv, open(out_prefix + '.tv.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(nav, open(out_prefix + '.nav.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(texts, open(out_prefix + '.text.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    return {'blocks': len(out), 'notes': len(notes), 'sections': len(texts), 'toc': len(toc), 'tocSource': len(toc_src), 'issues': issues}
def esc(s): return html.escape(s, quote=False)
