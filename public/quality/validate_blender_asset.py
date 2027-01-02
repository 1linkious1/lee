#!/usr/bin/env python3
"""Read-only Blender 4.x/5.x mesh/material intake gate. Run inside Blender.
   --json-out path writes ONLY the explicit report; never saves the input .blend.
"""
import argparse, json, math, os, sys, collections
import bpy

VERSION = "1.1.0"
LEVELS = ("ERROR", "REVIEW", "INFO")
ISSUES = []
def issue(level, code, scope, **detail):
    ISSUES.append({"level": level, "code": code, **scope, **detail})

def args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json-out", help="Explicit JSON report path (must not be a .blend or input file).")
    p.add_argument("--allow-external", action="store_true", help="Existing external maps are REVIEW instead of ERROR; missing maps remain ERROR.")
    p.add_argument("--fail-on-error", action="store_true", help="Raise after writing report; combine Blender --python-exit-code 20 for CI.")
    p.add_argument("--scene", help="Audit only named scene; default all scenes.")
    p.add_argument("--low-face-threshold", type=int, default=16)
    p.add_argument("--mass-dimension", type=float, default=2.0, help="Minimum XYZ dimensions in meters for low-face mass hint.")
    p.add_argument("--uv-area-epsilon", type=float, default=1e-12)
    p.add_argument("--face-area-epsilon", type=float, default=1e-12)
    p.add_argument("--vertex-manifold-check", action="store_true", help="Additional BMesh vertex manifold check for expected-closed or edge-closed meshes; costs memory.")
    return p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
A=args()

def socket_label(s):
    return str(getattr(s, "name", getattr(s, "identifier", "")))
def linked_inputs(n):
    return [s for s in n.inputs if s.is_linked]
def active_output_nodes(tree, typ):
    ns=[n for n in tree.nodes if n.type==typ]
    active=[n for n in ns if getattr(n,"is_active_output", False)]
    return active or ns

# Scene/view-layer collection inclusion. A mesh with at least one unexcluded render
# path is included. hide_viewport/hide_set are intentionally not render flags.
def visible_objects(scene):
    found={}
    def walk(lc, ancestry=()):
        if getattr(lc,"exclude",False) or lc.collection.hide_render:return
        for o in lc.collection.objects:
            if not o.hide_render:
                item=found.setdefault(o.as_pointer(),{"object":o,"layers":set()})
                item["layers"].add(layer.name)
        for ch in lc.children:walk(ch,ancestry+(lc.collection.name,))
    for layer in scene.view_layers:
        if not getattr(layer,"use",True):continue
        if layer.material_override is not None:
            issue("REVIEW","VIEW_LAYER_MATERIAL_OVERRIDE",{"scene":scene.name,"view_layer":layer.name},material=layer.material_override.name)
        walk(layer.layer_collection)
    return found

