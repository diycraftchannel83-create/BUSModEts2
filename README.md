# BUSModEts2 — 3D Bus Livery Studio

Android-first livery editor for Euro Truck Simulator 2 bus mods.

## Current foundation
- Native Android app using Kotlin and Jetpack Compose.
- Import .scs archives with Android Storage Access Framework.
- Inspect archive entries and classify SCS model, material, texture, and definition files.
- Multi-bus compatibility profile architecture.
- Staged pipeline: archive inspection, model conversion/GLB preview, UV editing, texture encoding, and SCS packaging.

## Important format notes
ETS2 uses SCS-specific assets such as .pmd, .pmg, .pma, .mat, .tobj, .dds, and .sii. An archive being readable does not mean its model can be rendered directly by Android. Protected or encrypted assets are not bypassed. Use assets you are authorized to modify.

## Build
Open this repository in Android Studio with JDK 17, allow Gradle sync, then run the app configuration on Android 8.0+.

## Planned milestones
1. Android foundation and SCS archive inspector.
2. Model conversion/import pipeline (desktop SCS Blender Tools to glTF/GLB).
3. Filament 3D viewer and multi-view bus preview.
4. 2D texture/UV editor with layers and undo/redo.
5. DDS export with format/dimension validation.
6. Per-mod skin profile and SCS package export.
7. Validation in the target ETS2 version.

## Initial reference families
Jetbus 2/3 (HDD/SHD/UHD), Legacy SR2 (including XHD/double decker), Avante, Discovery, Scorpion X, Skyliner, and other buses through user-defined profiles. These are compatibility targets, not bundled copyrighted models.
