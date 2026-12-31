from pathlib import Path
import argparse, gzip, json, math, wave
from xml.etree import ElementTree as ET

TICKS = 254016000000

def snapshot(project, sequence):
    """Read saved Premiere XML. Fail on ambiguous sequence names."""
    with gzip.open(project) as f:
        root = ET.parse(f).getroot()
    db = {e.get("ObjectID") or e.get("ObjectUID"): e for e in root}
    def ref(e):
        return db[e.get("ObjectRef") or e.get("ObjectURef")]
    matches = [s for s in root.findall("Sequence") if s.findtext("Name")==sequence]
    if len(matches)!=1:
        raise ValueError(f"Expected one {sequence!r}, found {len(matches)}")
    result = {}
    for prefix,group in zip("VA",matches[0].findall("./TrackGroups/TrackGroup")[:2]):
        for i,tr in enumerate(ref(group.find("Second")).findall(".//Track"),1):
            rows = result[prefix+str(i)] = []
            for item in ref(tr).findall(".//ClipItems/TrackItems/TrackItem"):
                clip = ref(item)
                if clip.find(".//SubClip") is None:
                    continue
                sub = ref(clip.find(".//SubClip"))
                src = ref(sub.find("Clip"))
                rows.append(dict(start=int(clip.findtext(".//Start","0"))/TICKS,
                                 end=int(clip.findtext(".//End"))/TICKS,
                                 source_in=int(src.findtext(".//InPoint","0"))/TICKS,
                                 name=sub.findtext("Name"),source=src.find(".//Source").get("ObjectRef") if src.find(".//Source") is not None else None))
    return result

def candidates(topic,episode,origin):
    for t in topic:
        if not t["source"]:
            continue
        for e in episode:
            if e["source"]!=t["source"]:
                continue
            offset=t["source_in"]-e["source_in"]
            if 0<=offset<e["end"]-e["start"] and e["start"]+offset>=origin:
                yield dict(topic_time=t["start"],source=t["name"],
                           episode_seconds=round(e["start"]+offset-origin,3))

def chapters(rows,duration):
    last=-10
    lines=[]
    for seconds,title in rows:
        stamp=int(seconds)
        if not lines and stamp!=0 or seconds<0 or stamp-last<10 or not title.strip() or len(title.splitlines())!=1:
            raise ValueError(f"Check timestamp, order, spacing or title at {seconds}")
        h,r=divmod(stamp,3600)
        m,s=divmod(r,60)
        lines.append((f"{h:02}:" if duration>=3600 else "")+f"{m:02}:{s:02} {title.strip()}")
        last=stamp
    if len(lines)<3 or duration-last<10:
        raise ValueError("Check chapter count and final chapter length")
    return "\n".join(lines)+"\n"

def extend(source,dest,at,extra,db):
    import numpy as np
    with wave.open(source) as f:
        rate=f.getframerate()
        channels=f.getnchannels()
        if f.getsampwidth()!=2 or f.getcomptype()!="NONE":
            raise ValueError("Expected PCM16 WAV")
        x=np.frombuffer(f.readframes(f.getnframes()),"<i2").reshape(-1,channels)
    s,d=round(at*rate),round(extra*rate)
    r=min(round(.20*rate),d//2)
    if r<1 or s-d<r or s+r>len(x) or not -90<=db<=0:
        raise ValueError("Check available handles, insertion length and duck level")
    y=np.concatenate([x[:s],x[s-d:]])
    w=np.sin(np.linspace(0,math.pi/2,2*r))[:,None]**2
    y[s-r:s+r]=np.rint(x[s-r:s+r]*(1-w)+x[s-d-r:s-d+r]*w)
    k=np.arange(-r,d+r)
    gain=1-(1-10**(db/20))*np.sin(np.clip(np.minimum(k+r,d+r-k)/r,0,1)*math.pi/2)**2
    y[s-r:s+d+r]=np.rint(y[s-r:s+d+r]*gain[:,None])
    with open(dest,"xb") as raw, wave.open(raw,"wb") as f:
        f.setparams((channels,2,rate,0,"NONE","not compressed"))
        f.writeframes(y.tobytes())

def inset(src,dest):
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    canvas=Image.new("RGBA",(1920,1080))
    d=ImageDraw.Draw(canvas)
    d.rounded_rectangle((105,78,1815,1036),88,fill=(0,0,0,180))
    canvas=canvas.filter(ImageFilter.GaussianBlur(23))
    d=ImageDraw.Draw(canvas)
    d.rounded_rectangle((102,49,1818,1031),92,fill="#151519",outline="#ebbc63",width=9)
    im=ImageOps.contain(Image.open(src).convert("RGBA"),(1680,944))
    canvas.alpha_composite(im,((1920-im.width)//2,(1080-im.height)//2))
    with open(dest,"xb") as f:
        canvas.save(f,"PNG")

def main():
    parser=argparse.ArgumentParser()
    subs=parser.add_subparsers(dest="cmd",required=True)
    for name,fields in {"snapshot":"project sequence out","match":"topics episode topic_track episode_track origin out",
                        "chapters":"rows duration out","extend":"wav at extra db out","inset":"image out"}.items():
        sub=subs.add_parser(name)
        for field in fields.split():
            sub.add_argument(field,type=float if field in ("origin","duration","at","extra","db") else str)
    a=parser.parse_args()
    def read(p):
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    if a.cmd=="extend":
        return extend(a.wav,a.out,a.at,a.extra,a.db)
    if a.cmd=="inset":
        return inset(a.image,a.out)
    if a.cmd=="snapshot":
        result=json.dumps(snapshot(a.project,a.sequence),indent=2)
    elif a.cmd=="match":
        result=json.dumps(list(candidates(read(a.topics)[a.topic_track],read(a.episode)[a.episode_track],a.origin)),indent=2)
    else:
        result=chapters(read(a.rows),a.duration)
    with open(a.out,"x",encoding="utf8") as f:
        f.write(result)

if __name__=="__main__":
    main()
