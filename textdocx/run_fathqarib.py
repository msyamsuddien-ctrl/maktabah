"""فتح القريب المجيب A5 DOCX -> tv/nav/text. Teks tidak diubah."""
import sys, re, json
sys.path.insert(0, '/workspace/maktabah/textdocx')
import conv2
from run_generic import run as _unused  # noqa: keep path consistent with other runners

# Pertahankan pemisah ✦ antar unit syarah (conv2.DECOR baku membuangnya).
conv2.DECOR = re.compile(r'^[\s❁❖٭✵─━—\-\*•·۞☆★✿❀⁂◆]*$')

SRC = '/workspace/maktabah/incoming-20261206/fath-qarib-a5.docx'
OUT = 'fath-qarib-mujib'

# Pola merujuk: angka ta'liq setelah kata, dengan spasi; bukan matan dalam kurung.
AT = r'(?<=\S)\s*\(([٠-٩]+)\)'

def main():
    # cover_end=1: hanya paragraf judul sampul, supaya basmalah jadi judul
    # body sampai tabel fihris (elemen 1715); sectPr di 1716 diabaikan
    cfg = {
        'cover_end': 1,
        'body_end': 1716,
        'note_sz': {22},
        'ref_re': AT,
        'all_tables_data': True,
        'h': [
            ('center', 38, '6B1D14', 1, r'^(كتاب|بسم الله|خاتمه)'),
            ('center', 38, '6B1D14', 2),
            ('center', 28, '1B4332', 2, r'^فصل$'),
            ('center', 28, '1B4332', 3),
            ('center', 36, '1B4332', 1),
        ],
        'cls': [
            ('center', None, None, 'c'),
        ],
    }
    blocks, notes, issues, body = conv2.convert(SRC, cfg)
    out, toc, texts = conv2.finalize(blocks, [])
    conv2.save(out, toc, texts, notes, '/workspace/maktabah/textdocx/out/' + OUT)
    sups = sum(b[2].count('class="fn"') for b in out if len(b) > 2 and isinstance(b[2], str))
    nblocks = sum(1 for b in out if b[0] == 'n')
    rep = {
        'id': OUT, 'blocks': len(out), 'notes': len(notes), 'sups': sups,
        'nblocks': nblocks, 'toc': len(toc),
        'toc_l1': sum(1 for t in toc if t[0] == 1),
        'secs': len(texts), 'issues': issues,
    }
    json.dump(rep, open('/workspace/maktabah/textdocx/out/' + OUT + '.report.json', 'w'), ensure_ascii=False, indent=1)
    print(OUT, {k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()})
    for x in issues:
        print('  ', x)
    return out, toc, rep

if __name__ == '__main__':
    main()
