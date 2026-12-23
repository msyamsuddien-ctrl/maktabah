#!/usr/bin/env python3
r"""pair_translation.py — pairs an Arabic book's text view (tv.json) with a translation (DOCX or TXT), paragraph by paragraph.
No wording is changed: Arabic stays exactly as in the tv.json blocks, translation lines are copied as they are.

  python3 pair_translation.py --tv ar.tv.json --tr translation.docx --out book.tv.json --report report.json
        [--skip-tr REGEX]   translation lines to ignore (headings); default ^(Bagian \d+:|Terjemahan )
        [--ratio R]         expected translation/Arabic length ratio (default: estimated from the data)

How units are matched
 1. NUMBERED mode: if the translation lines start with [١] / [1] / [١٢] ..., line [N] is paired with the Nth Arabic paragraph
    (Arabic paragraphs = tv blocks of type p/v that contain Arabic letters; if an Arabic block itself starts with [N], that N is used).
    A line equal to "-" means "not translated" (the Arabic paragraph stays unpaired but numbering stays aligned).
 2. SEQUENTIAL mode (no numbers): both sides are read in order and aligned by dynamic programming, allowing
    1:1, 1:2 (e.g. a bait translated as two lines), 2:1, 3:1 ... and unpaired items. Cost = size mismatch (length ratio)
    + years/numbers that appear on both sides + names that match after a rough Arabic->Latin consonant skeleton
    (e.g. عبد الله = Abdullah) + a gap penalty. 'v' blocks (bait) are always paired 1:2. Everything not 1:1 is listed in the report.
Output: the tv.json gets a key "tr": {"units":[{"a":[block indices],"t":[translation lines],"k":"1:1","n":unit number}], "n": count}
"""
import json, re, sys, math, argparse
AR_DIG = '٠١٢٣٤٥٦٧٨٩'
HAR = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
ARL = re.compile('[\u0621-\u064a\u0671-\u06d3]')
def strip(h): return re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', h)).strip()
def alen(h): return len(HAR.sub('', strip(h)))
def nums(s):
    s = ''.join(str(AR_DIG.index(c)) if c in AR_DIG else c for c in s)
    return set(re.findall(r'\d{2,}', s))
def to_int(s): return int(''.join(str(AR_DIG.index(c)) if c in AR_DIG else c for c in s))
MARK = re.compile(r'^\s*\[([٠-٩0-9]+)\]\s*')

AMAP = dict(zip('بتثجحخدذرزسشصضطظغفقكلمنهوي', 'btsjhkddrzssstdzgfkklmnhwy'))
def skel_ar(w):
    w = HAR.sub('', w)
    if len(w) > 4: w = re.sub('^(وال|فال|بال|كال|لل|ال)', '', w)
    return re.sub(r'(.)\1+', r'\1', ''.join(AMAP.get(c, '') for c in w))
def skel_lat(w):
    w = w.lower().replace("'", '').replace('’', '')
    for a, b in (('kh', 'k'), ('sy', 's'), ('sh', 's'), ('dh', 'd'), ('dz', 'd'), ('th', 't'), ('ts', 's'), ('gh', 'g'), ('zh', 'z'), ('ng', 'n')):
        w = w.replace(a, b)
    w = w.replace('q', 'k').replace('p', 'f').replace('v', 'f').replace('c', 'j').replace('x', 'ks')
    w = re.sub('[aeiou]', '', w); w = re.sub('[^a-z]', '', w)
    return re.sub(r'(.)\1+', r'\1', w)
def words_ar(h): return [x for x in (skel_ar(w) for w in re.findall('[\u0621-\u064a\u0671-\u06d3\u064b-\u0652\u0670]+', strip(h))) if len(x) >= 3]
def words_lat(l): return [x for x in (skel_lat(w) for w in re.findall(r"[A-Za-z’']+", l)) if len(x) >= 3]
def close(a, b):
    if a == b: return True
    if len(a) < 4 or len(b) < 4 or abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(1 for x, y in zip(a, b) if x != y) <= 1
    if len(a) > len(b): a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))
def lex_matches(WA, WT):
    return sum(1 for x in set(WA) if any(close(x, y) for y in set(WT)))

def load_tr(path, skip):
    lines = []
    if path.endswith('.docx'):
        import docx
        d = docx.Document(path)
        for i, p in enumerate(d.paragraphs):
            for l in p.text.split('\n'):
                l = l.strip()
                if l: lines.append((i, l))
    else:
        for i, l in enumerate(open(path, encoding='utf8').read().splitlines()):
            if l.strip(): lines.append((i, l.strip()))
    out = []
    for i, l in lines:
        if skip and re.search(skip, l): continue
        if len(ARL.findall(l)) > len(l) * 0.4: continue      # an Arabic line inside the translation file: not a translation
        out.append((i, l))
    return out

def arabic_units(blocks):
    return [i for i, b in enumerate(blocks) if b[0] in ('p', 'v') and b[1] != 'sep' and ARL.search(strip(b[2]))]