# Reachability of nodes from active material outputs. Shader groups are conservative:
# inspect internal linked outputs, but cross-group mappings or roles are unresolved.
def reachable(tree, roots, depth=0, seen_groups=None):
    found={};seen=set();group_unknown=False
    def trace_input(t,s,path,stack,used_inner):
        for link in s.links:
            if getattr(link,"is_valid",True):
                trace_node(t,link.from_node,path,stack,used_inner,link.from_socket)
    def trace_node(t,n,path,stack,used_inner,out_socket=None):
        nonlocal group_unknown
        ident=getattr(out_socket,"identifier","") if out_socket else ""
        key=(t.as_pointer(),n.as_pointer(),path,ident if n.type in {"GROUP","GROUP_INPUT"} else "")
        if key in seen:return
        seen.add(key)
        found[(t.as_pointer(),n.as_pointer())]=(t,n,path)
        if n.type=="GROUP_INPUT":
            if out_socket is not None:used_inner.add((ident,socket_label(out_socket)))
            return
        if n.type=="GROUP":
            group_unknown=True
            gt=getattr(n,"node_tree",None)
            if not gt or gt.as_pointer() in stack or len(stack)>12:return
            nested_used=set()
            # Only the group output actually linked by parent graph is traced.
            for g in active_output_nodes(gt,"GROUP_OUTPUT"):
                found[(gt.as_pointer(),g.as_pointer())]=(gt,g,path+"/"+n.name)
                selected=[s for s in g.inputs if s.identifier==ident] if ident else []
                if not selected and out_socket is not None:
                    selected=[s for s in g.inputs if socket_label(s)==socket_label(out_socket)]
                if len(selected)!=1:continue  # ambiguous -> group review, not guessed error
                trace_input(gt,selected[0],path+"/"+n.name,stack+(gt.as_pointer(),),nested_used)
            # Only outer inputs reached by the selected internal path.
            for inp_id,inp_name in nested_used:
                match=[s for s in n.inputs if s.identifier==inp_id]
                if not match:match=[s for s in n.inputs if socket_label(s)==inp_name]
                if len(match)==1:trace_input(t,match[0],path,stack,used_inner)
            return
        for inp in linked_inputs(n):trace_input(t,inp,path,stack,used_inner)
    for t,n,path in roots:trace_node(t,n,path,(t.as_pointer(),),set())
    return found,group_unknown

# UV source tracing. An unlinked Image Texture Vector uses active render UV;
# Generated/Object/Geometry coordinates are explicit non-UV. Unknown routes never
# substitute a guessed UV requirement. Mixed dependency retains proven UV requirements.
def coords_from_socket(sock, seen=None, depth=0):
    if seen is None:seen=set()
    if depth>18:return {("UNKNOWN","trace depth")}
    if sock is None or not sock.is_linked:return {("CONSTANT","unlinked vector")}
    out=set()
    for link in sock.links:
        n=link.from_node;out_sock=link.from_socket
        key=(n.as_pointer(),out_sock.as_pointer())
        if key in seen:
            out.add(("UNKNOWN","cycle or shared branch"));continue
        ss=seen|{key};typ=n.type;label=socket_label(out_sock)
        if typ=="UVMAP":
            out.add(("UNKNOWN","UV Map from instancer") if getattr(n,"from_instancer",False) else ("UV",getattr(n,"uv_map","") or "<ACTIVE_RENDER>"))
        elif typ=="TEX_COORD":
            if label=="UV":
                out.add(("UNKNOWN","Texture Coordinate UV from instancer") if getattr(n,"from_instancer",False) else ("UV","<ACTIVE_RENDER>"))
            else:out.add(("NON_UV",label))
        elif typ in {"NEW_GEOMETRY","GEOMETRY"}:out.add(("NON_UV","Geometry:"+label))
        elif typ=="ATTRIBUTE":out.add(("ATTRIBUTE",str(getattr(n,"attribute_name",""))))
        elif typ in {"REROUTE","MAPPING","VECTOR_ROTATE","VECTOR_TRANSFORM"}:
            inp=n.inputs.get("Vector") if typ!="REROUTE" else (n.inputs[0] if n.inputs else None)
            out|=coords_from_socket(inp,ss,depth+1)
        elif typ in {"VECT_MATH","VECTOR_MATH","SEPARATE_XYZ","COMBINE_XYZ","SEPXYZ","COMBXYZ","MATH","MIX","MIX_RGB","SEPARATE_COLOR","COMBINE_COLOR","SEP_COLOR","COMB_COLOR","SEPRGB","COMBRGB"}:
            ins=linked_inputs(n)
            if not ins:out.add(("CONSTANT",n.name))
            for i in ins:out|=coords_from_socket(i,ss,depth+1)
        elif typ in {"VALUE","RGB"}:out.add(("CONSTANT",typ))
        else:out.add(("UNKNOWN",typ+":"+label))
    return out or {("UNKNOWN","no valid source")}
def mapping(n):
    v=n.inputs.get("Vector")
    if v is None:return {("UNKNOWN","no Vector socket")}
    if not v.is_linked:return {("UV","<ACTIVE_RENDER>")}
    return coords_from_socket(v)

