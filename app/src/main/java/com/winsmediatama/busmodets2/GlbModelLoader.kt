package com.winsmediatama.busmodets2

import android.content.ContentResolver
import android.net.Uri
import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Minimal, read-only GLB 2.0 geometry intake.
 *
 * Supports embedded BIN data, triangle primitives, POSITION, TEXCOORD_0,
 * and unsigned index accessors. Sparse accessors, Draco/meshopt compression,
 * external buffers, skinning and morph targets are intentionally not decoded.
 */
data class GlbVertex(
    val x: Float,
    val y: Float,
    val z: Float,
    val u: Float?,
    val v: Float?
)

data class GlbTriangle(
    val a: Int,
    val b: Int,
    val c: Int,
    val materialIndex: Int
)

data class GlbMaterialInfo(
    val name: String,
    val baseColor: List<Float>
)

data class GlbPrimitiveInfo(
    val meshName: String,
    val materialName: String,
    val vertexCount: Int,
    val triangleCount: Int,
    val hasUv0: Boolean
)

data class GlbModel(
    val fileName: String,
    val vertices: List<GlbVertex>,
    val triangles: List<GlbTriangle>,
    val materials: List<GlbMaterialInfo>,
    val primitives: List<GlbPrimitiveInfo>,
    val warnings: List<String>
) {
    val vertexCount: Int get() = vertices.size
    val triangleCount: Int get() = triangles.size
}

object GlbModelLoader {
    private const val GLB_MAGIC = 0x46546C67L
    private const val JSON_CHUNK = 0x4E4F534AL
    private const val BIN_CHUNK = 0x004E4942L
    private const val MAX_FILE_BYTES = 256 * 1024 * 1024
    private const val MAX_VERTICES = 2_000_000

