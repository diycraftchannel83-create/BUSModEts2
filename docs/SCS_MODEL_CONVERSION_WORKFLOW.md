# End-to-end SCS model conversion workflow

This repository now contains a desktop-side preparation and packaging pipeline. It deliberately separates Blender source preparation, SCS-specific authoring/export, official binary conversion, and `.scs` packaging.

## Important distinction

A GLB file is not an ETS2 game model. Do not rename `.glb` to `.pmd`/`.pmg` or put a GLB directly in a vehicle model path. The official pipeline uses SCS Blender Tools to export SCS intermediate resources, then SCS Conversion Tools to convert the complete mod resource tree into game-ready binary resources. See the official SCS conversion instructions: https://eurotrucksimulator2.com/conversion_tools.php

## Stage A — prepare an authorized GLB in Blender

Requires Blender with the glTF importer. Run in Windows PowerShell from the repository root:

```powershell
blender --background --python tools/blender/prepare_glb_for_scs.py -- `
  --input "C:\\BUSModEts2\\source\\authorized_bus.glb" `
  --output "C:\\BUSModEts2\\build\\scs_project\\bus_source.blend" `
  --report "C:\\BUSModEts2\\build\\scs_project\\model_report.json"
```

The script imports the GLB, preserves mesh objects/material slots/UV layers, saves a Blender project and writes a source inspection report. It does not automatically invent SCS shaders, locators, variants, collision, or vehicle definitions.

## Stage B — author/export with official SCS Blender Tools

Open the saved `.blend` in Blender with the official SCS Blender Tools add-on installed. Complete the SCS-specific work for the exact vehicle and intended mod type:

1. Verify scale, axes, origin, mesh naming, component splits, normals and UVs.
2. Assign SCS-compatible shader materials and correct texture references.
3. Add required locators, parts, variants, looks and collision objects where the vehicle setup requires them.
4. Configure the correct SCS project base path and export scope.
5. Export the SCS intermediate resource tree into a clean project base folder. A GLB preview export alone is not sufficient.
6. Prepare the exact vehicle/skin definition files from an authorized source or documented mod specification. Do not guess a truck accessory slot, chassis path, material path, or paint-job definition.

The exact definition structure is model- and base-vehicle-specific. For a skin on an existing bus mod, preserve that mod's actual texture paths and definition structure and obtain the required source files with permission.

## Stage C — run official conversion and package

Install/extract the official SCS Conversion Tools for the target game and use a writable folder. The official SCS wiki currently lists Conversion Tools v2.21 for ETS2 1.58+; select the tool version matching the actual ETS2 target version. Prepare `manifest.sii` from `tools/ets2/templates/manifest.sii.template`; replace every placeholder and ensure its icon/description references match the files supplied. Add the actual vehicle/skin definitions and all required resources to the exported project base.

Then run:

```powershell
python tools/ets2/build_scs_mod.py `
  --project-base "C:\\BUSModEts2\\build\\scs_project\\base" `
  --conversion-tools "C:\\SCSConversionTools" `
  --manifest "C:\\BUSModEts2\\build\\scs_project\\manifest.sii" `
  --icon "C:\\BUSModEts2\\build\\scs_project\\mod_icon.jpg" `
  --description "C:\\BUSModEts2\\build\\scs_project\\mod_description.txt" `
  --output "C:\\BUSModEts2\\build\\output\\BUSModEts2_Jetbus5.scs" `
  --mod-name "BUSModEts2 Jetbus 5"
```

The runner copies the Conversion Tools into a temporary workspace, stages the project under `base/`, executes `convert.cmd`, locates the official converter output under `rsrc/**/@cache`, requires both `.pmd` and `.pmg` by default, and packages the *contents* of the converted cache at the mod archive root alongside `manifest.sii`. It then reopens the archive, checks CRCs and verifies the manifest/model entries. This follows the official SCS Conversion Tools packing layout. A JSON report is written beside the `.scs` file. Use `--keep-work` to retain the temporary conversion log and workspace after failure.

The runner is a conversion orchestrator and packager, not a replacement for SCS Blender Tools or the official converter. It will fail if the Blender/SCS intermediate resources are absent or if the converter does not produce model binaries.

## Stage D — ETS2 validation

1. Copy the `.scs` to the ETS2 user `mod` folder.
2. Activate it in Mod Manager on a separate test profile.
3. Check `game.log.txt` after loading; resolve missing material, texture, model, definition and dependency errors.
4. Confirm the correct vehicle/skin is visible, UV placement is correct, glass/paint materials render, wheels and accessories are positioned correctly, and no missing resources remain.
5. Record the tested ETS2 game version and required dependencies in the release notes.

Archive CRC validation is not a substitute for in-game validation. The `.scs` file must not be described as tested until it has been loaded in the target game.

## Current Jetbus 5 SHD blocker

The repository still does not contain the author-provided editable Hanzelart × Edan Creation model package or its source-specific vehicle/skin definitions. The earlier sample `.scs` was indexed only; its payload entries were encrypted and were not decrypted. Therefore this repository now has the conversion workflow, but cannot truthfully produce the final Jetbus 5 SHD `.scs` model until the authorized editable asset and required source definitions are supplied.

Keep creator attribution and permission scope with the source. Do not redistribute model files unless the permission explicitly covers it.

## No-build policy

This is a desktop asset-conversion workflow. No Android build or APK test is required to run the Blender/SCS pipeline. In the current development phase, do not run the app build or claim a successful ETS2 game test before the user performs the requested final PC validation.


## Original coach asset development

The repository's own generated model is the selected fallback when no authorized third-party editable model is available. It is an original generic Indonesian three-axle coach concept, not an exact Jetbus 5 replica. The Blender generator now creates a lower livery shell with window openings, upper rails and pillars, translucent glazing, a basic cockpit, steering wheel, driver seat, and 20 passenger seats. The UV is a starter smart unwrap and must be reviewed before livery production.

Run the generator on a Windows workstation with Blender 3.6+:

```powershell
blender --background --python tools/blender/generate_jetbus_style_template.py
```

This creates the GLB and UV guide under `build/jetbus_style_template/`. Review the GLB in Blender before proceeding to SCS authoring. The generated concept is not yet a complete standalone ETS2 vehicle: vehicle definitions, chassis/engine data, wheel setups, locators, collision, SCS shader materials, and model export settings must be completed against the chosen game version and vehicle integration target.
