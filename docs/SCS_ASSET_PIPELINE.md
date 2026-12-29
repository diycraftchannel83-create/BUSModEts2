# SCS asset pipeline

## Why conversion is required
An ETS2 .scs archive is a game asset package, not a ready-to-render glTF scene. Common asset types include PMD/PMG geometry, PMA animation, MAT materials, TOBJ texture references, DDS textures, and SII/SUI definitions.

## Supported workflow target
1. User selects an SCS archive they are authorized to modify.
2. Inspector inventories entries and identifies likely model, material, texture, and definition files.
3. On a desktop conversion workstation, use the official SCS Blender Tools workflow to import supported game assets.
4. Resolve material presets and texture references; preserve UV layers and texture aliases.
5. Export a GLB/glTF preview asset plus a profile manifest that maps each material slot to its original game texture and UV set.
6. Android app loads the GLB for preview and edits the linked texture layers.
7. Export textures to the dimensions and DDS compression expected by the selected bus profile.
8. Rebuild the skin package using the profile's original relative paths and required definition files.
9. Validate in the target ETS2 version and keep a backup of the original archive.

## Profile requirements
Each bus profile must record:
- Profile ID, display name, creator/source attribution, supported ETS2 versions.
- Model preview GLB path (when legally distributable).
- Material slot names and texture aliases.
- UV map names, texture dimensions, and expected color/alpha behavior.
- Original texture paths and output paths.
- Required skin definition files and package layout.
- Validation status and known limitations.

## Safety and compatibility
- Do not bypass encryption, DRM, or mod protections.
- Do not redistribute bus models or textures without permission.
- Never assume two buses share the same UV layout or material names.
- The Android archive inspector is an inventory tool only; it does not yet decode PMD/PMG or convert a native SCS model.


## Inspected sample: Jetbus 5 Triple Axle Mizta Doel (BASE)

The supplied archive was inventoried from its ZIP central directory (no protected payload was decrypted):
- Archive size: approximately 43.2 MiB.
- 1,011 central-directory entries, including directories; 889 file entries.
- 889 file entries have the ZIP encryption flag set.
- File inventory: 122 PMD, 122 PMG, 93 PMA, 30 PMC, 153 MAT, 183 TOBJ, 148 DDS, and 36 SII files.
- 89 files are under vehicle/bus/ (25 PMD + 25 PMG, plus associated material and texture files), primarily upgrade/accessory assets.
- 218 files are under vehicle/truck/project/, including project body/interior-related assets and their materials/textures.
- The archive also contains vehicle/truck/upgrade and Volvo FH16 2009 truck-base paths.

This points to a bus mod built on a truck/project asset structure with separate bus upgrade assets. It does not prove the exact visible body mesh or UV mapping because all file payloads are encrypted. The counts are inventory facts only, not evidence that the geometry is ready to edit.

Next input needed for model conversion: an authorized unencrypted source archive, creator-provided GLB/FBX/Blend export, or the corresponding editable project files and UV templates. Do not attempt to bypass the archive's encryption.

## Native PMG/PMD preview through Blender + ConverterPIX

The Windows desktop app can now launch Blender in its normal GUI mode and hand the selected SCS archive to the installed SCS Tools ConverterPIX importer. The importer converts the selected game model from PMG to SCS intermediate PIM resources and imports the PIM into Blender. After the imported mesh count is stable, the helper saves a Blender project and exports a GLB preview for the BUSModEts2 3D editor.

### Workstation requirements

- Windows with Blender 5.0 or newer.
- SCS Tools (Aristodemus) 2.5.1a or another compatible build installed and enabled in Blender. This is a community-maintained, unofficial update, not an SCS Software release.
- The add-on must expose bpy.ops.scs_tools.converter_pix_import and bpy.ops.scs_tools.import_pim.
- Use a SCS Tools / ConverterPIX version compatible with the installed ETS2 version. The cited community release identifies ETS2/ATS 1.61 and Blender 5.0+ as its test target; compatibility with older game versions is not guaranteed.
- An unencrypted archive that ConverterPIX can read. Add dependency archives such as base.scs and base_share.scs in the Blender importer's Add Archives to List control when the selected model references game assets outside its own archive.

### App workflow

1. In Import / Analyze SCS Template, select the authorized SCS archive.
2. Click Import native PMG via Blender and select blender.exe from Blender 5.x.
3. In Blender's file picker, confirm the archive. In the ConverterPIX browser, navigate to the desired bus model and select its .pmg file.
4. Add required dependency archives if prompted, then press Import.
5. The helper waits for the imported mesh objects to settle, saves scs_model_imported.blend, and exports scs_model_preview.glb under _busmodets2_native_preview.
6. When the desktop app reports success, click Open converted PMG preview. The resulting mesh parts can then receive individual livery texture overrides in the Windows preview.

### Limits and diagnostics

- This integration calls the add-on's ConverterPIX importer; BUSModEts2 does not implement its own PMG/PMD decoder.
- It does not decrypt protected archives or bypass DRM. Encrypted or unsupported archive payloads must be replaced with an authorized, readable source from the creator.
- A model may import without every material texture if dependent archives are missing. Add the correct game archives and retry.
- The GLB is a preview/editing bridge, not a replacement for the original SCS model resources or vehicle definitions. Use the saved Blender project and the proper SCS export/conversion pipeline for game-ready resources.
- The helper writes blender_import.log and blender_import_status.json beside the output files. If import does not finish, inspect the log and the Blender window.
- The community add-on is not bundled or installed automatically by BUSModEts2. Install it from its own release page and review its license and compatibility notes first.

References:
- SCS Tools community release and requirements: https://github.com/Aristodemus1612/BlenderTools-Aristodemus/releases
- SCS Conversion Tools official documentation: https://modding.scssoft.com/wiki/Documentation/Tools/Conversion_Tools
