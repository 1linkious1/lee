"""NJFU campus public rendering recipes; runs inside Blender 5.3.1.
Only output images/reports. Never saves or overwrites the source .blend.
"""
import argparse, json, math, struct, sys, time, uuid
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("--preset",choices=["night","globe-quick","day-globe","day-avenue","library-photo","library-center","library-front","library-roof","yifu-day","teach5-side"],default="night")
ap.add_argument("--output",required=True,help="New or existing output folder, never the input .blend path.")
ap.add_argument("--frames",type=int,nargs="+",help="Night only; default 30 100 151 210")
ap.add_argument("--animation",action="store_true",help="Night, all frames 1-240.")
ap.add_argument("--device",choices=["auto","optix","cuda","cpu","hip","metal","oneapi"],default="auto")
ap.add_argument("--width",type=int,help="Optional preview override, specify both width and height.")
ap.add_argument("--height",type=int)
ap.add_argument("--samples",type=int)
ap.add_argument("--dry-run",action="store_true")
ap.add_argument("--resume",action="store_true",help="Skip existing complete PNGs of expected size; use a separate folder for each configuration.")
a=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
if bpy.app.version[:2]!=(5,3): raise RuntimeError("Use Blender 5.3.x (tested 5.3.1).")
if bool(a.width)!=bool(a.height) or (a.width and min(a.width,a.height)<64):raise ValueError("Specify both width and height >=64, or neither.")
if a.samples is not None and a.samples<1:raise ValueError("Samples must be positive.")
if a.preset!="night" and (a.animation or a.frames):raise ValueError("Frame overrides are for the night preset only.")
s=bpy.context.scene
source=Path(bpy.data.filepath).resolve()
if not source.is_file():raise RuntimeError("Open the public NJFU .blend first.")
out=Path(a.output).expanduser().resolve()
if out==source:raise ValueError("Output must be a folder.")
full=s.view_layers.get("02 Full Detail + Render")
if full:
    for layer in s.view_layers: layer.use=(layer==full)
    bpy.context.window.view_layer=full
elif len(s.view_layers)==1:
    s.view_layers[0].use=True
else:
    raise RuntimeError("Choose verified public base v0.2.0 or v0.2.1 ReadyView, not a custom view-layer scene.")
assert (s.frame_start,s.frame_end)==(1,240)
markers=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
assert [m[0] for m in markers]==[1,73,127,185] and all(c.name.startswith("RAIN ") for _,c in markers)
missing=[i.name for i in bpy.data.images if i.source=="FILE" and i.users and not i.packed_file]
if missing:raise RuntimeError("Missing packed image(s): "+str(missing))
s.render.engine="CYCLES";s.render.use_persistent_data=False
s.render.fps=24;s.render.fps_base=1
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB";s.render.image_settings.color_depth="8";s.render.use_file_extension=True
s.cycles.seed=0;s.cycles.use_adaptive_sampling=True;s.cycles.use_denoising=True
prefs=bpy.context.preferences.addons["cycles"].preferences
backend="CPU";device_names=[]
if a.device!="cpu":
    candidates=["OPTIX","CUDA"] if a.device=="auto" else [a.device.upper()]
    for kind in candidates:
        try:
            prefs.compute_device_type=kind;prefs.refresh_devices()
            devices=[d for d in prefs.devices if d.type==kind]
            if not devices:continue
            preferred=[d for d in devices if "4070" in d.name] or devices
            for d in prefs.devices:d.use=d in preferred
            device_names=[d.name for d in preferred];backend=kind;break
        except Exception as e:print("DEVICE_UNAVAILABLE",kind,str(e),flush=True)
    if backend=="CPU":
        raise RuntimeError("Requested GPU not available; choose --device cpu explicitly if memory and time permit.")
s.cycles.device="CPU" if backend=="CPU" else "GPU"
s.cycles.denoiser="OPTIX" if backend=="OPTIX" else "OPENIMAGEDENOISE"
def marker_camera(frame):
    return next(c for mf,c in reversed(markers) if mf<=frame)
