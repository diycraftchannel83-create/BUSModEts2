#!/usr/bin/env python3
"""Safely extract ZIP-compatible ETS2 SCS archives into an empty workspace."""
from __future__ import annotations

import stat
import zipfile
from pathlib import Path, PurePosixPath

MAX_ENTRIES = 200_000
MAX_TOTAL_UNCOMPRESSED = 8 * 1024 * 1024 * 1024
MAX_SINGLE_FILE = 2 * 1024 * 1024 * 1024


def safe_extract_scs(archive_path: str | Path, destination: str | Path) -> int:
    target = Path(destination).resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise ValueError("Folder tujuan harus kosong agar file yang sudah ada tidak tertimpa.")

    with zipfile.ZipFile(archive_path, "r") as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            raise ValueError(f"Terlalu banyak entri: {len(infos)} (maksimum {MAX_ENTRIES}).")
        total = sum(info.file_size for info in infos)
        if total > MAX_TOTAL_UNCOMPRESSED:
            raise ValueError("Ukuran hasil ekstraksi melebihi batas aman 8 GiB.")

        planned: list[tuple[zipfile.ZipInfo, Path]] = []
        seen: set[str] = set()
        for info in infos:
            name = info.filename.replace("\\\\", "/")
            relative = PurePosixPath(name)
            if (relative.is_absolute() or not relative.parts
                    or any(part in ("", ".", "..") for part in relative.parts)
                    or (relative.parts and ":" in relative.parts[0])):
                raise ValueError(f"Path arsip tidak aman: {info.filename}")
            if info.file_size > MAX_SINGLE_FILE:
                raise ValueError(f"File terlalu besar untuk diekstrak: {info.filename}")
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symlink tidak diizinkan: {info.filename}")
            key = relative.as_posix().casefold()
            if key in seen:
                raise ValueError(f"Nama file duplikat/tidak konsisten: {info.filename}")
            seen.add(key)
            output = (target / Path(*relative.parts)).resolve()
            if output != target and target not in output.parents:
                raise ValueError(f"Path keluar dari folder tujuan: {info.filename}")
            planned.append((info, output))

        # Validate the complete archive before writing any payload.
        for info, output in planned:
            if info.is_dir():
                output.mkdir(parents=True, exist_ok=True)
                continue
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as source, output.open("xb") as sink:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    sink.write(chunk)
    return sum(not info.is_dir() for info, _ in planned)
