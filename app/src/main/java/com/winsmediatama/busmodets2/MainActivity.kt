package com.winsmediatama.busmodets2

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.RectF
import android.graphics.Canvas as AndroidCanvas
import android.graphics.Paint
import android.graphics.Rect
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.RandomAccessFile
import java.util.zip.ZipFile
import kotlin.math.abs
import kotlin.math.cos

data class ArchiveReport(
    val fileName: String,
    val entries: List<String>,
    val totalFiles: Int,
    val modelFiles: Int,
    val busModelFiles: Int,
    val materialFiles: Int,
    val textureFiles: Int,
    val definitionFiles: Int,
    val encryptedFiles: Int,
    val isZipReadable: Boolean,
    val note: String
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { BusModHome(this) } }
    }
}

@Composable
private fun BusModHome(context: Context) {
    var report by remember { mutableStateOf<ArchiveReport?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var scanning by remember { mutableStateOf(false) }
    var editorMode by remember { mutableStateOf(true) }
    var importedGlb by remember { mutableStateOf<GlbModel?>(null) }
    var importingGlb by remember { mutableStateOf(false) }
    var glbError by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    val glbPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument()
    ) { uri: Uri? ->
        if (uri != null) {
            scope.launch {
                importingGlb = true
                glbError = null
                try {
                    importedGlb = withContext(Dispatchers.IO) {
                        GlbModelLoader.load(
                            context.contentResolver,
                            uri,
                            uri.lastPathSegment?.substringAfterLast('/') ?: "Imported model.glb"
                        )
                    }
                } catch (e: Exception) {
                    glbError = e.message ?: "Model GLB tidak dapat diimpor."
                } finally {
                    importingGlb = false
                }
            }
        }
    }

    val picker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument()
    ) { uri: Uri? ->
        if (uri != null) {
            scope.launch {
                scanning = true
                error = null
                report = null
                try {
                    report = withContext(Dispatchers.IO) { inspectScs(context, uri) }
                } catch (e: Exception) {
                    error = e.message ?: "Tidak dapat membaca arsip."
                } finally {
                    scanning = false
                }
            }
        }
    }

    if (editorMode) {
        LiveryStudio(
            onOpenInspector = { editorMode = false },
            onImportGlb = { glbPicker.launch(arrayOf("model/gltf-binary", "application/octet-stream", "*/*")) },
            importedGlb = importedGlb,
            importingGlb = importingGlb,
            glbError = glbError
        )
    } else {
        Scaffold { padding ->
            LazyColumn(
                modifier = Modifier.fillMaxSize().padding(padding).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                item {
                    Text("BUSModEts2", style = MaterialTheme.typography.headlineMedium)
                    Text("SCS Mod Inspector", style = MaterialTheme.typography.titleMedium)
                    OutlinedButton(onClick = { editorMode = true }, modifier = Modifier.fillMaxWidth()) {
                        Text("Kembali ke Livery Studio")
                    }
                    Text("Impor dan audit arsip mod bus ETS2 tanpa membuka atau melewati proteksi mod.")
                }
                item {
                    Button(
                        onClick = { picker.launch(arrayOf("*/*")) },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = !scanning
                    ) { Text(if (scanning) "Memeriksa arsip..." else "Pilih file mod .scs") }
                }
                item {
                    Text("Target kompatibilitas", style = MaterialTheme.typography.titleMedium)
                    Text("Jetbus 2/3/5 • Legacy SR2 • Double Decker • Avante • Discovery • Scorpion X • Skyliner • Profil kustom")
                }
                error?.let { message ->
                    item { Text("Gagal: $message", color = MaterialTheme.colorScheme.error) }
                }
                report?.let { result ->
                    item {
                        ElevatedCard(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text(result.fileName, style = MaterialTheme.typography.titleMedium)
                                Text(if (result.isZipReadable) "Indeks arsip berhasil dibaca" else "Arsip tidak dikenali")
                                Text("Total file: ${result.totalFiles}")
                                Text("Model keseluruhan: ${result.modelFiles} • Aset di vehicle/bus: ${result.busModelFiles}")
                                Text("Material: ${result.materialFiles} • Tekstur: ${result.textureFiles}")
                                Text("Definisi SII/SUI: ${result.definitionFiles}")
                                Text("Entri terenkripsi: ${result.encryptedFiles}")
                                Text(result.note, style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                    item { Text("Daftar aset (maksimal 250)", style = MaterialTheme.typography.titleMedium) }
                    items(result.entries) { entry -> Text(entry, style = MaterialTheme.typography.bodySmall) }
                }
                item {
                    Text("Catatan", style = MaterialTheme.typography.titleSmall)
                    Text("Arsip terenkripsi hanya dapat diindeks. Untuk preview akurat, impor GLB hasil ekspor resmi pembuat mod atau model yang memang Anda berhak gunakan.")
                }
            }
        }
    }
}

@Composable
private fun LiveryStudio(
    onOpenInspector: () -> Unit,
    onImportGlb: () -> Unit,
    importedGlb: GlbModel?,
    importingGlb: Boolean,
    glbError: String?
) {
    val palette = listOf(
        Color(0xFF0D47A1), Color(0xFFE53935), Color(0xFFFFC107),
        Color(0xFF00897B), Color(0xFFEEEEEE), Color(0xFF212121),
        Color(0xFF7B1FA2), Color(0xFFFF6D00)
    )
    var bodyColor by remember { mutableStateOf(palette[0]) }
    var accentColor by remember { mutableStateOf(palette[2]) }
    var viewMode by remember { mutableStateOf("Realistis") }
    var yaw by remember { mutableFloatStateOf(-12f) }
    var liveryName by remember { mutableStateOf("WINS EXPRESS") }
    var stripeEnabled by remember { mutableStateOf(true) }
    var textureEditor by remember { mutableStateOf(false) }
    var textureBitmap by remember { mutableStateOf<Bitmap?>(null) }

    if (textureEditor) {
        TextureEditor(
            onBack = { textureEditor = false },
            onTextureSaved = { textureBitmap = it }
        )
        return
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = 16.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("BUSModEts2", style = MaterialTheme.typography.headlineSmall)
                    Text(if (importedGlb != null) "GLB Model Studio • model impor" else "OBJ Livery Studio • model cadangan", style = MaterialTheme.typography.bodySmall)
                }
                Column(horizontalAlignment = Alignment.End) {
                    TextButton(onClick = onImportGlb, enabled = !importingGlb) {
                        Text(if (importingGlb) "Memuat GLB..." else "Impor GLB")
                    }
                    TextButton(onClick = { textureEditor = true }) { Text("Texture Editor") }
                    TextButton(onClick = onOpenInspector) { Text("SCS Inspector") }
                }
            }
            SingleChoiceSegmentedButtonRow(modifier = Modifier.fillMaxWidth()) {
                listOf("Realistis", "CAD").forEachIndexed { index, mode ->
                    SegmentedButton(
                        selected = viewMode == mode,
                        onClick = { viewMode = mode },
                        shape = SegmentedButtonDefaults.itemShape(index, 2)
                    ) { Text(mode) }
                }
            }
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Pratinjau bus", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.weight(1f))
                        Text("Geser untuk putar", style = MaterialTheme.typography.labelSmall)
                    }
                    if (importedGlb != null) {
                        GlbBusPreview(
                            model = importedGlb,
                            bodyColor = bodyColor,
                            cadMode = viewMode == "CAD",
                            rotation = yaw,
                            textureBitmap = textureBitmap,
                            onRotate = { yaw = (yaw + it * 0.65f).coerceIn(-150f, 150f) }
                        )
                    } else {
                        ObjBusPreview(
                            bodyColor = bodyColor,
                            accentColor = accentColor,
                            cadMode = viewMode == "CAD",
                            stripeEnabled = stripeEnabled,
                            rotation = yaw,
                            textureBitmap = textureBitmap,
                            onRotate = { yaw = (yaw + it * 0.65f).coerceIn(-150f, 150f) }
                        )
                    }
                    importedGlb?.let { model ->
                        Text(
                            "${model.fileName} • ${model.vertexCount} vertex • ${model.triangleCount} segitiga • ${model.primitives.count { it.hasUv0 }} primitive ber-UV",
                            style = MaterialTheme.typography.labelSmall
                        )
                        model.warnings.take(3).forEach { warning ->
                            Text(warning, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.error)
                        }
                    }
                    glbError?.let { message ->
                        Text("Impor GLB gagal: $message", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                    }
                    Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                        Text("Sudut: ${yaw.toInt()}°", style = MaterialTheme.typography.labelSmall)
                        Text(if (viewMode == "CAD") "Mode teknis • garis panel" else "Mode material • bayangan", style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
            Text("Warna bodi", style = MaterialTheme.typography.titleSmall)
            ColorPalette(palette, bodyColor) { bodyColor = it }
            Text("Warna aksen", style = MaterialTheme.typography.titleSmall)
            ColorPalette(palette, accentColor) { accentColor = it }
            OutlinedTextField(
                value = liveryName,
                onValueChange = { liveryName = it.take(24) },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Tulisan livery") },
                singleLine = true
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                Checkbox(checked = stripeEnabled, onCheckedChange = { stripeEnabled = it })
                Text("Tampilkan striping samping")
                Spacer(Modifier.weight(1f))
                TextButton(onClick = { yaw = 0f; bodyColor = palette[0]; accentColor = palette[2] }) {
                    Text("Reset")
                }
            }
            Text(
                if (importedGlb != null) {
                    "Model GLB telah dimuat. Preview ini memakai proyeksi mesh dan dukungan UV dasar; material PBR, rig, animasi, kompresi mesh, dan ekspor skin SCS belum didukung."
                } else {
                    "Preview memakai mesh OBJ blockout original dari app/src/main/assets. Impor GLB tersedia untuk model yang Anda berhak gunakan; model ini bukan model resmi Jetbus 5."
                },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}

private data class TextureStroke(
    val points: List<Offset>,
    val color: Color,
    val widthFraction: Float
)

@Composable
private fun TextureEditor(onBack: () -> Unit, onTextureSaved: (Bitmap) -> Unit) {
    val palette = listOf(
        Color(0xFF0D47A1), Color(0xFFE53935), Color(0xFFFFC107),
        Color(0xFF00897B), Color(0xFFEEEEEE), Color(0xFF212121),
        Color(0xFF7B1FA2), Color(0xFFFF6D00)
    )
    val strokes = remember { mutableStateListOf<TextureStroke>() }
    var activeStroke by remember { mutableStateOf<TextureStroke?>(null) }
    var selectedColor by remember { mutableStateOf(palette.first()) }
    var brushSize by remember { mutableFloatStateOf(10f) }
    var showUvWireframe by remember { mutableStateOf(true) }
    var overlayText by remember { mutableStateOf("WINS EXPRESS") }
    var logoBitmap by remember { mutableStateOf<Bitmap?>(null) }
    var moveTarget by remember { mutableStateOf("BRUSH") }
    var textX by remember { mutableFloatStateOf(0.50f) }
    var textY by remember { mutableFloatStateOf(0.84f) }
    var textScale by remember { mutableFloatStateOf(0.055f) }
    var logoX by remember { mutableFloatStateOf(0.68f) }
    var logoY by remember { mutableFloatStateOf(0.43f) }
    var logoScale by remember { mutableFloatStateOf(0.21f) }
    val context = androidx.compose.ui.platform.LocalContext.current
    val uvPolygons = remember(context) {
        runCatching { loadObjUvPolygons(context) }.getOrDefault(emptyList())
    }
    var message by remember { mutableStateOf("Kanvas tekstur 2048 × 2048 • UV model ditampilkan sebagai panduan") }
    val scope = rememberCoroutineScope()

    val pickLogo = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri != null) {
            runCatching {
                context.contentResolver.openInputStream(uri).use { input ->
                    requireNotNull(input) { "File logo tidak dapat dibuka." }.use { stream ->
                        BitmapFactory.decodeStream(stream)
                    }
                }
            }.onSuccess { decoded ->
                if (decoded != null) {
                    logoBitmap = decoded
                    message = "Logo berhasil dimuat ke livery."
                } else message = "Format gambar logo tidak dikenali."
            }.onFailure { message = "Gagal membuka logo: ${it.message}" }
        }
    }

    val savePng = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.CreateDocument("image/png")
    ) { uri ->
        if (uri != null) {
            val allStrokes = strokes.toList() + listOfNotNull(activeStroke)
            val textToRender = overlayText.trim()
            val logoToRender = logoBitmap
            scope.launch {
                try {
                    val renderedBitmap = withContext(Dispatchers.IO) {
                        val bitmap = Bitmap.createBitmap(2048, 2048, Bitmap.Config.ARGB_8888)
                        val canvas = AndroidCanvas(bitmap)
                        canvas.drawColor(android.graphics.Color.TRANSPARENT, android.graphics.PorterDuff.Mode.CLEAR)
                        allStrokes.forEach { stroke ->
                            if (stroke.points.isNotEmpty()) {
                                val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                                    color = stroke.color.toArgb()
                                    style = Paint.Style.STROKE
                                    strokeCap = Paint.Cap.ROUND
                                    strokeJoin = Paint.Join.ROUND
                                    strokeWidth = (stroke.widthFraction * 2048f).coerceAtLeast(1f)
                                }
                                val path = android.graphics.Path()
                                val first = stroke.points.first()
                                path.moveTo(first.x * 2048f, first.y * 2048f)
                                stroke.points.drop(1).forEach { point ->
                                    path.lineTo(point.x * 2048f, point.y * 2048f)
                                }
                                if (stroke.points.size == 1) {
                                    canvas.drawCircle(first.x * 2048f, first.y * 2048f, paint.strokeWidth / 2f, Paint(paint).apply { style = Paint.Style.FILL })
                                } else {
                                    canvas.drawPath(path, paint)
                                }
                            }
                        }
                        if (textToRender.isNotBlank()) {
                            val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                                color = selectedColor.toArgb()
                                textSize = 2048f * textScale
                                textAlign = Paint.Align.CENTER
                                typeface = android.graphics.Typeface.create("sans-serif-condensed", android.graphics.Typeface.BOLD)
                                setShadowLayer(5f, 2f, 2f, android.graphics.Color.BLACK)
                            }
                            canvas.drawText(textToRender, 2048f * textX, 2048f * textY, textPaint)
                        }
                        logoToRender?.let { logo ->
                            val maxWidth = 2048f * logoScale
                            val maxHeight = 2048f * logoScale
                            val scale = minOf(maxWidth / logo.width, maxHeight / logo.height)
                            val w = logo.width * scale
                            val h = logo.height * scale
                            val left = 2048f * logoX
                            val top = 2048f * logoY
                            canvas.drawBitmap(logo, null, RectF(left, top, left + w, top + h), Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG))
                        }
                        context.contentResolver.openOutputStream(uri).use { output ->
                            requireNotNull(output) { "Tidak dapat menyimpan file." }
                            bitmap.compress(Bitmap.CompressFormat.PNG, 100, output)
                        }
                        bitmap
                    }
                    onTextureSaved(renderedBitmap)
                    message = "PNG berhasil disimpan dan diterapkan ke preview 3D."
                } catch (e: Exception) {
                    message = "Gagal menyimpan: ${e.message ?: "kesalahan file"}"
                }
            }
        }
    }

    val saveUvGuide = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.CreateDocument("image/svg+xml")
    ) { uri ->
        if (uri != null) {
            scope.launch {
                try {
                    val svg = withContext(Dispatchers.IO) { buildUvGuideSvg(context) }
                    withContext(Dispatchers.IO) {
                        context.contentResolver.openOutputStream(uri).use { output ->
                            requireNotNull(output) { "Tidak dapat menyimpan UV guide." }
                            output.write(svg.toByteArray(Charsets.UTF_8))
                        }
                    }
                    message = "UV guide SVG berhasil disimpan dari koordinat OBJ."
                } catch (e: Exception) {
                    message = "Gagal ekspor UV: ${e.message ?: "kesalahan file"}"
                }
            }
        }
    }

    Scaffold { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("UV Texture Editor", style = MaterialTheme.typography.titleLarge, modifier = Modifier.weight(1f))
                TextButton(onClick = onBack) { Text("Kembali") }
            }
            Text("Kanvas tekstur 2D • 2048 × 2048 px", style = MaterialTheme.typography.bodySmall)
            Canvas(
                Modifier.fillMaxWidth().weight(1f).clip(RoundedCornerShape(10.dp))
                    .background(Color.White)
                    .pointerInput(selectedColor, brushSize, moveTarget) {
                        detectDragGestures(
                            onDragStart = { point ->
                                if (moveTarget == "BRUSH") {
                                    activeStroke = TextureStroke(
                                        points = listOf(Offset(point.x / size.width, point.y / size.height)),
                                        color = selectedColor,
                                        widthFraction = brushSize / size.width
                                    )
                                }
                            },
                            onDrag = { change, dragAmount ->
                                change.consume()
                                val dx = dragAmount.x / size.width
                                val dy = dragAmount.y / size.height
                                when (moveTarget) {
                                    "TEXT" -> {
                                        textX = (textX + dx).coerceIn(0.05f, 0.95f)
                                        textY = (textY + dy).coerceIn(0.05f, 0.95f)
                                    }
                                    "LOGO" -> {
                                        logoX = (logoX + dx).coerceIn(0f, 0.85f)
                                        logoY = (logoY + dy).coerceIn(0f, 0.85f)
                                    }
                                    else -> {
                                        val old = activeStroke ?: return@detectDragGestures
                                        activeStroke = old.copy(points = old.points + Offset(
                                            (change.position.x / size.width).coerceIn(0f, 1f),
                                            (change.position.y / size.height).coerceIn(0f, 1f)
                                        ))
                                    }
                                }
                            },
                            onDragEnd = {
                                if (moveTarget == "BRUSH") activeStroke?.let { strokes.add(it) }
                                activeStroke = null
                            },
                            onDragCancel = { activeStroke = null }
                        )
                    }
            ) {
                val visibleStrokes = strokes.toList() + listOfNotNull(activeStroke)
                visibleStrokes.forEach { stroke ->
                    if (stroke.points.isNotEmpty()) {
                        val path = Path().apply {
                            moveTo(stroke.points.first().x * size.width, stroke.points.first().y * size.height)
                            stroke.points.drop(1).forEach { point ->
                                lineTo(point.x * size.width, point.y * size.height)
                            }
                        }
                        if (stroke.points.size == 1) {
                            drawCircle(
                                stroke.color,
                                radius = stroke.widthFraction * size.width / 2f,
                                center = Offset(stroke.points[0].x * size.width, stroke.points[0].y * size.height)
                            )
                        } else {
                            drawPath(
                                path, stroke.color,
                                style = Stroke(width = stroke.widthFraction * size.width, cap = StrokeCap.Round)
                            )
                        }
                    }
                }
                if (overlayText.isNotBlank()) {
                    drawContext.canvas.nativeCanvas.drawText(
                        overlayText,
                        size.width * textX,
                        size.height * textY,
                        Paint(Paint.ANTI_ALIAS_FLAG).apply {
                            color = selectedColor.toArgb()
                            textSize = size.width * textScale
                            textAlign = Paint.Align.CENTER
                            typeface = android.graphics.Typeface.create("sans-serif-condensed", android.graphics.Typeface.BOLD)
                            setShadowLayer(3f, 1f, 1f, android.graphics.Color.BLACK)
                        }
                    )
                }
                logoBitmap?.let { logo ->
                    val image = logo.asImageBitmap()
                    val targetWidth = (size.width * logoScale).toInt().coerceAtLeast(1)
                    val targetHeight = (targetWidth.toFloat() * logo.height / logo.width).toInt().coerceAtLeast(1)
                    drawImage(
                        image = image,
                        dstOffset = IntOffset((size.width * logoX).toInt(), (size.height * logoY).toInt()),
                        dstSize = IntSize(targetWidth, targetHeight)
                    )
                }
                if (showUvWireframe) {
                    uvPolygons.forEach { polygon ->
                        val uvPath = Path().apply {
                            polygon.points.forEachIndexed { index, uv ->
                                val x = uv.first.coerceIn(0f, 1f) * size.width
                                val y = (1f - uv.second.coerceIn(0f, 1f)) * size.height
                                if (index == 0) moveTo(x, y) else lineTo(x, y)
                            }
                            close()
                        }
                        val lineColor = when (polygon.material) {
                            "body_paint" -> Color(0xFF2563EB)
                            "glass_dark" -> Color(0xFF0891B2)
                            "rubber" -> Color(0xFF475569)
                            else -> Color.DarkGray
                        }
                        drawPath(uvPath, lineColor.copy(alpha = 0.72f), style = Stroke(width = 1.1f))
                    }
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Checkbox(checked = showUvWireframe, onCheckedChange = { showUvWireframe = it })
                Text("Tampilkan garis UV model")
                Spacer(Modifier.weight(1f))
                Text("${uvPolygons.size} UV faces", style = MaterialTheme.typography.labelSmall)
            }
            OutlinedTextField(
                value = overlayText,
                onValueChange = { overlayText = it.take(28) },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Tulisan livery") },
                singleLine = true
            )
            Text("Mode kanvas", style = MaterialTheme.typography.labelLarge)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("BRUSH" to "Kuas", "TEXT" to "Geser teks", "LOGO" to "Geser logo").forEach { (value, label) ->
                    FilterChip(selected = moveTarget == value, onClick = { moveTarget = value }, label = { Text(label) })
                }
            }
            if (moveTarget == "TEXT") {
                Text("Ukuran teks")
                Slider(value = textScale, onValueChange = { textScale = it }, valueRange = 0.025f..0.10f)
            }
            if (moveTarget == "LOGO") {
                Text("Ukuran logo")
                Slider(value = logoScale, onValueChange = { logoScale = it }, valueRange = 0.08f..0.38f)
            }
            Text("Seret objek pada kanvas untuk mengubah posisinya.", style = MaterialTheme.typography.bodySmall)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { pickLogo.launch(arrayOf("image/png", "image/jpeg", "image/webp")) }, modifier = Modifier.weight(1f)) {
                    Text(if (logoBitmap == null) "Pilih logo" else "Ganti logo")
                }
                OutlinedButton(onClick = { logoBitmap = null }, enabled = logoBitmap != null, modifier = Modifier.weight(1f)) {
                    Text("Hapus logo")
                }
            }
            Text("Warna kuas / tulisan", style = MaterialTheme.typography.labelLarge)
            ColorPalette(palette, selectedColor) { selectedColor = it }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Ukuran", modifier = Modifier.width(58.dp))
                Slider(value = brushSize, onValueChange = { brushSize = it }, valueRange = 2f..30f)
                Text("${brushSize.toInt()}", modifier = Modifier.width(28.dp))
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = { if (strokes.isNotEmpty()) strokes.removeAt(strokes.lastIndex) },
                    modifier = Modifier.weight(1f),
                    enabled = strokes.isNotEmpty()
                ) { Text("Undo") }
                OutlinedButton(
                    onClick = { strokes.clear(); activeStroke = null },
                    modifier = Modifier.weight(1f)
                ) { Text("Hapus") }
                Button(
                    onClick = { savePng.launch("busmodets2_livery_texture.png") },
                    modifier = Modifier.weight(1f)
                ) { Text("Simpan PNG") }
            }
            OutlinedButton(
                onClick = { saveUvGuide.launch("busmodets2_uv_guide.svg") },
                modifier = Modifier.fillMaxWidth()
            ) { Text("Ekspor UV Guide dari OBJ (SVG)") }
            Text(message, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(
                "Kanvas memakai UV OBJ generik. Tulisan dan logo dirender ke PNG; garis UV hanya panduan. Posisi teks/logo dapat digeser dan ukurannya diubah; UV tetap generik, bukan UV resmi Jetbus 5.",
                style = MaterialTheme.typography.bodySmall
            )
        }
    }
}

