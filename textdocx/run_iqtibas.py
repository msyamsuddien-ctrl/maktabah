import sys, json, re; sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2, qref
P = '/workspace/maktabah/pdf-review-20261110/docx/iqtibas-umar.docx'
cfg = {'body_end': 752, 'note_sz': {23},
       'h': [('center', 39, '6B1D14', 1)],
       'cls': [('center', None, None, 'c'), ('left', None, None, 'l')]}
blocks, notes, issues, body = conv2.convert(P, cfg)
for i in range(8): 
    if blocks[i][0] == 'p': blocks[i][1] = 'c'
back = conv2.back_matter(body, 752, 769, {'fh_head': [('center', 39, '6B1D14', 1)]})
back.append(['p', 'c', 'تمت وبالخير عمت'])
log = []
for b in blocks:
    if b[0] in 'pv': b[2] = qref.fix(b[2], log)
out, toc, texts = conv2.finalize(blocks, back)
conv2.save(out, toc, texts, notes, '/workspace/maktabah/textdocx/out/iqtibas-qirtas-umar')
print('blocks', len(out), 'notes', len(notes), 'sups', sum(b[2].count('class="fn"') for b in out), 'toc', len(toc), 'secs', len(texts))
print('\n'.join(issues))
for l in log: print(l)
