# BUSModEts2 — Bus Livery Studio

BUSModEts2 is a cross-platform livery workflow for creating and previewing bus skins, inspecting authorized ETS2 SCS templates, preparing model assets, and packaging SCS resources through the official SCS toolchain.

## Applications

### Windows Livery Studio
The Windows desktop application includes:
- Layered 2D livery canvas, brush, text, logo/image import, layer visibility/opacity/reordering and canvas resizing.
- Editable `.bmlivery` project save/open, PNG export and DDS export through a user-supplied `texconv.exe`.
- UV guide overlay and interactive 3D preview for GLB/glTF/OBJ, with Blender-assisted FBX conversion.
- Per-mesh texture assignment saved with the project.
- SCS archive inspection and safe extraction, material/texture reference mapping, and skin-definition candidate inspection.
- Native PMG import handoff to Blender + ConverterPIX, automatic .blend and GLB preview export, and per-mesh livery editing (requires a compatible community SCS Tools add-on).
- Livery workspace creation and preflight validation of selected material/texture references.
- Advanced SCS conversion/package dialog for projects containing valid SCS intermediate resources.

Launch on Windows 10/11 with Python 3.10+:
1. Open the repository folder.
2. Run `desktop/run_windows.bat`.
3. The script creates a virtual environment, installs desktop dependencies and starts the application.

A portable Windows x64 package is built by GitHub Actions. Download the artifact named `BUSModEts2-LiveryStudio-Windows-x64` from the successful workflow run, extract it, and launch `BUSModEts2-LiveryStudio.exe`.

### Android
The Android app uses Kotlin and Jetpack Compose. It includes a bus concept preview, paint/texture canvas, color and stripe controls, model preview and UV-oriented workflow. Build the debug APK with Android Studio/JDK 17 or download the `BUSModEts2-debug-apk` artifact from a successful GitHub Actions run.

## SCS workflow

1. Import an SCS/ZIP archive that you are authorized to use.
2. Inspect its vehicle definitions, materials, texture references and readable skin/paint-job blocks.
3. Extract the archive safely to a new empty workspace.
4. (Optional) Click Import native PMG via Blender to use the installed SCS Tools + ConverterPIX importer; after Blender imports the selected model, BUSModEts2 saves a .blend and generates a GLB preview.
5. Create a livery workspace from a selected material and texture candidate.
6. Review the material-to-texture mapping and skin-definition candidate report.
7. Prepare a valid SCS Blender Tools project, including required model parts, materials, locators, collision and vehicle definitions.
8. Run preflight validation.
9. Convert and package using the official SCS Conversion Tools.
10. Test the resulting mod in the target ETS2 version.

The SCS archive inspector is not a decryption or protection bypass tool. The skin-definition inspector extracts heuristic candidates; it does not automatically author or certify valid paint-job definitions. A resource path existing on disk does not prove that its material semantics are correct. Native PMG import requires Blender 5.x and a compatible SCS Tools community add-on with ConverterPIX; the add-on is not bundled. Encrypted assets are not decrypted. See the native PMG preview guide in docs/SCS_ASSET_PIPELINE.md for setup and limitations.

## Original model assets

The repository includes an original generic Indonesian three-axle coach concept and a UV starter guide. It is not an official Jetbus mesh and must not be represented as a game-ready recreation of a commercial bus body. Use a compatible authorized base model when producing a real vehicle mod.

## Build and validation

GitHub Actions provides manual workflows for:
- Python syntax and SCS pipeline tests.
- Windows x64 desktop packaging.
- Android debug APK assembly.
- Optional Blender/SCS model-resource export and conversion, run only on demand.

Build workflows are manual-only to avoid creating a new queued build on every repository commit. Open **Actions**, select the required workflow, and click **Run workflow** when a build is wanted.

The heavyweight SCS conversion job remains opt-in. To run it, open **Actions → Build Android app and original coach assets → Run workflow**, select the branch, enable **Jalankan export Blender Tools dan konversi SCS (proses berat)**, then start the workflow. Leave it disabled for routine Android builds. This prevents downloading Blender/SCS toolchains unless explicitly requested.

Artifacts are published only when their respective workflow jobs succeed. A successful CI build proves that the pipeline completed, not that the mod has been visually or functionally tested in ETS2. In-game validation is still required.

## Requirements

- Windows 10/11 for the desktop app.
- Python 3.10+ for desktop source execution.
- Blender 3.6+ for FBX conversion and SCS model export.
- Official SCS Blender Tools and SCS Conversion Tools for SCS resource conversion.
- Android Studio with JDK 17 for local Android builds.
- ETS2 installation for final in-game mod validation.

## Compatibility targets

Jetbus 2/3/5 variants, Legacy SR2, double decker, Avante, Discovery, Scorpion X and custom bus profiles are intended compatibility targets. They are not bundled commercial models and require matching authorized geometry, UVs, materials and vehicle definitions.
