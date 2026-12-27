#!/usr/bin/env python3
"""Inspect an author-authorized GLB and write a BUSModEts2 intake manifest.

This is a read-only validator. It does not decrypt SCS archives, extract protected
assets, modify the source model, or redistribute any model data.
"""
from __future__ import annotations
import argparse
import json
import struct
from pathlib import Path


def read_glb(path: Path):
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError("File is too small to be a GLB.")
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("Expected a binary glTF 2.0 (.glb) file.")
    if total_length != len(data):
        raise ValueError("GLB header length does not match file size.")
    offset = 12
    document = None
    chunks = []
    while offset + 8 <= len(data):
        chunk_length, chunk_type = struct.unpack_from("<I4s", data, offset)
        offset += 8
        chunk = data[offset:offset + chunk_length]
        if len(chunk) != chunk_length:
            raise ValueError("Truncated GLB chunk.")
        offset += chunk_length
        chunks.append((chunk_type, chunk))
        if chunk_type == b"JSON":
            document = json.loads(chunk.decode("utf-8").rstrip(" \t\r\n\0"))
    if document is None:
        raise ValueError("GLB has no JSON chunk.")
    return document, chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Author-authorized GLB file")
    parser.add_argument("--profile-id", required=True)
    parser.add_argument("--creator", action="append", required=True,
                        help="Creator attribution; repeat for multiple creators")
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--permission-note", required=True,
                        help="Reference or concise scope of the granted permission")
    parser.add_argument("--output", type=Path, default=Path("jetbus5_intake_manifest.json"))
    args = parser.parse_args()

    doc, chunks = read_glb(args.model)
    meshes = []
    uv_missing = []
    material_ids = set()
    for mesh_index, mesh in enumerate(doc.get("meshes", [])):
        primitives = []
        for primitive_index, primitive in enumerate(mesh.get("primitives", [])):
            attrs = primitive.get("attributes", {})
            uv_sets = sorted(
                int(key.split("_", 1)[1]) for key in attrs
                if key.startswith("TEXCOORD_") and key.split("_", 1)[1].isdigit()
            )
            material_index = primitive.get("material")
            if material_index is not None:
                material_ids.add(material_index)
            if not uv_sets:
                uv_missing.append({"mesh": mesh_index, "primitive": primitive_index})
            primitives.append({
                "primitive": primitive_index,
                "vertexAccessor": attrs.get("POSITION"),
                "normalAccessor": attrs.get("NORMAL"),
                "uvSets": uv_sets,
                "indexAccessor": primitive.get("indices"),
                "materialIndex": material_index,
                "mode": primitive.get("mode", 4)
            })
        meshes.append({"index": mesh_index, "name": mesh.get("name", f"mesh_{mesh_index}"),
                       "primitives": primitives})

    materials = []
    for index, material in enumerate(doc.get("materials", [])):
        pbr = material.get("pbrMetallicRoughness", {})
        materials.append({
            "index": index,
            "name": material.get("name", f"material_{index}"),
            "baseColorTexture": pbr.get("baseColorTexture"),
            "metallicRoughnessTexture": pbr.get("metallicRoughnessTexture"),
            "normalTexture": material.get("normalTexture"),
            "occlusionTexture": material.get("occlusionTexture"),
            "emissiveTexture": material.get("emissiveTexture"),
            "alphaMode": material.get("alphaMode", "OPAQUE"),
            "doubleSided": material.get("doubleSided", False)
        })

    images = []
    for index, image in enumerate(doc.get("images", [])):
        images.append({
            "index": index,
            "name": image.get("name", f"image_{index}"),
            "uri": image.get("uri"),
            "mimeType": image.get("mimeType"),
            "bufferView": image.get("bufferView")
        })

    report = {
        "schemaVersion": 1,
        "profileId": args.profile_id,
        "sourceModel": args.model.name,
        "sourceSha256": __import__("hashlib").sha256(args.model.read_bytes()).hexdigest(),
        "sourceUrl": args.source_url,
        "creatorAttribution": args.creator,
        "permissionNote": args.permission_note,
        "inspection": {
            "glbVersion": 2,
            "meshCount": len(meshes),
            "materialCount": len(materials),
            "imageCount": len(images),
            "bufferCount": len(doc.get("buffers", [])),
            "hasScene": bool(doc.get("scenes")),
            "hasUvCoordinates": not bool(uv_missing),
            "primitivesWithoutUv": uv_missing,
            "usedMaterialIndices": sorted(material_ids)
        },
        "meshes": meshes,
        "materials": materials,
        "images": images,
        "integrationStatus": "intake-inspected-not-yet-game-validated"
    }
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Manifest: {args.output}")
    print(f"Meshes: {len(meshes)} | Materials: {len(materials)} | Images: {len(images)}")
    print("UV coordinates: " + ("present on every primitive" if not uv_missing else f"missing on {len(uv_missing)} primitive(s)"))


if __name__ == "__main__":
    main()