# Downstream roles direct or via common color/math nodes. Alpha output is
# explicitly exempt from color-space classification because alpha isn't gamma transformed.
DATA_INPUTS={"Roughness","Metallic","IOR","Alpha","Normal","Coat Normal","Tangent","Anisotropic IOR Level",
             "Anisotropic","Anisotropic Rotation","Transmission Weight","Transmission",
             "Specular IOR Level","Coat Weight","Coat Roughness","Sheen Weight","Sheen Roughness",
             "Subsurface Weight","Subsurface Radius","Subsurface Scale","Subsurface IOR","Subsurface Anisotropy",
             "Emission Strength","Weight","IOR Level","Specular","Clearcoat","Clearcoat Roughness","Clearcoat Normal"}
COLOR_INPUTS={"Base Color","Emission Color","Emission","Coat Tint","Sheen Tint","Tint","Color","Subsurface Color"}
def downstream_roles(tree,node,reach):
    roles=set();todo=[];seen=set()
    for o in node.outputs:
        if socket_label(o)=="Alpha":
            if o.is_linked:roles.add("ALPHA_CHANNEL")
        else:todo.extend(o.links)
    while todo:
        link=todo.pop();dest=link.to_node;s=link.to_socket
        if (tree.as_pointer(),dest.as_pointer()) not in reach:continue
        key=(dest.as_pointer(),s.as_pointer())
        if key in seen:continue
        seen.add(key);nt=dest.type;nm=socket_label(s)
        if nt=="BSDF_PRINCIPLED":
            roles.add("COLOR" if nm in COLOR_INPUTS else ("DATA" if nm in DATA_INPUTS else "UNKNOWN_ROLE:"+nt+"."+nm));continue
        if nt in {"NORMAL_MAP","BUMP","DISPLACEMENT","VECTOR_DISPLACEMENT"}:
            roles.add("DATA");continue
        if nt in {"BSDF_DIFFUSE","BSDF_GLOSSY","BSDF_GLASS","BSDF_REFRACTION","BSDF_TRANSPARENT","BSDF_TOON","BSDF_VELVET","BSDF_SHEEN","EMISSION","VOLUME_PRINCIPLED","VOLUME_ABSORPTION","VOLUME_SCATTER"}:
            roles.add("COLOR" if nm in COLOR_INPUTS else ("DATA" if nm in DATA_INPUTS or nm in {"Density","Anisotropy","Strength"} else "UNKNOWN_ROLE:"+nt+"."+nm));continue
        if nt in {"MIX_SHADER","ADD_SHADER"}:
            if nm in {"Fac","Factor"}:roles.add("DATA")
            else:roles.add("UNKNOWN_ROLE:"+nt+"."+nm)
            continue
        if nt in {"GROUP","GROUP_OUTPUT","GROUP_INPUT","OUTPUT_MATERIAL"}:
            roles.add("DATA" if nt=="OUTPUT_MATERIAL" and nm=="Displacement" else "UNKNOWN_ROLE:"+nt+"."+nm);continue
        if nt in {"MIX_RGB","MIX","VALTORGB","HUE_SAT","BRIGHTCONTRAST","GAMMA","INVERT","CURVE_RGB","RGBTOBW","MATH","VECT_MATH","VECTOR_MATH","SEPARATE_COLOR","COMBINE_COLOR","SEPARATE_RGB","COMBINE_RGB","SEPARATE_XYZ","COMBINE_XYZ","SEPXYZ","COMBXYZ","SEP_COLOR","COMB_COLOR","SEPRGB","COMBRGB","REROUTE","MAP_RANGE","CLAMP","RGB_CURVE"}:
            # Factor of a Mix is numerical data, even when mix output is color.
            if nt in {"MIX_RGB","MIX"} and nm in {"Fac","Factor"}:
                roles.add("DATA");continue
            for o in dest.outputs:todo.extend(o.links)
        else:
            roles.add("UNKNOWN_ROLE:"+nt+"."+nm)
    return roles or {"UNKNOWN_ROLE:no proven terminal"}

