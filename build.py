#!/usr/bin/env python3
"""Bangun data situs Maktabah dari catalog.json.
Pakai: python3 build.py            -> bangun semua kitab
       python3 build.py id1 id2    -> bangun ulang kitab tertentu saja
       python3 build.py --meta     -> hanya perbarui katalog/aplikasi (tanpa ekstraksi ulang)"""
import json, re, subprocess, sys, os, shutil, hashlib, unicodedata
os.chdir(os.path.dirname(os.path.abspath(__file__)))
CAT = json.load(open('catalog.json'))
SITE = 'site'; DATA = f'{SITE}/data'; PDFD = f'{SITE}/pdf'
os.makedirs(DATA, exist_ok=True); os.makedirs(PDFD, exist_ok=True)
AD = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
HARAKAT = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u08d3-\u08ff]')
def norm(s):
    s = HARAKAT.sub('', s.translate(AD))
    s = re.sub('[أإآٱٲٳ]', 'ا', s); s = s.replace('ة', 'ه').replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي')
    s = re.sub(r'[^\w\s]', ' ', s); return re.sub(r'\s+', ' ', s).strip()

def braced(s, i):
    """return (content, end) for brace group starting at s[i]=='{'"""
    d = 0
    for j in range(i, len(s)):
        if s[j] == '{': d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0: return s[i+1:j], j+1
    return s[i+1:], len(s)
def args(s, i, n):
    out = []
    for _ in range(n):
        while i < len(s) and s[i] in ' \t': i += 1
        if i >= len(s) or s[i] != '{': break
        a, i = braced(s, i); out.append(a)
    return out, i
def detex(s):
    s = re.sub(r'\\fontsize\{[^}]*\}\{[^}]*\}', '', s)
    s = re.sub(r'\\(textcolor|color)\s*\{[^}]*\}', '', s)
    s = re.sub(r'\\fx\{[^}]*\}\{[^}]*\}', '', s)
    s = s.replace('~', ' ').replace('\\,', ' ').replace('\\-', '')
    s = re.sub(r'\\[a-zA-Z@]+\*?', '', s)
    s = s.replace('{', '').replace('}', '').replace('\\', '')
    return re.sub(r'\s+', ' ', s).strip()
def pnum(s): 
    s = detex(s).translate(AD); m = re.findall(r'\d+', s); return int(m[0]) if m else None

def toc_from_tex(path):
    t = open(path, encoding='utf-8').read(); out = []
    lv = {'part': 1, 'chapter': 1, 'section': 2, 'subsection': 3, 'subsubsection': 3}
    for m in re.finditer(r'\\contentsline\s*', t):
        a, _ = args(t, m.end(), 3)
        if len(a) < 3: continue
        p = pnum(a[2]); title = detex(a[1])
        if p and title: out.append([lv.get(a[0].strip(), 3), title, p])
    return out
def clean_title(t):
    t = re.sub('[\u0000-\u001f\u007f\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]', ' ', t or '')
    return re.sub(r'\s+', ' ', t).strip()
def toc_from_outline(pdf):
    """Bookmark/outline PDF asli -> [[level(1-3), judul, halaman fisik]]. Hanya entri nyata yang punya tujuan halaman."""
    import pymupdf
    doc = pymupdf.open(pdf); n = doc.page_count; out = []
    for l, t, p in doc.get_toc():
        t = clean_title(t)
        if t and 1 <= p <= n: out.append([min(l, 3), t, p])
    return out

def fihris_from_tex(path):
    t = open(path, encoding='utf-8').read(); secs = []; cur = None; grp = ''
    for m in re.finditer(r'\\(mainheading|fihrishead|fxsec|fxsub|fxgroup|fxline)\s*', t):
        kind = m.group(1)
        if kind in ('mainheading', 'fihrishead', 'fxsec', 'fxsub'):
            a, _ = args(t, m.end(), 1)
            if not a: continue
            cur = {'title': detex(a[0]), 'items': []}; secs.append(cur); grp = ''
        elif kind == 'fxgroup':
            a, _ = args(t, m.end(), 1); grp = detex(a[0]) if a else grp
        elif cur is not None:
            a, _ = args(t, m.end(), 2)
            if len(a) == 2:
                pages = [int(x) for x in re.findall(r'\d+', detex(a[1]).translate(AD))]
                cur['items'].append([detex(a[0]), pages, grp])
    return secs

