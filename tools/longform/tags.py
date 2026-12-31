from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
for field in ('font_file','left_name','left_role','right_name','right_role','folder'):
 parser.add_argument(field)
args=parser.parse_args()
out=Path(args.folder)
out.mkdir(parents=True,exist_ok=False)
for i,(name,role) in enumerate([(args.left_name,args.left_role),(args.right_name,args.right_role)]):
 x=960+i*1920;y=1832
 im=Image.new('RGBA',(3840,2160));d=ImageDraw.Draw(im)
 def plate(w,h,dy,c):
  d.polygon([(x-w+42,y-h+dy),(x+w,y-h+dy),(x+w-42,y+h+dy),(x-w,y+h+dy)],fill=c)
 plate(472,100,14,(0,0,0,185))
 im=im.filter(ImageFilter.GaussianBlur(19));d=ImageDraw.Draw(im)
 plate(470,98,0,'#ebae44');plate(467,96,0,'#10141c')
 for sign in [-1,1]:
  a=x+sign*470
  d.polygon([(a+9,y-98),(a+23,y-98),(a-19,y+98),(a-33,y+98)] if sign==1 else [(a-23,y+98),(a-9,y+98),(a+33,y-98),(a+19,y-98)],fill='#ffba32')
 font=ImageFont.truetype(args.font_file,82)
 small=ImageFont.truetype(args.font_file,39)
 while font.getlength(name)>810 and font.size>52:
  font=font.font_variant(size=font.size-2)
 if font.getlength(name)>810 or small.getlength(role.upper())+5*len(role)>535:
  raise ValueError("Shorten name or role")
 d.text((x,y-22),name,font=font,anchor='mm',fill='#fffaf1')
 plate(298,37,92,'#ffc344')
 st=role.upper();pos=x-(sum(small.getlength(c) for c in st)+5*(len(st)-1))/2
 for c in st:
  d.text((pos,y+92),c,font=small,anchor='lm',fill='#14161c');pos+=small.getlength(c)+5
 im=im.resize((1920,1080),Image.Resampling.LANCZOS)
 im.save(out/('left.png' if i==0 else 'right.png'))