def camera(name,pos,target,lens,ortho=None):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d)
    s.collection.objects.link(o);o.location=Vector(pos);o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    d.lens=lens;d.sensor_width=36;d.dof.use_dof=False;d.clip_end=1100
    if ortho:d.type="ORTHO";d.ortho_scale=ortho
    return o
daylight=a.preset not in ("night","globe-quick")
if daylight:
    # Version-controlled day comparison setup; uses the already packed CC0 environment.
    for m in s.timeline_markers:m.camera=None
    for o in s.objects:
        if o.type=="LIGHT" or any(v in o.name.lower() for v in ("rain repeating","animated rainy","mist","haze")):o.hide_render=True
    im=next((i for i in bpy.data.images if i.name=="overcast_soil_puresky_4k.hdr" and i.packed_file),None)
    if im is None:raise RuntimeError("The packed public CC0 overcast HDRI is missing.")
    # Some Blender builds defer loading packed images until the pixel buffer is accessed.
    buf=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(buf)
    ar=buf.reshape(im.size[1],im.size[0],4)
    lum=float(np.median(ar[ar.shape[0]//2:,:,:3]@np.array([.2126,.7152,.0722])));del ar,buf
    w=bpy.data.worlds.new("NJFU reproducible diffuse daylight");s.world=w;w.use_nodes=True
    nt=w.node_tree;nt.nodes.clear()
    tc=nt.nodes.new("ShaderNodeTexCoord");mp=nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value[2]=-1;mp.inputs["Rotation"].default_value[2]=math.radians(35)
    en=nt.nodes.new("ShaderNodeTexEnvironment");en.image=im
    bg=nt.nodes.new("ShaderNodeBackground");bg.inputs["Strength"].default_value=.55/max(lum,.001)
    wo=nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Normal"],mp.inputs["Vector"]);nt.links.new(mp.outputs["Vector"],en.inputs["Vector"]);nt.links.new(en.outputs["Color"],bg.inputs["Color"]);nt.links.new(bg.outputs[0],wo.inputs[0])
    s.view_settings.view_transform="AgX";s.view_settings.look="AgX - Medium High Contrast";s.view_settings.exposure=.63;s.use_nodes=False
    r=Vector((55.103565938428936,154.28408000005334,0))
    u=(Vector((117.3002304020258,170.48656999949117,0))-r).normalized();v=Vector((-u.y,u.x,0));mid=(Vector((117.3002304020258,170.48656999949117,0))-r).length/2
    def lp(x,y,z):return r+u*x+v*y+Vector((0,0,z))
    if a.preset=="day-globe":
        f=100;W,H=1536,1024;s.view_settings.exposure=1.0
        pos=Vector((-31.707227400043454,-4.213316216351351,1.3073296391017375))
        yaw,pitch,roll=(.13209110241812894,.08978825680892935,.008064323802881726)
        fw=Vector((math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch)));rt=Vector((math.sin(yaw),-math.cos(yaw),0));up=rt.cross(fw)
        rr=rt*math.cos(roll)+up*math.sin(roll);uu=-rt*math.sin(roll)+up*math.cos(roll)
        c=camera("NJFU globe fitted photo angle",pos,pos+fw,53.08395365910608);c.rotation_euler=Matrix((rr,uu,-fw)).transposed().to_euler()
    elif a.preset=="day-avenue":f=151;W,H=1600,900;c=marker_camera(f)
    elif a.preset=="library-photo":f=210;W,H=1500,1000;c=bpy.data.objects["VERIFY | Old library photo-pose, EXIF eq 105.6 mm"]
    elif a.preset=="library-center":
        f=210;W,H=1080,1620;s.view_settings.exposure=1.0;c=camera("NJFU library front portrait",lp(mid,-57,1.72),lp(mid,-1.5,8.8),105);c.data.sensor_fit="HORIZONTAL"
    elif a.preset=="library-front":
        f=210;W,H=1700,850;c=camera("NJFU library front orthographic",lp(mid,-67,8),lp(mid,0,8),50,73.5)
        for o in s.objects:
            if o.type!="MESH" or o.hide_render:continue
            vv=o.location-r;xx=vv.dot(u);yy=vv.dot(v)
            if -9<xx<75 and -34<yy<4 and (o.data.name.startswith(("CC0","Physical ","Actual trunk junction")) or "tree" in o.name.lower() or "planting" in o.name.lower()):o.hide_render=True
    elif a.preset=="library-roof":f=210;W,H=1600,1000;c=camera("NJFU library roof",lp(mid+43,-52,35),lp(mid,8,12),43)
    elif a.preset=="yifu-day":f=151;W,H=1600,1200;c=camera("NJFU Yifu public base", (348.03,204.29,2.05),(393.61,240.17,9.20),30)
    elif a.preset=="teach5-side":
        f=151;W,H=1600,1200;origin=Vector((160.81148505286814,150.4912999998581,0));ax=(Vector((247.60761886973552,172.1057099995008,0))-origin).normalized();ay=Vector((-ax.y,ax.x,0))
        def t(x,y,z):return origin+ax*x+ay*y+Vector((0,0,z))
        c=camera("NJFU Teach5 side proof",t(15,-40,1.8),t(35,0,19.7),18.5)
    frames=[f];samples=56;threshold=.025
else:
    if a.preset=="globe-quick":frames=[100];W,H=1600,900;samples=48;threshold=.035
    else:frames=list(range(1,241)) if a.animation else (a.frames or [30,100,151,210]);W,H=1920,1080;samples=96;threshold=.018
    if any(not 1<=f<=240 for f in frames):raise ValueError("Night frame range is 1-240.")
    # Do not change saved night lighting, weather, camera DOF or compositor.
if a.width:W,H=a.width,a.height
if a.samples is not None:samples=a.samples
s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
s.cycles.samples=samples;s.cycles.adaptive_threshold=threshold
def valid(path):
    try:
        with path.open("rb") as f:
            hdr=f.read(24)
            if len(hdr)!=24 or hdr[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">II",hdr[16:24])!=(W,H):return False
            f.seek(-12,2);return f.read(12)[4:8]==b"IEND"
    except OSError:return False
report={"source":source.name,"blender":bpy.app.version_string,"preset":a.preset,"device":backend,"device_names":device_names,"samples":samples,"adaptive_threshold":threshold,"resolution":[W,H],"fps":24,"view_transform":s.view_settings.view_transform,"look":s.view_settings.look,"exposure":s.view_settings.exposure,"frames":[]}
print("RENDER_PLAN",json.dumps({**report,"camera_markers":[[f,c.name] for f,c in markers],"requested_frames":frames},ensure_ascii=False),flush=True)
if a.dry_run:sys.exit(0)
out.mkdir(parents=True,exist_ok=True)
for f in frames:
    s.frame_set(f);s.camera=c if daylight else marker_camera(f)
    name=f"frame_{f:04d}.png" if a.preset=="night" else a.preset+".png"
    p=out/name
    if p.exists():
        if a.resume and valid(p):print("SKIP_COMPLETE",p,flush=True);continue
        raise FileExistsError("Output exists; use a fresh output directory or --resume for the same configuration.")
    temp=out/(f".pending_{uuid.uuid4().hex}.png")
    s.render.filepath=str(temp);t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    if not valid(temp):raise RuntimeError("Render failed PNG validation: "+str(temp))
    if p.exists():raise FileExistsError(str(p))
    temp.rename(p)
    record={"frame":f,"camera":s.camera.name,"camera_matrix":[list(row) for row in s.camera.matrix_world],"lens_mm":s.camera.data.lens,"file":p.name,"seconds":round(time.monotonic()-t,2)}
    report["frames"].append(record);print("RENDER_DONE",json.dumps(record,ensure_ascii=False),flush=True)
    path=out/f"render_report_{uuid.uuid4().hex[:8]}.json";path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
print("RENDER_COMPLETE",len(report["frames"]),flush=True)
