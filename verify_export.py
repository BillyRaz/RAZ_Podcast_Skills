"""Decode a portrait reel and save its first three frames for visual review."""
import argparse, json, subprocess
from pathlib import Path
from fractions import Fraction
import cv2

def verify(path, frames):
    streams = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                         "-of","json",str(path)]))["streams"]
    v = next(s for s in streams if s["codec_type"]=="video")
    a = next(s for s in streams if s["codec_type"]=="audio")
    if (v["width"],v["height"],v["codec_name"],a["codec_name"]) != (1080,1920,"h264","aac"):
        raise ValueError("Expected vertical H.264 and AAC")
    if Fraction(v["avg_frame_rate"]) != Fraction(30000,1001) or int(v["nb_frames"]) != frames:
        raise ValueError("Unexpected rate or frame count")
    if abs(float(a["duration"])-float(v["duration"])) > .07:
        raise ValueError("Check audio duration")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
    cap=cv2.VideoCapture(str(path))
    try:
        images=[cap.read()[1] for _ in range(3)]
    finally:
        cap.release()
    if any(i is None for i in images) or images[0].mean()<3:
        raise ValueError("Missing or black opening frame")
    sheet=cv2.hconcat([cv2.resize(i,(270,480)) for i in images])
    out=Path("jobs")/path.stem
    out.mkdir(parents=True,exist_ok=True)
    png=out/"opening.png"
    if not cv2.imwrite(str(png),sheet):
        raise IOError(png)
    print(path, frames, "frames. Inspect cover, cover, footage in",png)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    p.add_argument("frames", type=int)
    args=p.parse_args()
    verify(args.file,args.frames)
