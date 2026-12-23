import json, re, html, sys
sys.path.insert(0,'.')
import qref
from conv2 import ar2i, iar
Q = qref.Q
# indeks: teks ternormalisasi per ayat
AY = [(su['number'], a['numberInSurah'], qref.nn(a['text'])) for su in Q for a in su['ayahs']]
def locate(q):
    """cari ayat-ayat yang memuat potongan kutipan (setiap bagian dipisah *)"""
    parts = [qref.nn(p) for p in re.split(r'\*|…|\.\.\.', q) if len(qref.nn(p)) >= 8]
    res = []
    for p in parts:
        hits = [(s, n) for s, n, t in AY if p in t]
        if not hits and len(p) > 30:  # kutipan melintasi batas ayat: coba awal/akhir
            hits = [(s, n) for s, n, t in AY if p[:25] in t]
        res.append(hits)
    return res
d = json.load(open('out/jawahir-anfas.tv.json')); B = d['blocks']
NAME = {su['number']: su['name'] for su in Q}
rows = []
for k, b in enumerate(B):
    if b[0] != 'n': continue
    host = B[k-1]
    for m in re.finditer(r'<p id="fn(\d+)"><b class="fnn">([^<]*)</b> (.*?)</p>', b[2]):
        gid, num, t = m.groups(); t = html.unescape(re.sub('<[^>]+>', '', t))
        mm = re.match(r'الآي(?:ة|ات)\s*:?\s*([٠-٩]+)(?:\s*[–-]\s*([٠-٩]*))?\s+(.+?)\s*\(', t)
        if not mm: continue
        hh = host[2]; i = hh.find(f'data-n="{gid}"'); pre = html.unescape(re.sub('<[^>]+>', '', hh[:i]))
        qs = re.findall(r'﴿([^﴾]*)﴾', pre)
        q = qs[-1] if qs else ''
        su = qref.surah(mm.group(3)); a = ar2i(mm.group(1)); bb = ar2i(mm.group(2)) if mm.group(2) else a
        loc = locate(q) if q else []
        flat = sorted({h for hs in loc for h in hs})
        cited = set((su['number'], n) for n in range(a, bb + 1)) if su else set()
        ok = bool(flat) and all(any(h in cited for h in hs) for hs in loc if hs)
        rows.append({'gid': int(gid), 'num': num, 'note': t, 'quote': q[:90], 'cited': (mm.group(3), mm.group(1), mm.group(2)), 'found': [(NAME[s], n) for s, n in flat][:6], 'ok': ok, 'unfound': [i for i, hs in enumerate(loc) if not hs]})
print(len(rows), 'ok', sum(r['ok'] for r in rows))
for r in rows:
    if not r['ok']: print(json.dumps(r, ensure_ascii=False))
