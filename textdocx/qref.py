"""Periksa rujukan ayat [السورة: n] setelah kutipan ﴿…﴾ terhadap teks mushaf; perbaiki HANYA jika
angka terbalik (urutan digit) cocok dengan ayat yang dikutip dan bentuk asli tidak cocok."""
import json, re
from conv2 import norm, iar, ar2i, AR
Q = json.load(open('/workspace/safinah/work/quran_simple.json'))['data']['surahs']
def nn(s):
    s = norm(s).replace('ٰ', '').replace('ـ', '')
    return re.sub(r'\s+', '', s)
NAMES = {}
for su in Q:
    nm = nn(su['name'].replace('سُورَةُ', '').replace('سورة', ''))
    NAMES[nm] = su
def surah(name):
    k = nn(name)
    if k in NAMES: return NAMES[k]
    for a, su in NAMES.items():
        if a.replace('ال', '', 1) == k.replace('ال', '', 1): return su
    return None
def ayat(su, a, b):
    if a < 1 or b > len(su['ayahs']) or a > b: return None
    return nn(' '.join(x['text'] for x in su['ayahs'][a - 1:b]))
def fits(quote, su, a, b):
    t = ayat(su, a, b)
    if not t: return False
    q = nn(quote)
    if not q: return False
    # ambil potongan 12 huruf dari awal/tengah kutipan
    probes = [q[:12], q[len(q)//2:len(q)//2+12], q[-12:]]
    return sum(p in t for p in probes if len(p) >= 6) >= 2 or q in t
REF = re.compile(r'﴿([^﴾]*)﴾\s*(?:</span>)?\s*([\[(])\s*([^\]:)]+?)\s*:\s*([٠-٩]+)(?:\s*[-–]\s*([٠-٩]+))?\s*([\])])')
def fix(html_text, log, where=''):
    def rep(m):
        quote, op, nm, x, y, cl = m.groups()
        su = surah(nm)
        if not su: log.append(('?', where, nm, x, y, 'surah tak dikenal')); return m.group(0)
        a = ar2i(x); b = ar2i(y) if y else a
        if fits(quote, su, min(a, b), max(a, b)) and a <= b: return m.group(0)
        # bentuk terbalik: seluruh string "x-y" dibalik
        whole = (x + ('-' + y if y else ''))[::-1]
        parts = whole.split('-')
        ra = ar2i(parts[0]); rb = ar2i(parts[1]) if len(parts) > 1 else ra
        if (ra, rb) != (a, b) and ra <= rb and fits(quote, su, ra, rb):
            new = m.group(0)
            old = x + (m.group(0)[m.group(0).index(x) + len(x):m.group(0).rindex(y) + len(y)] if y else '')
            newref = iar(ra) + ('-' + iar(rb) if y else '')
            seg = m.group(0)
            # ganti bagian angka saja
            i0 = seg.rfind(x) if not y else seg.rfind(x, 0, seg.rfind(y))
            i1 = (seg.rfind(y) + len(y)) if y else i0 + len(x)
            new = seg[:i0] + newref + seg[i1:]
            log.append(('fix', where, nm.strip(), x + ('-' + y if y else ''), newref))
            return new
        if not fits(quote, su, min(a, b), max(a, b)):
            log.append(('unverified', where, nm.strip(), x + ('-' + y if y else ''), norm(quote)[:40]))
        return m.group(0)
    return REF.sub(rep, html_text)
