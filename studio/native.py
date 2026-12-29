"""Disposable-project validation. Never save, export or close a project."""
from core import *
from bridge import Session,transport,SERVER,TEMP
from collections import Counter
def signature(b,a,z,offset=0):
 result=Counter()
 for kind in ('videoTracks','audioTracks'):
  for i,t in enumerate(b[kind]):
   for c in t['clips']:
    s,e=frame(c['start']),frame(c['end'])
    if e<=a or s>=z: continue
    check(a<=s<e<=z,'boundary slices existing edit')
    result[(kind,i,c['name'],s-offset,e-offset,frame(c['inPoint']),frame(c['outPoint']))]+=1
 return result

class Lab(Session):
 def __init__(self,p):
  transport.NODE=shutil.which('node')
  transport.SERVER=str(SERVER)
  transport.TEMP=str(TEMP)
  super().__init__()
  self.p=p
  self.project=Path(p['project']).resolve()
  check(self.project.is_relative_to(ROOT/'jobs') and self.project.suffix=='.prproj','sandbox copy only')
  self.log=self.project.parent/'requests.jsonl'
 def guard_host(self):
  info=self.read('verify_premiere_connection')
  check(info.get('success') and Path(info['project']['path']).resolve()==self.project,'wrong active project')
 def write_once(self,action,name,args):
  check(name in ('duplicate_sequence','set_sequence_in_out_points','create_subsequence','add_to_timeline_batch','import_fcp_xml','rename_sequence'),'unsupported')
  if name not in ('duplicate_sequence','import_fcp_xml'):
   check(args.get('sequenceId') and args['sequenceId']!=self.p['sequence'],'source forbidden')
  self.guard_host()
  with self.mutex:
   if self.log.exists():
    check(not any(json.loads(line)['action']==action for line in self.log.read_text().splitlines()),'already attempted, inspect before proceeding')
   def event(status,**kw):
    with self.log.open('a') as f:
     print(json.dumps(dict(action=action,name=name,status=status,at=time.time(),**kw)),file=f,flush=True)
     os.fsync(f.fileno())
   event('unknown',args=args)
   t=time.monotonic()
   result=self.session.request('tools/call',dict(name=name,arguments=args),timeout=100)
   data=json.loads(transport.text_of(result))
   elapsed=round(time.monotonic()-t,3)
   event('response',elapsed=elapsed,data=data)
   print(action,elapsed,str(data)[:320],flush=True)
   if not data.get('success') or result.get('isError'):
    if name in ('import_fcp_xml','add_to_timeline_batch') and not data.get('userActionRequired') and data.get('retry') is not False:
     print('Uncertain outcome. Reconcile without replay.')
    else: raise ValueError(data.get('nextStep','inspect response'))
   return data
 def inspect(self,id,label):
  b=self.read('get_full_sequence_info',dict(sequenceId=id))['data']
  check(b['id']==id,'wrong sequence')
  save(self.project.parent/(label+'-'+uuid.uuid4().hex[:6]+'.json'),b)
  return b
 def duplicates(self,src,name,clear=False):
  before={s['id'] for s in self.read('list_sequences')['sequences']}
  check(src in before,'source unavailable')
  result=self.write_once(name,'duplicate_sequence',dict(sequenceId=src,newName=name,clearContents=clear))
  after=self.read('list_sequences')['sequences']
  candidates=[s['id'] for s in after if s['id'] not in before and s['name']==name]
  check(len(candidates)==1 and candidates[0]==result['newSequenceId'],'verify clone manually')
  return candidates[0]
def native(p):
 b=baseline(p)
 runs=mapper.audio_runs(b)
 ids=mapper.parse_runs(p['runs'],len(runs))
 check(ids==list(range(min(ids),max(ids)+1)),'contiguous range required')
 a,z=frame(runs[min(ids)-1][0]['start']),frame(runs[max(ids)-1][-1]['end'])
 expected=signature(load(p['baseline']),a,z,a)
 check(expected,'empty scope')
 out=Path(p['project']).parent/'native.json'
 check(not out.exists(),'existing plan')
 with Lab(p) as lab:
  lab.guard_host()
  if p.get('copyEvidence'):
   evidence=p['copyEvidence']
   check(sha(lab.project)==evidence['sha256'],'copy changed')
   live=load(evidence['snapshot'])
   check(live['id']==p['sequence'] and signature(live,0,10**10)==signature(load(p['baseline']),0,10**10),'late snapshot mismatch')
   info=[v for v in lab.read('list_sequences')['sequences'] if v['id']==live['id']]
   check(len(info)==1 and frame(info[0]['duration'])==frame(live['durationSeconds']) and int(info[0]['timebase'])==TICKS,'sequence changed')
  else:
   live=lab.inspect(p['sequence'],'copy')
  check(signature(live,a,z,a)==expected,'disk copy differs from live edit')
  clone=lab.duplicates(p['sequence'],p['name']+' Range')
  state=dict(anchor=a,end=z,clone=clone)
  save(out,state)
  lab.write_once('range','set_sequence_in_out_points',dict(sequenceId=clone,inPoint=float(a/RATE),outPoint=float(z/RATE)))
  boundaries=lab.read('get_sequence_in_out_points',dict(sequenceId=clone))
  print(boundaries)
  check((frame(boundaries['inPoint']),frame(boundaries['outPoint']))==(a,z),'in/out mismatch')
  sub=lab.write_once('extract','create_subsequence',dict(sequenceId=clone,ignoreTrackTargeting=True))['sequenceId']
  check(sub and sub not in (p['sequence'],clone),'unexpected sequence')
  state.update(sub=sub)
  save(out,state)
  actual=lab.inspect(sub,'sub')
  check(signature(actual,0,10**10)==expected,'source trims, tracks or gaps differ')
  state.update(verified=True)
  save(out,state)
  print('Verified native edits',len(expected),state)
