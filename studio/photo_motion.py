"""Lossless, silent RGBA timeline overlays from local original photos."""
from pathlib import Path
import subprocess,json
import numpy as np
import cv2
from PIL import Image,ImageOps

def settings(r):
 n=r['endFrame']-r['startFrame']
 a,b,shift,fade=r['motion']
 if not (1<=a<=b<=3 and abs(shift)<=0.2 and 0<fade*2<n):
  raise ValueError('invalid photo motion')
 return n,a,b,shift,fade

def render(r,out):
 n,a,b,shift,fade=settings(r)
 with Image.open(r['path']) as im:
  rgb=np.asarray(ImageOps.exif_transpose(im).convert('RGB'))
 h,w=rgb.shape[:2]
 cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','rgba','-video_size','1080x1920','-framerate','30000/1001','-i','pipe:0','-an','-c:v','qtrle','-pix_fmt','argb','-video_track_timescale','30000',str(out)]
 rgba=np.empty((1920,1080,4),dtype=np.uint8)
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
  for i in range(n):
   t=i/(n-1)
   scale=max(1080/w,1920/h)*(a+(b-a)*t)
   x=540-scale*w/2
   y=min(0,max(1920-scale*h,960-scale*h/2+shift*1920*t))
   rgba[:,:,:3]=cv2.warpAffine(rgb,np.float64([[scale,0,x],[0,scale,y]]),(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
   rgba[:,:,3]=round(255*min(1,i/fade,(n-1-i)/fade))
   process.stdin.write(rgba.tobytes())
  process.stdin.close()
  if process.wait(): raise RuntimeError('overlay encode failed')
def probe(r):
 n,*_=settings(r)
 s=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',r['path']]))['streams']
 if len(s)!=1 or (s[0]['width'],s[0]['height'],s[0]['pix_fmt'],s[0]['avg_frame_rate'],int(s[0]['nb_frames']))!=(1080,1920,'argb','30000/1001',n):
  raise ValueError('unexpected overlay stream')
def frame_at(r,index):
 raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(index*1001/30000),'-i',r['path'],'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','pipe:1'])
 return Image.frombytes('RGBA',(1080,1920),raw)
