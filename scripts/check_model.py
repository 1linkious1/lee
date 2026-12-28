"""Run only after reviewing the input file, with Blender --disable-autoexec.
Reports integrity hints; never writes or executes embedded code."""
import bpy, sys, os, json, traceback
from pathlib import Path
out=Path(sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "model-check.json").resolve()
report={"file":Path(bpy.data.filepath).name,"state":"passed","errors":[],"warnings":[]}
try:
    report["objects"]=len(bpy.data.objects)
    report["meshes"]=sum(o.type=="MESH" for o in bpy.data.objects)
    report["faces"]=sum(len(o.data.polygons) for o in bpy.data.objects if o.type=="MESH")
    report["images"]=len(bpy.data.images)
    report["packed_images"]=sum(bool(i.packed_file) for i in bpy.data.images)
    for i in bpy.data.images:
        if i.source=="FILE" and not i.packed_file and i.filepath and not os.path.isfile(bpy.path.abspath(i.filepath)):
            report["errors"].append("Missing image: "+i.name)
    if len(bpy.data.libraries): report["warnings"].append("External library dependencies require review")
    if any(t.name.endswith(".py") for t in bpy.data.texts): report["errors"].append("Embedded Python text blocks require manual review")
    if not report["meshes"]: report["errors"].append("No mesh objects")
except Exception:
    report["errors"].append(traceback.format_exc())
if report["errors"]: report["state"]="failed"
out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(report["state"].upper(),out.name)
if report["errors"]: sys.exit(2)
