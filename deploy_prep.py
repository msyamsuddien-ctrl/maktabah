"""Siapkan deploy: hitung sha1 semua file di site/, tulis base64 ke /workspace/b64/<sha>.txt,
dan tulis deploy_files.json (daftar {file,sha,size}) untuk create_deployment Vercel.
Setiap file diunggah dulu lewat upload_file (sha+size), lalu create_deployment dengan daftar ini.
uploaded.txt menyimpan sha yang sudah pernah diunggah, sehingga hanya file baru yang perlu diunggah."""
import os, hashlib, base64, json
os.makedirs('/workspace/b64', exist_ok=True)
done = set(open('uploaded.txt').read().split()) if os.path.exists('uploaded.txt') else set()
L = []; todo = []
for r, _, fs in os.walk('site'):
    for f in sorted(fs):
        p = os.path.join(r, f); d = open(p, 'rb').read(); s = hashlib.sha1(d).hexdigest()
        L.append({'file': os.path.relpath(p, 'site'), 'sha': s, 'size': len(d)})
        if s not in done:
            open(f'/workspace/b64/{s}.txt', 'w').write(base64.b64encode(d).decode()); todo.append(L[-1])
json.dump(L, open('deploy_files.json', 'w'), separators=(',', ':'))
json.dump(todo, open('deploy_todo.json', 'w'), indent=0)
print(len(L), 'file;', len(todo), 'perlu diunggah')
