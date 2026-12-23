import docx,sys
from docx.oxml.ns import qn
def g(e,tag):
    x=e.find('.//'+qn(tag)); return x.get(qn('w:val')) if x is not None else '-'
def ptxt(p): return ''.join(t.text or '' for t in p.iter(qn('w:t')))
d=docx.Document(sys.argv[1])
for i,c in enumerate(d.element.body):
    tag=c.tag.split('}')[1]
    if tag=='p':
        pb='PB' if any(x.get(qn('w:type'))=='page' for x in c.iter(qn('w:br'))) or c.find('.//'+qn('w:pageBreakBefore')) is not None else ''
        t=ptxt(c)
        print('P',g(c,'w:jc'),g(c,'w:sz'),g(c,'w:color'),pb,i,t[:150])
    elif tag=='tbl':
        rows=c.findall(qn('w:tr')); print('T',len(rows),len(rows[0].findall(qn('w:tc'))) if rows else 0,i,' | '.join(ptxt(tc)[:40] for tc in rows[0].findall(qn('w:tc'))) if rows else '')
