package com.winsmediatama.busmodets2

import android.content.Context
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlin.math.cos
import kotlin.math.sin

private data class ObjPoint(val x: Float, val y: Float, val z: Float)
private data class ObjFace(val points: List<Int>, val material: String)
private data class ObjMesh(val vertices: List<ObjPoint>, val faces: List<ObjFace>)

private fun loadCoachObj(context: Context): ObjMesh {
    val vertices = mutableListOf<ObjPoint>()
    val faces = mutableListOf<ObjFace>()
    var material = "body_paint"
    context.assets.open("jetbus_coach_blockout.obj").bufferedReader().useLines { lines ->
        lines.forEach { raw ->
            val line = raw.trim()
            when {
                line.startsWith("v ") -> {
                    val p = line.split(Regex("\\s+"))
                    if (p.size >= 4) vertices += ObjPoint(p[1].toFloat(), p[2].toFloat(), p[3].toFloat())
                }
                line.startsWith("usemtl ") -> material = line.removePrefix("usemtl ").trim()
                line.startsWith("f ") -> {
                    val indices = line.split(Regex("\\s+")).drop(1).mapNotNull { token ->
                        token.substringBefore('/').toIntOrNull()?.let { if (it < 0) vertices.size + it else it - 1 }
                    }
                    if (indices.size >= 3 && indices.all { it in vertices.indices }) faces += ObjFace(indices, material)
                }
            }
        }
    }
    require(vertices.isNotEmpty() && faces.isNotEmpty()) { "Mesh OBJ kosong atau format tidak didukung." }
    return ObjMesh(vertices, faces)
}

@Composable
internal fun ObjBusPreview(
    bodyColor: Color,
    accentColor: Color,
    cadMode: Boolean,
    stripeEnabled: Boolean,
    rotation: Float,
    onRotate: (Float) -> Unit
) {
    val context = LocalContext.current
    val mesh = remember(context) { runCatching { loadCoachObj(context) }.getOrNull() }
    Canvas(
        Modifier.fillMaxWidth().height(220.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(if (cadMode) Color(0xFFF5F7FA) else Color(0xFF17212B))
            .pointerInput(Unit) {
                detectDragGestures { change, drag ->
                    change.consume()
                    onRotate(drag.x)
                }
            }
    ) {
        if (cadMode) {
            val step = 24.dp.toPx()
            var gx = 0f
            while (gx < size.width) {
                drawLine(Color(0xFFDCE3EA), androidx.compose.ui.geometry.Offset(gx, 0f), androidx.compose.ui.geometry.Offset(gx, size.height), 1f)
                gx += step
            }
            var gy = 0f
            while (gy < size.height) {
                drawLine(Color(0xFFDCE3EA), androidx.compose.ui.geometry.Offset(0f, gy), androidx.compose.ui.geometry.Offset(size.width, gy), 1f)
                gy += step
            }
        }
        if (mesh == null) return@Canvas
        val minX = mesh.vertices.minOf { it.x }; val maxX = mesh.vertices.maxOf { it.x }
        val minY = mesh.vertices.minOf { it.y }; val maxY = mesh.vertices.maxOf { it.y }
        val minZ = mesh.vertices.minOf { it.z }; val maxZ = mesh.vertices.maxOf { it.z }
        val cx = (minX + maxX) / 2f; val cy = (minY + maxY) / 2f; val cz = (minZ + maxZ) / 2f
        val yaw = Math.toRadians((rotation + 90f).toDouble()).toFloat()
        val pitch = -0.18f
        val projected = mesh.vertices.map { v ->
            val x = v.x - cx; val y = v.y - cy; val z = v.z - cz
            val rx = x * cos(yaw) - z * sin(yaw)
            val rz = x * sin(yaw) + z * cos(yaw)
            val py = y * cos(pitch) - rz * sin(pitch)
            val depth = y * sin(pitch) + rz * cos(pitch)
            Triple(rx, py, depth)
        }
        val span = maxOf(maxX - minX, maxZ - minZ, maxY - minY)
        val scale = minOf(size.width * 0.76f / span, size.height * 0.76f / (maxY - minY + maxZ - minZ) * 1.35f)
        val centerX = size.width * 0.5f
        val centerY = size.height * 0.57f
        val ordered = mesh.faces.map { face ->
            face to face.points.map { projected[it] }.averageOf { it.third }
        }.sortedBy { it.second }
        ordered.forEach { (face, _) ->
            val path = Path()
            face.points.forEachIndexed { index, vertexIndex ->
                val p = projected[vertexIndex]
                val perspective = 1f / (1f + p.third * 0.018f).coerceAtLeast(0.35f)
                val px = centerX + p.first * scale * perspective
                val py = centerY - p.second * scale * perspective
                if (index == 0) path.moveTo(px, py) else path.lineTo(px, py)
            }
            path.close()
            val fill = when (face.material) {
                "glass_dark" -> Color(0xFF102B3D)
                "rubber" -> Color(0xFF171B20)
                else -> bodyColor
            }
            drawPath(path, fill)
            drawPath(path, if (cadMode) Color(0xFF526777) else Color.Black.copy(alpha = 0.36f),
                style = Stroke(width = if (cadMode) 1.1f else 0.55f))
        }
        if (stripeEnabled) {
            val stripeY = centerY + size.height * 0.09f
            drawLine(accentColor, androidx.compose.ui.geometry.Offset(size.width * 0.20f, stripeY),
                androidx.compose.ui.geometry.Offset(size.width * 0.80f, stripeY - size.height * 0.025f),
                strokeWidth = 5f)
        }
    }
}

private inline fun <T> List<T>.averageOf(selector: (T) -> Float): Float =
    if (isEmpty()) 0f else sumOf { selector(it).toDouble() }.toFloat() / size
