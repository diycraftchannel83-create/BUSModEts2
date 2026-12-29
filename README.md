# BUSModEts2 — 3D Bus Livery Studio

Android and Windows desktop livery tooling with a Blender-assisted asset-preparation pipeline for Euro Truck Simulator 2 bus mods.

## Implemented foundation
- Kotlin + Jetpack Compose Android app.
- Interactive Jetbus-style coach concept preview with drag-to-rotate perspective, body/accent palettes, striping toggle, and Realistis/CAD modes.
- 2D texture painting canvas with color palette, adjustable brush, undo, clear, and 2048×2048 PNG export.
- SCS archive index inspector with model/material/texture/definition counts and ZIP encryption-flag detection.
- Original Blender-generated Indonesian three-axle coach concept with visible glazing, right-hand-drive cockpit, 20 passenger seats, and generated SVG UV guide.
- GLB 2.0 import parser and lightweight read-only model preview for supported meshes, indices, materials, and UVs.
- JSON compatibility profile catalog.
- Windows desktop Livery Studio with layered 2D texture editing, PNG/DDS export, UV guide overlay, and interactive 3D mesh preview for GLB/glTF/OBJ plus Blender-assisted FBX conversion, and an advanced SCS packaging dialog for already-exported SCS resources.

## Windows Livery Studio
See [desktop/README.md](desktop/README.md). Launch `desktop/run_windows.bat` on Windows 10/11 with Python 3.10+; the first run installs the desktop dependencies. Blender is needed for FBX conversion.

## Desktop asset pipeline
See [Desktop asset pipeline](docs/DESKTOP_PIPELINE.md) and [SCS model conversion workflow](docs/SCS_MODEL_CONVERSION_WORKFLOW.md). Blender 3.6+ is required to generate the original coach GLB and SVG UV guide. GitHub Actions also generates and validates these assets, commits them to the repository, and builds the Android debug APK.

## Important limitations
- The Android GLB viewer is a lightweight projected preview, not a full Filament/PBR renderer; unsupported glTF features are documented in the loader.
- The Blender template is an original generic blockout, not an official Jetbus mesh. Its Smart UV layout is only a starter guide.
- Layer-based texture painting, DDS encoding, exact mod-specific UV mapping, and complete SCS vehicle authoring/export remain future milestones.
- Protected or encrypted assets are not bypassed. Use assets you are authorized to modify.

## Build Android
Open in Android Studio with JDK 17, sync Gradle, then run the app on Android 8.0+. GitHub Actions builds a debug APK and uploads it as the `BUSModEts2-debug-apk` artifact on successful runs.

## Roadmap
1. Refine original coach geometry, proportions, UVs, and material assignments.
2. Complete the SCS Blender Tools project with valid SCS materials, locators, collision, and model parts.
3. Integrate the coach with a compatible ETS2 vehicle/chassis definition set.
4. Complete layer-based texture editing and DDS export.
5. Convert, package, and validate the mod in the target ETS2 version.

## Compatibility targets
Jetbus 2/3/5 (including variants), Legacy SR2, double decker, Avante, Discovery, Scorpion X, Skyliner, and custom profiles. These are compatibility targets, not bundled copyrighted models.
