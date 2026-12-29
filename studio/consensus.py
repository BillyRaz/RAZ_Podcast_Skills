"""Assemble auditable, explicitly selected source spans from local ASR passes."""
from core import *
def combine(p):
 a=load(p['asr'])
 originals=[w for s in a['segments'] for w in s['words']]
 selected=[]
 for part in p['passes']:
  source=part['source']
  if source=='primary':
   words=[w for w in originals if part['start']<=w['s']<part['end']]
  else:
   words=[w for s in load(source)['segments'] for w in s['words']][slice(*part['slice'])]
  check(words,'empty selection')
  for w in words:
   item=dict(w,origin=source,source_clip=part.get('clip'))
   if item['s']==item['e']:
    check(selected and selected[-1]['e']==item['s'],'orphan zero word')
    selected[-1]['w']+=' '+item['w'].strip()
    selected[-1]['joinedZero']=item
    continue
   check(item['s']<item['e'],'invalid timing')
   if selected and item['source_clip']==selected[-1]['source_clip'] and item['s']<selected[-1]['e']:
    check(selected[-1]['e']-item['s']<0.05,'overlapping ASR passes')
    selected[-1]['e']=item['s']
   selected.append(item)
 out=Path(p['combined'])
 with out.open('x',encoding='utf8') as file: json.dump(dict(segments=[dict(words=selected)],passes=p['passes']),file,ensure_ascii=False,indent=1)
 print(out,len(selected))
