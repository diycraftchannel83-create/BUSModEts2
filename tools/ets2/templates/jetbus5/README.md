# Jetbus 5 SCS structure reference

This directory contains a **clean structural reference only**. It does not contain the
third-party bus model, textures, definitions, logos, or other copyrighted assets from
the supplied `[EC] #1 Jetbus 5 Hanzelart 1.58.scs` archive.

## Reference archive profile

The supplied archive was inspected locally and reported:

- 2,564 archive entries
- 2,229 files
- 166,739,797 bytes
- Root files: `manifest.sii`, `description.txt`, `hanzel.jpg`
- Main folders: `def/`, `material/`, `unit/`, `vehicle/`, `automat/`
- File counts: 470 `.sii`, 469 `.mat`, 460 `.tobj`, 457 `.dds`,
  115 `.pma`, 105 `.pmd`, 105 `.pmg`, 78 `.sui`, 12 `.pmc`

## Structural map

```text
<mod-root>/
├── manifest.sii
├── description.txt
├── <preview-image>.jpg
├── def/
│   └── vehicle/
│       └── truck/
│           └── <vehicle-id>/
│               └── accessory/
├── vehicle/
│   ├── truck/
│   │   └── <vehicle-model>/
│   │       └── <chassis-variant>/
│   └── share/
├── material/
│   ├── environment/
│   └── ui/
├── unit/
│   └── hookup/
└── automat/
```

Actual folder and file names vary by mod. This map is an orientation guide, not a
drop-in vehicle project. The archive uses a truck-style definition path even though
the vehicle is a bus; the analyzer therefore detects paths rather than assuming a
specific vehicle naming convention.

## Use in BUSModEts2

Run the analyzer:

```powershell
python tools/ets2/analyze_scs_template.py "D:\Mods\example.scs" --json scs-report.json
```

The report counts model/animation files, material/texture files, definitions, and
checks for common root/vehicle folders. It does not decode proprietary SCS model
formats or guarantee that the archive can be converted or loaded by the game.

## Redistribution

The original archive is intentionally not stored in this repository. Add it only
when the rights holder has granted permission to redistribute the complete archive
and its embedded assets. For personal use, select the local `.scs` file from the
application instead.
