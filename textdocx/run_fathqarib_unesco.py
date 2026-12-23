#!/usr/bin/env python3
"""DOCX (UNESCO, مشكول بالكامل) -> tv/nav/text for فتح القريب المجيب. Wording is never changed."""
import sys, re, json, collections
from docx.oxml.ns import qn
import docx
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

SRC = '/workspace/maktabah/incoming-20261213/fath-qarib-unesco.docx'
OUT = '/workspace/maktabah/textdocx/out/fath-qarib-mujib-unesco'

def runs(p):
    out = []
    for r in p.findall(qn('w:r')):
        t = conv2._run_text(r)
        if not t: continue
        c = r.find('.//' + qn('w:color')); col = c.get(qn('w:val')) if c is not None else None
        out.append([col, t])
    return out

def pinfo(p):
    jc = p.find('.//' + qn('w:jc')); jc = jc.get(qn('w:val')) if jc is not None else '-'
    r = p.find(qn('w:r')); col = sz = None
    if r is not None:
        c = r.find('.//' + qn('w:color')); col = c.get(qn('w:val')) if c is not None else None
        s = r.find('.//' + qn('w:sz')); sz = s.get(qn('w:val')) if s is not None else None
    return jc, sz, col

def html_runs(p):
    """matn runs (991B1B) -> span.m ; Quran -> span.q. Wording unchanged."""
    parts = []
    for col, t in runs(p):
        cls = 'm' if col == '991B1B' else None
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
    body = [c for c in d.element.body if c.tag == qn('w:p')]
    blocks = []; heads = []   # heads: (block_index, kind) for PDF mapping
    for i, p in enumerate(body):
        t = conv2.ptxt(p).strip()
        if not t: continue
        jc, sz, col = pinfo(p)
        key = (col, sz)
        if i < 12:
            blocks.append(['p', 'c', conv2.inline(t)]); continue
        if key == ('4A2810', '40'):   # basmalah
            blocks.append(['h', '1', conv2.inline(t)]); continue
        if key == ('3D200E', '34'):   # مقدمة الشارح
            blocks.append(['h', '1', conv2.inline(t)]); heads.append((len(blocks) - 1, 'M', t)); continue
        if key == ('4A220D', '42'):   # كتاب
            blocks.append(['h', '1', conv2.inline(t)]); heads.append((len(blocks) - 1, 'K', t)); continue
        if key == ('8B1E1E', '31'):   # ❖ فَصْلٌ ❖
            nxt = pinfo(body[i + 1]) if i + 1 < len(body) else None
            if nxt and (nxt[2], nxt[1]) == ('3D200E', '33'):
                blocks.append(['p', 'c', conv2.inline(t)])
            else:   # فصل بلا عنوان بعده -> العنوان نفسه في الفهرس
                blocks.append(['h', '2', conv2.inline(t)]); heads.append((len(blocks) - 1, 'F0', t))
            continue
        if key == ('3D200E', '33'):   # عنوان الفصل
            blocks.append(['h', '2', conv2.inline(t)]); heads.append((len(blocks) - 1, 'F', t)); continue
        if key == ('6B3210', '32'):   # ▪ عنوان فرعي
            blocks.append(['h', '3', conv2.inline(t)]); heads.append((len(blocks) - 1, 'S', t)); continue
        blocks.append(['p', '', html_runs(p)])
    return blocks, heads

if __name__ == '__main__':
    blocks, heads = convert()
    out, toc, texts = conv2.finalize(blocks, [])
    conv2.save(out, toc, texts, [], OUT)
    json.dump(heads, open('/workspace/maktabah/incoming-20261213/heads-docx.json', 'w'), ensure_ascii=False)
    print(collections.Counter((b[0], b[1]) for b in out), 'toc', len(toc), collections.Counter(t[0] for t in toc), 'secs', len(texts), 'heads', len(heads))
    print('matn spans', sum(b[2].count('class="m"') for b in out), 'quran spans', sum(b[2].count('class="q"') for b in out))

