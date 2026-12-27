package com.winsmediatama.busmodets2

import android.content.Context

/** Exports actual OBJ texture coordinates as an SVG UV wireframe guide. */
internal fun buildUvGuideSvg(context: Context, canvasSize: Int = 1024): String {
    val uvs = mutableListOf<Pair<Float, Float>>()
    val polygons = mutableListOf<Pair<String, List<Int>>>()
    var material = "default"
    context.assets.open("jetbus_coach_blockout.obj").bufferedReader().useLines { lines ->
        lines.forEach { raw ->
            val line = raw.trim()
            when {
                line.startsWith("vt ") -> {
                    val values = line.split(Regex("\\s+"))
                    if (values.size >= 3) {
                        val u = values[1].toFloatOrNull()
                        val v = values[2].toFloatOrNull()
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
                    if (indices.size >= 3 && indices.all { it in uvs.indices }) polygons += material to indices
                }
            }
        }
    }
    require(polygons.isNotEmpty()) { "OBJ belum memiliki koordinat UV (vt) yang valid." }
    val colors = mapOf("body_paint" to "#2563eb", "glass_dark" to "#0891b2", "rubber" to "#475569")
    val grid = buildString {
        for (i in 0..10) {
            val p = canvasSize * i / 10
            append("<path d=\"M $p 0 V $canvasSize M 0 $p H $canvasSize\" stroke=\"#cbd5e1\" stroke-width=\"0.7\"/>")
        }
    }
    val faces = buildString {
        polygons.forEach { (mat, indices) ->
            val points = indices.joinToString(" ") { index ->
                val (u, v) = uvs[index]
                val x = (u.coerceIn(0f, 1f) * canvasSize).toInt()
                val y = ((1f - v.coerceIn(0f, 1f)) * canvasSize).toInt()
                "$x,$y"
            }
            val color = colors[mat] ?: "#64748b"
            append("<polygon points=\"$points\" fill=\"$color\" fill-opacity=\"0.10\" stroke=\"$color\" stroke-width=\"1.2\"/>")
        }
    }
    return buildString {
        append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>")
        append("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"$canvasSize\" height=\"$canvasSize\" viewBox=\"0 0 $canvasSize $canvasSize\">")
        append("<rect width=\"100%\" height=\"100%\" fill=\"#ffffff\"/>")
        append(grid)
        append(faces)
        append("<text x=\"16\" y=\"28\" font-family=\"Arial\" font-size=\"18\" fill=\"#0f172a\">BUSModEts2 UV guide • generic blockout</text>")
        append("<text x=\"16\" y=\"${canvasSize - 16}\" font-family=\"Arial\" font-size=\"12\" fill=\"#475569\">${polygons.size} UV faces</text>")
        append("</svg>")
    }
}
