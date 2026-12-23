import json, re, sys, html
from collections import Counter
for bid in sys.argv[1:]:
    d = json.load(open(f'out/{bid}.tv.json')); nav = json.load(open(f'out/{bid}.nav.json')); tx = json.load(open(f'out/{bid}.text.json'))
    allh = '\n'.join(b[2] for b in d['blocks'])
    sups = re.findall(r'<sup class="fn" data-n="(\d+)"', allh); fns = re.findall(r'<p id="fn(\d+)"', allh)
    ids = [b[3] for b in d['blocks'] if len(b) > 3]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    miss = [a for l, t, a in d['toc'] if a not in ids]
    txt = html.unescape(re.sub(r'<[^>]+>', '', allh))
    tags = Counter(re.findall(r'</?([a-zA-Z]+)', allh))
    bad = {'cid': txt.count('(cid:'), 'pua': len(re.findall('[\ue000-\uf8ff]', txt)), 'fffd': txt.count('\ufffd'), 'merged': txt.count('__MERGED__'),
           'lt': len(re.findall(r'[<>]', txt)), 'brace': txt.count('{') + txt.count('}'), 'latin': len(re.findall(r'[A-Za-z]{2,}', txt)),
           'zero-lead-ref': re.findall(r'[:：]\s*٠[٠-٩]+', txt)[:5], 'western': len(re.findall(r'[0-9]', txt))}
    print(bid, 'sups', len(sups), 'fn', len(fns), 'notes', len(d['notes']), 'sup-no-fn', len(set(sups) - set(fns)), 'fn-no-sup', len(set(fns) - set(sups)),
          'toc', len(d['toc']), 'navtoc', len(nav['toc']), 'miss', len(miss), 'dupid', dup[:3], 'pages', len(tx), 'maxp', max(t[2] for t in nav['toc']) if nav['toc'] else 0)
    print('   ', bad, dict(tags))
