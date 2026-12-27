# BUSModEts2 — 3D Bus Livery Studio

Android-first livery concept editor with a desktop Blender asset-preparation companion for Euro Truck Simulator 2 bus mods.

## Implemented foundation
- Kotlin + Jetpack Compose Android app.
- Interactive Jetbus-style coach concept preview with drag-to-rotate perspective, body/accent palettes, striping toggle, and Realistis/CAD modes.
- 2D texture painting canvas with color palette, adjustable brush, undo, clear, and 2048×2048 PNG export.
- SCS archive index inspector with model/material/texture/definition counts and ZIP encryption-flag detection.
- Original Blender-generated generic three-axle coach blockout plus starter UV layout script.
- JSON compatibility profile catalog.

## Desktop companion
See [Desktop asset pipeline](docs/DESKTOP_PIPELINE.md). Requires Blender 3.6+ to generate the original generic coach GLB and UV guide.

## Important limitations
- The Android preview is currently a procedural concept preview, not yet a Filament/GLB renderer.
- The Blender template is an original generic blockout, not an official Jetbus mesh. Its Smart UV layout is only a starter guide.
- GLB import/rendering, layer-based texture painting, DDS encoding, exact mod-specific UV mapping, and SCS package export remain future milestones.
- Protected or encrypted assets are not bypassed. Use assets you are authorized to modify.

## Build Android
Open in Android Studio with JDK 17, sync Gradle, then run the app on Android 8.0+.

## Roadmap
1. Android concept editor + archive inspector.
2. Desktop Blender template and authorized GLB/UV pipeline.
3. Filament GLB renderer on Android.
4. 2D UV/layer editor, drawing tools, undo/redo.
5. DDS export and mod-specific skin profile.
6. SCS packaging and validation in the target ETS2 version.

## Compatibility targets
Jetbus 2/3/5 (including variants), Legacy SR2, double decker, Avante, Discovery, Scorpion X, Skyliner, and custom profiles. These are compatibility targets, not bundled copyrighted models.
