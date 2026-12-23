"""Tambah / perbarui satu kitab di Maktabah, lalu siapkan deploy.
Contoh:
  python3 add_book.py --id fawaid --author "الحبيب ..." --qism "الفقه" --branch "النكاح" --title "الفوائد ..." --short "الفوائد" \
      --pdf /path/final.pdf --toc /path/final.toc --fihris /path/fihris.tex --mode xetex
  --textpdf : PDF untuk ekstraksi teks (untuk buku XeLaTeX: build ulang dengan \\XeTeXgenerateactualtext=1;
              kalau tidak diisi dipakai --pdf).  --mode plain untuk PDF dari Word/LibreOffice.
  --toc outline : ambil daftar isi dari bookmark PDF.  --offset N : halaman cetak = fisik - N.
Setelah selesai: unggah file di deploy_todo.json lalu create_deployment (lihat CARA_MENAMBAH_KITAB.md)."""
import argparse, json, subprocess, sys
a = argparse.ArgumentParser()
for k in ['id', 'title', 'pdf']: a.add_argument('--' + k, required=True)
for k in ['short', 'textpdf', 'toc', 'fihris', 'note', 'author', 'qism', 'branch']: a.add_argument('--' + k)
a.add_argument('--mode', default='xetex', choices=['xetex', 'plain', 'mixed'])
a.add_argument('--offset', type=int, default=0); a.add_argument('--no', type=int)
o = a.parse_args()
c = json.load(open('catalog.json'))
old = [x for x in c['books'] if x['id'] == o.id]
if not old and not (o.author and o.qism): sys.exit('kitab baru wajib --author dan --qism (opsional --branch)')
b = {'id': o.id, 'title': o.title, 'short': o.short or o.title, 'pdf': o.pdf,
     'textpdf': o.textpdf or o.pdf, 'toc': o.toc or 'outline', 'mode': o.mode}
for k in ('author', 'qism', 'branch'):
    if getattr(o, k): b[k] = getattr(o, k)
if o.qism and o.qism not in c.setdefault('aqsam', []): c['aqsam'].append(o.qism)
if o.fihris: b['fihris'] = o.fihris
if o.note: b['note'] = o.note
if o.offset: b['labelOffset'] = o.offset
b['no'] = o.no or (old[0]['no'] if old else 1 + max([x.get('no', 0) for x in c['books']] or [0]))
if old: c['books'][c['books'].index(old[0])] = {**old[0], **b}
else: c['books'].append(b)
json.dump(c, open('catalog.json', 'w'), ensure_ascii=False, indent=1)
subprocess.run([sys.executable, 'build.py', o.id], check=True)
subprocess.run([sys.executable, 'build.py', '--meta'], check=True)   # versi baru -> service worker memperbarui aplikasi
r = json.load(open('build_report.json'))[o.id]; print({k: r[k] for k in r if k != 'miss'})
subprocess.run([sys.executable, 'deploy_prep.py'], check=True)
