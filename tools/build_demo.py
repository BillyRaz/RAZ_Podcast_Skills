"""Recreate the six-word sample in a new standalone folder."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    root = parser.parse_args().destination
    root.mkdir(parents=True, exist_ok=False)
    (root / "examples").mkdir()

    def put(name, value):
        with (root / name).open("x", encoding="utf8") as output:
            json.dump(value, output, indent=2)
            output.write("\n")

    put('profile.json',dict(name='Demo',baseline='examples/baseline.json',sequence='demo',asr='examples/asr.json',runs='1-2',skipCovered=[],mapping='studio/config/roman_urdu_mapping.json',tracks=dict(caption=7,portrait=9,context=10,title=11),origin='relative',fps='30000/1001',audio=1,display='NDF'))
    clips=[dict(start=i*4,end=i*4+3,inPoint=i*10,outPoint=i*10+3,name='sample.mp4') for i in range(2)]
    put('examples/baseline.json',dict(id='demo',width=1080,height=1920,durationSeconds=7,videoTracks=[dict(clips=clips)]+[dict(clips=[]) for i in range(10)],audioTracks=[dict(clips=clips)]))
    put('examples/asr.json',dict(segments=[dict(words=[dict(w=w,s=i*10+j*.65,e=i*10+j*.65+.5,p=.99) for j,w in enumerate(line.split())]) for i,line in enumerate(['Hello podcast team','Test the captions'])]))


if __name__ == "__main__":
    main()
