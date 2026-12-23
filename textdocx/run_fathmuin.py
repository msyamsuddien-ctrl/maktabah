"""Fathul Mu'in (Arab / dwi bahasa) DOCX -> tv/nav/text. Teks tidak diubah."""
import sys, re, json, docx
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2
from docx.oxml.ns import qn
AR = re.compile('[\u0600-\u06ff]'); LAT = re.compile('[A-Za-z]')
DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆✦]*$')
def run(src, outid):
    d = docx.Document(src); cfg = {'matn_col': ['8B1A1E']}
    blocks = []; seen_h = False; last_h = False
    for p in d.element.body:
        if p.tag != qn('w:p'): continue
        t = conv2.ptxt(p).strip()
        if not t: continue
        st = p.find(qn('w:pPr')); sty = ''; jc = ''
        if st is not None:
            s = st.find(qn('w:pStyle')); sty = s.get(qn('w:val')) if s is not None else ''
            j = st.find(qn('w:jc')); jc = j.get(qn('w:val')) if j is not None else ''
        if sty.startswith('Heading') or sty.startswith('heading'):
            seen_h = True; last_h = True
            blocks.append(['h', '1', conv2.inline(t)]); continue
        lat = len(LAT.findall(t)) > len(AR.findall(t))
        if DECOR.match(t): blocks.append(['p', 'sep', conv2.esc(t)]); last_h = False; continue
        h = conv2.para_html(p, cfg)
        if lat and jc == 'center': cls = 'sid'
        elif lat: cls = 'tr'
        elif not seen_h: cls = 'c'
        else: cls = ''
        blocks.append(['p', cls, h]); last_h = False
    out, toc, texts = conv2.finalize(blocks, [])
    conv2.save(out, toc, texts, [], f'/workspace/maktabah/textdocx/out/{outid}')
    print(outid, 'blocks', len(out), 'toc', len(toc), 'secs', len(texts))
    return out
if __name__ == '__main__':
    I = '/workspace/maktabah/incoming-20261204/'
    run(I + 'fathul-muin.docx', 'fathul-muin')
    run(I + 'fathul-muin-dwibahasa.docx', 'fathul-muin-dwibahasa')
