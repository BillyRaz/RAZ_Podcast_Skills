from core import *
import subprocess,threading,importlib.util
import premiere_mcp as transport
TEMP=Path(os.getenv('PREMIERE_TEMP_DIR',Path(os.environ['LOCALAPPDATA'])/'Temp/premiere-mcp-bridge'))
SERVER=Path(os.getenv('RAZ_MCP',Path(os.environ['APPDATA'])/'npm/node_modules/adobe-premiere-pro-mcp/dist/index.js'))
def health(beat,now):
 if not beat.get('started') or not 0<=now-beat['t']<=2500: return 'disconnected'
 if not beat.get('scriptOkAt') or not 0<=now-beat['scriptOkAt']<4500: return 'degraded'
 return 'busy' if beat.get('pending') else 'connecting'
def observe():
 try:
  b=load(TEMP/'bridge-heartbeat.json')
  b['pending']=len(list(TEMP.glob('command-*.json')))
  return health(b,time.time()*1000)
 except (OSError,ValueError,KeyError,TypeError): return 'disconnected'
def reconcile(want,actual,fresh=False):
 if not fresh: return 'unknown'
 matches=[r for r in actual if r['track']==want['track'] and r['startFrame']<want['endFrame'] and r['endFrame']>want['startFrame']]
 if sum(r['identity']==want['identity'] for r in actual)==1 and len(matches)==1 and all(matches[0][k]==want[k] for k in ('track','startFrame','endFrame','identity')): return 'verified'
 return 'conflict' if matches or any(r['identity']==want['identity'] for r in actual) else 'absent'
class Session:
 def __init__(self,factory=transport.MCP,observe=observe):
  self.factory,self.observe=factory,observe
  self.state='disconnected'
  self.session=None
  self.mutex=threading.Lock()
 def __enter__(self):
  self.guard=lock(ROOT/'bridge.lock')
  self.guard.__enter__()
  return self
 def __exit__(self,*exc):
  try:
   if self.session: self.session.close()
  finally:
   self.state='disconnected'
   self.guard.__exit__(*exc)
   del self.guard
   self.session=None
 def read(self,name,args=None):
  check(hasattr(self,'guard'),'session lock required')
  check(name in ('verify_premiere_connection','list_sequences','get_active_sequence','get_full_sequence_info','get_sequence_settings','get_sequence_in_out_points','find_project_item_by_name','check_offline_media','get_footage_interpretation'),'read only')
  with self.mutex:
   for attempt in range(2):
    self.state=self.observe()
    if self.state in ('busy','degraded') and attempt==0:
     for _ in range(10):
      time.sleep(.5)
      self.state=self.observe()
      if self.state=='connecting': break
    check(self.state=='connecting',self.state)
    begin=time.monotonic()
    try:
     if not self.session: self.session=self.factory()
     self.state='busy'
     res=self.session.call(name,{'launchIfNeeded':False} if name.startswith('verify') else args or {},timeout=120 if name=='get_full_sequence_info' else 15)
     data=json.loads(transport.text_of(res))
     if res.get('isError') or isinstance(data,dict) and (data.get('success') is False or data.get('error')):
      raise RuntimeError(data.get('nextStep','host rejected read') if isinstance(data,dict) else 'host rejected read')
     self.state='ready'
     return data
    except TimeoutError:
     self.state='degraded'
     if attempt: raise
     time.sleep(.4)
    except Exception:
     self.state='degraded'
     raise
    finally:
     print(json.dumps(dict(call=name,attempt=attempt+1,state=self.state,seconds=round(time.monotonic()-begin,3),request=getattr(self.session,'_id',None))))
def probe():
 transport.NODE=shutil.which('node')
 transport.SERVER=str(SERVER)
 transport.TEMP=str(TEMP)
 with Session() as s:
  data=s.read('verify_premiere_connection')
  check(data.get('success') is True,'readiness unconfirmed')
  print(data.get('activeSequence'))
  info=s.read('list_sequences')
  print('Sequence response received',type(info).__name__)
