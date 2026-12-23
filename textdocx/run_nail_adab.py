#!/usr/bin/env python3
"""DOCX -> tv/nav/text for نيل المقصود and آداب سلوك المريد. Wording is never changed."""
import sys, re, json, html, zipfile
from lxml import etree
import docx
from docx.oxml.ns import qn
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

AR = '٠١٢٣٤٥٦٧٨٩'
def iar(n): return ''.join(AR[int(c)] for c in str(n))
def ar2i(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆✦]+$')

def g(e, tag):
    x = e.find('.//' + qn(tag)); return x.get(qn('w:val')) if x is not None else None

def load_footnotes(path):
    z = zipfile.ZipFile(path)
    if 'word/footnotes.xml' not in z.namelist():
        return {}
    root = etree.fromstring(z.read('word/footnotes.xml'))
    out = {}
    for f in root.findall(qn('w:footnote')):
        if f.get(qn('w:type')): continue
        tid = f.get(qn('w:id'))
        texts = []
        for p in f.findall(qn('w:p')):
            t = conv2.ptxt(p).strip()
            if t: texts.append(t)
        raw = ' '.join(texts)
        raw = re.sub(r'^\s*\(([٠-٩]+|[0-9]+)\)\s*', '', raw).strip()
        out[tid] = raw
    return out

def para_with_fn(p, notes, note_map):
    """Build HTML for a paragraph, inserting raised footnote numbers at their runs."""
    parts = []
    for r in p.iter(qn('w:r')):
        fn = r.find(qn('w:footnoteReference'))
        if fn is not None:
            wid = fn.get(qn('w:id'))
            txt = note_map.get(wid, '')
            notes.append(txt); gid = len(notes)
            parts.append(f'<sup class="fn" data-n="{gid}">{iar(gid)}</sup>')
            continue
        t = conv2._run_text(r)
        if t:
            parts.append(t)
    raw = ''.join(parts)
    # split around already-inserted sup so we only escape/wrap the wording
    bits = re.split(r'(<sup class="fn"[^>]*>.*?</sup>)', raw)
    out = []
    for b in bits:
        if b.startswith('<sup '):
            out.append(b)
        else:
            out.append(conv2.inline(b))
    return ''.join(out).strip()

def notes_block(ids_gids, notes):
    htmls = [f'<p id="fn{g}"><b class="fnn">{iar(g)}</b> {conv2.inline(notes[g-1])}</p>' for g in ids_gids]
    return ['n', '', ''.join(htmls)]

def convert_nail(path):
    note_map = load_footnotes(path)
    d = docx.Document(path)
    notes = []
    blocks = []
    seen_h = False
    for c in d.element.body:
        tag = c.tag.split('}')[-1]
        if tag == 'tbl':
            rows = c.findall(qn('w:tr'))
            for r in rows:
                cells=[]; cell_fns=[]
                for tc in r.findall(qn('w:tc')):
                    fns=list(tc.iter(qn('w:footnoteReference')))
                    if fns:
                        # build from first paragraph of the cell
                        ps=tc.findall(qn('w:p'))
                        htm=' '.join(para_with_fn(pp, notes, note_map) if list(pp.iter(qn('w:footnoteReference'))) or conv2.ptxt(pp).strip() else '' for pp in ps).strip()
                        cells.append(htm); cell_fns.append(len(fns))
                    else:
                        t=conv2.ptxt(tc).strip()
                        if t: cells.append(conv2.inline(t)); cell_fns.append(0)
                if not cells: continue
                blocks.append(['v', '', ''.join(f'<span>{x}</span>' for x in cells)])
                nfn=sum(cell_fns)
                if nfn:
                    gids=list(range(len(notes)-nfn+1, len(notes)+1))
                    blocks.append(notes_block(gids, notes))
            continue
        if tag != 'p': continue
        t = conv2.ptxt(c).strip()
        if not t and not list(c.iter(qn('w:footnoteReference'))): continue
        jc, sz, col = g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color')
        fns = list(c.iter(qn('w:footnoteReference')))
        if col == '6B241C' and jc == 'center' and sz == '31':
            seen_h = True
            h = para_with_fn(c, notes, note_map) if fns else conv2.inline(t)
            blocks.append(['h', '1', h])
            if fns:
                gids = list(range(len(notes) - len(fns) + 1, len(notes) + 1))
                blocks.append(notes_block(gids, notes))
            continue
        if col == '6B241C' and jc == 'right' and sz == '25':
            seen_h = True
            h = para_with_fn(c, notes, note_map) if fns else conv2.inline(t)
            blocks.append(['h', '2', h])
            if fns:
                gids = list(range(len(notes) - len(fns) + 1, len(notes) + 1))
                blocks.append(notes_block(gids, notes))
            continue
        if DECOR.match(t):
            blocks.append(['p', 'sep', conv2.esc(t)]); continue
        htm = para_with_fn(c, notes, note_map) if fns else conv2.inline(t)
        if not seen_h or jc == 'center':
            cls = 'c'
        elif jc in ('left', 'start'):
            cls = 'l'
        else:
            cls = ''
        blocks.append(['p', cls, htm])
        if fns:
            gids = list(range(len(notes) - len(fns) + 1, len(notes) + 1))
            blocks.append(notes_block(gids, notes))
    return blocks, notes

