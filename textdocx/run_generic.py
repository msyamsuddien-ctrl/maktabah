import sys, json, re; sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2, qref
def run(src, outid, cfg, back_rng=None, back_cfg=None, cover_c=0, extra_back=None):
    P = '/workspace/maktabah/pdf-review-20261110/docx/' + src
    blocks, notes, issues, body = conv2.convert(P, cfg)
    for i in range(cover_c):
        if blocks[i][0] == 'p': blocks[i][1] = 'c'
    back = conv2.back_matter(body, *back_rng, back_cfg) if back_rng else []
    if extra_back: back += extra_back
    log = []
    for b in blocks:
        if b[0] in 'pvh': b[2] = qref.fix(b[2], log)
    out, toc, texts = conv2.finalize(blocks, back)
    conv2.save(out, toc, texts, notes, '/workspace/maktabah/textdocx/out/' + outid)
    sups = sum(b[2].count('class="fn"') for b in out)
    rep = {'id': outid, 'blocks': len(out), 'notes': len(notes), 'sups': sups, 'toc': len(toc),
           'toc_l1': sum(1 for t in toc if t[0] == 1), 'secs': len(texts), 'issues': issues,
           'qref_fix': [l for l in log if l[0] == 'fix'], 'qref_unverified': [l for l in log if l[0] != 'fix']}
    json.dump(rep, open('/workspace/maktabah/textdocx/out/' + outid + '.report.json', 'w'), ensure_ascii=False, indent=1)
    print(outid, {k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()})
    for x in issues[:15]: print('  ', x)
    for x in rep['qref_fix'][:40]: print('  fix', x[2:])
    return out, toc, rep
