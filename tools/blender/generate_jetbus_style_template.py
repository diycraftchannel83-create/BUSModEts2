"""Generate an original, generic Indonesian coach-bus template for BUSModEts2.

Run with Blender 3.6+:
  blender --background --python tools/blender/generate_jetbus_style_template.py

This is an original blockout with a Jetbus-style coach silhouette, not a copy of
any commercial mod or protected vehicle mesh. Replace/refine it only with assets
you are authorized to use.
"""
import bpy
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "build", "jetbus_style_template")
os.makedirs(OUT, exist_ok=True)
GLB = os.path.join(OUT, "jetbus_style_coach_template.glb")
UV = os.path.join(OUT, "jetbus_style_coach_uv.png")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, metallic=0.0, roughness=0.42):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

paint = material("LIVERY_BODY_PAINT", (0.04, 0.20, 0.58), 0.35)
glass = material("WINDOW_TINT", (0.015, 0.055, 0.09), 0.15, 0.18)
rubber = material("TIRE_RUBBER", (0.012, 0.014, 0.018), 0.0, 0.85)
metal = material("WHEEL_METAL", (0.48, 0.53, 0.58), 0.72)
trim = material("BUMPER_TRIM", (0.08, 0.09, 0.11), 0.25)

def cube(name, loc, scale, mat, bevel=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    obj.data.materials.append(mat)
    return obj

# Local axes: X = bus length, Y = width, Z = height. Front is +X.
parts = []
parts.append(cube("Body_Livery_Panel", (0, 0, 1.72), (10.8, 2.48, 2.65), paint, 0.16))
parts.append(cube("Roof_Cap", (-0.05, 0, 3.10), (10.2, 2.42, 0.18), paint, 0.08))
parts.append(cube("Lower_Skirt", (0, 0, 0.48), (10.5, 2.50, 0.45), trim, 0.06))

# Side passenger windows on both sides; the repeated geometry is intentionally simple.
for side in (-1, 1):
    y = side * 1.255
    for i in range(9):
        x = -4.45 + i * 0.99
        parts.append(cube("Passenger_Window_%02d_%s" % (i, side), (x, y, 2.42), (0.82, 0.035, 0.86), glass, 0.045))
    parts.append(cube("Driver_Window_%s" % side, (4.88, y, 2.45), (0.46, 0.04, 0.72), glass, 0.035))
    parts.append(cube("Side_Accent_%s" % side, (0, side * 1.27, 1.10), (10.3, 0.045, 0.12), metal, 0.018))

# Windscreen and rear glass.
parts.append(cube("Front_Windscreen", (5.405, 0, 2.38), (0.035, 2.05, 1.05), glass, 0.05))
parts.append(cube("Rear_Glass", (-5.405, 0, 2.38), (0.035, 1.95, 0.92), glass, 0.05))
parts.append(cube("Front_Bumper", (5.48, 0, 0.48), (0.34, 2.45, 0.38), trim, 0.08))
parts.append(cube("Rear_Bumper", (-5.48, 0, 0.48), (0.34, 2.45, 0.38), trim, 0.08))

# Three axles: front steering axle and tandem rear.
for x in (3.55, -2.65, -4.15):
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.53, depth=0.34,
                                            location=(x, side * 1.18, 0.54),
                                            rotation=(math.pi / 2, 0, 0))
        tire = bpy.context.object
        tire.name = "Tire"
        tire.data.materials.append(rubber)
        parts.append(tire)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.27, depth=0.36,
                                            location=(x, side * 1.18, 0.54),
                                            rotation=(math.pi / 2, 0, 0))
        hub = bpy.context.object
        hub.name = "Wheel_Hub"
        hub.data.materials.append(metal)
        parts.append(hub)

# Join meshes while retaining material slots, then generate a usable starter UV map.
bpy.ops.object.select_all(action="DESELECT")
for obj in parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
bus = bpy.context.object
bus.name = "BUSModEts2_JetbusStyle_GenericCoach"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=0.012)
bpy.ops.object.mode_set(mode="OBJECT")
bus["asset_notice"] = "Original generic template; not an official Jetbus mesh."
bus["livery_uv"] = "UVMap - starter smart unwrap; verify panel islands before production."

# Export UV guide for the joined mesh.
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.export_layout(filepath=UV, size=(2048, 2048), opacity=0.72)
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")
bus.select_set(True)
bpy.context.view_layer.objects.active = bus
bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=True,
                          export_apply=True, export_materials="EXPORT")
print("BUSModEts2 template exported:", GLB)
print("UV guide exported:", UV)
