"""Generate ROI metrics from five unedited 1920x1080 v0.2.2 render PNGs.

Usage: python measure_ab_frames.py /path/to/frames /new/metrics.json
For one-frame diagnostic only: add --frame 166 (not eligible for 5-frame gate).
Requires Pillow and numpy. Fixed camera crop preset specific to this animation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

# Exact pixel boundaries from the fixed 1920x1080 review preset; left/top inclusive.
ROIS = {
 30: {"top": [988,23,1048,82], "gateLamp": [1234,410,1290,452], "plaque": [203,466,469,557]},
 100: {"orb": [898,387,977,458], "grass": [706,636,1186,710], "rim": [706,732,1186,786]},
 210: {"lamp": [1180,410,1279,478], "left": [664,625,805,777], "right": [1110,625,1240,777],
       "header": [898,594,1042,664], "wall": [703,271,802,438]},
}
for n in (151,166):
    ROIS[n] = {"beacon":[1172,254,1271,351],"entry":[796,509,915,602],
               "roadL":[568,831,754,1006],"roadC":[776,831,954,1006],"roadR":[991,831,1177,1006],
               "grass":[1578,684,1765,766]}

def measure(path, frame):
    data={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"size":[1920,1080],"roi":{}}
    with Image.open(path) as im:
        if im.format!="PNG" or im.size!=(1920,1080):
            raise ValueError(f"Expected unedited 1920x1080 PNG: {path.name}")
        if im.mode not in ("RGB","RGBA"):
            raise ValueError(f"RGB/RGBA PNG required: {path.name}")
        for name, box in ROIS[frame].items():
            a=np.asarray(im.crop(box).convert("RGB"))
            y=a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
            data["roi"][name]={"xyxy":box,"all250":int((a.min(2)>=250).sum()),
                               "all255":int((a.min(2)==255).sum()),"Y240":int((y>=240).sum()),
                               "Yp":[round(float(x),2) for x in np.percentile(y,[10,50,90,99])],
                               "sd":round(float(y.std()),2)}
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--frame",type=int,choices=sorted(ROIS))
    a=p.parse_args()
    ns=[a.frame] if a.frame is not None else sorted(ROIS)
    data={str(n):measure(a.frames/f"frame_{n:04d}.png",n) for n in ns}
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2);f.write("\n")
    print(f"Measured {len(data)} original PNG(s); same camera/exposure and unedited images must be verified separately.")

if __name__=="__main__": main()
