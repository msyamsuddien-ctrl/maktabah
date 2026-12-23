from run_generic import run
import conv2
AT = r'(?<=[^\s(])\(([٠-٩]+)\)'
def ibadat():
    return run('taqrirat-ibadat.docx','taqrirat-sadidah-ibadat',{'body_end':4854,'cover_end':12,'plain_from':4849,'note_sz':{20},'ref_re':AT,
     'h':[('center',36,'6B1D14',1,'^(كتاب|مقدمه|تقاريظ|خاتمه)'),('center',36,'6B1D14',2),('center',28,'6B1D14',3)],
     'cls':[('center',None,None,'c'),('left',None,None,'l'),('right',27,None,'sh')]})
def sabil():
    return run('sabil-revisi.docx','sabil-muhtadin',{'body_end':671,'note_sz':{20,21,22,23,24},
     'h':[('center',37,'6B1D14',1),('center',33,'6B1D14',2)],'cls':[('center',None,None,'c')]}, cover_c=1)
def buyu():
    return run('taqrirat-buyu.docx','taqrirat-sadidah-buyu',{'body_end':3173,'cover_end':16,'note_sz':{21},'ref_re':AT,'not_h':'^وصلي الله',
     'h':[('center',40,'6B1D14',1,'^(كتاب|مقدمه|خاتمه|اهم المراجع)'),('center',40,'6B1D14',2),('center',30,'6B1D14',3)],
     'cls':[('center',None,None,'c'),('left',None,None,'l'),('right',30,'6B1D14','sh')]})

def qatr():
    REF2 = r'(?:(?<=[^\s(])|(?<=[^\s(] )|(?<=[^\s(]\xa0))\(([٠-٩]+)\)'
    return run('sharh-qatr-nada.docx','sharh-qatr-nada',{'body_end':2844,'cover_end':8,'note_sz':set(),'ref_re':REF2,
      'box_tables':True,'note_box':('F9F6F0',),'box_cls':'bx',
      'h':[('center',32,'6B1D14',1)],
      'cls':[('center',None,None,'c'),('left',None,None,'l')]},
      back_rng=(2845,4444), back_cfg={'fh_head':[('center',32,'6B1D14',1)],'fh_sub':[('center',28,'6B1D14','sh')]},
      extra_back=[['p','',conv2.inline(conv2.ptxt(__import__('docx').Document('/workspace/maktabah/pdf-review-20261110/docx/sharh-qatr-nada.docx').element.body[4444]).strip())]])

if __name__ == '__main__':
    import sys
    for n in sys.argv[1:]: globals()[n]()
