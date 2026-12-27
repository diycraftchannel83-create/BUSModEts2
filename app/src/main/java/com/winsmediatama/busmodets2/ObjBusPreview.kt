package com.winsmediatama.busmodets2

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Path as AndroidPath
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
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlin.math.cos
import kotlin.math.sin

private data class ObjPoint(val x: Float, val y: Float, val z: Float)
private data class ObjFace(val points: List<Int>, val uvPoints: List<Int>, val material: String)
private data class ObjMesh(
    val vertices: List<ObjPoint>,
    val uvs: List<Pair<Float, Float>>,
    val faces: List<ObjFace>
)

private fun loadCoachObj(context: Context): ObjMesh {
    val vertices = mutableListOf<ObjPoint>()
    val uvs = mutableListOf<Pair<Float, Float>>()
    val faces = mutableListOf<ObjFace>()
    var material = "body_paint"
    context.assets.open("jetbus_coach_blockout.obj").bufferedReader().useLines { lines ->
        lines.forEach { raw ->
            val line = raw.trim()
            when {
                line.startsWith("v ") -> {
                    val p = line.split(Regex("\\s+"))
                    if (p.size >= 4) {
                        val x = p[1].toFloatOrNull()
                        val y = p[2].toFloatOrNull()
                        val z = p[3].toFloatOrNull()
                        if (x != null && y != null && z != null) vertices += ObjPoint(x, y, z)
                    }
                }
                line.startsWith("vt ") -> {
                    val p = line.split(Regex("\\s+"))
                    if (p.size >= 3) {
                        val u = p[1].toFloatOrNull()
                        val v = p[2].toFloatOrNull()
                        if (u != null && v != null) uvs += u to v
                    }
                }
                line.startsWith("usemtl ") -> material = line.removePrefix("usemtl ").trim()
                line.startsWith("f ") -> {
                    val vertexIndices = mutableListOf<Int>()
                    val uvIndices = mutableListOf<Int>()
                    line.split(Regex("\\s+")).drop(1).forEach { token ->
                        val parts = token.split("/")
                        val rawVertex = parts.getOrNull(0)?.toIntOrNull()
                        val vertexIndex = rawVertex?.let { if (it < 0) vertices.size + it else it - 1 } ?: -1
                        val rawUv = parts.getOrNull(1)?.toIntOrNull()
                        val uvIndex = rawUv?.let { if (it < 0) uvs.size + it else it - 1 } ?: -1
                        vertexIndices += vertexIndex
                        uvIndices += uvIndex
                    }
                    if (vertexIndices.size >= 3 && vertexIndices.all { it in vertices.indices }) {
                        faces += ObjFace(vertexIndices, uvIndices, material)
                    }
                }
            }
        }
    }
    require(vertices.isNotEmpty() && faces.isNotEmpty()) { "Mesh OBJ kosong atau format tidak didukung." }
    return ObjMesh(vertices, uvs, faces)
}

@Composable
internal fun ObjBusPreview(
    bodyColor: Color,
    accentColor: Color,
    cadMode: Boolean,
    stripeEnabled: Boolean,
    rotation: Float,
    textureBitmap: Bitmap?,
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
            val screenPoints = face.points.map { vertexIndex ->
                val p = projected[vertexIndex]
                val perspective = 1f / (1f + p.third * 0.018f).coerceAtLeast(0.35f)
                androidx.compose.ui.geometry.Offset(
                    centerX + p.first * scale * perspective,
                    centerY - p.second * scale * perspective
                )
            }
            val outline = Path().apply {
                screenPoints.forEachIndexed { index, point ->
                    if (index == 0) moveTo(point.x, point.y) else lineTo(point.x, point.y)
                }
                close()
            }
            val fill = when (face.material) {
                "glass_dark" -> Color(0xFF102B3D)
                "rubber" -> Color(0xFF171B20)
                else -> bodyColor
            }
            val canTexture = textureBitmap != null &&
                face.material == "body_paint" &&
                face.uvPoints.size == face.points.size &&
                face.uvPoints.all { it in mesh.uvs.indices }
            if (canTexture) {
                drawPath(outline, fill)
                drawIntoCanvas { composeCanvas ->
                    val nativeCanvas = composeCanvas.nativeCanvas
                    val bitmap = textureBitmap!!
                    val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
                        isDither = true
                    }
                    for (i in 1 until screenPoints.lastIndex) {
                        val vertexSlots = intArrayOf(0, i, i + 1)
                        val src = FloatArray(6)
                        val dst = FloatArray(6)
                        val triangle = AndroidPath()
                        vertexSlots.forEachIndexed { slot, faceIndex ->
                            val uv = mesh.uvs[face.uvPoints[faceIndex]]
                            src[slot * 2] = uv.first * bitmap.width
                            src[slot * 2 + 1] = (1f - uv.second) * bitmap.height
                            val point = screenPoints[faceIndex]
                            dst[slot * 2] = point.x
                            dst[slot * 2 + 1] = point.y
                            if (slot == 0) triangle.moveTo(point.x, point.y) else triangle.lineTo(point.x, point.y)
                        }
                        triangle.close()
                        val matrix = Matrix()
                        if (matrix.setPolyToPoly(src, 0, dst, 0, 3)) {
                            nativeCanvas.save()
                            nativeCanvas.clipPath(triangle)
                            nativeCanvas.drawBitmap(bitmap, matrix, paint)
                            nativeCanvas.restore()
                        }
                    }
                }
            } else {
                drawPath(outline, fill)
            }
            drawPath(
                outline,
                if (cadMode) Color(0xFF526777) else Color.Black.copy(alpha = 0.36f),
                style = Stroke(width = if (cadMode) 1.1f else 0.55f)
            )
        }
        if (stripeEnabled && textureBitmap == null) {
            val stripeY = centerY + size.height * 0.09f
            drawLine(accentColor, androidx.compose.ui.geometry.Offset(size.width * 0.20f, stripeY),
                androidx.compose.ui.geometry.Offset(size.width * 0.80f, stripeY - size.height * 0.025f),
                strokeWidth = 5f)
        }
    }
}

