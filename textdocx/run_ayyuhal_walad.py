#!/usr/bin/env python3
"""DOCX (B6, مشكول بالكامل) -> tv/nav/text for أيها الولد (الغزالي). Wording is never changed."""
import sys, re, json, html, collections
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

SRC = '/workspace/maktabah/incoming-20261214/ayyuhal-walad.docx'
OUT = '/workspace/maktabah/textdocx/out/ayyuhal-walad'
conv2.DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆✦]*$')   # ✦ is only an ornament

cfg = {'cover_end': 1, 'note_sz': {20}, 'skip_re': 'الْحَوَاشِي وَالتَّعْلِيقَاتُ',
       'h': [('center', 36, '3A1D0C', 1), ('center', 32, '4A220D', 1), ('center', 31, '3A1D0C', 2)],
       'cls': [('center', None, None, 'c')]}

if __name__ == '__main__':
    blocks, notes, issues, body = conv2.convert(SRC, cfg)
    # the cover table has a nested frame (title + publisher) that convert() does not enter: rebuild the 4 cover blocks from all its paragraphs
    from docx.oxml.ns import qn
    cover = []
    for p in body[0].iter(qn('w:p')):
        t = conv2.ptxt(p).strip()
        if not t: continue
        if conv2.DECOR.match(t):
            if '❁' in t: cover.append(['p', 'sep', '❁ ❁ ❁'])
            continue
        cover.append(['p', 'c', conv2.inline(t)])
    assert blocks[0][1] == 'sep' and blocks[3][1] == 'c' and blocks[4][0] == 'h'
    blocks[:4] = cover
    out, toc, texts = conv2.finalize(blocks, [])
    # finalize() drops repeated sub-headings from the TOC; rebuild so all headings (23 x «أَيُّهَا الْوَلَدُ») are listed
    toc = []; sec = 1; started = False
    for b in out:
        if b[0] != 'h': continue
        lv = int(b[1])
        if lv == 1 and started: sec += 1
        started = True
        title = re.sub(r'\s+', ' ', html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2]))).strip()
        title = re.sub('<[^>]+>', '', title).strip('❧☙◆❖ ')
        toc.append([min(lv, 3), title, sec, b[3]])
    conv2.save(out, toc, texts, notes, OUT)
    print(collections.Counter((b[0], b[1]) for b in out), 'toc', len(toc), collections.Counter(t[0] for t in toc), 'secs', len(texts), 'notes', len(notes), 'sups', sum(b[2].count('class="fn"') for b in out))
    for x in issues: print('ISSUE', x)
    for b in out[:8]: print(b[:2], b[2][:100])