@Composable
private fun ColorPalette(colors: List<Color>, selected: Color, onSelect: (Color) -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(9.dp), modifier = Modifier.fillMaxWidth()) {
        colors.forEach { color ->
            Surface(
                onClick = { onSelect(color) },
                shape = RoundedCornerShape(50),
                color = color,
                modifier = Modifier.size(32.dp),
                border = if (selected == color) androidx.compose.foundation.BorderStroke(3.dp, MaterialTheme.colorScheme.primary)
                else androidx.compose.foundation.BorderStroke(1.dp, Color.Gray)
            ) {}
        }
    }
}

@Composable
private fun BusPreview(
    bodyColor: Color,
    accentColor: Color,
    cadMode: Boolean,
    stripeEnabled: Boolean,
    rotation: Float,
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
        val cx = size.width / 2f
        val cy = size.height / 2f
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
        val perspective = abs(cos(Math.toRadians(rotation.toDouble()))).toFloat().coerceAtLeast(0.34f)
        drawContext.transform.scale(perspective, 1f, androidx.compose.ui.geometry.Offset(cx, cy))
        val left = size.width * 0.10f
        val top = size.height * 0.22f
        val width = size.width * 0.78f
        val height = size.height * 0.48f
        val outline = if (cadMode) Color(0xFF243746) else Color(0xFF070B10)
        val body = Path().apply {
            moveTo(left, top + height * 0.18f)
            quadraticTo(left + width * 0.02f, top, left + width * 0.12f, top)
            lineTo(left + width * 0.86f, top)
            quadraticTo(left + width, top + height * 0.02f, left + width, top + height * 0.20f)
            lineTo(left + width, top + height * 0.88f)
            lineTo(left + width * 0.96f, top + height)
            lineTo(left + width * 0.05f, top + height)
            quadraticTo(left, top + height, left, top + height * 0.88f)
            close()
        }
        drawPath(
            body,
            brush = if (cadMode) Brush.linearGradient(listOf(Color.White, Color(0xFFE5EDF3)))
            else Brush.linearGradient(listOf(bodyColor.copy(alpha = 0.72f), bodyColor, bodyColor.copy(alpha = 0.88f)), start = androidx.compose.ui.geometry.Offset(left, top), end = androidx.compose.ui.geometry.Offset(left + width, top + height))
        )
        drawPath(body, outline, style = Stroke(if (cadMode) 2.2f else 1.5f))
        val windowTop = top + height * 0.12f
        val windowHeight = height * 0.36f
        val windowCount = 8
        for (i in 0 until windowCount) {
            val wx = left + width * (0.045f + i * 0.108f)
            val ww = width * 0.095f
            drawRoundRect(
                color = if (cadMode) Color(0xFFB9D1E0) else Color(0xFF142B3C),
                topLeft = androidx.compose.ui.geometry.Offset(wx, windowTop),
                size = androidx.compose.ui.geometry.Size(ww, windowHeight),
                cornerRadius = androidx.compose.ui.geometry.CornerRadius(5f)
            )
            if (!cadMode) {
                drawLine(Color.White.copy(alpha = 0.18f), androidx.compose.ui.geometry.Offset(wx + 4f, windowTop + 5f), androidx.compose.ui.geometry.Offset(wx + ww * 0.7f, windowTop + 5f), 2f)
            }
            if (cadMode) drawRoundRect(Color(0xFF607D8B), androidx.compose.ui.geometry.Offset(wx, windowTop), androidx.compose.ui.geometry.Size(ww, windowHeight), androidx.compose.ui.geometry.CornerRadius(5f), style = Stroke(1f))
        }
        if (stripeEnabled) {
            val stripe = Path().apply {
                moveTo(left, top + height * 0.60f)
                lineTo(left + width, top + height * 0.51f)
                lineTo(left + width, top + height * 0.68f)
                lineTo(left, top + height * 0.78f)
                close()
            }
            drawPath(stripe, if (cadMode) Color(0xFF78909C) else accentColor)
        }
        drawLine(outline, androidx.compose.ui.geometry.Offset(left, top + height * 0.84f), androidx.compose.ui.geometry.Offset(left + width, top + height * 0.84f), 2f)
        val wheelY = top + height * 0.91f
        for (wheelX in listOf(left + width * 0.20f, left + width * 0.78f, left + width * 0.90f)) {
            drawCircle(Color(0xFF111820), height * 0.105f, androidx.compose.ui.geometry.Offset(wheelX, wheelY))
            drawCircle(if (cadMode) Color(0xFF90A4AE) else Color(0xFFB0BEC5), height * 0.052f, androidx.compose.ui.geometry.Offset(wheelX, wheelY))
            drawCircle(outline, height * 0.018f, androidx.compose.ui.geometry.Offset(wheelX, wheelY))
        }
        drawRoundRect(accentColor, androidx.compose.ui.geometry.Offset(left + width * 0.91f, top + height * 0.69f), androidx.compose.ui.geometry.Size(width * 0.07f, height * 0.08f), androidx.compose.ui.geometry.CornerRadius(4f))
        if (cadMode) {
            drawLine(Color(0xFF607D8B), androidx.compose.ui.geometry.Offset(left, top - 8f), androidx.compose.ui.geometry.Offset(left + width, top - 8f), 1f)
        }
    }
}

