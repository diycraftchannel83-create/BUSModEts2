"""Prepare an authorized GLB in Blender for SCS Blender Tools authoring.

Run:
  blender --background --python tools/blender/prepare_glb_for_scs.py -- \
    --input model.glb --output build/scs_project/jetbus5_source.blend \
    --report build/scs_project/model_report.json

This does NOT create SCS PIM/PMG/PMD files. Configure SCS materials, locators,
variants and export settings in SCS Blender Tools before exporting intermediate
resources for the official Conversion Tools.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import bpy


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--collection", default="BUSModEts2_Authorized_Source")
    return parser.parse_args(argv)


def main():
    args = arguments()
    source = Path(args.input).resolve()
    output = Path(args.output).resolve()
    report_path = Path(args.report).resolve()
    if not source.is_file() or source.suffix.lower() != ".glb":
        raise SystemExit("Input must be an existing authorized .glb file.")
    output.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(source))
    if "FINISHED" not in result:
        raise SystemExit("Blender glTF importer did not finish successfully.")

    collection = bpy.data.collections.new(args.collection)
    bpy.context.scene.collection.children.link(collection)
    imported = list(bpy.context.scene.objects)
    for obj in imported:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)

    mesh_objects = [obj for obj in imported if obj.type == "MESH"]
    if not mesh_objects:
        raise SystemExit("GLB contains no mesh objects.")
    rows = []
    total_vertices = total_polygons = 0
    for obj in mesh_objects:
        mesh = obj.data
        uv_names = [layer.name for layer in mesh.uv_layers]
        material_names = [slot.material.name if slot.material else None for slot in obj.material_slots]
        total_vertices += len(mesh.vertices)
        total_polygons += len(mesh.polygons)
        rows.append({
            "object": obj.name,
            "vertices": len(mesh.vertices),
            "polygons": len(mesh.polygons),
            "uvLayers": uv_names,
            "materials": material_names,
            "hasUV": bool(uv_names),
            "scale": [float(v) for v in obj.scale],
            "dimensions": [float(v) for v in obj.dimensions],
        })
        obj["busmod_source_glb"] = source.name
        obj["busmod_authorized_source_review_required"] = True
        if not uv_names:
            print("WARNING: mesh has no UV layer:", obj.name)

    # Preserve imported geometry, transforms and UVs. Do not auto-apply transforms:
    # SCS coordinate system and scale must be explicitly reviewed by the author.
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.wm.save_as_mainfile(filepath=str(output))

    report = {
        "sourceFile": source.name,
        "sourceSha256": __import__("hashlib").sha256(source.read_bytes()).hexdigest(),
        "blendFile": str(output),
        "meshObjectCount": len(mesh_objects),
        "totalVertices": total_vertices,
        "totalPolygons": total_polygons,
        "objects": rows,
        "nextSteps": [
            "Review model orientation, scale, origin and component naming in Blender.",
            "Verify UV islands and material-to-texture assignments against the source.",
            "Install and configure official SCS Blender Tools.",
            "Assign valid SCS shader materials and required locators/parts/variants.",
            "Export SCS intermediate resources (for example PIM/PIT/PIC and material/texture resources).",
            "Run tools/ets2/build_scs_mod.py with the official Conversion Tools and exact manifest/definitions."
        ],
        "status": "blender-source-prepared-not-scs-exported"
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