def align(A, T, ratio):
    n, m = len(A), len(T); INF = 1e18
    M = [[lex_matches(A[i][2], T[j][2]) if A[i][2] and T[j][2] else 0 for j in range(m)] for i in range(n)]
    def cost(a0, a1, t0, t1):
        if any(A[x][3] == 'v' for x in range(a0, a1)) and (a1 - a0, t1 - t0) != (1, 2): return INF
        la = sum(x[0] for x in A[a0:a1]); lt = sum(x[0] for x in T[t0:t1])
        if la == 0 or lt == 0: return INF
        c = (math.log((lt / la) / ratio)) ** 2 * 3
        na = set().union(*[x[1] for x in A[a0:a1]]); nt = set().union(*[x[1] for x in T[t0:t1]])
        if na or nt: c += 1.5 * len(na ^ nt) / max(1, len(na | nt))
        wa = sum(len(set(A[x][2])) for x in range(a0, a1)); wt = sum(len(set(T[x][2])) for x in range(t0, t1))
        mt = sum(M[x][y] for x in range(a0, a1) for y in range(t0, t1))
        if min(wa, wt) >= 1: c -= 3.0 * min(1.0, mt / max(2, min(wa, wt)))
        k = (a1 - a0) + (t1 - t0) - 2
        return c + (0.0 if k <= 0 else 0.5 + 0.3 * k)
    D = [[INF] * (m + 1) for _ in range(n + 1)]; B = [[None] * (m + 1) for _ in range(n + 1)]; D[0][0] = 0
    SK = 2.2
    for i in range(n + 1):
        for j in range(m + 1):
            if D[i][j] >= INF: continue
            if i < n and D[i][j] + SK < D[i + 1][j]: D[i + 1][j] = D[i][j] + SK; B[i + 1][j] = (i, j)
            if j < m and D[i][j] + SK < D[i][j + 1]: D[i][j + 1] = D[i][j] + SK; B[i][j + 1] = (i, j)
            for a in range(1, 4):
                for t in range(1, 4):
                    if i + a <= n and j + t <= m:
                        c = D[i][j] + cost(i, i + a, j, j + t)
                        if c < D[i + a][j + t]: D[i + a][j + t] = c; B[i + a][j + t] = (i, j)
    path = []; i, j = n, m
    while (i, j) != (0, 0):
        pi, pj = B[i][j]; path.append((pi, i, pj, j)); i, j = pi, pj
    return path[::-1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tv', required=True); ap.add_argument('--tr', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--report'); ap.add_argument('--skip-tr', default=r'^(Bagian \d+:|Terjemahan )'); ap.add_argument('--ratio', type=float)
    a = ap.parse_args()
    d = json.load(open(a.tv)); blocks = d['blocks']
    au = arabic_units(blocks); tr = load_tr(a.tr, a.skip_tr)
    rep = {'arabic_paragraphs': len(au), 'translation_lines': len(tr)}
    units = []
    numbered = sum(1 for _, l in tr if MARK.match(l)) >= max(3, len(tr) * 0.8)
    if numbered:
        rep['mode'] = 'numbered'
        byn = {}
        for i, l in tr:
            m = MARK.match(l)
            if not m: rep.setdefault('lines_without_number', []).append(l[:60]); continue
            byn.setdefault(to_int(m.group(1)), []).append(MARK.sub('', l).strip())
        used = set()
        for k, bi in enumerate(au, 1):
            m = MARK.match(strip(blocks[bi][2])); n = to_int(m.group(1)) if m else k
            t = [x for x in byn.get(n, []) if x != '-']
            if t: units.append({'a': [bi], 't': t, 'k': '1:%d' % len(t), 'n': n}); used.add(n)
            else: rep.setdefault('arabic_without_translation', []).append({'block': bi, 'n': n, 'text': strip(blocks[bi][2])[:50]})
        for n in byn:
            if n not in used and byn[n] != ['-']: rep.setdefault('translation_without_arabic', []).append({'n': n, 'text': byn[n][0][:60]})
    else:
        rep['mode'] = 'sequential'
        A = [(alen(blocks[i][2]), nums(strip(blocks[i][2])), words_ar(blocks[i][2]), blocks[i][0]) for i in au]
        T = [(len(l), nums(l), words_lat(l)) for _, l in tr]
        ratio = a.ratio or (sum(x[0] for x in T) / max(1, sum(x[0] for x in A)))
        rep['ratio'] = round(ratio, 3)
        for (i0, i1, j0, j1) in align(A, T, ratio):
            if i1 > i0 and j1 > j0:
                units.append({'a': [au[x] for x in range(i0, i1)], 't': [tr[x][1] for x in range(j0, j1)], 'k': '%d:%d' % (i1 - i0, j1 - j0)})
            elif i1 > i0:
                for x in range(i0, i1): rep.setdefault('arabic_without_translation', []).append({'block': au[x], 'text': strip(blocks[au[x]][2])[:50]})
            else:
                for x in range(j0, j1): rep.setdefault('translation_without_arabic', []).append({'line': tr[x][1][:70]})
        for k, u in enumerate(units, 1): u['n'] = k
    kinds = {}
    for u in units: kinds[u['k']] = kinds.get(u['k'], 0) + 1
    rep['units'] = len(units); rep['kinds'] = kinds
    rep['non_1to1'] = [{'unit': u['n'], 'k': u['k'], 'ar': [strip(blocks[b][2])[:35] for b in u['a']], 'tr': [t[:50] for t in u['t']]} for u in units if u['k'] != '1:1']
    d['tr'] = {'units': units, 'n': len(units)}
    json.dump(d, open(a.out, 'w'), ensure_ascii=False, separators=(',', ':'))
    if a.report: json.dump(rep, open(a.report, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ('non_1to1', 'arabic_without_translation', 'translation_without_arabic')}, ensure_ascii=False))
    for k in ('arabic_without_translation', 'translation_without_arabic'): print(k, len(rep.get(k, [])))
main()
