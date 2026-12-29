"""Read-only audit of a saved Premiere project and a reconstructed visual proof."""
import gzip,xml.etree.ElementTree as ET
from collections import Counter
from core import *
def proof(p):
 d=Path(p['project']).resolve().parent
 report=d/('audit-'+uuid.uuid4().hex[:8])
 report.mkdir()
 print(report)
 state=load(d/'native.json')
 verified=load(d/('verified-'+p['graphicsJob']+'.json'))
 root=ET.parse(gzip.open(p['project'])).getroot()
 index={e.get('ObjectID') or e.get('ObjectUID'):e for e in root}
 def ref(e):return index[e.get('ObjectRef') or e.get('ObjectURef')]
 files={Path(e.findtext('ActualMediaFilePath')):e for e in root if e.tag=='Media' and e.findtext('ActualMediaFilePath')}
 results={}
 for job in p.get('referenceJobs',[])+[p['graphicsJob']]:
  manifest=load(ROOT/'jobs'/job/'manifest.json')
  stats=Counter()
  for c in manifest['clips']:
   path=Path(c['path'])
   check(path.is_file() and path in files,path.name)
   stream=ref(files[path].find('VideoStream'))
   props=tuple(stream.findtext(k) for k in ['FrameRect','FrameRate','AlphaType','IgnoreAlpha'])
   check(props[:2]==('0,0,1080,1920',str(TICKS)) and props[2]=='1' and props[3]!='true','media interpretation')
   stats[props]+=1
  results[job]=str(stats)
  print(job,stats)
 def inspect(uid,kind,lo,hi):
  seq=index[uid]
  group=ref(seq.findall('TrackGroups/TrackGroup/Second')[kind])
  track=ref(group.find('.//Track'))
  found=[]
  for t in track.findall('./ClipTrack/ClipItems/TrackItems/TrackItem'):
   c=ref(t)
   start=int(c.findtext('.//Start'))/TICKS
   if not lo<=round(start)<hi:continue
   item=ref(c.find('.//SubClip'))
   clip=ref(item.find('Clip'))
   chain=ref(c.find('.//Components'))
   effects=[]
   for f in chain.findall('.//Component'):
    component=ref(f)
    params={ref(v).findtext('Name'):[ref(v).findtext(k) for k in ['StartKeyframe','Keyframes','IsTimeVarying']] for v in component.findall('.//Param')}
    effects.append((component.findtext('MatchName'),component.findtext('.//Bypass'),params))
   found.append(dict(start=round(start)-lo,end=round(int(c.findtext('.//End'))/TICKS)-lo,master=item.find('MasterClip').get('ObjectURef'),source=item.findtext('Name'),channel=item.findtext('OrigChGrp'),points=[int(clip.findtext('.//'+k)) for k in ['InPoint','OutPoint']],effects=effects))
  return sorted(found,key=lambda x:x['start'])
 a,z=state['anchor'],state['end']
 output=[]
 for kind in [0,1]:
  source=inspect(p['sequence'],kind,a,z)
  edit=inspect(verified['id'],kind,0,z-a)
  print(kind,len(edit),'match',source==edit)
  save(report/f'track{kind}.json',dict(source=source,review=edit))
  output.append(edit)
 links=index[verified['id']].findall('.//Links/Link')
 print('links',len(links))
 save(report/'summary.json',dict(media=results,links=len(links),project=sha(p['project'])))
 sheet(report,output[0],manifest,files,a)
 for kind in [0,1]:
  r=load(report/f'track{kind}.json')
  check(r['source']==r['review'] and r['source'],'source or effects mismatch')
 check(len(links)==len(output[0]),'links')
def sheet(report,video,m,files,a):
 import cv2
 from PIL import ImageDraw
 from photo_motion import frame_at
 streams={}
 rows=m['clips']
 points=[]
 for clip in video:
  caps=[r for r in rows if r['kind']=='caption' and clip['start']<=r['startFrame']-a<clip['end']]
  if caps and (len(video)<=6 or len(caps)>30):
   points.append(caps[len(caps)//2]['startFrame'])
 for cue in rows:
  if cue['kind']!='caption':points.append((cue['startFrame']+cue['endFrame'])//2)
 points.sort()
 count=(len(points)+3)//4
 canvas=Image.new('RGB',(1000,50+count*469),'#10161f')
 draw=ImageDraw.Draw(canvas)
 font=ImageFont.truetype(str(cap.FONT),17)
 draw.text((12,10),'REVIEW    /    Source reconstruction    +    overlays     |     local frames',font=font,fill='#eacc1c')
 for i,f in enumerate(points):
  clip=next(c for c in video if c['start']<=f-a<c['end'])
  at=clip['points'][0]/254016000000+float((f-a-clip['start'])/RATE)
  if clip['source'] not in streams:
   src=[path for path in files if path.name==clip['source'] and path.is_file()]
   check(len(src)==1,'ambiguous video')
   streams[clip['source']]=cv2.VideoCapture(str(src[0]))
  stream=streams[clip['source']]
  stream.set(cv2.CAP_PROP_POS_MSEC,at*1000)
  ok,im=stream.read()
  check(ok,'cannot decode preview')
  motion=next(e[2] for e in clip['effects'] if e[0]=='AE.ADBE Motion')
  scale=float(motion['Scale'][0].split(',')[1])/100
  px,py=map(float,motion['Position'][0].split(',')[1].split(':'))
  base=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
  w,h=base.size
  x,y=w/2-1080*px/scale,h/2-1920*py/scale
  base=base.crop((x,y,x+1080/scale,y+1920/scale)).resize((1080,1920)).convert('RGBA')
  for r in sorted(rows,key=lambda r:r['track']):
   if r['startFrame']<=f<r['endFrame']:base=Image.alpha_composite(base,frame_at(r,f-r['startFrame']) if 'motion' in r else Image.open(r['path']))
  left,top=10+i%4*250,46+i//4*469
  canvas.paste(base.resize((230,409)),(left,top))
  draw.text((left,top+414),f'F {f-a}    /    {float((f-a)/RATE):.2f} s',font=font,fill='white')
 for stream in streams.values(): stream.release()
 canvas.save(report/'review.jpg',quality=94)
