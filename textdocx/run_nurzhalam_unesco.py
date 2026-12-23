#!/usr/bin/env python3
"""DOCX (UNESCO 15x23) -> tv/nav/text for نور الظلام. Wording is never changed."""
import sys, re, json
from docx.oxml.ns import qn
import docx
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆✦]+$')

def ptxt_lines(p):
    """paragraph text; returns list of visual lines split at manual line breaks"""
    lines = ['']; 
    for e in p.iter(qn('w:t'), qn('w:br'), qn('w:tab'), qn('w:cr')):
        if e.tag == qn('w:t'): lines[-1] += e.text or ''
        elif e.tag == qn('w:br') and e.get(qn('w:type')) != 'page': lines.append('')
        elif e.tag == qn('w:tab'): lines[-1] += ' '
    return [re.sub(r' {2,}', ' ', x).strip() for x in lines if x.strip()]

def pinfo(p):
    r = p.find(qn('w:r')); col = sz = None
    if r is not None:
        c = r.find('.//' + qn('w:color')); col = c.get(qn('w:val')) if c is not None else None
        s = r.find('.//' + qn('w:sz')); sz = s.get(qn('w:val')) if s is not None else None
    jc = p.find('.//' + qn('w:jc'))
    return (jc.get(qn('w:val')) if jc is not None else '-'), sz, col

def cell_lines(tc):
    out = []
    for p in tc.findall(qn('w:p')): out += ptxt_lines(p)
    return out

def convert(path):
    d = docx.Document(path)
    blocks = []; fihris = []
    for c in d.element.body:
        tag = c.tag.split('}')[-1]
        if tag == 'tbl':
            rows = c.findall(qn('w:tr'))
            ncol = len(rows[0].findall(qn('w:tc')))
            if ncol == 1:
                for p in c.iter(qn('w:p')):
                    for ln in ptxt_lines(p):
                        blocks.append(['p', 'sep' if DECOR.match(ln) else 'c', conv2.inline(ln)])
                continue
            if ncol == 3:
                for r in rows:
                    cells = [cell_lines(tc) for tc in r.findall(qn('w:tc'))]
                    a = ' '.join(cells[0]); m = ' '.join(cells[1]); b = ' '.join(cells[2])
                    mid = f'<span class="q">{conv2.esc(m)}</span>' if m else ''
                    blocks.append(['v', '', f'<span>{conv2.inline(a)}</span><span>{mid}</span><span>{conv2.inline(b)}</span>'])
                continue
            if ncol == 2 and len(rows) == 31:
                for r in rows:
                    cs = [' '.join(cell_lines(tc)) for tc in r.findall(qn('w:tc'))]
                    fihris.append(cs)
                html_t = '<table>' + ''.join('<tr>' + ''.join(f'<td>{conv2.inline(x)}</td>' for x in cs) + '</tr>' for cs in fihris) + '</table>'
                blocks.append(['t', '', html_t])
                continue
            raise Exception(f'unknown table {len(rows)}x{ncol}')
        if tag != 'p': continue
        lines = ptxt_lines(c)
        if not lines: continue
        jc, sz, col = pinfo(c)
        t = ' '.join(lines)
        if col == '1B365D' and jc == 'center' and t not in ('بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ',) and not t.startswith(('تَمَّتِ', 'وَالْحَمْدُ', 'وَبِاللَّهِ')):
            blocks.append(['h', '1', conv2.inline(t)]); continue
        if col == '1B365D' and jc == 'right' and t.startswith('❖'):
            blocks.append(['p', 'sh', conv2.inline(t)]); continue
        if DECOR.match(t):
            blocks.append(['p', 'sep', conv2.esc(t)]); continue
        cls = 'c' if jc == 'center' else ''
        blocks.append(['p', cls, conv2.inline(t)])
    return blocks, fihris

if __name__ == '__main__':
    blocks, fihris = convert('/workspace/maktabah/incoming-20261209/nur-zhalam-unesco.docx')
    # structure only (wording unchanged): inner title pages «نُورُ الظَّلَامِ» / «تَحْصِيلُ نَيْلِ الْمَرَامِ» become level-1 headings,
    # «❖ خَاتِمَةُ كِتَابِ …» becomes a level-2 heading (as in the previous edition's text TOC), colophon is a plain centred paragraph.
    for i, b in enumerate(blocks):
        if b[0] == 'p' and b[1] == 'c' and b[2] in ('نُورُ الظَّلَامِ', 'تَحْصِيلُ نَيْلِ الْمَرَامِ') and i > 0 and blocks[i-1][2] in ('الْكِتَابُ الْأَوَّلُ', 'الْكِتَابُ الثَّانِي'):
            b[0] = 'h'; b[1] = '1'
        if b[0] == 'p' and b[1] == 'sh' and b[2].startswith('❖ خَاتِمَةُ كِتَابِ'):
            b[0] = 'h'; b[1] = '2'
        if b[0] == 'h' and b[2].startswith('تَمَّ بِحَمْدِ اللَّهِ تَعَالَى وَحُسْنِ تَوْفِيقِهِ'):
            b[0] = 'p'; b[1] = 'c'
    out, toc, texts = conv2.finalize(blocks, [])
    conv2.save(out, toc, texts, [], '/workspace/maktabah/textdocx/out/nur-zhalam-unesco')
    json.dump(fihris, open('/workspace/maktabah/incoming-20261209/nur-fihris-docx.json', 'w'), ensure_ascii=False, indent=0)
    import collections
    print(collections.Counter((b[0], b[1]) for b in out), 'toc', len(toc), 'fihris', len(fihris))
    for e in toc: print(e)