    fun load(contentResolver: ContentResolver, uri: Uri, displayName: String): GlbModel {
        val bytes = contentResolver.openInputStream(uri).use { input ->
            requireNotNull(input) { "File GLB tidak dapat dibuka." }
            input.readBytes()
        }
        require(bytes.size in 20..MAX_FILE_BYTES) { "Ukuran GLB tidak valid atau melebihi batas 256 MB." }
        val container = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        require(u32(container, 0) == GLB_MAGIC) { "Header bukan file GLB yang valid." }
        require(u32(container, 4) == 2L) { "Hanya GLB versi 2 yang didukung." }
        require(u32(container, 8) == bytes.size.toLong()) { "Panjang file pada header GLB tidak cocok." }

        var cursor = 12
        var json: JSONObject? = null
        var binary: ByteBuffer? = null
        while (cursor + 8 <= bytes.size) {
            val chunkLength = u32(container, cursor).toInt()
            val chunkType = u32(container, cursor + 4)
            cursor += 8
            require(chunkLength >= 0 && cursor.toLong() + chunkLength <= bytes.size.toLong()) {
                "Chunk GLB berada di luar batas file."
            }
            when (chunkType) {
                JSON_CHUNK -> {
                    require(json == null) { "GLB memiliki lebih dari satu JSON chunk." }
                    val jsonBytes = bytes.copyOfRange(cursor, cursor + chunkLength)
                    json = JSONObject(String(jsonBytes, Charsets.UTF_8).trimEnd('\u0000', ' '))
                }
                BIN_CHUNK -> {
                    require(binary == null) { "GLB memiliki lebih dari satu BIN chunk." }
                    val copy = ByteBuffer.wrap(bytes, cursor, chunkLength).slice().order(ByteOrder.LITTLE_ENDIAN)
                    binary = copy
                }
            }
            cursor += chunkLength
        }

        val root = requireNotNull(json) { "JSON chunk tidak ditemukan dalam GLB." }
        require(root.optJSONObject("asset")?.optString("version")?.startsWith("2.") == true) {
            "Aset harus menggunakan glTF 2.x."
        }
        val buffers = root.optJSONArray("buffers") ?: JSONArray()
        if (buffers.length() > 0) {
            val first = buffers.getJSONObject(0)
            require(!first.has("uri")) {
                "GLB ini memakai buffer eksternal. Gunakan ekspor GLB mandiri yang menyertakan geometri."
            }
            require(binary != null) { "BIN chunk tidak ditemukan." }
            require(binary!!.remaining() >= first.optInt("byteLength")) { "BIN chunk lebih pendek dari ukuran buffer yang dinyatakan." }
        }

        val views = root.optJSONArray("bufferViews") ?: JSONArray()
        val accessors = root.optJSONArray("accessors") ?: JSONArray()
        val meshes = root.optJSONArray("meshes") ?: JSONArray()
        val materialArray = root.optJSONArray("materials") ?: JSONArray()
        val materials = (0 until materialArray.length()).map { index ->
            val material = materialArray.getJSONObject(index)
            val pbr = material.optJSONObject("pbrMetallicRoughness")
            val color = pbr?.optJSONArray("baseColorFactor")?.floatList() ?: listOf(1f, 1f, 1f, 1f)
            GlbMaterialInfo(material.optString("name", "Material ${index + 1}"), color)
        }
        val warnings = mutableListOf<String>()
        val vertices = mutableListOf<GlbVertex>()
        val triangles = mutableListOf<GlbTriangle>()
        val primitiveInfos = mutableListOf<GlbPrimitiveInfo>()
        // Several primitives may share POSITION/UV accessors (as in Blender's
        // material-split exports). Decode and append those vertices only once.
        val vertexAccessorCache = mutableMapOf<Pair<Int, Int>, Pair<Int, Int>>()

        for (meshIndex in 0 until meshes.length()) {
            val mesh = meshes.getJSONObject(meshIndex)
            val meshName = mesh.optString("name", "Mesh ${meshIndex + 1}")
            val primitives = mesh.optJSONArray("primitives") ?: continue
            for (primitiveIndex in 0 until primitives.length()) {
                val primitive = primitives.getJSONObject(primitiveIndex)
                val mode = primitive.optInt("mode", 4)
                if (mode != 4) {
                    warnings += "$meshName primitive $primitiveIndex dilewati: hanya TRIANGLES (mode 4) yang didukung."
                    continue
                }
                if (primitive.has("targets")) {
                    warnings += "$meshName memiliki morph targets; bentuk dasar saja yang diimpor."
                }
                val attributes = primitive.optJSONObject("attributes") ?: continue
                val positionAccessor = attributes.optInt("POSITION", -1)
                require(positionAccessor in 0 until accessors.length()) { "Accessor POSITION tidak valid pada $meshName." }
                val uvAccessor = attributes.optInt("TEXCOORD_0", -1)
                val cacheKey = positionAccessor to uvAccessor
                val cachedVertices = vertexAccessorCache[cacheKey]
                val baseVertex: Int
                val count: Int
                val uvsPresent: Boolean
                if (cachedVertices != null) {
                    baseVertex = cachedVertices.first
                    count = cachedVertices.second
                    uvsPresent = uvAccessor >= 0
                } else {
                    val positions = readFloatAccessor(positionAccessor, 3, accessors, views, binary!!)
                    val uvs = if (uvAccessor >= 0) {
                        readFloatAccessor(uvAccessor, 2, accessors, views, binary)
                    } else null
                    if (uvs == null) warnings += "$meshName tidak memiliki TEXCOORD_0; livery UV tidak tersedia untuk primitive ini."
                    require(positions.size / 3 <= MAX_VERTICES - vertices.size) { "Model melebihi batas $MAX_VERTICES vertex." }
                    baseVertex = vertices.size
                    count = positions.size / 3
                    repeat(count) { i ->
                        vertices += GlbVertex(
                            positions[i * 3], positions[i * 3 + 1], positions[i * 3 + 2],
                            uvs?.getOrNull(i * 2), uvs?.getOrNull(i * 2 + 1)
                        )
                    }
                    vertexAccessorCache[cacheKey] = baseVertex to count
                    uvsPresent = uvs != null
                }
                val localIndices = if (primitive.has("indices")) {
                    readIndexAccessor(primitive.getInt("indices"), accessors, views, requireNotNull(binary) { "GLB binary chunk missing for index accessor." })
                } else IntArray(count) { it }
                require(localIndices.size % 3 == 0) { "Jumlah index primitive bukan kelipatan tiga." }
                require(localIndices.all { it in 0 until count }) { "Index vertex berada di luar rentang POSITION." }
                val materialIndex = primitive.optInt("material", -1)
                val safeMaterial = if (materialIndex in materials.indices) materialIndex else -1
                for (i in localIndices.indices step 3) {
                    triangles += GlbTriangle(
                        baseVertex + localIndices[i],
                        baseVertex + localIndices[i + 1],
                        baseVertex + localIndices[i + 2],
                        safeMaterial
                    )
                }
                primitiveInfos += GlbPrimitiveInfo(
                    meshName,
                    materials.getOrNull(safeMaterial)?.name ?: "Default",
                    count,
                    localIndices.size / 3,
                    uvsPresent
                )
            }
        }
        require(vertices.isNotEmpty() && triangles.isNotEmpty()) {
            "Tidak ditemukan mesh segitiga yang dapat dibaca. Periksa ekspor GLB dan ekstensi kompresinya."
        }
        return GlbModel(displayName, vertices, triangles, materials, primitiveInfos, warnings.distinct())
    }

