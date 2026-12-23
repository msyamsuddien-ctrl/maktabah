import docx,collections,re,sys
from docx.oxml.ns import qn
def g(e,tag):
    x=e.find('.//'+qn(tag)); return x.get(qn('w:val')) if x is not None else '-'
def ptxt(p): return ''.join(t.text or '' for t in p.iter(qn('w:t')))
for f in sys.argv[1:]:
    d=docx.Document(f); body=list(d.element.body)
    print('=====',f, 'elements',len(body))
    st=collections.Counter(g(c,'w:pStyle') for c in body if c.tag.endswith('}p'))
    print('styles',st.most_common(12))
    sig=collections.Counter((g(c,'w:jc'),g(c,'w:sz'),g(c,'w:color')) for c in body if c.tag.endswith('}p') and ptxt(c).strip())
    print('fmt',sig.most_common(14))
    x=d.element.xml
    print('fnref',x.count('w:footnoteReference'),'tables',sum(1 for c in body if c.tag.endswith('tbl')),'fields',x.count('instrText'),'drawings',x.count('<w:drawing'))
    try:
        fp=d.part.package.part_related_by if False else None
    except: pass
    fonts=collections.Counter(re.findall(r'w:cs="([^"]+)"',x)+re.findall(r'w:ascii="([^"]+)"',x)); print('fonts',fonts.most_common(8))
    txt='\n'.join(ptxt(c) for c in body)
    print('chars',len(txt),'refs(n)',len(re.findall(r'\([٠-٩]+\)',txt)),'refs[n]',len(re.findall(r'\[[٠-٩]+\]',txt)),'cid',txt.count('(cid:'),'MERGED',txt.count('__MERGED__'),'<span',txt.count('<span'),'tofu',len(re.findall('[\ufffd\u25a1]',txt)),'pua',len(re.findall('[\ue000-\uf8ff]',txt)))
    print('﴿',txt.count('﴿'),'(',txt.count('{'))
