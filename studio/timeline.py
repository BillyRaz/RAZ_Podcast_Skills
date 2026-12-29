import xml.etree.ElementTree as ET
from pathlib import PureWindowsPath
from core import *
def uri(path):
 p=PureWindowsPath(path)
 check(p.is_absolute() and len(p.drive)==2,'local drive required')
 return p.as_uri().replace('file:///','file://localhost/',1)
def add(parent,key,value=None,**kw):
 x=ET.SubElement(parent,key,**kw)
 if value is not None: x.text=str(value)
 return x
def rate(x):
 r=add(x,'rate')
 add(r,'timebase',30)
 add(r,'ntsc','TRUE')
def fmt(x):
 s=add(x,'samplecharacteristics')
 rate(s)
 for k,v in dict(width=1080,height=1920,anamorphic='FALSE',pixelaspectratio='square',fielddominance='none').items(): add(s,k,v)
def document(m):
 rows=m['clips']
 gate(rows)
 a=m['anchor']
 check(0<=a<=min(r['startFrame'] for r in rows),'anchor')
 root=ET.Element('xmeml',version='5')
 seq=add(root,'sequence',id='sequence-'+m['job'])
 add(seq,'name',m['name'])
 add(seq,'duration',max(r['endFrame'] for r in rows)-a)
 rate(seq)
 tc=add(seq,'timecode')
 rate(tc)
 add(tc,'frame',0)
 add(tc,'displayformat',m['display'])
 video=add(add(seq,'media'),'video')
 fmt(add(video,'format'))
 for i in range(1,max(r['track'] for r in rows)+1):
  track=add(video,'track')
  for j,r in enumerate(sorted(rows,key=lambda x:x['startFrame'])):
   if r['track']!=i: continue
   p=Path(r['path'])
   s,e=r['startFrame']-a,r['endFrame']-a
   c=add(track,'clipitem',id=f'clip-{j}')
   add(c,'name',p.name)
   add(c,'enabled','TRUE')
   add(c,'duration',e-s)
   rate(c)
   for k,v in [('start',s),('end',e),('in',0),('out',e-s),('stillframe','FALSE' if 'motion' in r else 'TRUE'),('alphatype','straight')]: add(c,k,v)
   f=add(c,'file',id=f'file-{j}')
   add(f,'name',p.name)
   add(f,'pathurl',uri(p))
   rate(f)
   add(f,'duration',e-s)
   fmt(add(add(f,'media'),'video'))
  add(track,'enabled','TRUE')
  add(track,'locked','FALSE')
 return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'+ET.tostring(root,encoding='utf8',xml_declaration=False)
def export(p,d,rows):
 a=0 if p['origin']=='absolute' else min(r['startFrame'] for r in rows)
 a=p.get('anchorFrame',a)
 m=dict(schema=1,job=d.name,name=p['name']+' Graphics '+d.name,mode='graphics-only',origin=p['origin'],anchor=a,anchorTicks=a*TICKS,fps=str(RATE),display=p['display'],clips=rows)
 raw=document(m)
 check(len(ET.fromstring(raw).findall('.//clipitem'))==len(rows),'XML count')
 for r in rows: check(sha(r['path'])==r['sha256'],'media changed')
 save(d/'manifest.json',m)
 temp=d/(uuid.uuid4().hex+'.part')
 temp.write_bytes(raw)
 temp.rename(d/'graphics.xml')
def validate(d):
 start=time.monotonic()
 m=load(d/'manifest.json')
 raw=(d/'graphics.xml').read_bytes()
 check(raw==document(m),'XML differs from decisions')
 root=ET.fromstring(raw)
 seen=set()
 for node in root.iter():
  if 'id' in node.attrib:
   check(node.get('id') not in seen,'duplicate XML id')
   seen.add(node.get('id'))
 for r in m['clips']:
  check(sha(r['path'])==r['sha256'],r['id'])
  if 'motion' in r:
   import photo_motion
   photo_motion.probe(r)
   check(sha(r['original'])==r['sourceHash'],'photo changed')
  else: png(r['path'])
 print('Validated offline',len(m['clips']),'clips in',round(time.monotonic()-start,3),'seconds')
def planner(p):
 b=baseline(p)
 print('EXPERIMENTAL / no import. Native duplicate preferred. Verify source, manual tracks, audio, effects and vacancies before integration.')
 if b:
  runs=mapper.audio_runs(b)
  ids=mapper.parse_runs(p['runs'],len(runs))
  a=frame(runs[ids[0]-1][0]['start'])
  for i in ids:
   clips=runs[i-1]
   print(i,'source anchor',a,'zero-based range',frame(clips[0]['start'])-a,frame(clips[-1]['end'])-a)
 if p.get('sourceXML'):
  root=ET.parse(p['sourceXML']).getroot()
  check(root.tag=='xmeml' and len(root.findall('./sequence'))==1,'expected single FCP7 sequence')
  print('XML alternative / manual review required', {k:len(root.findall('.//'+k)) for k in ['effect','transitionitem','filter','link','audio','clipitem']})
 else: print('XML merge unavailable without original xmeml')

