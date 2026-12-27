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