def _page_text(t, mode):
    lines = []
    for ln in t.split('\n'):
        if mode == 'xetex' or (mode == 'mixed' and len(re.findall('[\u0621-\u064a]', ln)) > len(re.findall('[A-Za-z]', ln))):
            ln = re.sub('\u202b(.*?)\u202c', lambda m: m.group(1)[::-1], ln)
            ln = ' '.join(reversed(ln.split(' ')))
        ln = re.sub('[\u202a-\u202e\u200e\u200f\u2066-\u2069\f]', '', ln)
        if mode == 'plain': ln = re.sub(r'(?<=\S) (?=[\u064b-\u065f\u0670])', '', ln)
        ln = ln.strip()
        if ln: lines.append(ln)
    # buang nomor halaman / ornamen kepala-kaki
    lines = [l for l in lines if not re.fullmatch(r'[\d٠-٩◆❖\s]+', l)]
    return '\n'.join(lines)

def page_texts(pdf, n, mode):
    if mode == "pdf-only": return [""] * n
    if mode == 'mupdf':   # PyMuPDF: kata utuh; buang glif sampah ligatur (Latin-Extended/Oriya/Syriac dll.) dari PDF Word, lafaz tidak diubah
        import pymupdf
        junk = re.compile('[^\u0000-\u007f\u00a0\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff\u2000-\u206f\u2190-\u23ff\u2500-\u27bf«»]')
        out = []
        for pg in pymupdf.open(pdf):
            t = junk.sub('', pg.get_text()); t = re.sub('[\u202a-\u202e\u200e\u200f\u2066-\u2069]', '', t)
            t = re.sub(r'(?<=\S) (?=[\u064b-\u065f\u0670])', '', t)
            ls = [l.strip() for l in t.split('\n') if l.strip() and not re.fullmatch(r'[\d٠-٩◆❖\s]+', l.strip())]
            out.append('\n'.join(ls))
        return out
    flags = ['-raw'] if mode in ('xetex', 'mixed') else []
    t = subprocess.run(['pdftotext', '-f', '1', '-l', str(n)] + flags + [pdf, '-'], capture_output=True, text=True).stdout
    raw = t.split('\f')
    if raw and raw[-1] == '': raw = raw[:-1]
    if len(raw) != n:
        # pulang ke per-halaman jika pemisah form-feed tidak tepat
        out = []
        for i in range(1, n+1):
            ti = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i)] + flags + [pdf, '-'], capture_output=True, text=True).stdout
            out.append(_page_text(ti, mode))
        return out
    return [_page_text(p, mode) for p in raw]

def npages(pdf):
    return int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))

