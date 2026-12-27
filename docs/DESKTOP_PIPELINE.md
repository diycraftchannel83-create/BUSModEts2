# Desktop asset pipeline

This repository uses a **desktop companion workflow** for model preparation and Android for interactive livery concept editing.

## Generate the original Jetbus-style blockout

Requires Blender 3.6 or newer. From the repository root:

```bash
blender --background --python tools/blender/generate_jetbus_style_template.py
```

Outputs:
- `build/jetbus_style_template/jetbus_style_coach_template.glb`
- `build/jetbus_style_template/jetbus_style_coach_uv.png`

The generated bus is an original generic three-axle Indonesian coach blockout. It is not an official Jetbus mesh and its Smart UV Project is a starter layout, not a verified ETS2 mod UV template. Refine panel geometry and UVs in Blender before attempting a production skin.

## Bring an authorized model into the workflow

1. Obtain an unencrypted GLB/FBX/Blend or official export from the mod author, or use a model whose license permits modification.
2. Preserve the author-provided UV layout and material assignments.
3. Export GLB/glTF from Blender and import it into the Android viewer once the GLB renderer milestone is integrated.
4. Keep the source mod's texture paths and skin definitions in a profile. Do not infer them from a different bus variant.

## SCS packaging

A valid ETS2 skin package is mod-specific. The archive inspector does not currently extract encrypted content, and this project does not yet claim to generate a drop-in SCS package. A profile must define the exact texture destination, DDS format, dimensions, material mapping, and SII definitions before packaging can be considered reliable.