def image_state(img):
    packed_count=len(getattr(img,"packed_files",[]))
    if not packed_count and getattr(img,"packed_file",None):packed_count=1
    source=str(img.source)
    filepath=img.filepath or ""
    if source in {"FILE","MOVIE","SEQUENCE","TILED"}:
        # Only filesystem existence, no reading external file bytes.
        try:path=bpy.path.abspath(filepath,library=getattr(img,"library",None))
        except Exception:path=bpy.path.abspath(filepath)
        exists=os.path.isfile(path) if path and "<UDIM>" not in path else None
    else:exists=None
    expected_tiles=len(img.tiles) if source=="TILED" else None
    cs=img.colorspace_settings
    cname=cs.name
    data=bool(getattr(cs,"is_data",False)) or "non-color" in cname.lower() or cname.lower() in {"raw","data"}
    return {"image":img.name,"source":source,"packed_count":packed_count,"expected_tiles":expected_tiles,
            "file_basename":os.path.basename(filepath),"external_exists":exists,
            "color_space":cname,"is_data_space":data}

# Material graph metadata is cached per data-block. UV issues are object-local,
# material/color/portability issues are reported with the material and object context.
MC={}
def inspect_material(mat):
    key=mat.as_pointer()
    if key in MC:return MC[key]
    result={"material":mat.name,"flags":[],"texture_nodes":[],"non_node":not mat.use_nodes or mat.node_tree is None,
            "has_surface":False,"has_volume":False,"uniform_matte_white":False}
    if result["non_node"]:
        result["flags"].append(("REVIEW","LEGACY_OR_NON_NODE_MATERIAL",{}))
        MC[key]=result;return result
    tree=mat.node_tree;outs=active_output_nodes(tree,"OUTPUT_MATERIAL")
    roots=[]
    for n in outs:
        if n.inputs.get("Surface") is not None and n.inputs["Surface"].is_linked:result["has_surface"]=True
        if n.inputs.get("Volume") is not None and n.inputs["Volume"].is_linked:result["has_volume"]=True
        if linked_inputs(n):roots.append((tree,n,tree.name))
    if not outs or not (result["has_surface"] or result["has_volume"]):
        result["flags"].append(("ERROR","MATERIAL_OUTPUT_NO_SURFACE_OR_VOLUME",{}))
    reach,groups=reachable(tree,roots)
    if groups:result["flags"].append(("REVIEW","GROUP_GRAPH_CROSS_CONTEXT_UNRESOLVED",{}))
    for (_, _),(t,n,path) in reach.items():
        if n.type!="TEX_IMAGE":continue
        if n.image is None:
            result["flags"].append(("ERROR","REACHABLE_IMAGE_NODE_WITHOUT_IMAGE",{"node":n.name,"node_path":path}));continue
        state=image_state(n.image);roles=downstream_roles(t,n,reach)
        routes=mapping(n)
        result["texture_nodes"].append({"node":n.name,"node_path":path,**state,"roles":sorted(roles),"mapping":sorted([list(r) for r in routes])})
        extra={"node":n.name,"node_path":path,"image":state["image"]}
        if state["source"]=="TILED" and state["expected_tiles"] is not None and state["packed_count"]<state["expected_tiles"]:
            result["flags"].append(("REVIEW" if A.allow_external else "ERROR","INCOMPLETE_UDIM_PACKING",{**extra,"packed":state["packed_count"],"tiles":state["expected_tiles"]}))
        elif state["source"] in {"FILE","MOVIE","SEQUENCE","TILED"} and not state["packed_count"]:
            if state["external_exists"] is False:
                result["flags"].append(("ERROR","EXTERNAL_IMAGE_MISSING",extra))
            else:
                result["flags"].append(("REVIEW" if A.allow_external else "ERROR","IMAGE_NOT_PACKED",extra))
        elif state["source"]=="GENERATED" and not state["packed_count"]:
            result["flags"].append(("REVIEW","GENERATED_IMAGE_NOT_PACKED_VERIFY_PERSISTENCE",extra))
        if state["source"] in {"MOVIE","SEQUENCE"}:
            result["flags"].append(("REVIEW","MOVIE_OR_SEQUENCE_PORTABILITY_VERIFY",extra))
        if "DATA" in roles and "COLOR" in roles:
            result["flags"].append(("REVIEW","MIXED_COLOR_DATA_IMAGE_ROLES",extra))
        elif "DATA" in roles and not state["is_data_space"]:
            result["flags"].append(("REVIEW","DATA_IMAGE_COLORSPACE_NOT_NON_COLOR",{**extra,"color_space":state["color_space"]}))
        elif "COLOR" in roles and state["is_data_space"]:
            result["flags"].append(("REVIEW","COLOR_IMAGE_MARKED_NON_COLOR",{**extra,"color_space":state["color_space"]}))
        if any(x.startswith("UNKNOWN_ROLE") for x in roles):
            result["flags"].append(("INFO","IMAGE_ROLE_UNRESOLVED",{**extra,"roles":sorted(roles)}))
    # A constant valid Principled shader (glass/metal/paint) is a legitimate material.
    # Only suspicious white matte building-sized low-face mass triggers a soft hint.
    def get_default(n,names,fallback):
        for label in names:
            s=n.inputs.get(label)
            if s is not None:
                return fallback if s.is_linked else s.default_value
        return fallback
    for (_, _),(t,n,path) in reach.items():
        if n.type!="BSDF_PRINCIPLED":continue
        base=get_default(n,["Base Color"],None)
        trans=get_default(n,["Transmission Weight","Transmission"],-1)
        metal=get_default(n,["Metallic"],-1)
        if base is not None and min(base[:3])>.65 and 0<=trans<.05 and 0<=metal<.05:
            result["uniform_matte_white"]=True
    MC[key]=result;return result