private fun inspectScs(context: Context, uri: Uri): ArchiveReport {
    val temp = File.createTempFile("busmodets2-", ".scs", context.cacheDir)
    try {
        context.contentResolver.openInputStream(uri).use { input ->
            requireNotNull(input) { "File tidak dapat dibuka." }
            temp.outputStream().use { output -> input.copyTo(output) }
        }
        val names = mutableListOf<String>()
        var total = 0
        ZipFile(temp).use { zip ->
            val entries = zip.entries()
            while (entries.hasMoreElements()) {
                val entry = entries.nextElement()
                if (!entry.isDirectory) { total++; names += entry.name }
            }
        }
        val encrypted = countEncryptedEntries(temp)
        val model = names.count { it.endsWith(".pmd", true) || it.endsWith(".pmg", true) || it.endsWith(".pma", true) || it.endsWith(".pmc", true) }
        val busModels = names.count { it.startsWith("vehicle/bus/", true) && (it.endsWith(".pmd", true) || it.endsWith(".pmg", true)) }
        val material = names.count { it.endsWith(".mat", true) || it.endsWith(".tobj", true) }
        val texture = names.count { it.endsWith(".dds", true) || it.endsWith(".tga", true) || it.endsWith(".png", true) || it.endsWith(".jpg", true) }
        val definitions = names.count { it.endsWith(".sii", true) || it.endsWith(".sui", true) }
        val note = when {
            encrypted < 0 -> "Nama file berhasil dibaca, tetapi status enkripsi tidak dapat dipastikan dari direktori ZIP."
            encrypted > 0 -> "Sebagian/seluruh isi file ditandai terenkripsi. Aplikasi hanya menampilkan indeks; gunakan aset sumber yang tidak terenkripsi atau jalur ekspor resmi dari pembuat mod."
            else -> "Arsip tidak menandai file sebagai terenkripsi. Pembacaan isi dan konversi model tetap memerlukan pemeriksaan format SCS."
        }
        return ArchiveReport(
            fileName = uri.lastPathSegment?.substringAfterLast('/') ?: "bus-mod.scs",
            entries = names.take(250), totalFiles = total, modelFiles = model, busModelFiles = busModels,
            materialFiles = material, textureFiles = texture, definitionFiles = definitions,
            encryptedFiles = encrypted, isZipReadable = true, note = note
        )
    } finally { temp.delete() }
}

