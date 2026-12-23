# Cara Menambah / Memperbarui Kitab di Maktabah

Aplikasi: https://maktabah-attas-c0922429.vercel.app (proyek Vercel `maktabah-attas-c0922429`)
Semua sumber ada di `/workspace/maktabah` di box.

## 1. Siapkan bahan
- **PDF final** (versi warna hijau yang sudah ditahqiq). Halaman di aplikasi = halaman PDF ini persis.
- **PDF teks** (untuk pencarian):
  - Kitab XeLaTeX: salin `.tex` final, tambahkan baris `\XeTeXgenerateactualtext=1` di paling atas, kompilasi ulang
    (jumlah halaman harus sama), simpan di `textpdf/<id>.pdf`.
  - Kitab dari Word/LibreOffice: cukup PDF itu sendiri, pakai `--mode plain`.
- **Daftar isi**: file `.toc` hasil LaTeX, atau `outline` (bookmark PDF).
- **Fihris** (opsional): `fihris.tex` yang memakai `\mainheading`, `\fxgroup`, `\fxline{teks}{halaman}`.

## 2. Jalankan satu perintah
```
cd /workspace/maktabah
python3 add_book.py --id <id-pendek> --author "<nama pengarang>" --qism "<qism>" [--branch "<cabang>"] --title "<judul lengkap>" --short "<judul pendek>" \
   --pdf <pdf-final> --textpdf <pdf-teks> --toc <file.toc|outline> [--fihris fihris.tex] [--mode plain] [--offset N]
```
- `--author` = nama pengarang (muncul di tab «المؤلفون»; tulis persis sama untuk kitab-kitab dari pengarang yang sama).
- `--qism` = cabang ilmu (tab «الأقسام»), mis. السيرة والتراجم، التصوف، الأذكار والأوراد، الفقه، الشعر، الأدب واللغة. Qism baru otomatis ditambahkan.
- `--branch` = sub-cabang di dalam qism (mis. الفقه › النكاح، السيرة والتراجم › المناقب).
- Halaman depan punya 3 tab: «الكل» (semua judul alfabetis + lompat huruf), «المؤلفون», «الأقسام». Tidak ada lagi rak.
- Majmu' (satu PDF berisi beberapa karya): tambahkan `works` di `catalog.json` untuk kitab itu:
  `{"no":1,"title":"…","author":"…","qism":"…","branch":"…","from":<hal awal PDF>,"to":<hal akhir>}`.
  Tiap karya tampil sebagai entri terpisah (membuka PDF majmu' di halaman awalnya, daftar isi dibatasi rentangnya).
  `"whole": true` = majmu' utuh juga tampil sebagai entri; `false` = hanya karya-karyanya.
  Lalu `python3 build.py --meta` dan deploy.
- `--offset N` bila nomor halaman cetak = halaman PDF − N (contoh: Majmu Ahkam Nikah memakai 9).
- Memakai `--id` yang sudah ada = **memperbarui** kitab itu (misal setelah koreksi).
- Skrip ini: memperbarui `catalog.json`, mengekstrak teks per halaman + daftar isi + fihris, menaikkan
  versi aplikasi (service worker), dan menyiapkan daftar file deploy (`deploy_files.json`, `deploy_todo.json`).
- Periksa ringkasan yang dicetak: `pages` harus sama dengan PDF; `tocVerified` = judul daftar isi yang
  ditemukan di halamannya.

## 3. Deploy
Minta Grok Bot: "deploy ulang maktabah". Bot akan mengunggah file di `deploy_todo.json` lewat Vercel
(`upload_file`), lalu `create_deployment` proyek `maktabah-attas-c0922429` target production dengan isi
`deploy_files.json`, dan mencatat sha-nya ke `uploaded.txt`.
(Alternatif bila punya token Vercel: `cd site && npx vercel deploy --prod`.)

## 4. Di HP
Aplikasi yang sudah terpasang otomatis mendapat versi baru saat dibuka (muncul pesan «تم تحديث المكتبة»);
tutup lalu buka lagi. Kitab yang disimpan offline akan diunduh ulang bila PDF-nya berubah.

## Lain-lain
- Hanya ubah tampilan (src/): `python3 build.py --meta`, lalu deploy.

## Daftar isi otomatis dari bookmark PDF (2026-11-09)
- Jika PDF punya bookmark/outline, `build.py` otomatis mengambilnya (juga untuk kitab `"toc": "none"` / pdf-only) ke `data/<id>.nav.json`; `books.json` diberi `hasToc`.
- Kitab pdf-only dengan `hasToc` membuka halaman kitab (فهرس الموضوعات) alih-alih langsung ke pembaca.
- Cadangan saat runtime: tombol ☰ di pembaca membaca outline PDF lewat PDF.js bila data build kosong.
- Daftar isi dari teks (.toc TeX) tidak berubah.

## Kitab DOCX + PDF (tampilan «نص» dari DOCX) — 2026-12-04
- Contoh: `textdocx/run_fathmuin.py` (DOCX berstyle Heading 1 → `textdocx/out/<id>.{tv,nav,text}.json`; bait matn = run tebal warna 8B1A1E → `span.m`). Lalu di `catalog.json` tambah entri `textOnly:true, tvsrc:"textdocx/out/<id>", pdf:"…", mode:"text-only"` dan jalankan `python3 build.py <id>` → `python3 build.py --meta` → `python3 deploy_prep.py`.
- PDF tanpa bookmark: isi `pdfToc` di catalog `[[level,judul,halaman],…]` (dipakai bila outline PDF kosong).
- PDF-only dengan lapisan teks rusak (PDF Word): `mode:"mupdf"` (PyMuPDF + buang glif sampah).
- Deploy: `cd site && vercel deploy --prod --scope amhas --non-interactive`; hapus deployment lama dengan `vercel remove dpl_… --scope amhas --yes` (JANGAN `vercel remove <nama-proyek>` — itu menghapus proyek).