# UV audit per requested layer and per faces assigned to the sampled material.
# Supports legacy UVLoop data and modern attribute UV arrays.
def render_uv(mesh):
    for l in mesh.uv_layers:
        if getattr(l,"active_render",False):return l
    return mesh.uv_layers.active
def uv_at(layer, idx):
    arr=getattr(layer,"uv",None)
    if arr is not None:
        try:return tuple(arr[idx].vector)
        except Exception:pass
    return tuple(layer.data[idx].uv)
def audit_uv(mesh, layer, face_indices):
    n=collapsed=nonfinite=outside=0;amin=None;amax=0.
    for i in face_indices:
        p=mesh.polygons[i]
        vals=[uv_at(layer,k) for k in p.loop_indices]
        n+=1
        if len(vals)<3 or any(not math.isfinite(v) for u in vals for v in u):
            nonfinite+=1;continue
        area=abs(sum(vals[j][0]*vals[(j+1)%len(vals)][1]-vals[j][1]*vals[(j+1)%len(vals)][0] for j in range(len(vals))))*.5
        box=(max(x[0] for x in vals)-min(x[0] for x in vals))*(max(x[1] for x in vals)-min(x[1] for x in vals))
        if area<=max(A.uv_area_epsilon,box*1e-10):collapsed+=1
        if any(v<0 or v>1 for u in vals for v in u):outside+=1
        amin=area if amin is None else min(amin,area);amax=max(amax,area)
    return {"faces_checked":n,"collapsed_uv_faces":collapsed,"nonfinite_uv_faces":nonfinite,"out_of_01_faces_informational":outside,"min_uv_area":amin,"max_uv_area":amax}

# Structural geometry check base mesh. Explicit custom property "expected_closed"
# enables hard boundary/manifold gate; otherwise open sheet can be intentional.
GC={}
VC={}
def vertex_manifold(mesh):
    key=mesh.as_pointer()
    if key not in VC:
        import bmesh
        bm=bmesh.new()
        try:
            bm.from_mesh(mesh);VC[key]=sum(not v.is_manifold for v in bm.verts)
        finally:bm.free()
    return VC[key]
