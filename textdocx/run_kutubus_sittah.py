#!/usr/bin/env python3
"""Kutubus Sittah (6 kitab hadits, B5, 20 jilid + 6 fihris jami = 26 entri).
DOCX -> tv/nav/text per jilid (dibagi tepat pada Heading1 awal tiap jilid PDF),
tanpa mengubah teks Arab sedikit pun. Fihris Jami tv/nav/text dibangun bersih
dari daftar kitab (bookmark L1 terverifikasi) + PDF Fihris Jami asli."""
import os, sys, re, json, html
import docx, pymupdf
from docx.oxml.ns import qn

sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2

BASE = '/workspace/kutubus-sittah-20261222'
OUTD = '/workspace/maktabah/textdocx/out'
os.makedirs(OUTD, exist_ok=True)

VOL_NAMES = {
    1: 'المجلد الأول',
    2: 'المجلد الثاني',
    3: 'المجلد الثالث',
    4: 'المجلد الرابع',
}

WORKS = [
    {
        'group': 'sahih-bukhari',
        'title': 'صحيح البخاري (الجامع المسند الصحيح المختصر)',
        'short': 'صحيح البخاري',
        'folder': '30-bukhari',
        'docx': 'Shahih_al_Bukhari_B5_Lengkap_4_Jilid.docx',
        'nvols': 4,
        'pdf_pat': 'Shahih_al_Bukhari_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Shahih_al_Bukhari_B5_Fihris_Jami.pdf',
    },
    {
        'group': 'sahih-muslim',
        'title': 'صحيح مسلم (المسند الصحيح المختصر)',
        'short': 'صحيح مسلم',
        'folder': '31-muslim',
        'docx': 'Shahih_Muslim_B5_Lengkap.docx',
        'nvols': 4,
        'pdf_pat': 'Shahih_Muslim_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Shahih_Muslim_B5_Fihris_Jami.pdf',
    },
    {
        'group': 'sunan-tirmidzi',
        'title': 'سنن الترمذي (الجامع الكبير)',
        'short': 'سنن الترمذي',
        'folder': '32-tirmidzi',
        'docx': 'Sunan_al_Tirmidzi_B5_Lengkap_4_Jilid.docx',
        'nvols': 4,
        'pdf_pat': 'Sunan_al_Tirmidzi_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Sunan_al_Tirmidzi_B5_Fihris_Jami.pdf',
    },
    {
        'group': 'sunan-ibn-majah',
        'title': 'سنن ابن ماجه',
        'short': 'سنن ابن ماجه',
        'folder': '33-ibn-majah',
        'docx': 'Sunan_Ibn_Majah_B5_Lengkap_2_Jilid.docx',
        'nvols': 2,
        'pdf_pat': 'Sunan_Ibn_Majah_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Sunan_Ibn_Majah_B5_Fihris_Jami.pdf',
    },
    {
        'group': 'sunan-nasai',
        'title': 'سنن النسائي (المجتبى من السنن)',
        'short': 'سنن النسائي',
        'folder': '34-nasai',
        'docx': 'Sunan_al_Nasai_B5_Lengkap_3_Jilid.docx',
        'nvols': 3,
        'pdf_pat': 'Sunan_al_Nasai_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Sunan_al_Nasai_B5_Fihris_Jami.pdf',
    },
    {
        'group': 'sunan-abi-dawud',
        'title': 'سنن أبي داود',
        'short': 'سنن أبي داود',
        'folder': '35-abi-dawud',
        'docx': 'Sunan_Abi_Dawud_B5_Lengkap_3_Jilid.docx',
        'nvols': 3,
        'pdf_pat': 'Sunan_Abi_Dawud_B5_Jilid_{}.pdf',
        'fihris_pdf': 'Sunan_Abi_Dawud_B5_Fihris_Jami.pdf',
    },
]

def pstyle_name(p):
    ppr = p.find(qn('w:pPr'))
    if ppr is None: return ''
    ps = ppr.find(qn('w:pStyle'))
    return ps.get(qn('w:val')) if ps is not None else ''

def pjc(p):
    ppr = p.find(qn('w:pPr'))
    if ppr is None: return ''
    jc = ppr.find(qn('w:jc'))
    return jc.get(qn('w:val')) if jc is not None else ''

def toc_of(out):
    toc = []
    sec = 1
    started = False
    for b in out:
        if b[0] != 'h': continue
        lv = int(b[1])
        if lv == 1 and started:
            sec += 1
        started = True
        title = re.sub(r'\s+', ' ', html.unescape(re.sub('<sup[^>]*>.*?</sup>', '', b[2]))).strip()
        title = re.sub('<[^>]+>', '', title).strip('❧☙◆❖ ')
        toc.append([min(lv, 3), title, sec, b[3]])
    return toc

