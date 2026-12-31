import sys, tempfile, subprocess, wave
from pathlib import Path
from PIL import Image
import numpy as np
import longform as lf
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
    p=Path(tmp)
    x=np.arange(48000,dtype="<i2").reshape(-1,2)
    with wave.open(str(p/"test.wav"),"wb") as f:
        f.setparams((2,2,8000,0,"NONE","not compressed"))
        f.writeframes(x.tobytes())
    lf.extend(str(p/"test.wav"),p/"out.wav",1.5,.5,-12)
    with wave.open(str(p/"out.wav")) as f:
        assert f.getnframes()==28000
        y=np.frombuffer(f.readframes(28000),"<i2").reshape(-1,2)
        assert np.array_equal(y[-6000:],x[-6000:])
    Image.new("RGB",(720,480),"orange").save(p/"test.png")
    lf.inset(p/"test.png",p/"matte.png")
    assert Image.open(p/"matte.png").size==(1920,1080)
    assert lf.chapters([[0,"A"],[12,"B"],[3601,"C"]],3620).endswith("01:00:01 C\n")
    try:
        lf.chapters([[0,"A"],[4,"B"],[32,"C"]],52)
    except ValueError:
        pass
    else:
        raise AssertionError()
    a=dict(start=12,end=22,source_in=4,source="1",name="mic")
    assert list(lf.candidates([dict(a,source_in=7)],[a],10))[0]["episode_seconds"]==5
    if len(sys.argv)>1:
        subprocess.run([sys.executable,str(Path(__file__).with_name("tags.py")),sys.argv[1],"Host Name","Podcaster","Guest Name","Pakistani Singer",str(p/"tags")],check=True)
        boxes=[Image.open(f).getbbox() for f in sorted((p/"tags").glob("*.png"))]
        assert len(boxes)==2 and boxes[0][1:4:2]==boxes[1][1:4:2] and boxes[1][0]-boxes[0][0]==960

    # Retain repeated hooks and ignore unrelated microphones and earlier cuts.
    topic=dict(a,source_in=7)
    clips=[dict(a,start=0,end=6),a,dict(a,source="2"),dict(a,start=32,end=42)]
    assert [m["episode_seconds"] for m in lf.candidates([topic],clips,10)]==[5,25]
    assert not list(lf.candidates([dict(topic,source=None)],clips,0))
    import gzip
    project=p/"synthetic.prproj"
    project.write_bytes(gzip.compress(b"<Root><Sequence><Name>Demo</Name></Sequence></Root>"))
    assert lf.snapshot(project,"Demo")=={}
    project.write_bytes(gzip.compress(b"<Root>"+b"<Sequence><Name>Demo</Name></Sequence>"*2+b"</Root>"))
    try:
        lf.snapshot(project,"Demo")
    except ValueError:
        pass
    else:
        raise AssertionError("Ambiguous sequence accepted")
print("Passed synthetic long-form checks")
