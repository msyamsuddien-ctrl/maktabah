# Menambah terjemah per paragraf ke kitab (pair_translation.py)

Fitur di aplikasi: dalam tampilan «نص» sebuah kitab, ketuk paragraf Arab -> tombol bola dunia -> panel terjemah
(skop: فقرة / صفحة / باب / فصل / الكتاب كله; mode baca: العربية / Indonesia / العربية + Indonesia).
Terjemah adalah teks statis yang disimpan bersama kitab (tanpa AI, tanpa biaya). Kode: src/trans.js (+ CSS di src/style.css).
Kitab tanpa data terjemah tidak berubah sama sekali.

## Bahan yang dibutuhkan
1. Tampilan teks Arab kitab (`<id>.tv.json`): hasil pipeline yang sudah ada (textdocx/run_*.py -> textdocx/out/<id>.tv.json,
   atau textview/tex2html.py untuk kitab TeX). Heading di dalamnya (level 1 = باب, level 2 = فصل) dipakai untuk skop.
2. DOCX (atau TXT) terjemah. Paling baik: **satu paragraf terjemah = satu paragraf Arab, urutan sama**, dan diberi nomor
   `[١]`, `[٢]` ... di awal paragraf (paragraf Arab ke-N <-> `[N]`). Paragraf yang tidak diterjemahkan ditulis `[N] -`.
   Judul/penanda bagian dalam DOCX terjemah yang bukan terjemah (mis. «Bagian 1: ...») dilewati dengan --skip-tr.

## Perintah
```
cd /workspace/maktabah
python3 textdocx/pair_translation.py --tv textdocx/out/<id>.tv.json --tr <terjemah.docx> \
        --out textdocx/out/<id>.tr.tv.json --report textdocx/out/<id>.pair-report.json [--skip-tr 'REGEX']
```
- Mode otomatis: bernomor (jika >=80% baris diawali [N]) atau berurutan (DP: panjang teks, angka/tahun yang sama,
  nama yang cocok setelah Arab->Latin kasar; bait 'v' selalu 1:2).
- Teks Arab dan terjemah **tidak diubah**; terjemah disalin apa adanya.
- **Periksa laporan** (`--report`): `non_1to1` (pasangan bukan 1:1), `arabic_without_translation`, `translation_without_arabic`.
  Jika banyak yang tidak pas, beri nomor [N] pada DOCX terjemah lalu ulangi.

## Memasang ke aplikasi
1. Salin hasil `<id>.tr.tv.json` ke `site/data/<id>.tv.json` (untuk kitab PDF) — atau, untuk kitab textOnly, ke `textdocx/out/<id>.tv.json`
   (build.py menyalinnya lewat `tvsrc`). Untuk kitab PDF, `site/data` tidak dihapus build.py, jadi simpan juga salinan di `textdocx/out/`.
2. `python3 build.py --meta` (menaikkan versi service worker dan menandai `tv:true`).
3. Cek: `site/pdfjs/build/pdf.mjs` dan `pdf.worker.mjs` ada -> `cd site && vercel deploy --scope amhas` (preview) -> uji ->
   `vercel deploy --prod --scope amhas` -> uji situs live -> hapus deployment lama (jangan hapus proyek).

## Contoh yang sudah jalan
Kitab «سيرة الحبيب شيخ بن سالم» (id `syaikh`): Arab = kitab10/body.tex (via textview/tex2html), terjemah = kitab11/src.docx.
113 pasangan; hasil + laporan awal ada di /workspace/maktabah-trial/work/ (syaikh.tv.json, report.json). Salinan data: textdocx/out/syaikh.tv.json.
Catatan: terjemah syaikh bersifat ringkasan per bagian, jadi 15 pasangan bukan 1:1; kitab baru sebaiknya bernomor.
