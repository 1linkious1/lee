import bpy as b, json, math, hashlib, numpy as np, collections, argparse, sys
from pathlib import Path
from mathutils import Vector
parser=argparse.ArgumentParser(description="Create an independent fast initial view for NJFU community base v0.2.0")
parser.add_argument("--output",type=Path,help="New .blend path; default next to the opened source. Existing files never overwritten.")
parser.add_argument("--preview",type=Path,help="Optional checked overview render PNG/JPG to pack in the Rendered Preview workspace.")
parser.add_argument("--detail-preview",type=Path,help="Optional actual core-area preview image to pack in the same file.")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
source=Path(b.data.filepath).resolve()
assert source.is_file() and source.suffix.lower()==".blend", "Open the downloaded public base first"
out=(args.output or source.with_name(source.stem+"_ReadyView.blend")).expanduser().resolve()
assert out.suffix.lower()==".blend" and out!=source and not out.exists(), "Choose a new output path; existing files are never overwritten"
assert out.parent.is_dir(), "Create the output folder first"
assert b.app.version[:2]==(5,3), "Use Blender 5.3.x, matching the published source format"
D=out.parent;s=b.context.scene;win=b.context.window
original=list(s.objects); assert len(b.data.objects)==5736 and not b.data.libraries
assert not b.data.collections.get("VIEWPORT ONLY | simplified trees (originals in Full Detail)") and len(s.view_layers)==1, "Use the unmodified public base"
full=s.view_layers[0];old_hidden={o.name:o.hide_get(view_layer=full) for o in original};old_flag={o.name:(o.hide_render,o.hide_viewport) for o in original}
s.frame_set(1); before={o.name:tuple(round(v,8) for row in o.matrix_world for v in row) for o in original}
def hmesh(m):
 v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);h=hashlib.sha256(v.tobytes());l=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',l);h.update(l.tobytes());return h.hexdigest()
keymesh={o.data for o in original if o.type=='MESH' and (o.get('OSM way ID') or len(o.data.polygons)>200000 or 'library' in o.name.lower() or 'yifu' in o.name.lower())}
hashes={m.name:hmesh(m) for m in keymesh}
def cameras():
 # Exact static camera object matrices at saved frame, shared lens parameters and timeline binding.
 # No camera/action/keyframe edits are made. Include full immutable camera action curves for verification.
 r=[]
 for o in original:
  if o.type!='CAMERA':continue
  a=o.animation_data.action if o.animation_data else None
  act=[]
  if a:
   for layer in a.layers:
    for strip in layer.strips:
     for bag in strip.channelbags:
      for f in bag.fcurves:
       act.append([f.data_path,f.array_index,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]])
  r.append([o.name,list(o.matrix_world.translation),list(o.matrix_world.to_quaternion()),o.data.lens,act])
 return [r,[(m.frame,m.camera.name if m.camera else '') for m in s.timeline_markers],s.frame_start,s.frame_end]
path=cameras()
full.name='02 Full Detail + Render';full.use=True
overview=s.view_layers.new('01 Interactive Overview');overview.use=False
for o in original:o.hide_set(old_hidden[o.name],view_layer=overview)
proxycol=b.data.collections.new('VIEWPORT ONLY | simplified trees (originals in Full Detail)')
s.collection.children.link(proxycol);proxycol.hide_render=True;proxycol.hide_select=True
proto=b.data.meshes.get('Broadleaf variant.001');assert proto and len(proto.polygons)<4000
print('PROXY_NATIVE_PROTOTYPE',len(proto.polygons),[m.name for m in proto.materials],flush=True)
proxy_mesh={}
def bounds(pts):
 a=np.array([list(v) for v in pts],dtype=np.float64);return a.min(0),a.max(0)
pmin,pmax=bounds([v.co for v in proto.vertices])
def proxydata(o):
 m=o.data
 if m in proxy_mesh:return proxy_mesh[m]
 lo,hi=bounds(o.bound_box);rat=(hi-lo)/np.maximum(pmax-pmin,.001)
 new=proto.copy();new.name='VIEWPORT ONLY | crown envelope of '+m.name
 for v in new.vertices:v.co=Vector(lo+(np.array(v.co)-pmin)*rat)
 new.update();proxy_mesh[m]=new;return new
hidden=[];proxylist=[]
for o in original:
 if o.type!='MESH' or old_hidden[o.name] or o.hide_viewport:continue
 m=o.data;n=m.name.lower();faces=len(m.polygons)
 large_tree=faces>100000 and ('botanical' in n or 'physical plane tree form' in n or 'physical cherry tree form' in n or 'physical shrub tree form' in n)
 detail_tree=('true petiole' in n or 'terminal branch attached' in n)
 small_surface=faces>100000 and any(q in n for q in ['grass','groundcover','leaf detail','petals and leaf','vertical glyph edges','clipped hedge continuous front foliage','fine-leaved mondo','short modeled grass'])
 rain=any(q in o.name.lower() for q in ['rain repeating','animated rainy','mist','haze','rain volume'])
 if large_tree:
  p=b.data.objects.new('VIEWPORT ONLY | '+o.name,proxydata(o));proxycol.objects.link(p);p.matrix_world=o.matrix_world.copy();p.hide_render=True;p.hide_select=True;p['Full model reference']=o.name;proxylist.append(p)
 if large_tree or detail_tree or small_surface or rain:
  o.hide_set(True,view_layer=overview);hidden.append(o.name)
