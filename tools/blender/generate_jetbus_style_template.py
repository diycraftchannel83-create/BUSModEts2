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
UV = os.path.join(OUT, "jetbus_style_coach_uv.svg")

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
glass.diffuse_color = (0.015, 0.055, 0.09, 0.48)
glass.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = 0.48
if hasattr(glass, "blend_method"):
    glass.blend_method = "BLEND"
if hasattr(glass, "use_screen_refraction"):
    glass.use_screen_refraction = True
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
# Lower livery shell plus upper rails/pillars leave real window openings for cabin visibility.
parts.append(cube("Body_Livery_Lower_Panel", (0, 0, 1.10), (10.8, 2.48, 1.42), paint, 0.13))
parts.append(cube("Window_Belt_Rail", (0, 0, 2.91), (10.55, 2.48, 0.20), paint, 0.06))
parts.append(cube("Window_Sill_Rail", (0, 0, 1.94), (10.55, 2.48, 0.14), paint, 0.035))
for side in (-1, 1):
    for px in (-4.95, -3.52, -2.45, -1.38, -0.31, 0.76, 1.83, 2.90, 3.97, 4.92):
        parts.append(cube("Window_Pillar_%s" % side, (px, side * 1.20, 2.43), (0.095, 0.15, 0.91), paint, 0.025))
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
# Front windscreen is generated as a bowed mesh below.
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


# Front/rear lighting and exterior details. Front remains +X.
headlamp = material("HEADLAMP_LENS", (0.82, 0.91, 1.0), 0.18, 0.18)
tail_lamp = material("TAIL_LAMP_RED", (0.62, 0.018, 0.025), 0.12, 0.24)
signal = material("TURN_SIGNAL_AMBER", (1.0, 0.34, 0.025), 0.05, 0.28)
grille = material("FRONT_GRILLE", (0.025, 0.032, 0.04), 0.35, 0.48)
mirror_mat = material("MIRROR_HOUSING", (0.055, 0.065, 0.08), 0.35, 0.3)

