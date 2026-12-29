#!/usr/bin/env python3
"""Create a non-destructive ETS2 livery workspace from template resources."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path, PurePosixPath

TEXTURE_SUFFIXES = {".dds", ".tga", ".png", ".bmp", ".jpg", ".jpeg"}
QUOTED_PATH = re.compile(r'"([^"\r\n]+)"')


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


def _normalized_resource(value: str) -> str:
    return value.replace("\\", "/").lstrip("/").casefold()


def _material_texture_references(material: Path) -> list[str]:
    try:
        content = material.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    references = []
    for match in QUOTED_PATH.finditer(content):
        value = match.group(1).replace("\\", "/")
        if PurePosixPath(value).suffix.lower() in TEXTURE_SUFFIXES:
            references.append(value)
    return references


def create_workspace(template_root: str, material_path: str, texture_path: str,
                     destination: str, project_name: str = "My Jetbus 5 Livery") -> dict:
    base = Path(template_root).resolve()
    target = Path(destination).resolve()
    if not base.is_dir():
        raise ValueError(f"Template folder does not exist: {base}")
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ValueError("Destination must be a new or empty folder.")
    material = _inside(base, material_path)
    texture = _inside(base, texture_path)
    if not material.is_file() or material.suffix.lower() != ".mat":
        raise ValueError("Selected material must be an existing .mat file inside the template.")
    if not texture.is_file() or texture.suffix.lower() not in TEXTURE_SUFFIXES:
        raise ValueError("Selected texture must be an existing supported image/texture inside the template.")

    material_refs = _material_texture_references(material)
    selected_rel = texture.relative_to(base).as_posix()
    selected_norm = _normalized_resource(selected_rel)
    matching_refs = [ref for ref in material_refs if _normalized_resource(ref) == selected_norm]
    basename_candidates = [
        ref for ref in material_refs
        if PurePosixPath(_normalized_resource(ref)).name == PurePosixPath(selected_norm).name
        and _normalized_resource(ref) != selected_norm
    ]
    if matching_refs:
        reference_status = "matched"
    elif basename_candidates:
        reference_status = "basename-only-candidate"
    elif not material_refs:
        reference_status = "no-texture-references-found"
    else:
        reference_status = "not-matched"
    warnings = [
        "A material reference match does not prove that this slot is the livery/diffuse channel; verify it in SCS tools.",
        "No SII skin or vehicle accessory definitions were generated.",
        "No compiled PMD/PMG or source MAT files were modified.",
        "Use SCS Blender Tools and the matching vehicle author's documentation to create valid skin definitions."
    ]
    if reference_status == "not-matched":
        warnings.insert(0, "The selected texture was not found among quoted texture references in the selected material; verify the material/texture pairing.")
    elif reference_status == "basename-only-candidate":
        warnings.insert(0, "Only the texture filename matches a material reference; its directory/path differs, so verify the resource mapping manually.")
    elif reference_status == "no-texture-references-found":
        warnings.insert(0, "No readable texture references were found in the selected material; pairing could not be verified.")

    target.mkdir(parents=True, exist_ok=True)
    texture_dir = target / "texture"
    texture_dir.mkdir()
    copied_texture = texture_dir / ("livery_source" + texture.suffix.lower())
    shutil.copy2(texture, copied_texture)

    record = {
        "schema_version": 2,
        "project_name": project_name.strip() or "My ETS2 Livery",
        "template_root": str(base),
        "source_material": material.relative_to(base).as_posix(),
        "source_texture": selected_rel,
        "material_texture_references": material_refs,
        "selected_texture_reference_status": reference_status,
        "matching_material_references": matching_refs,
        "basename_only_texture_candidates": basename_candidates,
        "workspace_texture": copied_texture.relative_to(target).as_posix(),
        "workflow_state": "texture-workspace-created",
        "requires_manual_scs_setup": True,
        "warnings": warnings,
    }
    (target / "skin-project.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (target / "README.txt").write_text(
        f"{record['project_name']}\n\n"
        "This is a safe livery texture workspace, not a ready-to-install SCS mod.\n"
        f"Source material: {record['source_material']}\n"
        f"Source texture: {record['source_texture']}\n"
        f"Material reference check: {reference_status}\n"
        f"Copied texture: {record['workspace_texture']}\n\n"
        "Next: edit/export your livery texture, then create the vehicle-specific skin/accessory\n"
        "definitions and material setup using the matching SCS Blender Tools workflow.\n",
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
