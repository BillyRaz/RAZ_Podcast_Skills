"""Local second opinion on selected source ranges. No cache replacement."""
from core import *
import wave
def review(p):
 import numpy as np
 cfg=p['reviewASR']
 runs=mapper.audio_runs(baseline(p))
 selected=mapper.parse_runs(p['runs'],len(runs))
 old=load(p['asr'])
 check(old['segments'],'empty primary cache')
 output=ROOT/'jobs'/('asr'+time.strftime('%Y%m%d%H%M%S'))
 output.mkdir()
 print(output)
 model=Path(cfg['model'])
 check(model.is_dir(),'local model missing')
 dll=os.add_dll_directory(cfg['cuda'])
 os.environ['PATH']=cfg['cuda']+os.pathsep+os.environ['PATH']
 from faster_whisper import WhisperModel
 start=time.monotonic()
 worker=WhisperModel(str(model),device='cuda',compute_type='int8_float16',local_files_only=True,cpu_threads=4)
 if cfg.get('media'):
  import subprocess
  source=Path(cfg['media'])
  check(source.is_file() and all(c['name']==source.name for i in selected for c in runs[i-1]),'mismatched recording')
  wav=output/'audio.wav'
  subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-i',str(source),'-map','0:a:0','-ac','1','-ar','16000','-c:a','pcm_s16le',str(wav)],check=True)
  cfg['wav']=str(wav)
 with wave.open(cfg['wav'],'rb') as f:
  check((f.getframerate(),f.getnchannels(),f.getsampwidth())==(16000,1,2),'expected mono PCM16 16k')
  for i in selected:
   result=[]
   spans=[]
   for clip in runs[i-1]:
    if spans and spans[-1]['name']==clip['name'] and abs(spans[-1]['outPoint']-clip['inPoint'])<0.0001:
     spans[-1]['outPoint']=clip['outPoint']
    else: spans.append(dict(clip))
   if cfg.get('windows'):
    windows=cfg['windows'][str(i)]
    check(all(any(c['inPoint']<=a<z<=c['outPoint'] for c in spans) for a,z in windows),'outside range')
    spans=[dict(inPoint=a,outPoint=z) for a,z in windows]
   for c in spans:
    a=round(c['inPoint']*16000)
    z=round(c['outPoint']*16000)
    f.setpos(a)
    audio=np.frombuffer(f.readframes(z-a),dtype='<i2').astype(np.float32)/32768
    check(len(audio)==z-a,'truncated audio')
    segments,_=worker.transcribe(audio,language=cfg.get('language',{}).get(str(i),'ur'),beam_size=5,word_timestamps=True,vad_filter=False,condition_on_previous_text=False,temperature=0.0)
    for seg in segments:
     result.append(dict(text=seg.text,words=[dict(w=w.word,s=round(w.start+a/16000,4),e=round(w.end+a/16000,4),p=round(w.probability,3)) for w in seg.words]))
   save(output/f'{i}.json',dict(segments=result,elapsed=time.monotonic()-start))
   print(i,len(result),time.monotonic()-start,flush=True)