def geometry(mesh):
    key=mesh.as_pointer()
    if key in GC:return GC[key]
    deg=0;nonfinite=0;bad_vertices=0;edge_counts=collections.Counter()
    for v in mesh.vertices:
        if any(not math.isfinite(x) for x in v.co):bad_vertices+=1
    for p in mesh.polygons:
        if not math.isfinite(p.area):nonfinite+=1
        elif len(p.vertices)<3 or p.area<=A.face_area_epsilon:deg+=1
        for k in p.edge_keys:edge_counts[tuple(sorted(k))]+=1
    boundary=sum(v==1 for v in edge_counts.values());multi=sum(v>2 for v in edge_counts.values())
    loose=sum(tuple(sorted(e.vertices)) not in edge_counts for e in mesh.edges)
    result={"vertices":len(mesh.vertices),"edges":len(mesh.edges),"faces":len(mesh.polygons),
            "degenerate_faces":deg,"nonfinite_faces":nonfinite,"nonfinite_vertices":bad_vertices,
            "boundary_edges":boundary,"multi_face_edges":multi,"loose_edges":loose}
    GC[key]=result;return result

def custom_bool(obj, name):
    val=obj.get(name, obj.data.get(name,False))
    return val is True or val==1 or (isinstance(val,str) and val.strip().lower() in {"true","yes","1"})

def mass_effective_thickness(o,scale):
    # For a closed low-face mesh only, 2*volume/surface-area approximates
    # sheet thickness and rejects thin tilted panels with oversized world AABBs.
    # Never used as hard gate or inferred architectural dimension.
    from mathutils import Vector
    M=o.matrix_world;origin=M.translation
    vv=[(M@v.co-origin)*scale for v in o.data.vertices]
    vol=0.;area=0.
    for p in o.data.polygons:
        for j in range(1,len(p.vertices)-1):
            a,b,c=[vv[p.vertices[k]] for k in (0,j,j+1)]
            vol+=a.dot(b.cross(c))/6.
            area+=(b-a).cross(c-a).length*.5
    return 2*abs(vol)/area if area>0 else 0.

