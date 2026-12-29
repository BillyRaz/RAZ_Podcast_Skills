import json,sys,os,hashlib,time,uuid,shutil,msvcrt
from pathlib import Path
from fractions import Fraction
from PIL import Image, ImageFont
import roman_urdu_converter as roman, generate_day4_captions as cap, map_day4_words as mapper
from contextlib import contextmanager
load=mapper.load
ROOT=Path(__file__).resolve().parents[1]
RATE=Fraction(30000,1001)
TICKS=254016000000//30000*1001
def frame(t): return round(Fraction(str(t))*RATE)
cap.frame=frame
def check(ok,msg):
 if not ok: raise ValueError(str(msg))
def save(p,x):
 p=Path(p)
 tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
 tmp.write_text(json.dumps(x,ensure_ascii=False,indent=1),encoding='utf8')
 tmp.replace(p)
def sha(p):
 with open(p,'rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
@contextmanager
def lock(path):
 with open(path,'a+b') as f:
  f.seek(0)
  msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  try: yield
  finally:
   f.seek(0)
   msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def png(p):
 with Image.open(p) as im:
  check((im.format,im.mode,im.size)==('PNG','RGBA',(1080,1920)),p)
  a=im.getchannel('A')
  check(a.getextrema()==(0,255),f'alpha {p}')
  return a.getbbox()
def gate(rows):
 seen=set()
 ends={}
 for r in sorted(rows,key=lambda x:x['startFrame']):
  t,s,e=r['track'],r['startFrame'],r['endFrame']
  check(all(type(i)==int for i in (t,s,e)) and 1<=t<=64 and e>s>=ends.get(t,0),f"overlap or invalid interval {r}")
  check(r['id'] and r['id'] not in seen,'duplicate cue '+r['id'])
  seen.add(r['id'])
  ends[t]=e
def cues(p):
 raw=load(p['cues']) if p.get('cues') else []
 if isinstance(raw,dict): raw=[c for g in raw['reel_groups'] for c in g['cues']]
 if p.get('runs'):
  runs=mapper.audio_runs(baseline(p))
  selected=mapper.parse_runs(p['runs'],len(runs))
  raw=[c for c in raw if c.get('run') is None or int(c['run']) in selected]
 return [dict(id=c['cue_id'],kind=c.get('kind','context'),track=p['tracks'][c.get('kind','context')],startFrame=c['startFrame'],endFrame=c['endFrame'],path=str(Path(c.get('path') or Path(p.get('images','.'))/(c['cue_id']+'.png')).resolve()),subject=c.get('subject',''),**({'motion':c['motion']} if 'motion' in c else {})) for c in raw if c.get('enabled',True)]
def baseline(p):
 b=load(p['baseline']) if p.get('baseline') else None
 if b:
  check(b['id']==p['sequence'] and (b['width'],b['height'])==(1080,1920),'sequence mismatch')
  check(1<=p['audio']<=len(b['audioTracks']),'audio track')
  b['audioTracks']=[b['audioTracks'][p['audio']-1]]
 return b
def convert(p,d):
 b=baseline(p)
 if p.get('runs'):
  raw=mapper.map_raw_words(b,load(p['asr']),p['runs'],p.get('skipCovered',[]),p['tracks']['caption'])[0]
 else: raw=load(p['words'])
 src=roman.normalize_input(raw)
 import math
 check(all(math.isfinite(w['start']) and math.isfinite(w['end']) and w['start']>=0 for w in src),'invalid timing')
 check(all(x['start']<=y['start'] for x,y in zip(src,src[1:])),'unsorted transcript')
 save(d/'source.json',src)
 m=roman.load_mapping(p['mapping'])
 m['token_map'].update(p.get('dictionary',{}))
 unknown=set()
 missing=set()
 for w in src:
  token=w['urdu']
  if token not in m['token_map']:
   if token.isascii(): m['token_map'][token]=token.upper()
   else:
    missing.add(token)
    m['token_map'][token]='REVIEW'
  if token in missing: unknown.add(w['id'])
 words=roman.convert_words(src,m)
 by={x['id']:x for x in src}
 for w in words:
  ids=w['source_word_ids']
  w['original']=' '.join(by[i]['urdu'] for i in ids)
  w['review']=bool(unknown.intersection(ids) and w['text']=='REVIEW')
  edit=p.get('edits',{}).get(str(w['id']))
  if edit:
   check(edit['original']==w['original'],'stale edit')
   w.update(text=edit['text'].strip().upper(),review=False)
 save(d/'roman.json',words)
 return words
def stamp(t):
 ms=round(t*1000)
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def plan(p,d):
 check(p['fps']==str(RATE) and p['origin'] in ('absolute','relative') and p['display'] in ('DF','NDF'),'profile')
 check(len(set(p['tracks'].values()))==len(p['tracks']),'layers need distinct tracks')
 words=load(d/'roman.json')
 check(words and not any(w['review'] for w in words),'review unknown words in roman.json')
 check(all(w['text'].isascii() and w['text'].strip() and w['text'].isprintable() and w['start']>=0 and w['end']>w['start'] for w in words),'text or timing')
 groups=cap.build_groups(words)
 t=p['tracks']['caption']
 b=baseline(p)
 records=cap.plan_records(groups,[])
 check(records,'no caption frames')
 rows=cues(p)
 for r in rows:
  if 'motion' in r:
   import photo_motion
   photo_motion.settings(r)
   with Image.open(r['path']) as im: im.verify()
  else: png(r['path'])
 rows.extend(dict(**r,track=t,kind='caption',id=f'C{i:05}') for i,r in enumerate(records))
 gate(rows)
 if b:
  if p.get('runs'):
   runs=mapper.audio_runs(b)
   selected=mapper.parse_runs(p['runs'],len(runs))
   ranges=[(frame(runs[i-1][0]['start']),frame(runs[i-1][-1]['end'])) for i in selected]
   for r in rows:
    check(any(a<=r['startFrame']<r['endFrame']<=z for a,z in ranges),f"outside selected runs, remove or trim cue {r['id']}")
  intervals={t:[(frame(c["start"]),frame(c["end"])) for c in tr["clips"]] for t,tr in enumerate(b["videoTracks"],1)}
  for r in rows:
   check(r['track'] in intervals,'track absent from snapshot')
   for start,end in intervals[r["track"]]:
    check(start>=r["endFrame"] or end<=r["startFrame"],f"baseline conflict {r['id']}")
 save(d/'plan.json',rows)
 return groups,rows
def build(p,d,action):
 start=time.monotonic()
 def log(state,**kw):
  obj=dict(state=state,elapsed=round(time.monotonic()-start,3),at=time.time(),**kw)
  save(d/'status.json',obj)
  with (d/'events.jsonl').open('a') as f: print(json.dumps(obj),file=f)
  print(d.name,json.dumps(obj),flush=True)
 with lock(d/'job.lock'):
  check(not (d/'graphics.xml').exists(),'already exported')
  try:
   log('checking')
   keys=['mapping','baseline']+([] if action=='convert' else ['cues'])+(['asr'] if p.get('runs') else ['words'])
   hashes={k:sha(p[k]) for k in keys if p.get(k)}
   hashes["engine"]=[sha(Path(__file__).parent/x) for x in ("core.py","generate_day4_captions.py","roman_urdu_converter.py","caption_text_validator.py","map_day4_words.py","timeline.py","photo_motion.py")]
   hashes["font"]=sha(cap.FONT)
   hashes['profile']=sha(d/'profile.json')
   if action!='convert': hashes['assets']=[sha(c['path']) for c in cues(p)]
   if action=='convert': save(d/'conversion.json',hashes)
   elif (d/'conversion.json').exists() and not (d/'inputs.json').exists():
    check(all(hashes.get(k)==v for k,v in load(d/'conversion.json').items()),'conversion inputs changed')
    save(d/'inputs.json',hashes)
   elif (d/'inputs.json').exists(): check(hashes==load(d/'inputs.json'),'inputs changed, start new job')
   else: save(d/'inputs.json',hashes)
   words=convert(p,d)
   check(ImageFont.truetype(str(cap.FONT),76).getname()==('Segoe UI','Black Italic'),'font identity')
   if not any(w['review'] for w in words):
    cap.preflight_words(d/'roman.json',d/'source.json')
    write_text_exports(d,words)
   log('converted',words=len(words),review=sum(w['review'] for w in words))
   if action=='convert': return
   groups,rows=plan(p,d)
   used={(r['group'],r['active']) for r in rows if r['kind']=='caption'}
   save(d/'short_words.json',[w['id'] for gi,g in enumerate(groups) for wi,w in enumerate(g) if (gi,wi) not in used])
   log('planned',total=len(rows),captions=sum(r['kind']=='caption' for r in rows))
   if action=='dry': return
   session=uuid.uuid4().hex[:8]
   for i,r in enumerate(rows):
    if (d/'STOP').exists():
     log('paused',verified=i,pending=len(rows)-i)
     return
    meta=d/(str(i)+'.ok.json')
    if meta.exists():
     old=load(meta)
     check(all(old.get(k)==v for k,v in r.items() if k!='path'),'plan changed')
     check(sha(old['path'])==old['sha256'],'checkpoint media changed')
     r.update(old)
    else:
     if r['kind']=='caption':
      g=r['group']
      dest=d/('media-'+session)
      cap.PREFIX='RAZ_'+d.name+'_'+r['id']+'_'
      r['path']=cap.render([groups[g]],[dict(r,group=0)],dest)[0]['path']
     elif 'motion' in r:
      import photo_motion
      out=d/('RAZ_'+d.name+'_'+str(i)+'_'+session+'.mov')
      photo_motion.render(r,out)
      check(sha(r['path'])==hashes['assets'][i],'photo changed')
      r.update(original=r['path'],path=str(out.resolve()),sourceHash=hashes['assets'][i])
      photo_motion.probe(r)
     else:
      out=d/('RAZ_'+d.name+'_'+str(i)+'.png')
      if out.exists(): out=d/(uuid.uuid4().hex+'.png')
      with open(out,'xb') as target: target.write(Path(r['path']).read_bytes())
      r['path']=str(out.resolve())
     if 'motion' not in r: box=png(r['path'])
     if r['kind']=='caption': check(box[0]>0 and box[2]<1080 and box[3]<1920,'caption clipped')
     r['sha256']=sha(r['path'])
     save(meta,r)
     if r['kind']!='caption' and 'motion' not in r: check(r['sha256']==hashes['assets'][i],'asset changed during copy')
    if i%25==0: log('rendering',verified=i+1,pending=len(rows)-i-1)
    if action=='preview' and r['kind']=='caption':
     log('preview',path=r['path'])
     return
   check(all(sha(p[k])==hashes[k] for k in keys if p.get(k)),'input changed during render')
   from timeline import export
   export(p,d,rows)
   log('offline-complete',verified=len(rows),pending=0,bridgeCalls=0)
  except BaseException as e:
   log('failed',error=str(e)[:400])
   raise

def write_text_exports(d,words):
 (d/'roman.txt').write_text(' '.join(w['text'] for w in words),encoding='utf8')
 (d/'roman.srt').write_text(''.join(f"{i}\n{stamp(w['start'])} --> {stamp(w['end'])}\n{w['text']}\n\n" for i,w in enumerate(words,1)),encoding='utf8')
