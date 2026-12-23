import json, re, sys, html
sys.path.insert(0, '.')
import qref
from conv2 import ar2i, iar
for bid in sys.argv[1:]:
    d = json.load(open(f'out/{bid}.tv.json')); B = d['blocks']
    ok = bad = unk = 0; badl = []
    for k, b in enumerate(B):
        if b[0] != 'n': continue
        host = B[k - 1]
        for m in re.finditer(r'<p id="fn(\d+)"><b class="fnn">[^<]*</b> (.*?)</p>', b[2]):
            gid, t = m.groups(); t = html.unescape(re.sub('<[^>]+>', '', t))
            mm = re.search(r'سُ?و?رَ?ةُ?\s*([^\s:،]+(?:\s+[^\s:،]+)?)\s*[:،]?\s*(?:الْ?آيَ?ةُ?\s*)?:?\s*([٠-٩]+)(?:\s*[-–]\s*([٠-٩]+))?', t)
            if not mm: continue
            su = qref.surah(mm.group(1)) or qref.surah(mm.group(1).split()[0])
            if not su: unk += 1; continue
            # kutipan sebelum sup ini di host
            hh = host[2]; i = hh.find(f'data-n="{gid}"')
            pre = html.unescape(re.sub('<[^>]+>', '', hh[:i])) if i > 0 else ''
            qs = re.findall(r'﴿([^﴾]*)﴾', pre)
            if not qs: unk += 1; continue
            q = qs[-1]; a = ar2i(mm.group(2)); bb = ar2i(mm.group(3)) if mm.group(3) else a
            if qref.fits(q, su, min(a, bb), max(a, bb)): ok += 1
            else:
                whole = (mm.group(2) + ('-' + mm.group(3) if mm.group(3) else ''))[::-1].split('-')
                ra = ar2i(whole[0]); rb = ar2i(whole[-1])
                rev = qref.fits(q, su, min(ra, rb), max(ra, rb))
                bad += 1; badl.append((t[:60], q[:30], 'REVERSED-FITS' if rev else 'no-fit'))
    print(bid, 'ok', ok, 'mismatch', bad, 'unchecked', unk)
    for x in badl[:30]: print('   ', x)
