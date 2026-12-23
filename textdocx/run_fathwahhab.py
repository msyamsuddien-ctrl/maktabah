import sys; sys.path.insert(0,'/workspace/maktabah/textdocx')
from run_fathmuin import run
I='/workspace/maktabah/incoming-20261204b/'
for n,o in [('ar-1','fath-wahhab-juz1'),('ar-2','fath-wahhab-juz2'),('id-1a','fath-wahhab-id-1a'),('id-1b','fath-wahhab-id-1b'),('id-2a','fath-wahhab-id-2a'),('id-2b','fath-wahhab-id-2b')]:
    run(I+f'fw-{n}.docx',o)
