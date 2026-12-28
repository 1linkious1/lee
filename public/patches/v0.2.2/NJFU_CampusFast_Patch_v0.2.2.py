import bpy as b, json, collections, math, pathlib, hashlib, numpy as np, argparse, sys
from mathutils import Vector
from pathlib import Path
src=Path(b.data.filepath).resolve()
# Derived from OpenStreetMap way 91198730, NJFU campus boundary, ODbL 1.0.
# Coordinates: origin 118.8081074 E, 32.0791636 N, metres east/north.
ap=argparse.ArgumentParser(description="Build independent campus-only navigation from v0.2.1 ReadyView")
ap.add_argument("--output",type=Path)
args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
assert b.app.version[:2]==(5,3) and src.is_file()
out=(args.output or src.with_name("NJFU_CampusFast_v0.2.2_Checked.blend")).resolve()
assert out.suffix.lower()==".blend" and out!=src and not out.exists() and out.parent.is_dir()
bound=[[312.72830001199867,696.0860300000888],[301.82454749151316,650.8277399999386],[307.83293015182,650.650300000229],[336.86558608432574,649.7631000001049],[358.7485496211295,655.9069600001955],[363.0119545847412,649.208599999929],[369.69003138819096,638.695279999996],[396.18539542848157,649.0533399996906],[422.79394720984044,649.2418699995299],[449.3930666798904,633.4607999995008],[501.0444064741858,650.2399700001617],[525.9457098081062,624.3448200001375],[590.1420243871422,616.4598300001877],[652.6122258947815,590.5757699995049],[694.727498388804,574.9943200002327],[736.0787536225733,556.318760000262],[762.7533315871157,537.6431999995034],[748.585999160738,505.3823899999486],[770.8462551713435,481.18401000005304],[807.2738436083267,463.0407699999992],[823.469123086751,485.2207699999475],[949.9658575604835,371.04921999979797],[964.1331899882016,341.1838499998687],[970.9716160919448,322.4750199995093],[962.8692601977485,316.1093599999788],[927.1962567097092,263.1878800001068],[911.406566640354,234.90837999979846],[899.9085784725582,222.50975999989748],[901.9459578359136,199.52018999994436],[821.7618746393126,192.15642999978186],[765.8754268166725,174.0908199998472],[730.3627726302672,166.6494299995655],[767.761889189703,16.712629999883433],[674.5423509894702,-1.7300399997296267],[619.3067326860148,-10.602040000181745],[523.6913872712425,-25.939509999754762],[42.020949375571924,-149.73718000050127],[25.07108494820363,-91.51468000014447],[-105.47211131697263,-117.23239000045922],[-164.42406049729507,-255.34724999988754],[-190.47610587926007,-274.2557000002158],[-245.24954090177198,-152.8312900004117],[-225.89443694721493,-144.9573899998036],[-242.84430137592364,-86.1582099997996],[-248.2207191410039,-66.61762999996412],[-289.27014039412336,81.88855999954754],[-265.3686621179224,127.05813000023696],[-172.18685316560595,266.4483399995973],[-61.07421935081942,428.17380999993236],[-50.32138382065889,421.37564000007546],[-45.501472454972486,427.0204499998499],[-42.0303816868808,431.6449799995212],[-40.077893130666986,433.85189000009564],[-50.06671139923415,442.79042999974934],[43.53955158744979,538.9407299996947],[153.08642163247362,615.6835299997838],[312.72830001199867,696.0860300000888]]
def inside(p):
    x,y=p; flag=False
    for (a,c),(d,e) in zip(bound,bound[1:]):
        if (c>y)!=(e>y) and x<(d-a)*(y-c)/(e-c)+a: flag=not flag
    return flag
