import os,sys,uuid,argparse
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('studio').resolve()))
from core import *
def main():
 if sys.argv[1:2]==['longform']:
  import subprocess
  args=sys.argv[2:]
  script='tags.py' if args[:1]==['tags'] else 'longform.py'
  if script=='tags.py': args=args[1:]
  raise SystemExit(subprocess.call([sys.executable,str(Path('tools/longform')/script),*args]))
 a=argparse.ArgumentParser(epilog='Landscape tools: app.py longform --help or app.py longform tags --help')
 a.add_argument('action',choices='doctor dry run convert preview status pause resume validate planner reconcile proof stage assemble combine benchmark native review-asr compare snapshot probe'.split())
 a.add_argument('--profile',default='profile.json')
 a.add_argument('--job')
 args=a.parse_args()
 op=args.action
 if op in ('doctor','probe','snapshot'):
  import bridge
  return getattr(bridge,op)()
 if op=='review-asr':
  from listen import review
  return review(load(args.profile))
 if op in ('stage','assemble','reconcile'):
  from assembly import stage
  return stage(load(args.profile),None if op=='reconcile' else op=='assemble')
 if op=='proof':
  from proof import proof
  return proof(load(args.profile))
 if op=='benchmark':
  from assembly import benchmark
  return benchmark(load(args.profile))
 if op=='combine':
  from consensus import combine
  return combine(load(args.profile))
 if op=='native':
  from native import native
  return native(load(args.profile))
 if op=='compare':
  from bridge import compare
  return compare(load(args.profile))
 if op=='planner':
  from timeline import planner
  return planner(load(args.profile))
 if op in ('status','pause','resume','validate'):
  check(args.job and args.job.isalnum(),'job ID required')
  d=ROOT/'jobs'/args.job
  if op=='status': return print(load(d/'status.json'))
  if op=='pause': return (d/'STOP').touch()
  if op=='validate':
   from timeline import validate
   return validate(d)
  check(not (d/'graphics.xml').exists(),'already exported, validate instead')
  (d/'STOP').unlink(missing_ok=True)
 else:
  d=ROOT/'jobs'/(time.strftime('%Y%m%d%H%M%S')+uuid.uuid4().hex[:6])
  d.mkdir(parents=True)
  save(d/'profile.json',load(args.profile))
 build(load(d/'profile.json'),d,op)
if __name__=='__main__': main()
