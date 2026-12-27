# Original Jetbus-inspired coach blockout

This is an original, procedural low-poly Indonesian three-axle high-deck coach concept created for BUSModEts2. It is inspired by general modern Indonesian touring-coach proportions, not copied from the Sketchfab listing or any protected Jetbus 5 source model.

- Format: glTF Binary (GLB 2.0)
- Geometry: body shell, panoramic window bands, front/rear glazing, bumpers, six wheel assemblies and trim.
- Materials: body, tinted glass, rubber, metallic trim, wheel hubs/lamps.
- UV: basic per-face UV coordinates for preview and texture-pipeline prototyping.
- Intended use: editable placeholder/blockout for livery editor and Blender/SCS pipeline development.
- Limitations: not an exact Jetbus 5 replica; simplified geometry, no production-quality interior, no proper wheel arches, no SCS PIM/PMG conversion, no collision or game-ready vehicle definitions.

Generated in-repository on 2026-12-28.

## Model refinement source update

The Blender generator now adds a bowed panoramic windscreen, wheel-arch trim,
front grille, headlamps, indicators, rear lamps, mirror assemblies, a roof
A/C pod and a destination display. These additions are generated as editable
geometry/materials before the model is joined and UV-unwrapped.

The committed GLB is still the previously generated blockout until the Blender
generator is rerun. Regenerate with Blender 3.6+ using
`blender --background --python tools/blender/generate_jetbus_style_template.py`,
then inspect the resulting GLB and UV guide before replacing the committed
asset. This source change does not claim a completed SCS conversion or an
exact Jetbus 5 replica.
