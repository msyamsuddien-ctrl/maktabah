import json,re,html,sys
sys.path.insert(0,'.'); import qref
from conv2 import ar2i
exec(open('jq.py').read().split("d = json.load")[0])
d=json.load(open('out/jawahir-anfas.tv.json'))
n=ok=0
for k,b in enumerate(d['blocks']):
    t=html.unescape(re.sub('<[^>]+>','',b[2]))
    m=re.match(r'﴿([^﴾]*)﴾\s*—\s*(.+?)\s*:\s*([٠-٩]+)(?:\s*[–-]\s*([٠-٩]+))?\s*$',t)
    if not m: continue
    n+=1; q,sn,x,y=m.groups(); su=qref.surah(sn); a=ar2i(x); bb=ar2i(y) if y else a
    loc=locate(q); flat=sorted({h for hs in loc for h in hs})
    cited=set((su['number'],i) for i in range(a,bb+1)) if su else set()
    good=bool(flat) and all(any(h in cited for h in hs) for hs in loc if hs)
    if good: ok+=1
    else: print(k, t[:110], '| found', [(NAME[s],i) for s,i in flat][:4])
print(n,ok)