def element_to_blocks(el):
    if el.tag == qn('w:p'):
        t = conv2.ptxt(el).strip()
        if not t: return []
        st = pstyle_name(el)
        if st == 'Heading1':
            return [['h', '1', conv2.inline(t)]]
        if st == 'Heading2':
            return [['h', '2', conv2.inline(t)]]
        if st == 'Heading3':
            return [['h', '3', conv2.inline(t)]]
        if conv2.DECOR.match(t):
            return [['p', 'sep', t]]
        if pjc(el) == 'center' and len(t) <= 140:
            return [['p', 'c', conv2.inline(t)]]
        return [['p', '', conv2.inline(t)]]
    elif el.tag == qn('w:tbl'):
        out = []
        for tr in el.findall('.//' + qn('w:tr')):
            cells = [conv2.ptxt(tc).strip() for tc in tr.findall(qn('w:tc'))]
            cells = [x for x in cells if x and x != '__MERGED__' and not conv2.DECOR.match(x) and x != '***' and x != '✦']
            if not cells: continue
            out.append(['v', '', ''.join(f'<span>{conv2.inline(x)}</span>' for x in cells)])
        return out
    return []

def main():
    report = {}
    for w in WORKS:
        dp = os.path.join(BASE, w['folder'])
        doc = docx.Document(os.path.join(dp, w['docx']))
        body = list(doc.element.body)

        # Collect all Heading1 positions
        h1s = []
        for i, el in enumerate(body):
            if el.tag == qn('w:p') and pstyle_name(el) == 'Heading1':
                h1s.append((i, conv2.ptxt(el).strip()))

        first_h1_idx = h1s[0][0]
        # Cover blocks = everything before first Heading1
        cover_blocks = []
        for el in body[:first_h1_idx]:
            if el.tag == qn('w:p'):
                t = conv2.ptxt(el).strip()
                if t:
                    cover_blocks.append(['p', 'c', conv2.inline(t)])
        cover_blocks.append(['p', 'sep', '❖ ─── ✦ ─── ❖'])

        # Determine exact start index in body for each jilid from PDF L1 bookmark
        starts = []
        vol_fihris_data = []
        for v in range(1, w['nvols'] + 1):
            pdf_path = os.path.join(dp, w['pdf_pat'].format(v))
            pdf = pymupdf.open(pdf_path)
            toc_pdf = pdf.get_toc()
            l1 = [(t.strip(), p) for l, t, p in toc_pdf if l == 1]
            # Exclude trailing فهرس المجلد bookmark from kitab list
            l1_books = [(t, p) for t, p in l1 if not re.match(r'^فِ?هْ?رِ?س', t)]
            first_l1 = l1_books[0][0]
            matches = [i for i, ht in h1s if conv2.norm(ht) == conv2.norm(first_l1)]
            assert len(matches) == 1, f"{w['group']} J{v}: expected 1 H1 match for {first_l1!r}, got {matches}"
            starts.append(matches[0])
            vol_fihris_data.append((v, pdf.page_count, l1_books))

        # Build each jilid tv/nav/text
        for idx, v in enumerate(range(1, w['nvols'] + 1)):
            s = starts[idx]
            e = starts[idx + 1] if idx + 1 < w['nvols'] else len(body)
            blocks = list(cover_blocks)
            blocks.append(['p', 'c', conv2.inline(VOL_NAMES[v])])
            verse_cnt = 0
            for el in body[s:e]:
                bs = element_to_blocks(el)
                for b in bs:
                    if b[0] == 'v': verse_cnt += 1
                    blocks.append(b)
            out, _toc0, texts = conv2.finalize(blocks, [])
            toc = toc_of(out)
            bid = f"{w['group']}-j{v}"
            conv2.save(out, toc, texts, [], f"{OUTD}/{bid}")
            report[bid] = {
                'blocks': len(out),
                'verses': verse_cnt,
                'textToc': len(toc),
                'textPages': len(texts),
                'pdfPages': vol_fihris_data[idx][1],
            }

        # Build clean Fihris Jami tv/nav/text from verified jilid L1 bookmarks
        fb = [
            ['h', '1', conv2.inline(f"الفهرس الجامع — {w['title']}")],
            ['p', 'c', conv2.inline(f"فهرس الكتب والأبواب مرتبة حسب المجلدات وأرقام الصفحات الفعلية ({conv2.iar(w['nvols'])} مجلدات)")],
        ]
        total_f_entries = 0
        seq = 0
        for v, pp, l1_books in vol_fihris_data:
            fb.append(['h', '2', conv2.inline(f"{VOL_NAMES[v]} ({conv2.iar(len(l1_books))} كتابًا/قسمًا — {conv2.iar(pp)} صفحة)")])
            for t, pno in l1_books:
                seq += 1
                total_f_entries += 1
                fb.append(['p', 'fx', conv2.inline(f"{conv2.iar(seq)} — {t} — ({VOL_NAMES[v]}، ص {conv2.iar(pno)})")])
        out_f, _toc_f0, texts_f = conv2.finalize(fb, [])
        toc_f = toc_of(out_f)
        fid = f"{w['group']}-fihris"
        conv2.save(out_f, toc_f, texts_f, [], f"{OUTD}/{fid}")
        fpdf = pymupdf.open(os.path.join(dp, w['fihris_pdf']))
        report[fid] = {
            'blocks': len(out_f),
            'entries': total_f_entries,
            'textToc': len(toc_f),
            'pdfPages': fpdf.page_count,
        }

    print(json.dumps(report, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