def mesh_part(name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    parts.append(obj)
    return obj

# A gently bowed, slanted panoramic windscreen instead of a flat cube.
verts, faces = [], []
rows, cols = 5, 12
for iz in range(rows):
    z = 1.93 + iz * 0.225
    for iy in range(cols + 1):
        y = -1.04 + iy * (2.08 / cols)
        bow = 0.075 * (1.0 - (y / 1.04) ** 2)
        x = 5.365 - (z - 2.38) * 0.13 - bow
        verts.append((x, y, z))
for iz in range(rows - 1):
    for iy in range(cols):
        a = iz * (cols + 1) + iy
        b = a + 1
        c = b + cols + 1
        d = a + cols + 1
        faces.append((a, b, c, d))
mesh_part("Curved_Panoramic_Windscreen", verts, faces, glass)

# Dark wheel-arch liners/trim follow the upper half of each wheel.
for axle_x in (3.55, -2.65, -4.15):
    for side in (-1, 1):
        verts, faces = [], []
        segments = 24
        for i in range(segments + 1):
            angle = math.pi * i / segments
            for radius in (0.61, 0.72):
                x = axle_x + radius * math.cos(angle)
                z = 0.54 + radius * math.sin(angle)
                verts.append((x, side * 1.267, z))
        for i in range(segments):
            a = i * 2
            faces.append((a, a + 1, a + 3, a + 2))
        mesh_part("Wheel_Arch_Trim", verts, faces, trim)

# Front fascia: grille, paired headlamps and amber indicators.
parts.append(cube("Front_Central_Grille", (5.505, 0, 0.79), (0.055, 0.72, 0.22), grille, 0.025))
for side in (-1, 1):
    parts.append(cube("Front_Headlamp", (5.515, side * 0.91, 0.82), (0.075, 0.43, 0.19), headlamp, 0.055))
    parts.append(cube("Front_Indicator", (5.51, side * 1.13, 0.68), (0.06, 0.12, 0.09), signal, 0.025))
    parts.append(cube("Rear_Tail_Lamp", (-5.515, side * 0.96, 1.03), (0.07, 0.22, 0.42), tail_lamp, 0.035))
    parts.append(cube("Rear_Reverse_Lamp", (-5.52, side * 0.96, 0.69), (0.07, 0.20, 0.10), headlamp, 0.02))
    # Mirror arm and housing on both sides.
    parts.append(cube("Mirror_Arm", (4.72, side * 1.42, 2.22), (0.42, 0.055, 0.055), metal, 0.02))
    parts.append(cube("Side_Mirror_Housing", (4.91, side * 1.53, 2.30), (0.24, 0.14, 0.34), mirror_mat, 0.06))

# Roof equipment and subtle front destination panel.
parts.append(cube("Roof_AC_Pod", (-0.65, 0, 3.24), (1.55, 0.92, 0.20), trim, 0.08))
parts.append(cube("Destination_Display", (5.39, 0, 2.98), (0.045, 1.08, 0.19), grille, 0.025))

# Interior: continuous floor, 20 passenger seats, driver's cockpit and controls.
floor_mat = material("CABIN_FLOOR", (0.075, 0.085, 0.10), 0.05, 0.72)
seat_mat = material("SEAT_UPHOLSTERY", (0.12, 0.20, 0.34), 0.0, 0.68)
seat_frame = material("SEAT_FRAME", (0.035, 0.04, 0.05), 0.35, 0.58)
dash_mat = material("DASHBOARD", (0.025, 0.03, 0.04), 0.12, 0.55)
screen_mat = material("COCKPIT_DISPLAY", (0.015, 0.22, 0.28), 0.15, 0.28)
parts.append(cube("Cabin_Floor", (-0.05, 0, 1.72), (10.25, 2.12, 0.12), floor_mat, 0.025))

# Ten rows with a pair of forward-facing passenger seats per row.
for row in range(10):
    x = -4.25 + row * 0.82
    for side in (-1, 1):
        y = side * 0.53
        parts.append(cube("Passenger_Seat_Cushion_%02d_%s" % (row, side),
                          (x, y, 2.02), (0.64, 0.62, 0.16), seat_mat, 0.055))
        parts.append(cube("Passenger_Seat_Back_%02d_%s" % (row, side),
                          (x - 0.25, y, 2.36), (0.16, 0.62, 0.62), seat_mat, 0.055))
        parts.append(cube("Passenger_Seat_Leg_%02d_%s" % (row, side),
                          (x + 0.04, y, 1.88), (0.10, 0.46, 0.22), seat_frame, 0.018))

# Right-hand-drive cockpit: dashboard, instrument display, steering column/wheel and driver seat.
parts.append(cube("Driver_Dashboard", (4.78, -0.55, 2.02), (0.72, 1.02, 0.30), dash_mat, 0.075))
parts.append(cube("Instrument_Display", (4.63, -0.55, 2.23), (0.24, 0.40, 0.055), screen_mat, 0.018))
parts.append(cube("Driver_Seat_Cushion", (3.72, -0.55, 2.02), (0.68, 0.68, 0.16), seat_mat, 0.055))
parts.append(cube("Driver_Seat_Back", (3.43, -0.55, 2.38), (0.18, 0.68, 0.66), seat_mat, 0.055))
parts.append(cube("Steering_Column", (4.43, -0.55, 2.17), (0.34, 0.07, 0.07), metal, 0.025))
bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.025,
                                major_segments=32, minor_segments=8,
                                location=(4.40, -0.55, 2.31),
                                rotation=(math.pi / 2, 0, 0))
steering = bpy.context.object
steering.name = "Steering_Wheel"
steering.data.materials.append(seat_frame)
parts.append(steering)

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
bus["asset_notice"] = "Original generic Indonesian three-axle coach; not an official Jetbus mesh or commercial mod replica."
bus["interior_notice"] = "Includes basic original cockpit and 20 passenger seats; geometry is a concept blockout."
bus["livery_uv"] = "UVMap - starter smart unwrap; verify panel islands before production."

# Export a deterministic SVG UV guide without Blender's GPU-dependent UV layout operator.
# This works in both GUI and headless/background Blender sessions.
uv_layer = bus.data.uv_layers.active
if uv_layer is None:
    raise RuntimeError("Smart UV projection did not create an active UV layer.")
svg_parts = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="0 0 2048 2048">',
    '<rect width="2048" height="2048" fill="#ffffff"/>',
    '<g fill="none" stroke="#25364a" stroke-width="1.25" stroke-linejoin="round">'
]
for polygon in bus.data.polygons:
    coords = []
    for loop_index in polygon.loop_indices:
        uv = uv_layer.data[loop_index].uv
        coords.append("%.2f,%.2f" % (uv.x * 2048.0, (1.0 - uv.y) * 2048.0))
    if len(coords) >= 3:
        svg_parts.append('<polygon points="%s"/>' % " ".join(coords))
svg_parts.extend(['</g>', '</svg>'])
with open(UV, "w", encoding="utf-8") as svg_file:
    svg_file.write("\n".join(svg_parts))

bpy.ops.object.select_all(action="DESELECT")
bus.select_set(True)
bpy.context.view_layer.objects.active = bus
bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=True,
                          export_apply=True, export_materials="EXPORT")
print("BUSModEts2 template exported:", GLB)
print("UV guide exported:", UV)