def doctor():
 print(sys.executable,sys.version)
 for name in ('PIL','cv2','faster_whisper','whisper','PySide6'):
  print(name, bool(importlib.util.find_spec(name)))
 for name in ('node','ffmpeg','ollama','lms'): print(name,shutil.which(name))
 print('MCP',load(SERVER.parents[1]/'package.json')['version'] if SERVER.exists() else 'missing',observe(),'passive only')
 print('responses',len(list(TEMP.glob('response-*.json'))))
 print('font',ImageFont.truetype(str(cap.FONT),76).getname(),'ASCII',set(range(32,127))<=cap.V.font_codepoints(cap.FONT))
 if not os.getenv('RAZ_VECTOR'): return
 v=Path(os.environ['RAZ_VECTOR'])
 env=dict(os.environ,RAZ_CAIRO_BIN=os.getenv('RAZ_CAIRO_BIN','C:/msys64/mingw64/bin'))
 env['PATH']=env['RAZ_CAIRO_BIN']+os.pathsep+env['PATH']
 worker=v/'.venv/Scripts/python.exe'
 print('Vector',worker,worker.exists())
 if worker.exists():
  res=subprocess.run([worker,'-B','-c',"""import os,sys,io
dll=os.add_dll_directory(os.environ['RAZ_CAIRO_BIN'])
import cairosvg
from core.scene import Scene
from exporters.svg import export_svg
from PIL import Image
data=cairosvg.svg2png(bytestring=b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="4" height="4"/></svg>')
assert Image.open(io.BytesIO(data)).getchannel('A').getextrema()==(0,255)
print(sys.version,'SVG transparent OK',flush=True)"""],cwd=v/'engines/vector_studio_v2',env=env,timeout=20)
  check(res.returncode==0,'vector worker failed')



def snapshot():
 transport.NODE=shutil.which('node')
 transport.SERVER=str(SERVER)
 transport.TEMP=str(TEMP)
 d=ROOT/'jobs'/('snapshot'+time.strftime('%Y%m%d%H%M%S'))
 d.mkdir()
 print(d,flush=True)
 with Session() as s:
  info=s.read('verify_premiere_connection')
  check(info.get('success') is True,'readiness')
  save(d/'host.json',info)
  target={'sequenceId':info['activeSequence']['id']}
  settings=s.read('get_sequence_settings',target)['settings']
  save(d/'settings.json',settings)
  data=s.read('get_full_sequence_info',target)['data']
  check(data['id']==target['sequenceId'],'sequence changed')
  save(d/'baseline.json',data)
  print(len(mapper.audio_runs(data)), 'audio runs')

def compare(profile):
 from collections import Counter
 transport.NODE=shutil.which('node')
 transport.SERVER=str(SERVER)
 transport.TEMP=str(TEMP)
 d=ROOT/'jobs'/('compare'+time.strftime('%Y%m%d%H%M%S'))
 d.mkdir()
 print(d,flush=True)
 with Session() as s:
  info=s.read('verify_premiere_connection')
  check(Path(info['project']['path'])==Path(profile['project']),'wrong project')
  settings=s.read('get_sequence_settings',{'sequenceId':profile['sequence']})['settings']
  save(d/'settings.json',settings)
  b=s.read('get_full_sequence_info',{'sequenceId':profile['sequence']})['data']
  save(d/'baseline.json',b)
  check(b['id']==profile['sequence'] and settings['sequenceID']==b['id'],'wrong sequence')
  check(int(settings['timebase'])==TICKS and (settings['width'],settings['height'])==(1080,1920),'format')
 m=load(profile['manifest'])
 want=Counter((r['track'],Path(r['path']).name,r['startFrame']-m['anchor'],r['endFrame']-m['anchor']) for r in m['clips'])
 got=Counter((i,c['name'],frame(c['start']),frame(c['end'])) for i,t in enumerate(b['videoTracks'],1) for c in t['clips'])
 report=dict(expected=want.total(),actual=got.total(),missing=list((want-got).elements()),extra=list((got-want).elements()))
 save(d/'comparison.json',report)
 print('actual',got.total(),'matched',(want&got).total(), 'track counts',[len(t['clips']) for t in b['videoTracks']])
 check(want==got,'manifest mismatch')

