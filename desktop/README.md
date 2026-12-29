# BUSModEts2 Windows Livery Studio

A Windows desktop texture/livery editor for ETS2 bus and truck skin projects. This is the first desktop companion milestone; it complements the existing Android concept editor and Blender/SCS asset pipeline.

## Requirements
- Windows 10/11 64-bit
- Python 3.10 or newer
- Internet connection for the first dependency installation

## Run
Double-click `run_windows.bat`, or run:

```powershell
py -3 -m pip install -r requirements.txt
py -3 main.py
```

## Included
- 2048 x 2048 livery canvas (configurable dimensions)
- Brush painting, color selection, and adjustable brush size
- Text and image/logo placement
- Layer list, visibility, opacity, reordering, and deletion
- Optional UV-guide overlay that is not baked into the exported skin
- Save/open editable `.bmlivery` project files
- Export final PNG texture
- Optional DDS conversion through a user-supplied Microsoft DirectXTex `texconv.exe`
- Local SCS template analyzer with per-material texture-slot mapping and guarded extraction into a selected workspace
- Safe livery texture workspace generator that copies a selected candidate texture and records its source material without modifying the template

## Workflow
1. Import a UV guide using **Load UV Guide**; this is only a visual reference.
2. Use **Open 3D Model Preview** to load an authorized GLB/glTF/OBJ vehicle model. FBX files are converted to GLB using a Blender executable selected by the user. Drag to rotate and use the mouse wheel to zoom. The current canvas texture is rasterized per pixel through interpolated mesh UV coordinates with a depth buffer, so overlapping triangles are displayed in the correct front-to-back order. The preview lists imported mesh parts and lets you assign a separate image texture to each selected mesh; **Use canvas texture** clears that override and returns the part to the active livery canvas texture.
3. Add paint, text, and logo layers and design the skin over the guide.
4. Hide the UV guide before exporting; it is never included in the final texture.
5. Save the editable project and export a PNG.
6. For DDS, choose a compatible `texconv.exe` and a compression format supported by the target ETS2 material/profile.
7. Use **Import / Analyze SCS Template** to select an existing `.scs`/`.zip` archive from your PC. The app reports its manifest, vehicle definitions, model/material counts, folder layout, and file extensions without modifying the source archive. It also exports a material-to-texture slot map (`busmodets2-material-texture-map.json` after extraction); role labels are heuristic hints only and must be verified against the original material and SCS tools. **Extract template to folder** safely extracts the archive to a folder you choose; it rejects path traversal, symlinks, excessive entry counts, and oversized archives. This local import does not upload the binary to GitHub and does not automatically convert a third-party vehicle into an editable SCS Blender Tools project. The destination must be empty; the app writes `busmodets2-template-report.json` into the extracted workspace.
8. Use **Create Livery Workspace** to select the extracted template folder first, then one `.mat` file and a candidate texture from inside it. The dialog normalizes selected resource paths relative to the template root, even if the files were selected before changing the root. It creates a separate empty workspace with a copied source texture, `skin-project.json`, and `README.txt`. The generator reads quoted texture paths from the selected `.mat`, compares the normalized resource paths exactly, and records `matched`, `basename-only-candidate`, `not-matched`, or `no-texture-references-found` plus warnings in the project metadata. A filename-only match is never treated as a verified path match. A match is only a path-level check and does not identify the correct diffuse/livery channel. By default, it also exports the current editor canvas as `livery_canvas.png` and records that export in the project metadata; this is a separate PNG source, not an automatic replacement of the candidate DDS or a guaranteed UV-aligned skin. This remains a texture-workspace scaffold only, not a ready-to-install skin or SCS mod. No vehicle-specific SII definitions are fabricated.
9. Open **Build SCS (advanced)** after exporting a valid SCS Blender Tools project. Select the project base, official SCS Conversion Tools folder, valid `manifest.sii`, and output `.scs` path. Run **Run Preflight** to inspect model exports, referenced resources, and manifest metadata. The build button automatically repeats preflight before starting the official converter.

## Important
The livery workspace generator does not generate SII skin/accessory definitions or rewrite source MAT/model resources; a vehicle-specific SCS setup remains necessary. The 3D preview is a lightweight CPU rasterizer, not a full physically based renderer; accurate skin placement depends on valid UV coordinates and a texture layout matching the imported vehicle. Per-mesh texture assignments are saved in `.bmlivery` projects and restored for matching mesh keys, but remain preview/editor overrides and are not automatically converted into SCS material definitions. FBX files are converted through Blender's FBX importer and glTF exporter; Blender must be installed for that workflow. This editor creates textures; it does not guess a mod's UV layout, material path, skin definition, or vehicle compatibility. Use the exact UV template and texture settings supplied by the authorized vehicle/mod author. DDS export is an optional external conversion step. The SCS packaging dialog runs a read-only preflight validator and then the official-converter wrapper; it requires valid SCS intermediate resources and a matching manifest. The preflight report is saved as `busmodets2-preflight.json` inside the selected project folder. It does not create a complete vehicle model, material setup, or skin definition from a generic GLB. In-game validation remains a separate stage.


## Per-mesh texture assignments in project files

The 3D preview supports assigning a separate image texture to each imported mesh.
Assignments are identified by the mesh name plus its occurrence number (for example,
`Body#1`) and are now stored inside the `.bmlivery` ZIP project under
`mesh_textures/`. Reopening the project restores the saved assignment set; when
the same model is imported again, matching mesh keys are reapplied automatically.
The canvas texture remains the fallback for meshes without an override.

Older version-1 `.bmlivery` projects remain readable. The new save format uses
project metadata version 2. If a model changes its mesh names or ordering, some
saved assignments may not match and must be reassigned in the preview. This is
a preview/editor feature only; it does not create or rewrite SCS `.mat`,
`.sii`, `.pmd`, or `.pmg` assets.

## SCS definition evidence scan

SCS template analysis now reports keyword-based candidates in readable `.sii`
and `.sui` resources for paint-job, skin/livery, and vehicle-accessory
definitions. Each candidate includes the source path, matched marker categories,
and a small set of evidence lines. This is a discovery aid, not a parser or
compatibility verdict: review the complete definition block and its referenced
resources before reusing it. The analyzer does not generate or modify skin
definitions automatically.


## Inspecting extracted skin definitions

The **Inspect skin definitions** action can scan an extracted template folder and export a JSON report containing balanced candidate blocks from readable SII/SUI files. Each result includes its relative source path, line range, marker categories, and full extracted block. Braces inside quoted strings and common comments are ignored by the block scanner. The scan is bounded by file-size, total-byte, file-count, and candidate-count limits. This remains a review aid only: it does not validate the complete SCS grammar, resolve every resource reference, or generate a vehicle-compatible skin definition.


The definition inspector also checks quoted resource paths inside each extracted candidate block against files under the selected template root. Existing references and missing references are reported separately with their resolved relative paths or a reason code. This is a path-existence check only: it does not prove that a resource is valid for the definition or that the SII block is compatible with the installed ETS2 version. Symlinked definition files and paths resolving outside the template root are excluded.
