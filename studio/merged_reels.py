"""Offline frame and audio planning for pre-switched landscape interviews."""
from fractions import Fraction
from pathlib import Path
import json,sys

RATE=Fraction(30000,1001)
def frame(seconds):
    return round(Fraction(str(seconds))*RATE)

def validate(rows):
    if not rows: raise ValueError('Empty plan')
    previous=None
    groups=[]
    for q in rows:
        a,b,u=q['start'],q['end'],q['src']
        if not all(type(n)==int for n in (a,b,u)) or min(a,u)<0 or b<=a:
            raise ValueError('Invalid frame bounds')
        scale=q['scale']/100
        if 1080*scale<1920 or abs(q['x']-.5)*1080+540>960*scale:
            raise ValueError('Crop exposes the canvas')
        if previous and previous['reel']==q['reel']:
            if previous['end']!=a or previous['src']+a-previous['start']!=u:
                raise ValueError('Broken picture or audio continuity')
        else:
            if previous and (a<previous['end'] or q['reel']<=previous['reel']):
                raise ValueError('Overlapping or unordered reels')
            groups.append(dict(reel=q['reel'],start=a,source=u,cover=[a,a+2]))
        groups[-1]['end']=b
        previous=q
    if any(g['end']-g['start']<2 for g in groups): raise ValueError('No cover space')
    return groups

def build(spec):
    if spec.get('gapFrames',0)<0: raise ValueError('Negative gap')
    cursor=spec['anchorFrame']
    rows=[]
    for number,reel in enumerate(spec['reels'],1):
        shots=reel['shots']
        if not shots: raise ValueError('Missing first shot')
        for j,shot in enumerate(shots):
            u=frame(shot['sourceSeconds'])
            end=frame(shots[j+1]['sourceSeconds'] if j+1<len(shots) else reel['endSeconds'])
            if not shot['speaker'] or not 0<=shot['centerX']<=1920: raise ValueError('Check speaker and center')
            scale=shot['scale']
            x=.5+(960-shot['centerX'])*scale/108000
            rows.append(dict(reel=number,start=cursor,end=cursor+end-u,src=u,
                             speaker=shot['speaker'],scale=scale,x=x))
            cursor+=end-u
        cursor+=spec.get('gapFrames',frame(18))
    return rows

if __name__=='__main__':
    inp,out=map(Path,sys.argv[1:])
    spec=json.loads(inp.read_text(encoding='utf-8-sig'))
    rows=spec if isinstance(spec,list) else build(spec)
    report=dict(shots=rows,reels=validate(rows))
    with out.open('x',encoding='utf8') as file: json.dump(report,file,indent=2)
    print(len(rows),'shots',len(report['reels']),'reels')
