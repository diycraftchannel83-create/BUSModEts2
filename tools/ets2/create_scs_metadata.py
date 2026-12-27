#!/usr/bin/env python3
"""Create deterministic ETS2 mod metadata for the original coach resource pack."""
from __future__ import annotations
import argparse
import struct
import zlib
from pathlib import Path


def png_chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)


def make_icon(path: Path) -> None:
    width, height = 276, 162
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            t = x / max(1, width - 1)
            # Dark navy-to-blue gradient with a simple gold coach silhouette.
            r = int(8 + 8 * t)
            g = int(20 + 28 * t)
            b = int(38 + 52 * t)
            # Bus body and windows, kept deliberately simple for a legible small icon.
            if 34 <= x <= 242 and 54 <= y <= 112:
                r, g, b = 220, 174, 62
            if 52 <= x <= 223 and 64 <= y <= 91:
                r, g, b = 20, 45, 68
            if 46 <= x <= 230 and 104 <= y <= 116:
                r, g, b = 175, 130, 45
            for wx in (65, 99, 133, 167, 201):
                if wx <= x <= wx + 22 and 67 <= y <= 87:
                    r, g, b = 94, 155, 190
            for cx in (75, 193):
                if (x - cx) ** 2 + (y - 116) ** 2 <= 13 ** 2:
                    r, g, b = 8, 10, 15
                if (x - cx) ** 2 + (y - 116) ** 2 <= 6 ** 2:
                    r, g, b = 175, 180, 185
            row.extend((r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(raw, 9))
    data += png_chunk(b"IEND", b"")
    path.write_bytes(data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--display-name", default="BUSModEts2 Original Coach — Model Resource Prototype")
    parser.add_argument("--author", default="Wins Mediatama")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.sii").write_text(
        'SiiNunit\n{\n'
        'mod_package : .busmodets2_original_coach\n{\n'
        '    package_version: "1.0"\n'
        f'    display_name: "{args.display_name}"\n'
        f'    author: "{args.author}"\n'
        '    category[]: "truck"\n'
        '    icon: "mod_icon.png"\n'
        '    description_file: "mod_description.txt"\n'
        '}\n}\n',
        encoding="utf-8"
    )
    (root / "mod_description.txt").write_text(
        "BUSModEts2 — Original Indonesian Three-Axle Coach (Model Resource Prototype)\n\n"
        "This package contains an original generic coach model resource authored for BUSModEts2. "
        "It is not an official Jetbus 5 model and is not a drivable standalone vehicle yet. "
        "A compatible ETS2 vehicle/chassis definition integration and in-game validation are still required.\n",
        encoding="utf-8"
    )
    make_icon(root / "mod_icon.png")
    print("Created manifest.sii, mod_description.txt and mod_icon.png in", root)


if __name__ == "__main__":
    main()