private fun countEncryptedEntries(file: File): Int {
    RandomAccessFile(file, "r").use { raf ->
        val tailLength = minOf(raf.length(), 65_557L).toInt()
        val tail = ByteArray(tailLength)
        raf.seek(raf.length() - tailLength)
        raf.readFully(tail)
        var eocd = -1
        for (i in tail.size - 22 downTo 0) { if (u32(tail, i) == 0x06054b50L) { eocd = i; break } }
        if (eocd < 0) return -1
        val totalEntries = u16(tail, eocd + 10)
        val centralOffset = u32(tail, eocd + 16)
        if (totalEntries == 0xffff || centralOffset == 0xffffffffL) return -1
        raf.seek(centralOffset)
        var encrypted = 0
        repeat(totalEntries) {
            val header = ByteArray(46)
            raf.readFully(header)
            if (u32(header, 0) != 0x02014b50L) return -1
            if ((u16(header, 8) and 1) != 0) encrypted++
            val nameLength = u16(header, 28)
            val extraLength = u16(header, 30)
            val commentLength = u16(header, 32)
            raf.seek(raf.filePointer + nameLength + extraLength + commentLength)
        }
        return encrypted
    }
}

private fun u16(data: ByteArray, offset: Int): Int =
    (data[offset].toInt() and 0xff) or ((data[offset + 1].toInt() and 0xff) shl 8)

private fun u32(data: ByteArray, offset: Int): Long =
    (data[offset].toLong() and 0xff) or ((data[offset + 1].toLong() and 0xff) shl 8) or
        ((data[offset + 2].toLong() and 0xff) shl 16) or ((data[offset + 3].toLong() and 0xff) shl 24)