    private fun readFloatAccessor(
        accessorIndex: Int,
        expectedComponents: Int,
        accessors: JSONArray,
        views: JSONArray,
        binary: ByteBuffer
    ): FloatArray {
        val accessor = accessors.getJSONObject(accessorIndex)
        require(accessor.optInt("componentType") == 5126) { "Accessor vertex harus memakai FLOAT (5126)." }
        require(accessor.optString("type") == if (expectedComponents == 3) "VEC3" else "VEC2") {
            "Tipe accessor vertex tidak sesuai."
        }
        require(!accessor.has("sparse")) { "Sparse accessor belum didukung." }
        val count = accessor.optInt("count")
        require(count > 0 && count <= MAX_VERTICES) { "Jumlah data accessor tidak valid." }
        val viewIndex = accessor.optInt("bufferView", -1)
        require(viewIndex in 0 until views.length()) { "bufferView accessor tidak valid." }
        val view = views.getJSONObject(viewIndex)
        require(view.optInt("buffer", 0) == 0) { "Hanya buffer GLB pertama yang didukung." }
        val stride = view.optInt("byteStride", expectedComponents * 4)
        require(stride >= expectedComponents * 4) { "byteStride accessor tidak valid." }
        val start = view.optInt("byteOffset", 0) + accessor.optInt("byteOffset", 0)
        val viewEnd = view.optInt("byteOffset", 0) + view.optInt("byteLength")
        require(start >= 0 && start.toLong() + (count - 1L) * stride + expectedComponents * 4 <= viewEnd) {
            "Accessor vertex melampaui batas bufferView."
        }
        val result = FloatArray(count * expectedComponents)
        for (i in 0 until count) {
            val offset = start + i * stride
            for (c in 0 until expectedComponents) {
                val value = binary.getFloat(offset + c * 4)
                require(value.isFinite()) { "Vertex mengandung nilai non-finite." }
                result[i * expectedComponents + c] = value
            }
        }
        return result
    }

    private fun readIndexAccessor(
        accessorIndex: Int,
        accessors: JSONArray,
        views: JSONArray,
        binary: ByteBuffer
    ): IntArray {
        require(accessorIndex in 0 until accessors.length()) { "Accessor index tidak valid." }
        val accessor = accessors.getJSONObject(accessorIndex)
        require(accessor.optString("type") == "SCALAR" && !accessor.has("sparse")) {
            "Accessor index harus SCALAR dan bukan sparse."
        }
        val componentType = accessor.optInt("componentType")
        val componentBytes = when (componentType) {
            5121 -> 1
            5123 -> 2
            5125 -> 4
            else -> throw IllegalArgumentException("Tipe index harus UNSIGNED_BYTE/SHORT/INT.")
        }
        val count = accessor.optInt("count")
        require(count > 0 && count <= MAX_VERTICES * 6) { "Jumlah index tidak valid." }
        val viewIndex = accessor.optInt("bufferView", -1)
        require(viewIndex in 0 until views.length()) { "bufferView index tidak valid." }
        val view = views.getJSONObject(viewIndex)
        require(view.optInt("buffer", 0) == 0) { "Hanya buffer GLB pertama yang didukung." }
        val stride = view.optInt("byteStride", componentBytes)
        val start = view.optInt("byteOffset", 0) + accessor.optInt("byteOffset", 0)
        val viewEnd = view.optInt("byteOffset", 0) + view.optInt("byteLength")
        require(stride >= componentBytes && start >= 0 &&
            start.toLong() + (count - 1L) * stride + componentBytes <= viewEnd) {
            "Accessor index melampaui batas bufferView."
        }
        return IntArray(count) { i ->
            val offset = start + i * stride
            when (componentType) {
                5121 -> binary.get(offset).toInt() and 0xff
                5123 -> binary.getShort(offset).toInt() and 0xffff
                else -> binary.getInt(offset).toLong().and(0xffffffffL).toInt()
            }
        }
    }

    private fun JSONArray.floatList(): List<Float> =
        (0 until length()).map { getDouble(it).toFloat() }

    private fun u32(buffer: ByteBuffer, offset: Int): Long =
        buffer.getInt(offset).toLong() and 0xffffffffL
}
