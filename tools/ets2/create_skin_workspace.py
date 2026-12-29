#!/usr/bin/env python3
"""Create a non-destructive ETS2 livery workspace from verified template resources.

This tool deliberately does not synthesize vehicle/skin SII definitions or
rewrite compiled model/material assets. It copies a user-selected texture into
a clean workspace and records the source material mapping for manual SCS setup.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path, PurePosixPath

TEXTURE_SUFFIXES = {".dds", ".tga", ".png", ".bmp", ".jpg", ".jpeg"}


def _inside(base: Path, relative: str) -> Path:
    normalized = relative.replace("\\", "/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
        raise ValueError(f"Invalid relative resource path: {relative}")
    candidate = (base / Path(*pure.parts)).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"Resource escapes template folder: {relative}") from exc
    return candidate


def create_workspace(template_root: str, material_path: str, texture_path: str,
                     destination: str, project_name: str = "My Jetbus 5 Livery") -> dict:
    base = Path(template_root).resolve()
    target = Path(destination).resolve()
    if not base.is_dir():
        raise ValueError(f"Template folder does not exist: {base}")
    if target.exists():
        if not target.is_dir() or any(target.iterdir()):
            raise ValueError("Destination must be a new or empty folder.")
    material = _inside(base, material_path)
    texture = _inside(base, texture_path)
    if not material.is_file() or material.suffix.lower() != ".mat":
        raise ValueError("Selected material must be an existing .mat file inside the template.")
    if not texture.is_file() or texture.suffix.lower() not in TEXTURE_SUFFIXES:
        raise ValueError("Selected texture must be an existing supported image/texture inside the template.")

    target.mkdir(parents=True, exist_ok=True)
    texture_dir = target / "texture"
    texture_dir.mkdir()
    copied_texture = texture_dir / ("livery_source" + texture.suffix.lower())
    shutil.copy2(texture, copied_texture)

    record = {
        "schema_version": 1,
        "project_name": project_name.strip() or "My ETS2 Livery",
        "template_root": str(base),
        "source_material": material.relative_to(base).as_posix(),
        "source_texture": texture.relative_to(base).as_posix(),
        "workspace_texture": copied_texture.relative_to(target).as_posix(),
        "workflow_state": "texture-workspace-created",
        "requires_manual_scs_setup": True,
        "warnings": [
            "The selected texture is a candidate only; verify that it is the correct livery/diffuse slot.",
            "No SII skin or vehicle accessory definitions were generated.",
            "No compiled PMD/PMG or MAT files were modified.",
            "Use SCS Blender Tools and the matching vehicle author's documentation to create valid skin definitions."
        ]
    }
    (target / "skin-project.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8"
    )
    (target / "README.txt").write_text(
        f"{record['project_name']}\\n\\n"
        "This is a safe livery texture workspace, not a ready-to-install SCS mod.\\n"
        f"Source material: {record['source_material']}\\n"
        f"Source texture: {record['source_texture']}\\n"
        f"Copied texture: {record['workspace_texture']}\\n\\n"
        "Next: edit/export your livery texture, then create the vehicle-specific skin/accessory\\n"
        "definitions and material setup using the matching SCS Blender Tools workflow.\\n",
        encoding="utf-8"
    )
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a safe ETS2 livery texture workspace.")
    parser.add_argument("--template-root", required=True, type=Path)
    parser.add_argument("--material", required=True)
    parser.add_argument("--texture", required=True)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--name", default="My Jetbus 5 Livery")
    args = parser.parse_args()
    try:
        result = create_workspace(str(args.template_root), args.material, args.texture,
                                  str(args.destination), args.name)
    except (OSError, ValueError, shutil.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
