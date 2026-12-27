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