def convert_adab(path):
    d = docx.Document(path)
    blocks = []; seen_h = False
    for c in d.element.body:
        tag = c.tag.split('}')[-1]
        if tag == 'tbl':
            rows = []
            for r in c.findall(qn('w:tr')):
                cells = [conv2.ptxt(tc).strip() for tc in r.findall(qn('w:tc'))]
                rows.append(cells)
            if not any(x for row in rows for x in row): continue
            # drop trailing empty columns only
            maxc = 0
            for row in rows:
                for j, x in enumerate(row, 1):
                    if x: maxc = max(maxc, j)
            rows = [row[:maxc] for row in rows]
            html_t = '<table>' + ''.join('<tr>' + ''.join(f'<td>{conv2.inline(x)}</td>' for x in row) + '</tr>' for row in rows) + '</table>'
            blocks.append(['t', '', html_t])
            continue
        if tag != 'p': continue
        t = conv2.ptxt(c).strip()
        if not t: continue
        jc, sz, col = g(c, 'w:jc'), g(c, 'w:sz'), g(c, 'w:color')
        if col == '6B241C' and jc == 'center' and sz == '30':
            seen_h = True
            t = re.sub(r'\s+', ' ', t)
            blocks.append(['h', '1', conv2.inline(t)]); continue
        if DECOR.match(t):
            blocks.append(['p', 'sep', conv2.esc(t)]); continue
        t = t.replace('\n', ' ')
        t = re.sub(r' {2,}', ' ', t).strip()
        cls = 'c' if (not seen_h or jc == 'center') else ''
        blocks.append(['p', cls, conv2.inline(t)])
    return blocks, []

def save(blocks, notes, outid):
    out, toc, texts = conv2.finalize(blocks, [])
    conv2.save(out, toc, texts, notes, '/workspace/maktabah/textdocx/out/' + outid)
    print(outid, 'blocks', len(out), 'toc', len(toc), 'secs', len(texts), 'notes', len(notes),
          'fn', sum(b[2].count('class="fn"') for b in out))

if __name__ == '__main__':
    I = '/workspace/maktabah/incoming-20261207/'
    b, n = convert_nail(I + 'nail-maqshud.docx'); save(b, n, 'nail-maqshud')
    b, n = convert_adab(I + 'adab-suluk.docx'); save(b, n, 'adab-suluk-murid-id')
    # TOC labels for «فصل» come from the PDF outline (body wording is unchanged)
    import pymupdf, json
    pref='/workspace/maktabah/textdocx/out/adab-suluk-murid-id'
    tv=json.load(open(pref+'.tv.json')); nav=json.load(open(pref+'.nav.json'))
    bm=[t[1] for t in pymupdf.open(I+'adab-suluk.pdf').get_toc()]
    for i,ent in enumerate(tv['toc']):
        if ent[1]=='فَصْلٌ':
            ent[1]=bm[i]; nav['toc'][i][1]=bm[i]
    json.dump(tv,open(pref+'.tv.json','w'),ensure_ascii=False,separators=(',',':'))
    json.dump(nav,open(pref+'.nav.json','w'),ensure_ascii=False,separators=(',',':'))