full.layer_collection.children[proxycol.name].exclude=True
s['Startup view']='01 Interactive Overview uses viewport-only crown proxies + hidden micro foliage. 02 Full Detail + Render retains all original high-detail objects. F12 renders only Full Detail. Positions untouched.'
s['Render preview']='Rendered Preview is a static overview image, not a replacement for the editable scene or high-detail rain render.'
assert before=={o.name:tuple(round(v,8) for row in o.matrix_world for v in row) for o in original}
assert old_flag=={o.name:(o.hide_render,o.hide_viewport) for o in original}
assert all(o.hide_get(view_layer=full)==old_hidden[o.name] for o in original)
assert hashes=={name:hmesh(b.data.meshes[name]) for name in hashes}
assert path==cameras()
target=Vector((340.85,210.92,25));offset=Vector((-380,-690,1040));rotation=(-offset).to_track_quat('-Z','Y')
for ws in b.data.workspaces:
 for screen in ws.screens:
  for area in screen.areas:
   for sp in area.spaces:
    if sp.type=='VIEW_3D':
     sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO';sp.shading.show_shadows=True;sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH';sp.shading.cavity_ridge_factor=1.12;sp.shading.cavity_valley_factor=.95;sp.shading.curvature_ridge_factor=.7;sp.shading.curvature_valley_factor=.7;sp.shading.background_type='VIEWPORT';sp.shading.background_color=(.12,.145,.17);sp.clip_start=.2;sp.clip_end=5000
     sp.overlay.show_overlays=False;sp.show_gizmo=False;sp.region_3d.view_location=target;sp.region_3d.view_rotation=rotation;sp.region_3d.view_distance=1650;sp.region_3d.view_perspective='ORTHO'
for o in original:
 try:o.select_set(False,view_layer=overview)
 except RuntimeError:pass
win.workspace=b.data.workspaces['Layout'];win.view_layer=overview
def visible_faces(layer):
 return sum(len(o.data.polygons) for o in layer.objects if o.type=='MESH' and not o.hide_get(view_layer=layer) and not o.hide_viewport)
fullfaces=visible_faces(full);overviewfaces=visible_faces(overview)
q={'source_original_objects':len(original),'original_mesh_data_hashed':len(hashes),'original_matrices_identical':True,'original_render_and_viewport_flags_identical':True,'original_full_detail_hidden_state_identical':True,'original_camera_matrices_lens_action_curves_markers_identical':True,'original_full_detail_visible_faces':fullfaces,'interactive_overview_visible_faces':overviewfaces,'visibility_reduction_pct':100*(1-overviewfaces/fullfaces),'proxy_objects':len(proxylist),'proxy_shared_meshes':len(proxy_mesh),'overview_hidden_objects':len(hidden),'proxy_collection_render_hidden':proxycol.hide_render,'full_detail_render_enabled':full.use,'overview_render_enabled':overview.use,'full_render_proxies_excluded':full.layer_collection.children[proxycol.name].exclude,'initial_workspace':win.workspace.name,'initial_view_layer':win.view_layer.name,'packed_file_images':sum(bool(i.packed_file) for i in b.data.images),'missing_file_images':[i.name for i in b.data.images if i.source=='FILE' and i.users and not i.packed_file]}
assert q['initial_workspace']=='Layout' and q['initial_view_layer']=='01 Interactive Overview' and not q['missing_file_images']
if args.preview:
 preview=args.preview.expanduser().resolve();assert preview.is_file() and preview.suffix.lower() in ('.png','.jpg','.jpeg')
 ws=b.data.workspaces.get("Rendering")
 if ws:
  ws.name="Rendered Preview"
  im=b.data.images.load(str(preview),check_existing=True);im.name="Actual rendered campus overview | interaction preview";im.pack();im.filepath="//"+preview.name
  for screen in ws.screens:
   for area in screen.areas:
    if area.type=="IMAGE_EDITOR":area.spaces.active.image=im
  q["embedded_actual_overview_preview"]=True
  if args.detail_preview:
   detail=args.detail_preview.expanduser().resolve()
   assert detail.is_file() and detail.suffix.lower() in ('.png','.jpg','.jpeg')
   core=b.data.images.load(str(detail),check_existing=True);core.name="Actual rendered campus core | interaction preview";core.pack();core.filepath="//"+detail.name;core.use_fake_user=True
   q["embedded_actual_core_preview"]=True
  q["packed_file_images"]=sum(bool(i.packed_file) for i in b.data.images)
b.context.preferences.filepaths.save_version=0;b.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(out.with_suffix(".qa.json")).write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps(q,ensure_ascii=False),flush=True)
