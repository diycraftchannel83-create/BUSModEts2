"""Convert an authorized FBX file to GLB using Blender's bundled FBX importer."""
import sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(args) != 2:
    raise SystemExit("Usage: blender --background --python convert_fbx.py -- input.fbx output.glb")
source, target = map(Path, args)
if not source.is_file():
    raise SystemExit(f"Input FBX not found: {source}")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source))
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_apply=True)
if not target.is_file():
    raise SystemExit("Blender did not create the GLB output.")
print(f"Converted {source.name} -> {target}")
