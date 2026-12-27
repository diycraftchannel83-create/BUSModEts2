# Jetbus 5 SHD authorized asset intake

The repository has a profile shell for the Jetbus 5 SHD source page. The editable model package has not yet been received through this workspace. This intake tool prepares a verifiable record once the author supplies an authorized GLB export.

## Candidate source: Sketchfab Adiputro Jetbus

- Model: [Indonesian Bus Adiputro Jetbus](https://sketchfab.com/3d-models/indonesian-bus-adiputro-jetbus-6b9a78061dd34b2596f65f5fbd76bd97)
- Creator: Muhamad Mirza Arrafi (@nazidefenseforceofficial)
- Published license: Creative Commons Attribution (CC BY). Preserve creator and source attribution with any adaptation.
- The page describes interior, built-in textures, Blender support, editing, and game-mod use; its tags include `jetbus5`.
- **Identity is not yet verified:** the listing title says “Indonesian Bus Adiputro Jetbus”, not explicitly “Jetbus 5 SHD”. Do not label this as a confirmed Jetbus 5 source until its body design is inspected.
- Sketchfab's official Download API requires an authenticated Sketchfab account. Obtain the GLB through the model page's official download flow; do not bypass authentication or download restrictions.
- No GLB binary has been added to this repository yet.

## Inspect an authorized GLB

Run from the repository root:

```bash
python tools/blender/inspect_author_model.py "path/to/author-approved-model.glb" \
  --profile-id jetbus-5-shd-hanzelart-edan \
  --creator "Muhamad Mirza Arrafi — Sketchfab source candidate" \
  --source-url "https://sketchfab.com/3d-models/indonesian-bus-adiputro-jetbus-6b9a78061dd34b2596f65f5fbd76bd97" \
  --permission-note "Sketchfab CC BY; retain attribution and verify license terms and source identity." \
  --output "build/jetbus5_intake_manifest.json"
```

The script reads the GLB 2.0 container and records mesh/primitive counts, UV set availability, material slots, texture/image references, and a SHA-256 hash of the source. It does not modify the model or access protected SCS payloads.

## What the report does and does not prove

- UV attributes indicate that texture coordinates exist, not that the UV layout is suitable for a livery.
- Material names and texture references must be checked against the source and target skin definition.
- A GLB preview export is not automatically an ETS2-ready model package.
- Do not create SII paths, DDS settings, or skin definitions by guessing.

## Remaining integration work after source intake

1. Download the model through Sketchfab's official authenticated download flow, or obtain a creator-supplied GLB.
2. Confirm model identity, license, attribution, and permission scope for conversion and intended storage/distribution.
3. Review the generated manifest and inspect the model in Blender.
4. Verify UV orientation, islands, overlaps, seams, and body material assignment.
5. Produce the source-specific UV guide and profile material map.
6. Connect the body paint material to the livery editor.
7. Implement correct texture export and SCS skin folder generation from verified source paths.
8. Validate package and test in the user's ETS2 installation.

No Android build is run as part of this intake step.
