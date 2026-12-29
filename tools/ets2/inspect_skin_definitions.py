#!/usr/bin/env python3
"""Inspect readable ETS2 SII/SUI skin and paint-job definition blocks."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024
MAX_FILES = 200_000
MAX_BLOCKS = 5_000
MARKERS = {
    "paint_job": re.compile(r"\b(?:accessory_paint_job_data|paint_job|vehicle_paint_job)\b", re.I),
    "skin_or_livery": re.compile(r"\b(?:skin|livery)\b", re.I),
    "vehicle_accessory": re.compile(r"\b(?:accessory_data|accessory_hookup_data)\b", re.I),
}


def _find_open_brace(text: str, start: int) -> int:
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = start
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == "{":
            return i
        elif ch == "}" or ch == ";":
            return -1
        i += 1
    return -1


def _balanced_block(text: str, open_at: int) -> int:
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = open_at
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


def inspect_definition_text(text: str, source: str = "<memory>") -> list[dict]:
    results = []
    seen = set()
    for marker_name, pattern in MARKERS.items():
        for match in pattern.finditer(text):
            line_start = text.rfind("\n", 0, match.start()) + 1
            # Include the declaration prefix on this line; block opening may follow it.
            open_at = _find_open_brace(text, match.end())
            if open_at < 0:
                continue
            end = _balanced_block(text, open_at)
            if end < 0:
                continue
            start = line_start
            # Include adjacent declaration prefix, but not unrelated preceding statements.
            prefix = text[start:open_at]
            if len(prefix) > 500:
                start = match.start()
            key = (start, end)
            if key in seen:
                continue
            seen.add(key)
            line = text.count("\n", 0, start) + 1
            results.append({
                "source": source,
                "line_start": line,
                "line_end": text.count("\n", 0, end) + 1,
                "marker_types": [name for name, p in MARKERS.items() if p.search(text[start:end])],
                "definition": text[start:end].strip(),
            })
            if len(results) >= MAX_BLOCKS:
                return results
    results.sort(key=lambda item: item["line_start"])
    return results


def inspect_directory(root: str) -> dict:
    base = Path(root).resolve()
    if not base.is_dir():
        raise ValueError("Folder template tidak ditemukan.")
    candidates = []
    scanned = 0
    file_count = 0
    for path in base.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".sii", ".sui"}:
            continue
        file_count += 1
        if file_count > MAX_FILES:
            break
        size = path.stat().st_size
        if size > MAX_FILE_BYTES or scanned + size > MAX_TOTAL_BYTES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        scanned += size
        for block in inspect_definition_text(text, path.relative_to(base).as_posix()):
            candidates.append(block)
            if len(candidates) >= MAX_BLOCKS:
                break
        if len(candidates) >= MAX_BLOCKS:
            break
    return {
        "template_root": str(base),
        "definition_files_seen": file_count,
        "bytes_scanned": scanned,
        "candidate_block_count": len(candidates),
        "candidates": candidates,
        "warnings": [
            "Candidate extraction is heuristic and does not validate SII syntax or ETS2 version compatibility.",
            "Review resource references and the full vehicle accessory context before reuse.",
            "No source files are modified; no skin definition is generated automatically."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect ETS2 paint-job/skin definition blocks")
    parser.add_argument("template_folder")
    parser.add_argument("--json", dest="json_path")
    args = parser.parse_args()
    try:
        report = inspect_directory(args.template_folder)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_path:
        Path(args.json_path).write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
