"""Export the repository's original coach GLB through official SCS Blender Tools.

Run under Blender 3.6 with SCS Blender Tools installed:
  blender --background --python tools/blender/export_glb_to_scs.py -- \
    --input assets/models/original_indonesian_three_axle_coach.glb \
    --project-base build/scs_project/base \
    --model-name busmodets2_original_coach

This creates SCS intermediate files (PIM/PIT and material/texture resources).
It does not create vehicle/chassis definitions or make the bus drivable by itself.
"""
import argparse
import os
import sys
import math
from pathlib import Path

import bpy
import addon_utils


def args():
    values = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--project-base", required=True)
    parser.add_argument("--model-name", default="busmodets2_original_coach")
    parser.add_argument("--texture-path", default="/vehicle/busmodets2/textures/coach_base.tga")
    return parser.parse_args(values)


def main():
    opt = args()
    source = Path(opt.input).resolve()
    base = Path(opt.project_base).resolve()
    if not source.is_file():
        raise SystemExit("GLB source is missing: " + str(source))
    if bpy.app.version[:2] != (3, 6):
        raise SystemExit("This automated SCS export is pinned to Blender 3.6.x for SCS Blender Tools 2.4.x compatibility.")

    # Clear Blender startup objects before enabling the add-on; its persistent
    # object monitor expects its internal connection-storage collection to exist.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    addon_utils.enable("io_scs_tools", default_set=True, persistent=True)
    # The official add-on's immediate progress messenger calls wm.redraw_timer,
    # which is unavailable in Blender --background. Keep file/console logging,
    # but disable only the viewport redraw callback for headless export.
    from io_scs_tools.utils import printout as scs_printout
    scs_printout.immediate_messenger.report_message_and_redraw = lambda message: None
    if "io_scs_tools" not in bpy.context.preferences.addons:
        raise SystemExit("Official SCS Blender Tools add-on failed to enable.")

    addon_dir = Path(bpy.utils.script_paths(subdir="addons")[0]) / "io_scs_tools"
    preset_file = addon_dir / "shader_presets.txt"
    if not preset_file.is_file():
        # Blender may use a different scripts/addons directory than the first path.
        candidates = [Path(p) / "io_scs_tools" / "shader_presets.txt" for p in bpy.utils.script_paths(subdir="addons")]
        preset_file = next((p for p in candidates if p.is_file()), None)
    if not preset_file or not preset_file.is_file():
        raise SystemExit("SCS shader_presets.txt not found in the installed add-on.")

    base.mkdir(parents=True, exist_ok=True)
    (base / "vehicle" / "busmodets2" / "textures").mkdir(parents=True, exist_ok=True)
    prefs = bpy.context.preferences.addons["io_scs_tools"].preferences
    globals_ = prefs.scs_globals
    globals_.shader_presets_use_custom = True
    globals_.shader_presets_filepath = str(preset_file)
    globals_.scs_project_path = str(base)

    from io_scs_tools.internals import shader_presets
    from io_scs_tools.utils import material as scs_material_utils
    preset_name, preset_section = scs_material_utils.find_preset("eut2.dif", {})
    if not preset_section or preset_name != "dif":
        raise SystemExit("Required official SCS shader preset 'dif' was not loaded.")

    result = bpy.ops.import_scene.gltf(filepath=str(source))
    if "FINISHED" not in result:
        raise SystemExit("Blender GLB importer failed.")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise SystemExit("GLB contains no mesh objects.")

    # SCS project texture: white base map, with per-material diffuse tint retained in SCS shader attributes.
    texture_abs = base / opt.texture_path.lstrip("/").replace("/", os.sep)
    texture_abs.parent.mkdir(parents=True, exist_ok=True)
    image = bpy.data.images.new("BUSModEts2_White_Base", width=4, height=4, alpha=False)
    image.generated_color = (1.0, 1.0, 1.0, 1.0)
    image.filepath_raw = str(texture_abs)
    image.file_format = "TARGA"
    image.save()

    export_dir = base / "vehicle" / "busmodets2" / "model"
    export_dir.mkdir(parents=True, exist_ok=True)
    root = bpy.data.objects.new(opt.model_name, None)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.objects.active = root
    root.select_set(True)
    root.empty_display_type = "ARROWS"
    root.scs_props.empty_object_type = "SCS_Root"
    root.scs_props.scs_root_object_export_enabled = True
    root.scs_props.scs_root_object_allow_custom_path = True
    root.scs_props.scs_root_object_export_filepath = "//vehicle/busmodets2/model"
    if len(root.scs_object_part_inventory) == 0:
        raise SystemExit("SCS root did not initialize its default part inventory.")
    default_part = root.scs_object_part_inventory[0].name

    for obj in meshes:
        # Blender Y is forward; SCS coordinate conversion maps Blender Y to game Z.
        # The source generator uses +X as the coach front, so rotate it to +Y for SCS export.
        obj.rotation_euler.z = math.pi / 2.0
        obj.parent = root
        obj.scs_props.scs_part = default_part
        bpy.context.view_layer.objects.active = obj
        for slot_index, mat in enumerate(obj.data.materials):
            if mat is None:
                continue
            obj.active_material_index = slot_index
            mat.scs_props.mat_effect_name = "eut2.dif"
            scs_material_utils.set_shader_data_to_material(mat, preset_section)
            mat.scs_props.active_shader_preset_name = preset_name
            mat.scs_props.mat_effect_name = "eut2.dif"
            mat.scs_props.shader_texture_base = opt.texture_path
            color = tuple(float(c) for c in mat.diffuse_color[:3])
            mat.scs_props.shader_attribute_diffuse = color

    globals_ = bpy.context.preferences.addons["io_scs_tools"].preferences.scs_globals
    globals_.scs_project_path = str(base)
    globals_.export_scope = "scene"
    globals_.export_apply_modifiers = True
    bpy.context.scene.display_settings.display_device = "sRGB"
    bpy.context.scene.view_settings.view_transform = "Standard"

    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    export_result = bpy.ops.scs_tools.export_pim()
    if "FINISHED" not in export_result:
        raise SystemExit("SCS PIM export operator did not finish: " + repr(export_result))

    pim_files = list(base.rglob("*.pim"))
    pit_files = list(base.rglob("*.pit"))
    mat_files = list(base.rglob("*.mat"))
    tobj_files = list(base.rglob("*.tobj"))
    if not pim_files or not pit_files:
        raise SystemExit("SCS export returned but PIM/PIT files were not found. Check Blender SCS export log.")
    report = {
        "status": "scs-intermediate-exported",
        "source": str(source),
        "projectBase": str(base),
        "blenderVersion": bpy.app.version_string,
        "scsPreset": preset_name,
        "meshObjectCount": len(meshes),
        "pim": [str(p.relative_to(base)) for p in pim_files],
        "pit": [str(p.relative_to(base)) for p in pit_files],
        "mat": [str(p.relative_to(base)) for p in mat_files],
        "tobj": [str(p.relative_to(base)) for p in tobj_files],
        "limitations": [
            "This is a model-resource export, not a complete drivable ETS2 bus.",
            "Vehicle/chassis/engine/wheel/accessory definitions and collision still need a compatible vehicle integration target.",
            "SCS Conversion Tools and final in-game validation are separate required stages."
        ]
    }
    report_path = base.parent / "scs_export_report.json"
    report_path.write_text(__import__("json").dumps(report, indent=2), encoding="utf-8")
    print(__import__("json").dumps(report, indent=2))


if __name__ == "__main__":
    main()
