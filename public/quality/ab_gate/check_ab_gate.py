"""Screen fixed-camera A/B JSON metrics from the NJFU DetailGate measurement script.

Usage: python check_ab_gate.py baseline.json candidate.json report.json
Exit: 0 automated thresholds met; 1 threshold failed; 2 invalid/incomplete input.
A numeric pass is not a visual, geometric, or scene-integration pass.
Only apply to original 1920x1080 renders, not regraded/edited PNGs.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

FRAMES = ("30", "100", "151", "166", "210")
SHA_RE = re.compile(r"[0-9a-f]{64}")
REQUIRED = {
    "30": {"top", "gateLamp", "plaque"},
    "100": {"orb", "grass", "rim"},
    "151": {"beacon", "entry", "roadL", "roadC", "roadR", "grass"},
    "166": {"beacon", "entry", "roadL", "roadC", "roadR", "grass"},
    "210": {"lamp", "left", "right", "header", "wall"},
}

def require(value, message):
    if not value:
        raise ValueError(message)

def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)

def load(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream)

def validate(data, label):
    require(isinstance(data, dict) and set(data) == set(FRAMES), f"{label}: exactly five required frame IDs")
    for n in FRAMES:
        frame = data[n]
        require(isinstance(frame, dict), f"{label}/{n}: object required")
        require(frame.get("size") == [1920,1080], f"{label}/{n}: expected 1920x1080")
        require(isinstance(frame.get("sha256"), str) and SHA_RE.fullmatch(frame["sha256"]),
                f"{label}/{n}: invalid image sha256")
        rois = frame.get("roi")
        require(isinstance(rois,dict) and set(rois)==REQUIRED[n], f"{label}/{n}: missing or unexpected ROI")
        for key, roi in rois.items():
            context = f"{label}/{n}/{key}"
            box=roi.get("xyxy")
            require(isinstance(box,list) and len(box)==4 and all(type(v) is int for v in box),
                    context+": invalid ROI bounds")
            x0,y0,x1,y1=box
            require(0<=x0<x1<=1920 and 0<=y0<y1<=1080,context+": out-of-range ROI")
            area=(x1-x0)*(y1-y0)
            for k in ("all250","all255","Y240"):
                v=roi.get(k)
                require(type(v) is int and 0<=v<=area,context+": invalid "+k)
            require(roi["all255"] <= roi["all250"] <= roi["Y240"],context+": inconsistent white counts")
            p=roi.get("Yp")
            require(isinstance(p,list) and len(p)==4 and all(finite_number(v) and 0<=v<=255 for v in p)
                    and p==sorted(p),context+": invalid luminance percentiles")
            require(finite_number(roi.get("sd")) and 0<=roi["sd"]<=127.5,context+": invalid standard deviation")

def compare(base, cand):
    validate(base,"baseline")
    validate(cand,"candidate")
    for n in FRAMES:
        for key in REQUIRED[n]:
            require(base[n]["roi"][key]["xyxy"]==cand[n]["roi"][key]["xyxy"],f"{n}/{key}: ROI differs")
    checks=[]
    def add(code,n,key,metric,reference,observed,relation,limit,ok):
        checks.append({"check":code,"frame":int(n),"roi":key,"metric":metric,
            "baseline":reference,"candidate":observed,"relation":relation,
            "limit":limit,"result":"pass" if ok else "fail"})
    def roi(data,n,key): return data[n]["roi"][key]
    def white(n,key):
        a,b=roi(base,n,key),roi(cand,n,key); limit=a["all255"]//2
        add("highlight_clipping",n,key,"all255",a["all255"],b["all255"],"<=",limit,b["all255"]<=limit)
    def preserve_brightness(n,key,ratio):
        a,b=roi(base,n,key),roi(cand,n,key)
        x,y=a["Yp"][1],b["Yp"][1]; delta=abs(y-x); limit=x*ratio
        add("preserve_midtone",n,key,"abs median Y change",x,y,"<=",round(limit,6),delta<=limit+1e-8)
    for n,key in [("210","left"),("210","right"),("151","entry"),("166","entry")]: white(n,key)
    preserve_brightness("210","wall",.05)
    for n,key in [("30","top"),("151","beacon"),("166","beacon"),("210","lamp")]:
        white(n,key)
        a,b=roi(base,n,key),roi(cand,n,key); limit=math.ceil(a["Y240"]*.4)
        add("retain_lamp_presence",n,key,"Y240",a["Y240"],b["Y240"],">=",limit,b["Y240"]>=limit)
    for n in ("151","166"):
        for key in ("roadL","roadC","roadR"): preserve_brightness(n,key,.10)
        a,b=roi(base,n,"roadC"),roi(cand,n,"roadC")
        x=a["Yp"][2]-a["Yp"][0];y=b["Yp"][2]-b["Yp"][0];limit=x*.8
        add("preserve_road_contrast",n,"roadC","p90-p10 Y",round(x,6),round(y,6),">=",round(limit,6),y+1e-8>=limit)
    a,b=roi(base,"100","orb"),roi(cand,"100","orb")
    add("orb_no_clip","100","orb","all255",a["all255"],b["all255"],"<=",0,b["all255"]==0)
    add("orb_preserve_midtone","100","orb","abs median Y change",a["Yp"][1],b["Yp"][1],"<=",10,abs(b["Yp"][1]-a["Yp"][1])<=10)
    # Exact frame copies are not independently rendered candidates. Geometry/camera settings
    # cannot be authenticated by metric JSON; callers must separately validate metadata.
    identical=[int(n) for n in FRAMES if base[n]["sha256"]==cand[n]["sha256"]]
    failed=sum(c["result"]=="fail" for c in checks)
    return {"schema_version":1,"automated_thresholds": "pass" if failed==0 else "fail",
            "asset_approval":"NOT_EVALUATED","passed":len(checks)-failed,"failed":failed,
            "checks":checks,"identical_frame_hashes":identical,
            "manual_required":[
                "Confirm exact same camera, seed, resolution, exposure, rendering settings and no edited images.",
                "Inspect near/mid/far and adjacent frames for repeated wet bands, moving texture or flicker.",
                "Compare real photos and daylight: grass/soil borders, library lettering proportions, relief and gate lettering.",
                "Verify coordinates, geometry, packed textures, reopen, complete layer vs interactive layer and two independent reviews."
            ],
            "note":"Thresholds are trial targets, not measured illuminance or official campus standards. Unchanged frames may be expected for isolated changes; no automated pass validates a visual improvement."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline");p.add_argument("candidate");p.add_argument("report")
    a=p.parse_args()
    try:
        result=compare(load(a.baseline),load(a.candidate))
        with Path(a.report).open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write("\n")
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        print(f"Invalid/incomplete comparison: {e}",file=sys.stderr)
        return 2
    print(f'{result["passed"]} numerical checks met, {result["failed"]} failed. Asset approval: NOT_EVALUATED')
    return int(result["failed"]>0)

if __name__ == "__main__":
    sys.exit(main())
