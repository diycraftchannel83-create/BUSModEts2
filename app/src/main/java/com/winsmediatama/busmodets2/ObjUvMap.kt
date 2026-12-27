package com.winsmediatama.busmodets2

import android.content.Context

/** UV polygons parsed from OBJ face texture-coordinate indices. Values are normalized 0..1. */
internal data class ObjUvPolygon(val material: String, val points: List<Pair<Float, Float>>)

internal fun loadObjUvPolygons(context: Context): List<ObjUvPolygon> {
    val uvs = mutableListOf<Pair<Float, Float>>()
    val polygons = mutableListOf<ObjUvPolygon>()
    var material = "default"
    context.assets.open("jetbus_coach_blockout.obj").bufferedReader().useLines { lines ->
        lines.forEach { raw ->
            val line = raw.trim()
            when {
                line.startsWith("vt ") -> {
                    val parts = line.split(Regex("\\s+"))
                    if (parts.size >= 3) {
                        val u = parts[1].toFloatOrNull()
                        val v = parts[2].toFloatOrNull()
                        if (u != null && v != null) uvs += u to v
                    }
                }
                line.startsWith("usemtl ") -> material = line.removePrefix("usemtl ").trim()
                line.startsWith("f ") -> {
                    val indices = line.split(Regex("\\s+")).drop(1).mapNotNull { token ->
                        val parts = token.split("/")
                        if (parts.size < 2 || parts[1].isBlank()) null
                        else parts[1].toIntOrNull()?.let { if (it < 0) uvs.size + it else it - 1 }
                    }
                    if (indices.size >= 3 && indices.all { it in uvs.indices }) {
                        polygons += ObjUvPolygon(material, indices.map { uvs[it] })
                    }
                }
            }
        }
    }
    require(polygons.isNotEmpty()) { "Tidak ditemukan UV face pada OBJ." }
    return polygons
}
