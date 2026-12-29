from native import *
def verify_base(p,state,b):
 check(state['verified'] and state['sub']==b['id'],'unverified base')
 ref=load(p['baseline'])
 a,z=state['anchor'],state['end']
 check(signature(ref,a,z,a)==signature(b,0,10**10),'base changed')
 check(frame(b['durationSeconds'])==z-a,'base length')
def blank_layer(p,lab,name,t):
 state=load(lab.project.parent/'native.json')
 base=lab.inspect(state['sub'],'base')
 verify_base(p,state,base)
 check(not base['videoTracks'][t-1]['clips'],'occupied layer')
 target=lab.duplicates(state['sub'],name)
 fresh=lab.inspect(target,'target')
 check(signature(base,0,10**10)==signature(fresh,0,10**10),'copy changed')
 return base,target

def benchmark(p):
 with Lab(p) as lab:
  lab.guard_host()
  d=lab.project.parent
  test=load(p['benchmark'])
  m=load(test['manifest'])
  sample=load(test['sample'])
  items={Path(x['mediaPath']):x['id'] for x in sample}
  rows=[r for r in m['clips'] if Path(r['path']) in items]
  check(len(rows)==len(items)>0 and len(rows)<=20,'sample size')
  gate(rows)
  t=rows[0]['track']
  check(all(r['track']==t and r['kind']=='caption' and sha(r['path'])==r['sha256'] for r in rows),'sample mismatch')
  base,target=blank_layer(p,lab,'MCP timing sample',t)
  clips=[dict(projectItemId=items[Path(r['path'])],trackIndex=t-1,time=float((r['startFrame']-m['anchor'])/RATE),sourceInPoint=0,sourceOutPoint=float((r['endFrame']-r['startFrame'])/RATE)) for r in rows]
  check(all(0<=c['time']<base['durationSeconds'] for c in clips),'out of scope')
  lab.write_once('benchmark','add_to_timeline_batch',dict(sequenceId=target,clips=clips))
  verify_sample(lab,base,target,rows,m,t)

def verify_sample(lab,base,target,rows,m,t):
 lab.guard_host()
 now=lab.inspect(target,'benchmark')
 actual=Counter((c['name'],frame(c['start']),frame(c['end'])) for c in now['videoTracks'][t-1]['clips'])
 want=Counter((Path(r['path']).name,r['startFrame']-m['anchor'],r['endFrame']-m['anchor']) for r in rows)
 now['videoTracks'][t-1]['clips']=[]
 check(signature(base,0,10**10)==signature(now,0,10**10),'base mismatch')
 check(actual==want,'placement mismatch')
 return actual.total()

def graphics_signature(m):
 return Counter((r['track'],Path(r['path']).name,r['startFrame']-m['anchor'],r['endFrame']-m['anchor']) for r in m['clips'])
