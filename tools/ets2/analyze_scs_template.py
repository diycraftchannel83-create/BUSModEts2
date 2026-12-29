#!/usr/bin/env python3
"""Inspect an ETS2 .scs/.zip archive without extracting or modifying it."""
from __future__ import annotations
import argparse
import collections
import json
import os
import re
import sys
import zipfile
from pathlib import PurePosixPath

MODEL_EXTS = {".pmd", ".pmg", ".pmc", ".pma"}
TEXTURE_EXTS = {".dds", ".tobj", ".mat", ".tga", ".bmp"}
DEFINITION_EXTS = {".sii", ".sui"}
MAX_ENTRIES = 200_000
MAX_TEXT_SCAN_BYTES = 100 * 1024 * 1024
MAX_TEXT_FILE_BYTES = 2 * 1024 * 1024


def inspect_archive(path: str) -> dict:
    if not zipfile.is_zipfile(path):
        raise ValueError("File bukan arsip ZIP/SCS yang dapat dibaca.")
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            raise ValueError(f"Arsip memiliki terlalu banyak entri ({len(infos)}). Batas {MAX_ENTRIES}.")
        files = [i for i in infos if not i.is_dir()]
        paths = [i.filename.replace("\\", "/") for i in files]
        ext_counts = collections.Counter(PurePosixPath(p).suffix.lower() or "[tanpa ekstensi]" for p in paths)
        top_dirs = sorted({p.split("/", 1)[0] for p in paths if "/" in p})

        def count_prefix(prefix: str) -> int:
            return sum(p.startswith(prefix) for p in paths)

        def count_ext(exts: set[str]) -> int:
            return sum(PurePosixPath(p).suffix.lower() in exts for p in paths)

        root_files = sorted(p for p in paths if "/" not in p)
        texture_refs: set[str] = set()
        material_files: list[str] = []
        vehicle_definition_files: list[str] = []
        scanned_bytes = 0
        texture_suffixes = {".dds", ".tobj", ".tga", ".bmp", ".png", ".jpg", ".jpeg"}

        for info in files:
            normalized = info.filename.replace("\\", "/")
            suffix = PurePosixPath(normalized).suffix.lower()
            if suffix == ".mat":
                material_files.append(normalized)
            if suffix == ".sii" and normalized.lower().startswith("def/vehicle/"):
                vehicle_definition_files.append(normalized)
            if suffix not in {".mat", ".tobj", ".sii", ".sui"} or info.file_size > MAX_TEXT_FILE_BYTES:
                continue
            if scanned_bytes + info.file_size > MAX_TEXT_SCAN_BYTES:
                continue
            try:
                with archive.open(info, "r") as stream:
                    content = stream.read().decode("utf-8", errors="ignore")
                scanned_bytes += info.file_size
                for value in re.findall(r'"([^"\r\n]+)"', content):
                    candidate = value.replace("\\", "/")
                    if PurePosixPath(candidate).suffix.lower() in texture_suffixes:
                        texture_refs.add(candidate)
            except (OSError, RuntimeError, zipfile.BadZipFile):
                continue

        findings = {
            "manifest": "manifest.sii" in paths,
            "description": "description.txt" in paths,
            "vehicle_definitions": count_prefix("def/vehicle/") > 0,
            "vehicle_assets": count_prefix("vehicle/") > 0,
            "model_files": count_ext(MODEL_EXTS),
            "texture_related_files": count_ext(TEXTURE_EXTS),
            "definition_files": count_ext(DEFINITION_EXTS),
        }
        return {
            "archive": os.path.basename(path),
            "archive_size_bytes": os.path.getsize(path),
            "entry_count": len(infos),
            "file_count": len(files),
            "top_level_directories": top_dirs,
            "root_files": root_files,
            "extension_counts": dict(sorted(ext_counts.items())),
            "material_files": sorted(material_files),
            "vehicle_definition_files": sorted(vehicle_definition_files),
            "texture_references": sorted(texture_refs)[:1000],
            "texture_reference_count": len(texture_refs),
            "text_resources_scanned_bytes": scanned_bytes,
            "category_counts": {
                "model_animation": count_ext(MODEL_EXTS),
                "texture_material": count_ext(TEXTURE_EXTS),
                "definitions": count_ext(DEFINITION_EXTS),
            },
            "checks": findings,
            "notes": [
                "Analisis struktur tidak membuktikan kompatibilitas dengan versi ETS2 tertentu.",
                "Referensi tekstur dari .mat/.tobj/.sii membantu menemukan target material, tetapi perlu diverifikasi di SCS Blender Tools.",
                "File model/material tetap harus diproses dengan SCS Conversion Tools yang sesuai.",
                "Jangan mengekstrak atau mengemas ulang aset pihak ketiga tanpa izin."
            ],
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Analisis struktur arsip mod ETS2 .scs/.zip")
    parser.add_argument("archive", help="Path ke file .scs atau .zip")
    parser.add_argument("--json", dest="json_path", help="Simpan laporan JSON ke file")
    args = parser.parse_args()
    try:
        report = inspect_archive(args.archive)
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as handle:
            handle.write(output + "\n")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