s=b.context.scene; win=b.context.window
full=s.view_layers["02 Full Detail + Render"]; old=s.view_layers["01 Interactive Overview"]
assert len(s.view_layers)==2 and len(s.objects)==6135
original=list(s.objects); old_names={o.name for o in original}
def state(layer):
    return {o.name:(o.hide_get(view_layer=layer),o.hide_render,o.hide_viewport) for o in layer.objects if o.name in old_names}
def matrices():
    return {o.name:tuple(round(x,7) for row in o.matrix_world for x in row) for o in original}
def visible(layer):
    return sum(len(o.data.polygons) for o in layer.objects if o.type=="MESH" and not o.hide_get(view_layer=layer) and not o.hide_viewport)
s.frame_set(1)
before_full=state(full);before_old=state(old);before_m=matrices();basefaces=visible(full);oldfaces=visible(old)
assert (basefaces,oldfaces)==(194041317,10456843)
nav=s.view_layers.new("00 Campus Fast Navigation")
nav.use=False
for o in original:
    if o.name in before_old: o.hide_set(before_old[o.name][0],view_layer=nav)
    else: o.hide_set(True,view_layer=nav)
navcol=b.data.collections.new("NAV ONLY | campus tree batches and overview proxies")
s.collection.children.link(navcol);navcol.hide_render=True;navcol.hide_select=True
full.layer_collection.children[navcol.name].exclude=True
old.layer_collection.children[navcol.name].exclude=True
# Decimate only the tiny native tree prototype; the high-detail source is never modified.
proto=b.data.meshes["Broadleaf variant.001"]
temp=b.data.objects.new("NAV temporary trimmed prototype",proto);navcol.objects.link(temp)
win.view_layer=nav
mod=temp.modifiers.new("NAV silhouette decimation","DECIMATE");mod.ratio=.12
dg=b.context.evaluated_depsgraph_get()
mesh=b.data.meshes.new_from_object(temp.evaluated_get(dg))
assert len(mesh.polygons)>30 and len(mesh.polygons)<len(proto.polygons)
verts=np.array([list(v.co) for v in mesh.vertices],dtype=float)
lo=verts.min(axis=0);hi=verts.max(axis=0);vn=(verts-lo)/np.maximum(hi-lo,1e-6)
faces=[tuple(p.vertices) for p in mesh.polygons]; mids=[p.material_index for p in mesh.polygons]; mats=list(mesh.materials)
b.data.objects.remove(temp,do_unlink=True)
batches=collections.defaultdict(lambda:[[],[],[]]); tree_count=0; outside_trees=0; removed_tree_faces=0
def is_tree(o):
    n=o.data.name.lower()
    return (n.startswith("viewport only | crown envelope") or n.startswith("broadleaf variant") or n.startswith("metasequoia") or n.startswith("hd botanical branch leaf") or n.startswith("cc0 imported botanical fir_tree"))
for o in original:
    if o.type!="MESH" or o.name not in before_old or before_old[o.name][0] or o.hide_viewport or not is_tree(o): continue
    # Center in world XY; source bounds and source transform are preserved in each proxy.
    o.hide_set(True,view_layer=nav);removed_tree_faces+=len(o.data.polygons)
    bb=np.array([list(v) for v in o.bound_box],dtype=float); mn=bb.min(axis=0); mx=bb.max(axis=0)
    c=o.matrix_world@Vector((mn+mx)*.5)
    if not inside((c.x,c.y)):
        outside_trees+=1;continue
    key=(math.floor(c.x/100),math.floor(c.y/100)); vs,fs,ms=batches[key];off=len(vs)
    vs.extend([tuple(o.matrix_world@Vector(mn+v*(mx-mn))) for v in vn])
    fs.extend([tuple(i+off for i in f) for f in faces]);ms.extend(mids);tree_count+=1
