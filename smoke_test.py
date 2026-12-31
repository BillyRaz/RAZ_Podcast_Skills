"""Run a synthetic offline round trip in a fresh job."""
import json, subprocess, sys
from pathlib import Path

root=Path(__file__).resolve().parent
def run(*args):
    return subprocess.check_output([sys.executable,"app.py",*args],cwd=root,text=True)
if __name__=="__main__":
    log=run("run")
    job=next(line.split()[0] for line in log.splitlines() if '"offline-complete"' in line)
    d=root/"jobs"/job
    data=lambda name: json.loads((d/name).read_text(encoding="utf8"))
    assert data("status.json")["bridgeCalls"]==0
    words=data("roman.json")
    assert len(words)==6 and words[3]["start"]==4 and not any(w["review"] for w in words)
    assert len(data("manifest.json")["clips"])==6
    print(run("validate","--job",job))
    print("Passed offline job",job)
    subprocess.run([sys.executable,"-B",str(root/"tools/longform/test_delta.py"),
                    r"C:\Windows\Fonts\seguibli.ttf"],cwd=root,check=True)