def add_pdf_footnotes():
    """The PDF (pp. 69-70) has two footnote boxes (١) and (٢) that are absent from the DOCX.
    Transcribed verbatim from the PDF and inserted after their paragraphs, as inline notes."""
    tv = json.load(open(OUT + '.tv.json')); nav = json.load(open(OUT + '.nav.json')); texts = json.load(open(OUT + '.text.json'))
    bl = tv['blocks']
    F1 = '(١) وأكمله كما روي عن الحَسَن بن عَلِيٍّ - رضي الله عنهما - قال: عَلَّمَنِي رَسُولُ اللهِ - صلى الله عليه وآله وسلم - كَلِمَاتٍ أَقُولُهُنَّ فِي الْوِتْرِ. قال ابنُ جَوَّاسٍ: فِي قُنُوتِ الْوِتْرِ: «اللَّهُمَّ اهْدِنِي فِيمَنْ هَدَيْتَ، وَعَافِنِي فِيمَنْ عَافَيْتَ، وَتَوَلَّنِي فِيمَنْ تَوَلَّيْتَ، وَبَارِكْ لِي فِيمَا أَعْطَيْتَ، وَقِنِي شَرَّ مَا قَضَيْتَ، إِنَّكَ تَقْضِي وَلَا يُقْضَى عَلَيْكَ، وَإِنَّهُ لَا يَذِلُّ مَنْ وَالَيْتَ، وَلَا يَعِزُّ مَنْ عَادَيْتَ، تَبَارَكْتَ رَبَّنَا وَتَعَالَيْتَ» [سنن أبي داود: ٢/ ٦٣ (١٤٢٥)، وسنن الترمذي: ١/ ٤٧٨ - ٤٧٩ (٤٦٤)].'
    F2 = '(٢) كما أخرجه مسلم في صحيحه عَنْ عَلِيٍّ بْنِ أَبِي طَالِبٍ، عَنْ رَسُولِ اللهِ صلى الله عليه وآله وسلم، أَنَّهُ كَانَ إِذَا قَامَ إِلَى الصَّلَاةِ، قَالَ: «وَجَّهْتُ وَجْهِيَ لِلَّذِي فَطَرَ السَّمَاوَاتِ وَالْأَرْضَ حَنِيفًا، وَمَا أَنَا مِنَ الْمُشْرِكِينَ، إِنَّ صَلَاتِي، وَنُسُكِي، وَمَحْيَايَ، وَمَمَاتِي لِلَّهِ رَبِّ الْعَالَمِينَ، لَا شَرِيكَ لَهُ، وَبِذَلِكَ أُمِرْتُ وَأَنَا مِنَ الْمُسْلِمِينَ، اللهُمَّ أَنْتَ الْمَلِكُ لَا إِلَهَ إِلَّا أَنْتَ رَبِّي، وَأَنَا عَبْدُكَ، ظَلَمْتُ نَفْسِي، وَاعْتَرَفْتُ بِذَنْبِي، فَاغْفِرْ لِي ذُنُوبِي جَمِيعًا، إِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ، وَاهْدِنِي لِأَحْسَنِ الْأَخْلَاقِ لَا يَهْدِي لِأَحْسَنِهَا إِلَّا أَنْتَ، وَاصْرِفْ عَنِّي سَيِّئَهَا لَا يَصْرِفُ عَنِّي سَيِّئَهَا إِلَّا أَنْتَ، لَبَّيْكَ وَسَعْدَيْكَ وَالْخَيْرُ كُلُّهُ فِي يَدَيْكَ، وَالشَّرُّ لَيْسَ إِلَيْكَ، أَنَا بِكَ وَإِلَيْكَ، تَبَارَكْتَ وَتَعَالَيْتَ، أَسْتَغْفِرُكَ وَأَتُوبُ إِلَيْكَ». (صحيح مسلم: ١/ ٥٣٤ - ٥٣٥ (٧٧١)).'
    import html as H
    done = 0
    for n, (mk, txt) in enumerate([('(١)', F1), ('(٢)', F2)], start=1):
        idx = [i for i, b in enumerate(bl) if b[0] == 'p' and mk in b[2] and (mk + ' إِلَخْ' in b[2] or b[2].rstrip().endswith(mk))]
        assert len(idx) == 1, (mk, idx)
        i = idx[0]
        assert bl[i][2].count(mk) == 1
        bl[i][2] = bl[i][2].replace(mk, f'<sup class="fn" data-n="{n}">{mk}</sup>')
        body = txt[len(mk):].strip()
        note = f'<p id="fn{n}"><b class="fnn">{mk[1:-1]}</b> {conv2.inline(body)}</p>'
        bl.insert(i + 1, ['n', '', note])
        sec = 1
        for b in bl[:i + 1]:
            if b[0] == 'h' and b[1] == '1': sec = int(b[3][1:])
        texts[sec - 1] = (texts[sec - 1] + ' ' + body).strip()
        done += 1
    # keep heading anchors stable: anchors hN refer to block index; inserting shifts indices -> recompute? 
    # anchors are ids stored on blocks, unaffected by position. OK.
    tv['notes'] = []
    json.dump(texts, open(OUT + '.text.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(tv, open(OUT + '.tv.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('footnotes inserted', done)