def audit_object(scene, item):
    o=item["object"];mesh=o.data;scope={"scene":scene.name,"object":o.name,"mesh":mesh.name}
    start=len(ISSUES);g=geometry(mesh)
    result={**scope,"view_layers":sorted(item["layers"]),"geometry":g,"expected_closed":custom_bool(o,"expected_closed"),
            "material_slots":len(o.material_slots),"used_materials":[],"uv_results":[]}
    if not g["faces"]:issue("REVIEW","MESH_WITHOUT_FACES",scope)
    det=float(o.matrix_world.to_3x3().determinant())
    if not math.isfinite(det) or det==0:
        issue("ERROR","SINGULAR_OR_NONFINITE_OBJECT_TRANSFORM",scope,determinant=(det if math.isfinite(det) else None))
    if g["degenerate_faces"] or g["nonfinite_faces"] or g["nonfinite_vertices"]:
        issue("ERROR","DEGENERATE_OR_NONFINITE_GEOMETRY",scope,counts={k:g[k] for k in ("degenerate_faces","nonfinite_faces","nonfinite_vertices")})
    if A.vertex_manifold_check and (result["expected_closed"] or (g["faces"] and not g["boundary_edges"] and not g["multi_face_edges"])):
        k=vertex_manifold(mesh)
        result["nonmanifold_vertices"]=k
        if k:issue("ERROR" if result["expected_closed"] else "REVIEW","NONMANIFOLD_VERTICES",scope,count=k)
    if g["multi_face_edges"]:issue("ERROR" if result["expected_closed"] else "REVIEW","NONMANIFOLD_MULTI_FACE_EDGES",scope,count=g["multi_face_edges"])
    if g["boundary_edges"] or g["loose_edges"]:
        if result["expected_closed"] and not custom_bool(o,"allow_open"):level="ERROR"
        elif custom_bool(o,"allow_open"):level="INFO"
        else:level="REVIEW"
        issue(level,"OPEN_OR_LOOSE_EDGES",scope,boundary=g["boundary_edges"],loose=g["loose_edges"])
    if any(m.show_render for m in o.modifiers):
        result["render_modifiers"]=[{"name":m.name,"type":m.type} for m in o.modifiers if m.show_render]
        if any(m.type in {"NODES","REMESH","BOOLEAN","SKIN","SOLIDIFY","DECIMATE","SUBSURF","MIRROR","ARRAY"} and m.show_render for m in o.modifiers):
            issue("REVIEW","RENDER_MODIFIER_BASE_MESH_ONLY",scope,modifiers=result["render_modifiers"])
    # Each used slot, then group faces by actual material pointer (supports object-linked slots).
    by=collections.defaultdict(list);missing=[]
    for p in mesh.polygons:
        ix=p.material_index
        mat=o.material_slots[ix].material if 0<=ix<len(o.material_slots) else None
        if mat is None:missing.append(p.index)
        else:by[mat.as_pointer()].append(p.index)
    if missing:issue("ERROR","FACES_WITHOUT_MATERIAL",scope,face_count=len(missing),sample_face_indices=missing[:12])
    used={}
    for slot in o.material_slots:
        if slot.material is not None:used[slot.material.as_pointer()]=slot.material
    for ptr,ids in by.items():
        mat=used[ptr];mi=inspect_material(mat)
        result["used_materials"].append({"material":mat.name,"faces":len(ids),"reachable_images":len(mi["texture_nodes"]),"has_surface":mi["has_surface"],"has_volume":mi["has_volume"]})
        mscope={**scope,"material":mat.name}
        for level,code,detail in mi["flags"]:issue(level,code,mscope,**detail)
        # Consolidate repeated map dependencies to each requested UV layer.
        required=collections.defaultdict(list)
        for t in mi["texture_nodes"]:
            for route,detail in t["mapping"]:
                if route=="UV":required[detail].append(t["node"])
                elif route=="ATTRIBUTE":
                    if mesh.uv_layers.get(detail) is not None:required[detail].append(t["node"])
                    else:issue("REVIEW","IMAGE_MAPPING_UNRESOLVED",mscope,node=t["node"],image=t["image"],reason="Attribute "+repr(detail)+" not proven UV")
                elif route in {"UNKNOWN","CONSTANT"}:
                    issue("REVIEW","IMAGE_MAPPING_UNRESOLVED",mscope,node=t["node"],image=t["image"],reason=route+":"+detail)
        for layer_name,nodes in required.items():
            layer=render_uv(mesh) if layer_name=="<ACTIVE_RENDER>" else mesh.uv_layers.get(layer_name)
            if layer is None:
                issue("ERROR","IMAGE_UV_LAYER_MISSING",mscope,required_layer=layer_name,texture_nodes=nodes,faces=len(ids));continue
            try:
                a=audit_uv(mesh,layer,ids)
                result["uv_results"].append({"material":mat.name,"layer":layer.name,"texture_nodes":nodes,**a})
                if a["collapsed_uv_faces"] or a["nonfinite_uv_faces"]:
                    issue("ERROR","UV_DEGENERATE_OR_NONFINITE",mscope,layer=layer.name,texture_nodes=nodes,**a)
            except Exception as e:issue("REVIEW","UV_LAYER_READ_UNRESOLVED",mscope,layer=layer.name,error=type(e).__name__+": "+str(e))
    # Assets with valid non-textured glass, metal, and other shaders aren't treated as white models.
    cm=float(scene.unit_settings.scale_length or 1.0)
    dims=[abs(float(x))*cm for x in o.dimensions]
    result["dimensions_m_approx"]=[v if math.isfinite(v) else None for v in dims]
    if any(not math.isfinite(v) for v in dims):issue("ERROR","NONFINITE_OBJECT_DIMENSIONS",scope)
    if all(math.isfinite(v) for v in dims) and 0<g["faces"]<=A.low_face_threshold and min(dims)>=A.mass_dimension and not g["boundary_edges"] and not g["multi_face_edges"] and not g["loose_edges"]:
        effective=mass_effective_thickness(o,cm)
        result["low_face_effective_thickness_m_hint"]=effective
        if effective>=max(.2,.15*min(dims)):
            issue("REVIEW","LOW_FACE_LARGE_MASS_HINT",scope,faces=g["faces"],dimensions_m=dims,effective_thickness_m=effective)
            if by and any(inspect_material(used[k])["uniform_matte_white"] for k in by):
                issue("REVIEW","UNIFORM_WHITE_MATTE_MASS_HINT",scope,note="Aesthetic candidate hint only; a valid constant material is not missing.")
    result["issue_counts"]={l:sum(k["level"]==l for k in ISSUES[start:]) for l in LEVELS}
    return result

