#!/usr/bin/env python3
"""Preflight an SCS Blender Tools project before running official conversion.

This is a read-only validator. It does not decode protected archives, create
SCS resources, or replace the official SCS Conversion Tools.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TEXT_RESOURCE_SUFFIXES = {".pim", ".pit", ".pic", ".pis", ".pks", ".mat", ".tobj", ".sii", ".sui"}
IMAGE_SUFFIXES = {".tga", ".dds", ".png", ".jpg", ".jpeg", ".bmp"}
PLACEHOLDER_RE = re.compile(r"REPLACE_[A-Z0-9_]+")
QUOTED_PATH_RE = re.compile(r'"([^"\r\n]+)"')
KNOWN_PATH_SUFFIXES = TEXT_RESOURCE_SUFFIXES | IMAGE_SUFFIXES | {".ogg", ".wav", ".bank"}


def relative_resource(base: Path, value: str) -> Path:
    cleaned = value.replace("\\", "/").lstrip("/")
    return (base / cleaned).resolve()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only SCS project preflight validator.")
    parser.add_argument("--project-base", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--icon", type=Path)
    parser.add_argument("--description", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path)
    args = parser.parse_args()

    base = args.project_base.resolve()
    manifest = args.manifest.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not base.is_dir():
        errors.append(f"Project base folder does not exist: {base}")
        files: list[Path] = []
    else:
        files = sorted(p for p in base.rglob("*") if p.is_file())

    if not files:
        errors.append("Project base is empty; export SCS intermediate resources first.")

    by_suffix: dict[str, list[Path]] = {}
    for path in files:
        by_suffix.setdefault(path.suffix.lower(), []).append(path)
        if path.stat().st_size == 0:
            warnings.append(f"Zero-byte resource: {path.relative_to(base)}")

    pims = by_suffix.get(".pim", [])
    pits = by_suffix.get(".pit", [])
    if not pims:
        errors.append("No .pim model export found.")
    if not pits:
        errors.append("No .pit model/material assignment export found.")
    if not by_suffix.get(".tobj") and not by_suffix.get(".mat"):
        warnings.append("No .tobj/.mat resources found; verify whether the export is intentionally geometry-only.")
    if not any(s in by_suffix for s in IMAGE_SUFFIXES):
        warnings.append("No texture image files found in project base.")

    if not manifest.is_file() or manifest.name.lower() != "manifest.sii":
        errors.append("A real manifest.sii file is required; template files are not accepted.")
        manifest_text = ""
    else:
        manifest_text = manifest.read_text(encoding="utf-8", errors="replace")
        if PLACEHOLDER_RE.search(manifest_text):
            errors.append("manifest.sii still contains REPLACE_* placeholders.")
        for key in ("display_name", r"category\[\]", "package_version"):
            if not re.search(rf"(?m)^\s*{key}\s*:", manifest_text):
                warnings.append(f"manifest.sii has no obvious '{key}' field; verify against current SCS manifest schema.")

    for label, path, key in (
        ("icon", args.icon, "icon"),
        ("description", args.description, "description_file"),
    ):
        match = re.search(rf'(?m)^\s*{key}\s*:\s*"([^"]+)"', manifest_text)
        if match:
            reference = Path(match.group(1).replace("\\\\", "/"))
            # SCS manifest assets are commonly stored beside manifest.sii or under
            # the project base. Accept either location without requiring a dialog
            # selection, while still checking an explicitly supplied override.
            candidates = [base / reference, manifest.parent / reference]
            if path is not None:
                if not path.is_file():
                    errors.append(f"Provided --{label} file does not exist: {path}")
                elif path.name != reference.name:
                    errors.append(f"--{label} filename must match manifest reference: {match.group(1)}")
            elif not any(candidate.is_file() for candidate in candidates):
                errors.append(f"Manifest references {key}='{match.group(1)}' but the file was not found under the project base or manifest folder.")
        elif path is not None and not path.is_file():
            errors.append(f"Provided --{label} file does not exist: {path}")

    missing_refs: set[str] = set()
    external_refs: set[str] = set()
    for resource in files:
        if resource.suffix.lower() not in {".mat", ".tobj", ".sii", ".sui"}:
            continue
        content = resource.read_text(encoding="utf-8", errors="replace")
        for value in QUOTED_PATH_RE.findall(content):
            candidate = Path(value.replace("\\", "/"))
            if candidate.suffix.lower() not in KNOWN_PATH_SUFFIXES:
                continue
            resolved = relative_resource(base, value)
            try:
                resolved.relative_to(base)
            except ValueError:
                external_refs.add(f"{resource.relative_to(base)} -> {value}")
                continue
            if not resolved.is_file():
                missing_refs.add(f"{resource.relative_to(base)} -> {value}")

    errors.extend(f"Resource path escapes project base: {item}" for item in sorted(external_refs))
    errors.extend(f"Referenced resource not found: {item}" for item in sorted(missing_refs))

    report = {
        "status": "blocked" if errors else ("ready-for-conversion-with-warnings" if warnings else "ready-for-conversion"),
        "projectBase": str(base),
        "manifest": str(manifest),
        "fileCount": len(files),
        "resourceCounts": {suffix: len(paths) for suffix, paths in sorted(by_suffix.items())},
        "modelPimCount": len(pims),
        "modelPitCount": len(pits),
        "errors": errors,
        "warnings": warnings,
        "note": "Preflight only. Official conversion and ETS2 in-game validation are still required."
    }
    output = json.dumps(report, indent=2)
    print(output)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(output + "\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