def stage(p,assemble):
 from timeline import validate
 check(p['graphicsJob'].isalnum(),'job')
 job=ROOT/'jobs'/p['graphicsJob']
 validate(job)
 m=load(job/'manifest.json')
 with Lab(p) as lab:
  lab.guard_host()
  d=lab.project.parent
  state=load(d/'native.json')
  check(state.get('verified') and Path(load(job/'profile.json')['baseline']).resolve()==Path(p['baseline']).resolve(),'different source baseline')
  check(m['anchor']>=state['anchor'] and max(r['endFrame'] for r in m['clips'])<=state['end'],'out of range')
  def matching():
   return [v for v in lab.read('list_sequences')['sequences'] if v['name']==m['name']]
  matches=matching()
  if not matches:
   check(assemble is not None,'missing graphics, no writes during recovery')
   lab.write_once('import-'+m['job'],'import_fcp_xml',dict(filePath=str(job/'graphics.xml')))
   lab.guard_host()
   matches=matching()
  check(len(matches)==1,'missing or ambiguous import')
  seq=matches[0]
  check(int(seq['timebase'])==TICKS and (seq['width'],seq['height'])==(1080,1920),'settings')
  b=lab.inspect(seq['id'],'graphics')
  actual=Counter((i,c['name'],frame(c['start']),frame(c['end'])) for i,t in enumerate(b['videoTracks'],1) for c in t['clips'])
  check(actual==graphics_signature(m),'XML placements differ')
  check(not any(t.get('muted') and t['clips'] for t in b['videoTracks']),'muted graphics')
  check(not any(t['clips'] for t in b['audioTracks']),'unexpected audio')
  check(lab.read('check_offline_media')['offlineCount']==0,'offline media')
  print('Verified',actual.total(),seq,flush=True)
  save(d/('stage-'+m['job']+'.json'),seq)
  if assemble is None:
   return reconcile_review(lab,p,m,seq,state,b)
  if not assemble:return
  item=lab.read('find_project_item_by_name',dict(name=m['name'],type='sequence'))['items']
  check(len(item)==1 and item[0]['name']==m['name'],'ambiguous item')
  t=p['layer']
  base,target=blank_layer(p,lab,p['name']+' Review '+m['job'][-6:],t)
  start=m['anchor']-state['anchor']
  save(d/('target-'+m['job']+'.json'),dict(id=target,graphics=seq['id'],start=start,track=t))
  lab.write_once('nest-'+m['job'],'add_to_timeline_batch',dict(sequenceId=target,clips=[dict(projectItemId=item[0]['id'],trackIndex=t-1,time=float(start/RATE),linkAudio=False)]))
  lab.guard_host()
  now=lab.inspect(target,'assembled')
  rows=now['videoTracks'][t-1]['clips']
  check(len(rows)==1 and rows[0]['name']==m['name'],'missing nested layer')
  c=rows[0]
  print('Nested layer',c)
  check(frame(c['start'])==start and frame(c['end'])==start+frame(b['durationSeconds']) and frame(c['inPoint'])==0,'nested timing')
  now['videoTracks'][t-1]['clips']=[]
  check(signature(base,0,10**10)==signature(now,0,10**10),'base edit mismatch')
  save(d/('verified-'+m['job']+'.json'),dict(id=target,graphics=seq['id'],nested=c,matched=actual.total()))
  print('Verified standalone review',target)

def reconcile_review(lab,p,m,seq,state,b):
 d=lab.project.parent
 target=load(d/('target-'+m['job']+'.json'))
 check(target['graphics']==seq['id'],'different graphics')
 base=lab.inspect(state['sub'],'recheck-base')
 verify_base(p,state,base)
 now=lab.inspect(target['id'],'recheck-review')
 layer=now['videoTracks'][target['track']-1]
 check(not layer.get('muted') and len(layer['clips'])==1,'nested layer missing')
 c=layer['clips'][0]
 check(c['name']==m['name'] and frame(c['start'])==target['start']==m['anchor']-state['anchor'] and frame(c['end'])==target['start']+frame(b['durationSeconds']) and frame(c['inPoint'])==0,'nest mismatch')
 layer['clips']=[]
 check(signature(base,0,10**10)==signature(now,0,10**10),'underlying media changed')
 report=dict(review=target['id'],graphics=seq['id'],matched=len(m['clips']),status='verified',time=time.time())
 if p.get('benchmark'):
  test=load(p['benchmark'])
  sample=load(test['sample'])
  paths={Path(x['mediaPath']) for x in sample}
  batch=load(test['manifest'])
  rows=[r for r in batch['clips'] if Path(r['path']) in paths]
  actions=[json.loads(line) for line in lab.log.read_text().splitlines()]
  attempts=[x for x in actions if x['action']=='benchmark' and x['status']=='unknown']
  check(len(attempts)==1 and len(rows)==len(paths)>0,'ambiguous benchmark')
  report['verifiedBatch']=verify_sample(lab,base,attempts[0]['args']['sequenceId'],rows,batch,rows[0]['track'])
 lab.guard_host()
 save(d/('reconciled-'+uuid.uuid4().hex[:8]+'.json'),report)
 print(report)
