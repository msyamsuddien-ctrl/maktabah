#!/usr/bin/env python3
"""DOCX (UNESCO) -> tv/nav/text for تشنيف المسامع بجمع الجوامع (الزركشي). Wording is never changed."""
import sys, re, json, html, collections
import docx
from docx.oxml.ns import qn
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

SRC = '/workspace/maktabah/incoming-20261215/tashnif-masami.docx'
OUT = '/workspace/maktabah/textdocx/out/tashnif-masami'

def pinfo(p):
    jc = p.find('.//' + qn('w:jc')); jc = jc.get(qn('w:val')) if jc is not None else '-'
    r = p.find(qn('w:r')); col = sz = None
    if r is not None:
        c = r.find('.//' + qn('w:color')); col = c.get(qn('w:val')) if c is not None else None
        s = r.find('.//' + qn('w:sz')); sz = s.get(qn('w:val')) if s is not None else None
    return jc, sz, col

def html_runs(p):
    """matn runs (7A1F16, the quoted text of جمع الجوامع) -> span.m ; ﴿..﴾ -> span.q. Wording unchanged."""
    parts = []
    for r in p.findall(qn('w:r')):
        t = conv2._run_text(r)
        if not t: continue
        c = r.find('.//' + qn('w:color')); col = c.get(qn('w:val')) if c is not None else None
        cls = 'm' if col == '7A1F16' else None
        if parts and parts[-1][0] == cls: parts[-1][1] += t
        else: parts.append([cls, t])
    if parts: parts[0][1] = parts[0][1].lstrip(); parts[-1][1] = parts[-1][1].rstrip()
    out = []
    for cls, t in parts:
        t = re.sub(r' {2,}', ' ', t)
        frag = conv2.inline(t)
        out.append(f'<span class="m">{frag}</span>' if cls and t.strip() else frag)
    return ''.join(out)

def convert():
    d = docx.Document(SRC)
    body = [c for c in d.element.body if c.tag in (qn('w:p'), qn('w:tbl'))]
    blocks = []
    for p in body[0].iter(qn('w:p')):   # cover table
        t = conv2.ptxt(p).strip()
        if not t: continue
        if conv2.DECOR.match(t):
            if '❁' in t: blocks.append(['p', 'sep', '❁ ❁ ❁'])
            continue
        blocks.append(['p', 'c', conv2.inline(t)])
    ncover = len(blocks)
    for p in body[1:]:
        if p.tag != qn('w:p'): continue
        t = conv2.ptxt(p).strip()
        if not t: continue
        jc, sz, col = pinfo(p)
        if jc == 'center' and sz == '40': blocks.append(['h', '1', conv2.inline(t)]); continue
        if jc == 'center' and sz == '30': blocks.append(['h', '2', conv2.inline(t)]); continue
        blocks.append(['p', '', html_runs(p)])
    return blocks, ncover

if __name__ == '__main__':
    blocks, ncover = convert()
    out, toc0, texts = conv2.finalize(blocks, [])
    toc = []; sec = 1; started = False
    for b in out:
        if b[0] != 'h': continue
        lv = int(b[1])
        if lv == 1 and started: sec += 1
        started = True
        title = re.sub(r'\s+', ' ', html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2]))).strip()
        title = re.sub('<[^>]+>', '', title).strip('❧☙◆❖ ')
        toc.append([min(lv, 3), title, sec, b[3]])
    conv2.save(out, toc, texts, [], OUT)
    print(collections.Counter((b[0], b[1]) for b in out), 'cover', ncover, 'toc', len(toc), collections.Counter(t[0] for t in toc), 'secs', len(texts), [len(x) for x in texts])
    for t in toc: print(t)
    for b in out[:8]: print(b[:2], b[2][:100])
