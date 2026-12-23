import sys, json, re, html; sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2, qref
from conv2 import norm, ptxt
P = '/workspace/maktabah/pdf-review-20261110/docx/jawahir-anfas.docx'
AT = r'(?<=[^\s(])\(([٠-٩]+)\)'
cfg = {'body_end': 1835, 'cover_end': 6, 'note_sz': {20}, 'ref_re': AT, 'h': [],
       'cls': [('center', None, None, 'c'), ('left', None, None, 'l'), ('both', 25, '6B1D14', 'sh2')]}
# tandai indeks body untuk tiap blok: bungkus para() lewat jumlah blok sebelum/sesudah
import docx
blocks, notes, issues, body = conv2.convert(P, cfg)
# peta: teks paragraf body -> indeks blok (urut)
def bt(b): return norm(html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2])))
rows = [ptxt(body[i]).strip() for i in range(2661, 2782)]
ents = []
for r in rows[1:]:
    lv = 3 if r.startswith('•') else 2 if r.startswith('—') else 1
    ents.append([lv, r.lstrip('•—').strip()])
# tingkat 1: titik awal dari body index
L1_BODY = [7, 19, 151, 155, 442, 1226, 1319, 1680]
starts = {}
SRC = cfg['_src_out']
for k, bi in enumerate(L1_BODY):
    starts[k] = next(x for x in range(len(blocks)) if SRC[x] == bi and blocks[x][0] != 'n')
l1 = [e for e in ents if e[0] == 1]
assert len(l1) == len(L1_BODY), (len(l1))
GEN = {'فصل', 'مطلب', 'تنبيه', 'فايده'}
placed = []; unmatched = []; k1 = -1; pos = 0
def toks(s): return [t for t in norm(s).split()]
for lv, title in ents:
    if lv == 1:
        k1 += 1; pos = starts[k1]; placed.append([1, title, starts[k1], None]); continue
    end = starts.get(k1 + 1, len(blocks))
    tt = toks(title)
    while tt and tt[0] in GEN: tt = tt[1:]
    found = None
    mq = re.search(r'«([^»]+)', title)
    if mq:
        qk = ' '.join(toks(mq.group(1))[:3])
        if len(qk.split()) == 3:
            for j in range(pos, end):
                b = blocks[j]
                if b[0] in 'pv' and qk in ' '.join(bt(b).split()[:60]): found = j; break
    if found is not None: pos = found; placed.append([lv, title, found, None]); continue
    for klen in (5, 4):
        key = ' '.join(tt[:klen])
        if len(tt) < 3: break
        for j in range(pos, end):
            b = blocks[j]
            if b[0] not in 'pv': continue
            head = ' '.join(bt(b).split()[:45])
            if key and key in head:
                found = j; break
        if found is not None: break
    if found is None: unmatched.append([lv, title]); continue
    pos = found; placed.append([lv, title, found, None])
# sisipkan judul tingkat 1, jangkar tingkat 2/3
ins = {}
for e in placed:
    lv, title, j, _ = e
    if lv == 1:
        short = re.split(r'\s*[:：]\s*|\s+(?=فِي\s)', title, maxsplit=1)[0] if title.startswith(('الْبَابُ', 'الْخَاتِمَةُ')) else title
        ins.setdefault(j, []).append(['h', '1', conv2.inline(short), title])
    else:
        b = blocks[j]
        aid = f'a{j}'
        if len(b) < 4: b.append(aid)
        e[3] = b[3]
out = []; posmap = {}
for j, b in enumerate(blocks):
    for h in ins.get(j, []): out.append(h)
    posmap[j] = len(out); out.append(b)
back = conv2.back_matter(body, 1835, 2661, {'fh_head': [('center', 32, '6B1D14', 1)]})
# koreksi rujukan ayat dalam ta'liq (disetujui pengguna; diverifikasi terhadap teks mushaf dan fihris ayat kitab ini)
QFIX = {32: ('الآية : ١٠٣ آل', 'الآيات : ١٠٢–١٠٣ آل'), 33: ('الآية : ١٠٣ آل', 'الآيات : ١٠٢–١٠٣ آل'),
        51: ('الآية : ٥٩ الأعراف', 'الآية : ٥٨ الأعراف'), 79: ('الآية ٣٤ آل عمران', 'الآية ٣٤ الأنعام'),
        106: ('الآية : ٢١ محمد', 'الآية : ١١ محمد'), 16: ('٣٤–٣٦ عبس', '٣٤–٣٧ عبس'),
        76: ('الآية : ٧٣ الأنبياء', 'الآية : ٢٤ السجدة'), 77: ('الآية : ٧٣ الأنبياء', 'الآية : ٢٤ السجدة'), 78: ('الآية : ٧٣ الأنبياء', 'الآية : ٢٤ السجدة'),
        90: ('الآية : ٥٠ المدثر', 'الآيات : ٥٠–٥١ المدثر'), 109: ('الآيات : ٦ – العلق', 'الآيات : ٦–٧ العلق')}
def _n(x): return x.replace('\xa0', ' ')
for gid, (a, z) in QFIX.items():
    hit = 0
    for b in out:
        if b[0] == 'n' and f'id="fn{gid}"' in b[2]:
            m = re.search(r'<p id="fn%d">.*?</p>' % gid, b[2]); seg = m.group(0)
            if a not in _n(seg): raise SystemExit(f'QFIX {gid} tidak cocok: {seg}')
            new = _n(seg).replace(a, z, 1)
            b[2] = b[2].replace(seg, new); hit += 1
    assert hit == 1, gid
    notes[gid - 1] = _n(notes[gid - 1]).replace(a, z, 1)
log = []
for b in out:
    if b[0] in 'pv': b[2] = qref.fix(b[2], log)
# finalize sendiri: halaman = bagian tingkat 1
final = []; texts = ['']; sec = 1; started = False; toc = []
fulltitle = {}
for b in out + back:
    if b[0] == 'h':
        if started: sec += 1; texts.append('')
        aid = f's{sec}'
        full = b[3] if len(b) > 3 else html.unescape(re.sub('<[^>]+>', '', b[2]))
        b = b[:3] + [aid]
        toc.append([1, full, sec, aid])
    elif len(b) > 3 and b[0] in 'pv':
        for e in placed:
            if e[0] > 1 and e[3] == b[3]: toc.append([e[0], e[1], sec, b[3]])
    started = True
    final.append(b); texts[-1] += ' ' + html.unescape(re.sub('<[^>]+>', ' ', b[2]))
texts = [re.sub(r'\s+', ' ', x).strip() for x in texts]
conv2.save(final, toc, texts, notes, '/workspace/maktabah/textdocx/out/jawahir-anfas')
sups = sum(b[2].count('class="fn"') for b in final)
rep = {'id': 'jawahir-anfas', 'blocks': len(final), 'notes': len(notes), 'sups': sups, 'toc': len(toc), 'toc_l1': sum(1 for t in toc if t[0] == 1),
       'entries': len(ents), 'placed': len(placed), 'unmatched': unmatched, 'issues': issues, 'qref_fix': [l for l in log if l[0] == 'fix'], 'qref_unverified': [l for l in log if l[0] != 'fix']}
json.dump(rep, open('/workspace/maktabah/textdocx/out/jawahir-anfas.report.json', 'w'), ensure_ascii=False, indent=1)
print({k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()})
for x in issues[:10]: print(' ', x)
for u in unmatched: print(' UNM', u[0], u[1][:80])
for x in rep['qref_fix']: print(' fix', x[2:])
