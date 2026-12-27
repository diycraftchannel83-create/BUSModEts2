# GLB 2.0 Intake and Preview

BUSModEts2 now has a first-pass Android GLB import path for model files that the user is authorized to use.

## How to use

1. Open Livery Studio.
2. Select **Impor GLB**.
3. Choose a standalone `.glb` file exported by the model author or from an editable source project.
4. The app reads the GLB header, JSON chunk, embedded BIN chunk, mesh primitives, POSITION, TEXCOORD_0, optional indices, and material names.
5. If the import succeeds, the GLB projected preview replaces the generic OBJ blockout. If no GLB is loaded, the original OBJ preview remains the fallback.
6. A texture saved in Texture Editor is projected onto GLB triangles that contain TEXCOORD_0.

## Current supported subset

- GLB container version 2 and glTF asset version 2.x.
- Embedded geometry buffer in the GLB BIN chunk.
- Triangle-list primitives (mode 4).
- FLOAT POSITION (VEC3).
- FLOAT TEXCOORD_0 (VEC2), when present.
- UNSIGNED_BYTE, UNSIGNED_SHORT, and UNSIGNED_INT index accessors.
- Basic mesh/material names and base color metadata.
- Basic projected preview with drag rotation and per-triangle UV texture mapping.

## Not yet supported

- `.gltf` files that refer to external `.bin` or image files.
- External buffer URIs in GLB.
- Sparse accessors.
- Draco or meshopt compressed geometry.
- Non-triangle primitive modes.
- PBR lighting, full scene graph/node transforms, camera, skinning, rigging, and animation.
- Morph-target deformation.
- Full depth-buffered GPU rendering, backface culling, physically based materials, and robust transparent-material sorting.
- SCS `.pmd` / `.pmg` direct conversion or final ETS2 skin packaging.

The current renderer is a lightweight projected Canvas preview, not a production 3D engine. Imported source geometry is not modified by the loader.

## Asset permissions and provenance

Only import a model when the user has the right to use it for this workflow. Preserve creator credits and any license/permission conditions. This feature does not unlock, decrypt, or bypass protected `.scs` archives. The Jetbus 5 SHD profile remains an intake placeholder until the authorized editable model package is supplied.

## Implementation notes

- Parser: `app/src/main/java/com/winsmediatama/busmodets2/GlbModelLoader.kt`
- Preview: `GlbBusPreview` in `ObjBusPreview.kt`
- UI integration: `MainActivity.kt`
- GLB layout and accessor storage follow the Khronos glTF 2.0 specification: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html

No Android build or APK test has been run as part of this implementation stage.