for (x,y),(vs,fs,ms) in batches.items():
    m=b.data.meshes.new(f"NAV cluster {x},{y}");m.from_pydata(vs,[],fs);m.update()
    for mat in mats:m.materials.append(mat)
    for poly,mid in zip(m.polygons,ms):poly.material_index=min(mid,len(mats)-1)
    ob=b.data.objects.new(m.name,m);navcol.objects.link(ob);ob.hide_render=True;ob.hide_select=True
    ob["Purpose"]="Overview only; source trees preserved in other view layers."
b.data.meshes.remove(mesh)
# Proven map background/animated weather collections are excluded from navigation only.
exclude_prefixes=("17 | Real DEM terrain and OSM city surroundings","91 | Verified retail context","26 | Animated 3D rain","27 | Local scattering fog","07 | Dusk lighting","13 | HD2D lights and practicals","22 | Rain-night lights","08 | Cameras","VIEWPORT ONLY | simplified trees")
excluded=[]
for lc in nav.layer_collection.children:
    if lc.name.startswith(exclude_prefixes):
        lc.exclude=True;excluded.append(lc.name)
# Large professionally detailed lion scans are tiny in a campus-scale overview; never remove from source or render.
lion_faces=0
for o in original:
    if o.name in nav.objects and o.type=="MESH" and "Rama WIPO sculpture" in o.data.name and not o.hide_get(view_layer=nav):
        lion_faces+=len(o.data.polygons);o.hide_set(True,view_layer=nav)
# Second visual review: three retail context objects were linked to mixed campus collections.
# Hide those precise objects in the navigation layer only; gate structures and connecting roads stay.
residual_mall=["Retail real room partitions and ceiling behind translucent curtainwall","Actual source photo mall cantilever white angular entrance canopy","Observed mall entry local hardstanding over verified context terrain"]
for n in residual_mall:
    o=b.data.objects.get(n)
    assert o and n in nav.objects
    o.hide_set(True,view_layer=nav)
# Remove excessive screen-space effects from the starting viewport; these do not affect actual render materials.
for ws in b.data.workspaces:
    for scr in ws.screens:
        for a in scr.areas:
            for sp in a.spaces:
                if sp.type=="VIEW_3D":
                    sp.shading.show_cavity=False;sp.shading.show_shadows=False;sp.shading.show_specular_highlight=False
                    sp.overlay.show_overlays=False;sp.show_gizmo=False
win.workspace=b.data.workspaces["Layout"];win.view_layer=nav
b.context.view_layer.update()
assert matrices()==before_m and state(full)==before_full and state(old)==before_old
assert visible(full)==basefaces and visible(old)==oldfaces
assert full.use and not old.use and not nav.use
newfaces=visible(nav)
assert newfaces==2078552,(newfaces,oldfaces)
q=dict(residual_mall_meshes_hidden_after_visual_review=residual_mall,source=str(src.name),source_objects=len(original),full_faces=basefaces,interactive_faces=oldfaces,fast_nav_faces=newfaces,reduction_vs_full_pct=100*(1-newfaces/basefaces),reduction_vs_interactive_pct=100*(1-newfaces/oldfaces),trees_in_nav=tree_count,external_trees_excluded=outside_trees,proxy_mesh_faces=len(faces),tree_batches=len(batches),removed_visible_tree_faces=removed_tree_faces,lion_full_faces_hidden_in_nav=lion_faces,excluded_nav_collections=excluded,full_detail_and_original_interactive_unchanged=True,original_matrices_unchanged=True,packed_images=sum(bool(x.packed_file) for x in b.data.images),missing_images=[x.name for x in b.data.images if x.source=="FILE" and x.users and not x.packed_file],default_view_layer=win.view_layer.name,default_workspace=win.workspace.name)
assert not q["missing_images"] and q["packed_images"]==96
s["Fast navigation"]="Campus-only overview, merged low-cost vegetation proxies; original interactive and render layer preserved. Select the other layer for individual edits or render."
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
out.with_suffix(".qa.json").write_text(json.dumps(q,indent=2),encoding="utf8")
print("NAV_QA",json.dumps(q),flush=True)
