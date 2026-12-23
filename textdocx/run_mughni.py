#!/usr/bin/env python3
"""Mughni al-Muhtaj (UNESCO, 6 jilid + fihris tafshili).
DOCX -> tv/nav/text per jilid (split at the verified fihris headings), PDF copies without the cover bookmark,
and pdfToc per jilid from the verified bookmarks (PDF page numbers). Wording is never changed."""
import sys, re, json, html, collections, os, shutil
import docx, pymupdf
from docx.oxml.ns import qn
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

INC = '/workspace/maktabah/incoming-20261215/mughni'
SRC = f'{INC}/Mughni.docx'
OUTD = '/workspace/maktabah/textdocx/out'
VOLS = [(1, 1, 725), (2, 726, 1450), (3, 1451, 2175), (4, 2176, 2900), (5, 2901, 3625), (6, 3626, 4328)]
AR = '٠١٢٣٤٥٦٧٨٩'
def a2i(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))

def pstyle(p):
    x = p.xml
    sz = tuple(sorted(set(re.findall(r'<w:sz w:val="(\d+)"', x)))); col = tuple(sorted(set(re.findall(r'<w:color w:val="([^"]+)"', x))))
    jc = re.search(r'<w:jc w:val="([^"]+)"', x)
    return (jc.group(1) if jc else '-', sz, col)

KITAB = ('center', ('38',), ('0F2138',))
SUB = ('center', ('29',), ('0F2138',))

def load():
    d = docx.Document(SRC)
    body = list(d.element.body)
    fh = next(i for i, b in enumerate(body) if b.tag == qn('w:p') and conv2.ptxt(b).strip().startswith('فِهْرِسُ مَوْضُوعَاتِ'))
    F = []
    for b in body[fh + 1:]:
        if b.tag != qn('w:p'): continue
        t = conv2.ptxt(b).strip()
        m = re.match(r'\s*(?:•\s*)?(.+?)\s+—\s+\(([٠-٩]+)\)\s*$', t)
        if m: F.append([m.group(1).strip(), a2i(m.group(2))])
    heads = [i for i, b in enumerate(body[:fh]) if b.tag == qn('w:p') and pstyle(b) in (KITAB, SUB)]
    assert len(heads) == len(F) == 347, (len(heads), len(F))
    norm = lambda s: re.sub(r'[\u064B-\u0652\u0670\s\u0640❖]', '', s).replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
    for i, (t, p) in zip(heads, F):
        assert norm(conv2.ptxt(body[i])) == norm(t), (conv2.ptxt(body[i]), t)
    return d, body, fh, F, heads

def cover_blocks(body):
    out = []
    for p in body[0].iter(qn('w:p')):
        t = conv2.ptxt(p).strip()
        if not t: continue
        if conv2.DECOR.match(t):
            if '❁' in t: out.append(['p', 'sep', '❁ ❁ ❁'])
            continue
        out.append(['p', 'c', conv2.inline(t)])
    return out

def para_block(b):
    t = conv2.ptxt(b).strip()
    if not t: return None
    s = pstyle(b)
    if s == KITAB: return ['h', '1', conv2.inline(t)]
    if s == SUB: return ['h', '2', conv2.inline(re.sub(r'^❖\s*|\s*❖$', '', t))]
    if conv2.DECOR.match(t): return ['p', 'sep', t]
    if re.fullmatch(r'\[[^\]]{1,80}\]', t): return ['p', 'sh', conv2.inline(t)]
    return ['p', '', conv2.inline(t)]

def F_index_of(start_idx, heads): return heads.index(start_idx)

def toc_of(out):
    toc = []; sec = 1; started = False
    for b in out:
        if b[0] != 'h': continue
        lv = int(b[1])
        if lv == 1 and started: sec += 1
        started = True
        title = re.sub(r'\s+', ' ', html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2]))).strip()
        title = re.sub('<[^>]+>', '', title).strip('❧☙◆❖ ')
        toc.append([min(lv, 3), title, sec, b[3]])
    return toc

def main():
    d, body, fh, F, heads = load()
    cover = cover_blocks(body)
    report = {}
    # start body index per volume: heading whose page is the last <= volume start (the section continuing onto the first page)
    starts = []
    for v, a, z in VOLS:
        k = max(j for j, (t, p) in enumerate(F) if p <= a) if a > 1 else None
        starts.append(2 if k is None else heads[k])
    for n, (v, a, z) in enumerate(VOLS):
        s = starts[n]
        # end: include the whole section that continues into the next jilid (small overlap), so no text of this jilid is lost
        e = (heads[F_index_of(starts[n + 1], heads)] + 0) if n + 1 < len(VOLS) else fh
        if n + 1 < len(VOLS):
            k2 = F_index_of(starts[n + 1], heads)
            e = heads[k2 + 1] if k2 + 1 < len(heads) else fh
        blocks = list(cover)
        for b in body[s:e]:
            if b.tag != qn('w:p'): continue
            pb = para_block(b)
            if pb: blocks.append(pb)
        out, toc0, texts = conv2.finalize(blocks, [])
        toc = toc_of(out)
        bid = f'mughni-muhtaj-j{v}'
        conv2.save(out, toc, texts, [], f'{OUTD}/{bid}')
        # PDF: drop the cover bookmark so build.py uses the verified pdfToc
        pdf = pymupdf.open(f'{INC}/J{v}.pdf')
        bm = [x for x in pdf.get_toc() if 'Cover' not in x[1]]
        pdf.set_toc([]); pdf.save(f'{INC}/{bid}-nobm.pdf', garbage=1, deflate=True)
        # verify bookmark printed pages against fihris
        fmap = collections.defaultdict(list)
        for t, p in F: fmap[t].append(p)
        bad = [(t, pg, pg - 1 + a - 1) for lv, t, pg in bm if (pg - 1 + a - 1) not in fmap.get(t.strip(), [])]
        report[bid] = {'blocks': len(out), 'textToc': len(toc), 'pdfToc': len(bm), 'pdfPages': pdf.page_count,
                       'bodyFrom': s, 'bodyTo': e, 'firstHeading': conv2.ptxt(body[s]).strip() if s in heads else '(cover/start)', 'bmMismatch': bad}
        json.dump(bm_to_pdfToc(bm), open(f'{INC}/{bid}.pdftoc.json', 'w'), ensure_ascii=False)
    # fihris part: DOCX fihris text (titles + printed pages, as in the source) + fihris PDF
    fb = [['h', '1', conv2.inline(conv2.ptxt(body[fh]).strip())]]
    for b in body[fh + 1:]:
        if b.tag != qn('w:p'): continue
        t = conv2.ptxt(b)
        if not t.strip(): continue
        cls = 'fxh' if pstyle(b)[2] == ('0F2138',) else 'fx'
        fb.append(['p', cls, conv2.inline(t.strip())])
    out, toc0, texts = conv2.finalize(fb, [])
    conv2.save(out, toc_of(out), texts, [], f'{OUTD}/mughni-muhtaj-fihris')
    report['mughni-muhtaj-fihris'] = {'blocks': len(out), 'entries': sum(1 for b in fb if b[0] == 'p')}
    print(json.dumps(report, ensure_ascii=False, indent=1))

def bm_to_pdfToc(bm):
    return [[min(lv, 3), t.strip(), pg] for lv, t, pg in bm]

if __name__ == '__main__':
    main()