def build_text_only(b):
    """Kitab teks saja: data tv/nav/text dari DOCX. Bila ada PDF, salin sebagai tampilan tambahan tanpa mengubah فهرس النص."""
    bid = b['id']
    for k in ('tv', 'nav', 'text'): shutil.copyfile(f"{b['tvsrc']}.{k}.json", f'{DATA}/{bid}.{k}.json')
    texts = json.load(open(f'{DATA}/{bid}.text.json')); nav_ = json.load(open(f'{DATA}/{bid}.nav.json')); tv = json.load(open(f'{DATA}/{bid}.tv.json'))
    pdf_pages = 0; pdf_toc = []
    if b.get('pdf'):
        shutil.copyfile(b['pdf'], f'{PDFD}/{bid}.pdf')
        pdf_pages = npages(b['pdf'])
        pdf_toc = toc_from_outline(b['pdf']) or b.get('pdfToc') or []   # pdfToc di catalog = daftar isi PDF tanpa bookmark
        nav_['pdfToc'] = pdf_toc
        json.dump(nav_, open(f'{DATA}/{bid}.nav.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    rep = {'id': bid, 'pages': len(texts), 'textOnly': True, 'toc': len(nav_['toc']), 'blocks': len(tv['blocks']), 'notes': len(tv.get('notes', [])),
           'hasPdf': bool(b.get('pdf')), 'pdfPages': pdf_pages, 'pdfToc': len(pdf_toc)}
    print(json.dumps(rep, ensure_ascii=False), flush=True)
    return len(texts), rep

def build(b):
    if b.get('textOnly'): return build_text_only(b)
    bid = b['id']; n = npages(b['pdf']); tn = npages(b['textpdf'])
    assert n == tn + b.get('pageShift', 0), f'{bid}: jumlah halaman PDF ({n}) != PDF teks ({tn})'
    shutil.copyfile(b['pdf'], f'{PDFD}/{bid}.pdf')
    # 'none' = tidak ada daftar isi dari teks; tetap pakai bookmark PDF bila ada (otomatis).
    toc = toc_from_outline(b['pdf']) if b['toc'] in ('none', 'outline') else toc_from_tex(b['toc'])
    fih = fihris_from_tex(b['fihris']) if b.get('fihris') else []
    sh = b.get('pageShift', 0)
    texts = ([''] * sh) + page_texts(b['textpdf'], tn, b['mode'])
    if b['toc'] not in ('none', 'outline'): toc = [[l, t, p + sh] for l, t, p in toc]  # outline sudah memakai halaman fisik PDF
    for s_ in fih:
        for it in s_['items']: it[1] = [x + sh for x in it[1]]
    if b.get('coverImg'):
        from PIL import Image
        os.makedirs(f'{SITE}/covers', exist_ok=True); im = Image.open(b['coverImg']).convert('RGB'); im.thumbnail((360, 480)); im.save(f'{SITE}/covers/{bid}.jpg', quality=82)
    json.dump({'toc': toc, 'fihris': fih}, open(f'{DATA}/{bid}.nav.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(texts, open(f'{DATA}/{bid}.text.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    # validasi: judul daftar isi ada di halamannya (±1)
    ok = 0; miss = []
    nt = [norm(x) for x in texts]
    for lvl, title, p in toc:
        w = norm(title).split()[:3]; key = ' '.join(w)
        hit = any(key and key in nt[q-1] for q in (p, p-1, p+1) if 1 <= q <= n) if w else True
        ok += hit
        if not hit: miss.append((p, title[:40]))
    chars = sum(len(x) for x in texts); ar = sum(len(re.findall('[\u0621-\u064a]', x)) for x in texts)
    rep = {'id': bid, 'pages': n, 'toc': len(toc), 'tocVerified': ok, 'fihris': sum(len(s['items']) for s in fih),
           'arabicRatio': round(ar/max(chars, 1), 3), 'emptyPages': sum(1 for x in texts if len(x) < 30), 'miss': miss[:8],
           'pdfBytes': os.path.getsize(b['pdf'])}
    print(json.dumps(rep, ensure_ascii=False), flush=True)
    return n, rep

def main():
    only = set(a for a in sys.argv[1:] if not a.startswith('--')); meta = '--meta' in sys.argv; books = []; reps = json.load(open('build_report.json')) if os.path.exists('build_report.json') else {}
    for b in CAT['books']:
        if (not only and not meta) or b['id'] in only:
            n, rep = build(b); reps[b['id']] = rep
        else:
            n = reps.get(b['id'], {}).get('pages') or (len(json.load(open(f'{DATA}/{b["id"]}.text.json'))) if b.get('textOnly') else npages(b['pdf']))
        m = {k: b[k] for k in ('id', 'no', 'title', 'short', 'author', 'authors', 'qism', 'branch', 'whole', 'pin', 'pdfOnly', 'textOnly', 'group', 'volume', 'volKind', 'volLabel') if k in b}
        m.update({'pages': n, 'note': b.get('note', ''), 'works': b.get('works', []), 'labelOffset': b.get('labelOffset', 0), 'cover': bool(b.get('coverImg')),
                  'v': hashlib.md5((open(b['pdf'], 'rb').read() if b.get('pdf') else b'') + open(f'{DATA}/{b["id"]}.nav.json', 'rb').read() + open(f'{DATA}/{b["id"]}.text.json', 'rb').read() + (open(f'{DATA}/{b["id"]}.tv.json', 'rb').read() if os.path.exists(f'{DATA}/{b["id"]}.tv.json') else b'')).hexdigest()[:10]})
        m['lang'] = b.get('lang') or ('ar' if re.search('[\u0600-\u06FF]', b['title']) else 'id')
        if os.path.exists(f'{DATA}/{b["id"]}.tv.json'): m['tv'] = True
        if b.get('textOnly') and b.get('pdf'):
            m['hasPdf'] = True
            m['pdfPages'] = reps.get(b['id'], {}).get('pdfPages') or npages(b['pdf'])
        m['hasToc'] = bool(json.load(open(f'{DATA}/{b["id"]}.nav.json')).get('toc'))
        books.append(m)
    json.dump(reps, open('build_report.json', 'w'), ensure_ascii=False, indent=1)
    h = hashlib.md5(json.dumps(books, sort_keys=True).encode())
    for r, _, fs in sorted(os.walk('src')):
        for f in sorted(fs): h.update(open(os.path.join(r, f), 'rb').read())
    for f in sorted(os.listdir(DATA)):
        if f != 'books.json': h.update(open(f'{DATA}/{f}', 'rb').read())
    ver = h.hexdigest()[:12]
    payload = {'title': CAT['title'], 'aqsam': CAT.get('aqsam', []), 'books': books, 'version': ver}
    if CAT.get('groups'): payload['groups'] = CAT['groups']
    json.dump(payload, open(f'{DATA}/books.json', 'w'), ensure_ascii=False, indent=1)
    shutil.copytree('src', SITE, dirs_exist_ok=True)
    open(f'{SITE}/sw.js', 'w').write(open('src/sw.js').read().replace('__VERSION__', ver))
    print('version', ver)
if __name__ == '__main__': main()
