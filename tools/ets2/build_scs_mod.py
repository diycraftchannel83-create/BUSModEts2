#!/usr/bin/env python3
"""Convert an authorized SCS Blender Tools project and package an ETS2 .scs mod.

This is an orchestration/validation tool, not a PMD/PMG encoder. SCS Blender
Tools must first export valid intermediate resources into the project base.
The official SCS Conversion Tools then convert those resources to game format.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def copy_tree_contents(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run official SCS Conversion Tools and package the converted rsrc tree as .scs."
    )
    parser.add_argument("--project-base", required=True, type=Path,
                        help="SCS Blender Tools project base containing exported intermediate resources.")
    parser.add_argument("--conversion-tools", required=True, type=Path,
                        help="Extracted official SCS Conversion Tools directory containing convert.cmd.")
    parser.add_argument("--manifest", required=True, type=Path,
                        help="Mod manifest.sii prepared for the exact vehicle/skin definition.")
    parser.add_argument("--icon", type=Path, help="Optional mod icon image.")
    parser.add_argument("--description", type=Path, help="Optional description file.")
    parser.add_argument("--output", required=True, type=Path, help="Destination .scs file.")
    parser.add_argument("--mod-name", default="BUSModEts2_Authorized_Mod",
                        help="Readable mod name used in temporary workspace.")
    parser.add_argument("--allow-no-model", action="store_true",
                        help="Allow packaging non-model resources without both PMD and PMG.")
    parser.add_argument("--keep-work", action="store_true",
                        help="Keep temporary conversion workspace for diagnostics.")
    args = parser.parse_args()

    project = args.project_base.resolve()
    tools = args.conversion_tools.resolve()
    manifest = args.manifest.resolve()
    output = args.output.resolve()
    convert_cmd = tools / "convert.cmd"

    if not project.is_dir():
        fail(f"project base folder does not exist: {project}")
    if not convert_cmd.is_file():
        fail(f"convert.cmd not found under conversion tools: {convert_cmd}")
    if not manifest.is_file() or manifest.name.lower() != "manifest.sii":
        fail("--manifest must point to an existing manifest.sii file.")
    manifest_text = manifest.read_text(encoding="utf-8", errors="replace")
    if "REPLACE_" in manifest_text:
        fail("manifest.sii still contains template placeholders (REPLACE_...).")
    if output.suffix.lower() != ".scs":
        fail("--output must end in .scs.")
    if output.exists():
        fail(f"refusing to overwrite existing output: {output}")

    source_files = [p for p in project.rglob("*") if p.is_file()]
    if not source_files:
        fail("project base is empty; export SCS intermediate resources from Blender first.")
    intermediate_exts = {".pim", ".pit", ".pic", ".pis", ".pks", ".tobj", ".mat", ".sii", ".sui", ".tga", ".bmp", ".wav", ".ogg"}
    candidates = [p for p in source_files if p.suffix.lower() in intermediate_exts]
    if not candidates:
        fail("no recognizable SCS intermediate resources found in project base.")

    output.parent.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix="busmodets2_scs_"))
    workspace = temp_root / "conversion_tools"
    try:
        print(f"[1/5] Copying conversion tool workspace to {workspace}")
        shutil.copytree(tools, workspace, dirs_exist_ok=True)
        base_dir = workspace / "base"
        rsrc_dir = workspace / "rsrc"
        if base_dir.exists():
            shutil.rmtree(base_dir)
        if rsrc_dir.exists():
            shutil.rmtree(rsrc_dir)
        copy_tree_contents(project, base_dir)

        print(f"[2/5] Running official conversion command ({len(candidates)} source resources detected)")
        try:
            completed = subprocess.run(
                ["cmd.exe", "/d", "/s", "/c", "convert.cmd"],
                cwd=str(workspace),
                stdin=subprocess.DEVNULL,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                errors="replace",
                timeout=600,
            )
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or ""
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", errors="replace")
            log_path = temp_root / "conversion.log"
            log_path.write_text(partial, encoding="utf-8", errors="replace")
            fail(f"convert.cmd exceeded the 600-second limit; see {log_path}")
        log_path = temp_root / "conversion.log"
        log_path.write_text(completed.stdout or "", encoding="utf-8", errors="replace")
        print(completed.stdout[-12000:] if completed.stdout else "(converter produced no console output)")
        if completed.returncode != 0:
            fail(f"convert.cmd exited with code {completed.returncode}; see {log_path}")
        if not rsrc_dir.is_dir():
            fail(f"converter did not create expected output directory: {rsrc_dir}")

        cache_dirs = sorted(p for p in rsrc_dir.rglob("@cache") if p.is_dir())
        if not cache_dirs:
            fail("official converter produced no rsrc/**/@cache directory; see conversion log.")
        converted = [p for cache in cache_dirs for p in cache.rglob("*") if p.is_file()]
        if not converted:
            fail("conversion completed but the @cache output is empty.")
        pmd = [p for p in converted if p.suffix.lower() == ".pmd"]
        pmg = [p for p in converted if p.suffix.lower() == ".pmg"]
        if not args.allow_no_model and (not pmd or not pmg):
            fail(
                "converted output does not contain both .pmd and .pmg model resources. "
                "This is not a completed vehicle-model conversion. Check Blender export, "
                "conversion log, and source project."
            )

        print(f"[3/5] Validating converted output: {len(converted)} files, {len(pmd)} PMD, {len(pmg)} PMG")
        package_root = temp_root / "package"
        package_root.mkdir()
        # SCS docs specify packing the contents of each converted @cache
        # directory, not the surrounding rsrc/base/@cache folder hierarchy.
        for cache in cache_dirs:
            for file in sorted(p for p in cache.rglob("*") if p.is_file()):
                relative = file.relative_to(cache)
                target = package_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    if sha256(target) != sha256(file):
                        fail(f"conflicting converted resource from multiple mounts: {relative}")
                else:
                    shutil.copy2(file, target)
        shutil.copy2(manifest, package_root / "manifest.sii")

        icon_match = re.search(r'(?m)^\s*icon\s*:\s*"([^"]+)"', manifest_text)
        description_match = re.search(r'(?m)^\s*description_file\s*:\s*"([^"]+)"', manifest_text)
        if icon_match:
            if not args.icon or not args.icon.is_file():
                fail("manifest.sii references an icon; provide the matching --icon file.")
            if Path(icon_match.group(1)).name != args.icon.name:
                fail("The --icon filename must match the icon path declared in manifest.sii.")
            shutil.copy2(args.icon, package_root / icon_match.group(1))
        elif args.icon:
            if not args.icon.is_file():
                fail(f"icon file not found: {args.icon}")
            shutil.copy2(args.icon, package_root / args.icon.name)
        if description_match:
            if not args.description or not args.description.is_file():
                fail("manifest.sii references description_file; provide --description.")
            if Path(description_match.group(1)).name != args.description.name:
                fail("The --description filename must match description_file in manifest.sii.")
            shutil.copy2(args.description, package_root / description_match.group(1))
        elif args.description:
            if not args.description.is_file():
                fail(f"description file not found: {args.description}")
            shutil.copy2(args.description, package_root / args.description.name)

        print("[4/5] Creating ZIP-compatible .scs archive")
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for file in sorted(p for p in package_root.rglob("*") if p.is_file()):
                archive.write(file, file.relative_to(package_root).as_posix())

        print("[5/5] Reopening and verifying package")
        with zipfile.ZipFile(output, "r") as archive:
            bad_entry = archive.testzip()
            if bad_entry:
                fail(f"archive CRC check failed at {bad_entry}")
            names = archive.namelist()
            if "manifest.sii" not in names:
                fail("manifest.sii missing from archive root.")
            if not args.allow_no_model:
                if not any(name.lower().endswith(".pmd") for name in names):
                    fail("PMD missing from final package.")
                if not any(name.lower().endswith(".pmg") for name in names):
                    fail("PMG missing from final package.")

        report = {
            "status": "packaged-awaiting-in-game-validation",
            "modName": args.mod_name,
            "output": str(output),
            "sizeBytes": output.stat().st_size,
            "sha256": sha256(output),
            "convertedFileCount": len(converted),
            "cacheDirectoryCount": len(cache_dirs),
            "pmdCount": len(pmd),
            "pmgCount": len(pmg),
            "packageEntryCount": len(names),
            "conversionReturnCode": completed.returncode,
            "note": "Archive structure and CRC verified; only ETS2 in-game testing confirms runtime compatibility."
        }
        report_path = output.with_suffix(output.suffix + ".report.json")
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0
    finally:
        if args.keep_work:
            print(f"Diagnostic workspace retained: {temp_root}")
        else:
            shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
