# Jetbus 5 SHD authorized asset intake

The repository has a profile shell for the Jetbus 5 SHD source page. The editable model package has not yet been received through this workspace. This intake tool prepares a verifiable record once the author supplies an authorized GLB export.

## Inspect an authorized GLB

Run from the repository root:

```bash
python tools/blender/inspect_author_model.py "path/to/author-approved-model.glb" \
  --profile-id jetbus-5-shd-hanzelart-edan \
  --creator "Hanzelart — base 3D" \
  --creator "Edan Creation — conversion/editor 6x2" \
  --source-url "https://mods.to/L21W698b583a2a701" \
  --permission-note "Permission granted by author; retain written proof and follow its scope." \
  --output "build/jetbus5_intake_manifest.json"
```

The script reads the GLB 2.0 container and records mesh/primitive counts, UV set availability, material slots, texture/image references, and a SHA-256 hash of the source. It does not modify the model or access protected SCS payloads.

## What the report does and does not prove

- UV attributes indicate that texture coordinates exist, not that the UV layout is suitable for a livery.
- Material names and texture references must be checked against the author-provided source and target skin definition.
- A GLB preview export is not automatically an ETS2-ready model package.
- Do not create SII paths, DDS settings, or skin definitions by guessing.

## Remaining integration work after source intake

1. Confirm permission covers conversion and intended storage/distribution.
2. Review the generated manifest and inspect the model in Blender.
3. Verify UV orientation, islands, overlaps, seams, and body material assignment.
4. Produce the source-specific UV guide and profile material map.
5. Connect the body paint material to the livery editor.
6. Implement correct texture export and SCS skin folder generation from verified source paths.
7. Validate package and test in the user's ETS2 installation.

No Android build is run as part of this intake step.