private inline fun <T> List<T>.averageOf(selector: (T) -> Float): Float =
    if (isEmpty()) 0f else sumOf { selector(it).toDouble() }.toFloat() / size


/** Lightweight projected preview for imported GLB geometry; not a full PBR renderer. */
@Composable
internal fun GlbBusPreview(
    model: GlbModel,
    bodyColor: Color,
    cadMode: Boolean,
    rotation: Float,
    textureBitmap: Bitmap?,
    onRotate: (Float) -> Unit
) {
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

        // glTF uses a right-handed coordinate system with +Y up by convention,
        // but this project's coach template is authored with +Z up. Keep the
        // imported source axes intact and project Z as vertical here.
        val minX = model.vertices.minOf { it.x }; val maxX = model.vertices.maxOf { it.x }
        val minY = model.vertices.minOf { it.y }; val maxY = model.vertices.maxOf { it.y }
        val minZ = model.vertices.minOf { it.z }; val maxZ = model.vertices.maxOf { it.z }
        val cx = (minX + maxX) / 2f
        val cy = (minY + maxY) / 2f
        val cz = (minZ + maxZ) / 2f
        val yaw = Math.toRadians(rotation.toDouble()).toFloat()
        val projected = model.vertices.map { vertex ->
            val x = vertex.x - cx
            val y = vertex.y - cy
            val z = vertex.z - cz
            val screenX = x * cos(yaw) - y * sin(yaw)
            val depth = x * sin(yaw) + y * cos(yaw)
            Triple(screenX, z, depth)
        }
        val horizontalSpan = maxOf(maxX - minX, maxY - minY).coerceAtLeast(0.001f)
        val verticalSpan = (maxZ - minZ).coerceAtLeast(0.001f)
        val scale = minOf(size.width * 0.82f / horizontalSpan, size.height * 0.76f / verticalSpan)
        val centerX = size.width * 0.5f
        val centerY = size.height * 0.58f

        model.triangles.sortedBy { tri ->
            (projected[tri.a].third + projected[tri.b].third + projected[tri.c].third) / 3f
        }.forEach { tri ->
            val points = listOf(tri.a, tri.b, tri.c).map { index ->
                val point = projected[index]
                androidx.compose.ui.geometry.Offset(centerX + point.first * scale, centerY - point.second * scale)
            }
            val outline = Path().apply {
                moveTo(points[0].x, points[0].y)
                lineTo(points[1].x, points[1].y)
                lineTo(points[2].x, points[2].y)
                close()
            }
            val material = model.materials.getOrNull(tri.materialIndex)
            val factor = material?.baseColor
            val materialColor = when {
                cadMode -> Color(0xFFE5EDF3)
                tri.materialIndex == 0 -> bodyColor
                factor != null && factor.size >= 3 -> Color(
                    red = factor[0].coerceIn(0f, 1f),
                    green = factor[1].coerceIn(0f, 1f),
                    blue = factor[2].coerceIn(0f, 1f),
                    alpha = (factor.getOrNull(3) ?: 1f).coerceIn(0f, 1f)
                )
                else -> bodyColor
            }
            val uvReady = textureBitmap != null &&
                listOf(tri.a, tri.b, tri.c).all { model.vertices[it].u != null && model.vertices[it].v != null }
            if (uvReady) {
                drawPath(outline, materialColor)
                drawIntoCanvas { composeCanvas ->
                    val bitmap = textureBitmap!!
                    val selected = listOf(tri.a, tri.b, tri.c).map { model.vertices[it] }
                    val src = FloatArray(6)
                    val dst = FloatArray(6)
                    selected.forEachIndexed { index, vertex ->
                        src[index * 2] = vertex.u!!.coerceIn(0f, 1f) * bitmap.width
                        src[index * 2 + 1] = (1f - vertex.v!!.coerceIn(0f, 1f)) * bitmap.height
                        dst[index * 2] = points[index].x
                        dst[index * 2 + 1] = points[index].y
                    }
                    val matrix = Matrix()
                    if (matrix.setPolyToPoly(src, 0, dst, 0, 3)) {
                        val clip = AndroidPath().apply {
                            moveTo(points[0].x, points[0].y)
                            lineTo(points[1].x, points[1].y)
                            lineTo(points[2].x, points[2].y)
                            close()
                        }
                        composeCanvas.nativeCanvas.save()
                        composeCanvas.nativeCanvas.clipPath(clip)
                        composeCanvas.nativeCanvas.drawBitmap(
                            bitmap, matrix,
                            Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
                        )
                        composeCanvas.nativeCanvas.restore()
                    }
                }
            } else {
                drawPath(outline, materialColor)
            }
            drawPath(outline, if (cadMode) Color(0xFF526777) else Color.Black.copy(alpha = 0.30f), style = Stroke(0.55f))
        }
    }
}