def main():
    scenes=[bpy.data.scenes[A.scene]] if A.scene and A.scene in bpy.data.scenes else list(bpy.data.scenes)
    if A.scene and not any(s.name==A.scene for s in scenes):raise ValueError("scene not found")
    reports=[];sc=[]
    for scene in scenes:
        active=visible_objects(scene)
        mesh_items=[i for i in active.values() if i["object"].type=="MESH"]
        excluded=sum(o.type=="MESH" for o in scene.objects)-len(mesh_items)
        other=[i["object"] for i in active.values() if i["object"].type!="MESH"]
        instances=[o.name for o in other if getattr(o,"instance_type","NONE")!="NONE"]
        if instances:issue("REVIEW","NON_MESH_INSTANCERS_NOT_EXPANDED",{"scene":scene.name},count=len(instances),sample=instances[:15])
        sc.append({"scene":scene.name,"render_enabled_base_meshes":len(mesh_items),"excluded_or_hidden_meshes":max(0,excluded),"non_mesh_instances":len(instances)})
        for i in sorted(mesh_items,key=lambda i:i["object"].name):reports.append(audit_object(scene,i))
    counts={l:sum(x["level"]==l for x in ISSUES) for l in LEVELS}
    gate="TECHNICAL_FAILED" if counts["ERROR"] else ("TECHNICAL_REVIEW_REQUIRED" if counts["REVIEW"] else "TECHNICAL_CHECKS_NO_FINDINGS")
    summary={"validator_version":VERSION,"blender":bpy.app.version_string,"input_file":os.path.basename(bpy.data.filepath),
             "technical_gate":gate,"aesthetic_or_site_accuracy":"NOT_EVALUATED","counts":counts,
             "scenes":sc,"objects":reports,"materials":[{k:v for k,v in m.items() if k!="flags"} for m in MC.values()],
             "issues":ISSUES,"limitations":["Audits original mesh and linked material tree, not evaluated modifier/Geometry Node results.","External image existence checks only, no file bytes read; sequence/UDIM completeness may require manual inspection.","Shader group, attributes and unsupported mapping routes remain explicit review, not assumed UV.","UV face area only; overlapping islands, intentional seams and real-world UV scale cannot be certified.","Open sheets can be legitimate; expected_closed custom property makes boundary issues fail. Optional --vertex-manifold-check extends edge checks to BMesh vertex fans.","Technical success is not photo correspondence, site accuracy or independent aesthetic approval."]}
    payload=json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)
    if A.json_out:
        path=os.path.abspath(A.json_out)
        if not path.lower().endswith(".json") or (os.path.samefile(path,bpy.data.filepath) if os.path.exists(path) and bpy.data.filepath else False):
            raise ValueError("Report path must end in .json and must not point to input blend")
        with open(path,"w",encoding="utf-8") as f:f.write(payload+"\n")
    print("BLENDER_ASSET_VALIDATION_JSON_BEGIN");print(payload);print("BLENDER_ASSET_VALIDATION_JSON_END")
    if A.fail_on_error and counts["ERROR"]:raise RuntimeError(f"Technical gate failed: {counts['ERROR']} errors")
if __name__=="__main__":main()
