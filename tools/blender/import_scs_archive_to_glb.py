#!/usr/bin/env python3
"""Launch inside Blender GUI to import one SCS model with the installed SCS Tools add-on.

The add-on's ConverterPIX importer handles PMG -> PIM conversion. This script does not
decode encrypted archives or implement the proprietary SCS binary format itself.
"""
from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

import bpy


def arguments():
    values = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    result = {"archive": "", "output_dir": ""}
    index = 0
    while index < len(values):
        key = values[index]
        if key in ("--archive", "--output-dir") and index + 1 < len(values):
            result[key[2:].replace("-", "_")] = values[index + 1]
            index += 2
        else:
            index += 1
    if not result["archive"] or not result["output_dir"]:
        raise ValueError("Required arguments: --archive <file.scs> --output-dir <folder>")
    return result


ARGS = arguments()
ARCHIVE = Path(ARGS["archive"]).expanduser().resolve()
OUTPUT = Path(ARGS["output_dir"]).expanduser().resolve()
PROJECT = OUTPUT / "scs_project"
STATUS = OUTPUT / "blender_import_status.json"
GLB = OUTPUT / "scs_model_preview.glb"
BLEND = OUTPUT / "scs_model_imported.blend"
STARTED = time.monotonic()
LAST_MESH_COUNT = 0
STABLE_SINCE = None
FINISHED = False


def write_status(state, message, **extra):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "state": state,
        "message": message,
        "archive": str(ARCHIVE),
        "glb": str(GLB),
        "blend": str(BLEND),
        "updated_unix": time.time(),
    }
    payload.update(extra)
    temp = STATUS.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(STATUS)


def popup(title, message, icon="INFO"):
    def draw(self, context):
        for line in message.splitlines():
            self.layout.label(text=line[:240])
    try:
        bpy.context.window_manager.popup_menu(draw, title=title, icon=icon)
    except Exception:
        print(title + ": " + message)


def fail(message):
    global FINISHED
    FINISHED = True
    write_status("error", message)
    popup("BUSModEts2 SCS import", message, "ERROR")
    print(message)


def imported_meshes():
    return [
        obj for obj in bpy.context.scene.objects
        if obj.type == "MESH" and getattr(obj.data, "vertices", None) is not None
        and len(obj.data.vertices) > 0 and len(obj.data.polygons) > 0
    ]


def export_result(mesh_count):
    global FINISHED
    try:
        if not hasattr(bpy.ops.export_scene, "gltf"):
            raise RuntimeError(
                "Blender glTF exporter is unavailable. Enable/install the glTF 2.0 exporter, then retry."
            )
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
        window = bpy.context.window
        view_area = next((area for area in window.screen.areas if area.type == "VIEW_3D"), None) if window else None
        if window is None or view_area is None:
            raise RuntimeError("No active Blender 3D View is available for GLB export.")
        view_region = next((region for region in view_area.regions if region.type == "WINDOW"), None)
        with bpy.context.temp_override(window=window, area=view_area, region=view_region):
            result = bpy.ops.export_scene.gltf(
                filepath=str(GLB),
                export_format="GLB",
                export_texcoords=True,
                export_normals=True,
                export_materials="EXPORT",
                export_image_format="AUTO",
                export_apply=True,
                export_yup=True,
            )
        if "FINISHED" not in result or not GLB.is_file() or GLB.stat().st_size < 20:
            raise RuntimeError("Blender did not produce a valid GLB preview.")
        FINISHED = True
        write_status(
            "success",
            "SCS model imported with ConverterPIX and exported to GLB preview.",
            mesh_count=mesh_count,
            glb_size_bytes=GLB.stat().st_size,
        )
        popup(
            "SCS model ready",
            f"Imported {mesh_count} mesh object(s). GLB preview is ready for BUSModEts2.",
            "CHECKMARK",
        )
        print(f"BUSModEts2 preview ready: {GLB}")
    except Exception as exc:
        fail(f"GLB export failed: {exc}\n{traceback.format_exc()}")


def monitor_import():
    global LAST_MESH_COUNT, STABLE_SINCE
    if FINISHED:
        return None

    meshes = imported_meshes()
    count = len(meshes)
    now = time.monotonic()

    if count > 0:
        if count != LAST_MESH_COUNT:
            LAST_MESH_COUNT = count
            STABLE_SINCE = now
            write_status("importing", f"Detected {count} mesh object(s); waiting for import to finish.", mesh_count=count)
        elif STABLE_SINCE is not None and now - STABLE_SINCE >= 4.0:
            export_result(count)
            return None

    if now - STARTED > 900:
        fail(
            "Import timed out after 15 minutes. Check the Blender window and "
            "blender_import.log; the archive may be encrypted, unsupported, or missing dependencies."
        )
        return None

    return 1.0


def start_import():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PROJECT.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.is_file():
        fail(f"SCS archive not found: {ARCHIVE}")
        return None

    if bpy.app.version < (5, 0, 0):
        fail("This ConverterPIX integration expects Blender 5.0 or newer with a compatible SCS Tools community build.")
        return None

    # Enable the community SCS Tools add-on if it is installed but disabled.
    try:
        if not hasattr(bpy.ops.scs_tools, "converter_pix_import"):
            bpy.ops.preferences.addon_enable(module="io_scs_tools")
    except Exception as exc:
        print(f"Could not enable io_scs_tools: {exc}")

    if not hasattr(bpy.ops.scs_tools, "converter_pix_import"):
        fail(
            "SCS Tools with ConverterPIX import was not found. Install and enable "
            "SCS Tools (Aristodemus) 2.5.1a or a compatible build in Blender 5.x, "
            "then run this import again. The standard export-only add-on is not enough."
        )
        return None

    try:
        from io_scs_tools.utils import get_scs_globals
        get_scs_globals().scs_project_path = str(PROJECT)
    except Exception as exc:
        fail(f"Could not configure SCS Project Base Path: {exc}")
        return None

    # Start with a clean scene but keep the current Blender workspace and 3D View.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    write_status(
        "waiting_for_model",
        "Blender is ready. In the SCS file picker, confirm the selected archive. "
        "Then choose a .pmg model in the ConverterPIX browser and press Import.",
    )
    popup(
        "Choose the SCS model",
        "Confirm the selected SCS archive. In the next browser, navigate to the bus model, "
        "select its .pmg file and press Import. Add base.scs/base_share.scs as extra archives if needed.",
        "INFO",
    )
    try:
        window = bpy.context.window
        view_area = next((area for area in window.screen.areas if area.type == "VIEW_3D"), None) if window else None
        if window is None or view_area is None:
            raise RuntimeError("No active Blender 3D View is available. Open Blender with its normal UI.")
        view_region = next((region for region in view_area.regions if region.type == "WINDOW"), None)
        with bpy.context.temp_override(window=window, area=view_area, region=view_region):
            bpy.ops.scs_tools.converter_pix_import("INVOKE_DEFAULT", filepath=str(ARCHIVE))
    except Exception as exc:
        fail(f"Could not open the SCS ConverterPIX importer: {exc}\n{traceback.format_exc()}")
        return None

    bpy.app.timers.register(monitor_import, first_interval=1.0)
    return None


try:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_status("starting", "Starting Blender SCS model import.")
    bpy.app.timers.register(start_import, first_interval=1.5)
except Exception as exc:
    fail(f"Blender import bootstrap failed: {exc}\n{traceback.format_exc()}")
