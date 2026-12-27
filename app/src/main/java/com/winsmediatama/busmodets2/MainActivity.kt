package com.winsmediatama.busmodets2

import android.content.Context
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.RandomAccessFile
import java.util.zip.ZipFile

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
    val scope = rememberCoroutineScope()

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

    Scaffold { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            item {
                Text("BUSModEts2", style = MaterialTheme.typography.headlineMedium)
                Text("3D Bus Livery Studio", style = MaterialTheme.typography.titleMedium)
                Text("Impor dan audit arsip mod bus ETS2, termasuk pemeriksaan status enkripsi.")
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
                Text("Tahap berikutnya", style = MaterialTheme.typography.titleSmall)
                Text("Untuk pratinjau 3D, aset model yang dapat diakses harus dikonversi ke GLB/glTF dengan material dan UV tetap terhubung. Aplikasi tidak membuka proteksi atau enkripsi mod.")
            }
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
                if (!entry.isDirectory) {
                    total++
                    names += entry.name
                }
            }
        }

        val encrypted = countEncryptedEntries(temp)
        val model = names.count {
            it.endsWith(".pmd", true) || it.endsWith(".pmg", true) ||
                it.endsWith(".pma", true) || it.endsWith(".pmc", true)
        }
        val busModels = names.count {
            it.startsWith("vehicle/bus/", true) &&
                (it.endsWith(".pmd", true) || it.endsWith(".pmg", true))
        }
        val material = names.count { it.endsWith(".mat", true) || it.endsWith(".tobj", true) }
        val texture = names.count {
            it.endsWith(".dds", true) || it.endsWith(".tga", true) ||
                it.endsWith(".png", true) || it.endsWith(".jpg", true)
        }
        val definitions = names.count { it.endsWith(".sii", true) || it.endsWith(".sui", true) }

        val note = when {
            encrypted < 0 -> "Nama file berhasil dibaca, tetapi status enkripsi tidak dapat dipastikan dari direktori ZIP."
            encrypted > 0 -> "Sebagian/seluruh isi file ditandai terenkripsi. Aplikasi hanya menampilkan indeks; gunakan aset sumber yang tidak terenkripsi atau jalur ekspor resmi dari pembuat mod."
            else -> "Arsip tidak menandai file sebagai terenkripsi. Pembacaan isi dan konversi model tetap memerlukan pemeriksaan format SCS."
        }

        return ArchiveReport(
            fileName = uri.lastPathSegment?.substringAfterLast('/') ?: "bus-mod.scs",
            entries = names.take(250),
            totalFiles = total,
            modelFiles = model,
            busModelFiles = busModels,
            materialFiles = material,
            textureFiles = texture,
            definitionFiles = definitions,
            encryptedFiles = encrypted,
            isZipReadable = true,
            note = note
        )
    } finally {
        temp.delete()
    }
}

private fun countEncryptedEntries(file: File): Int {
    RandomAccessFile(file, "r").use { raf ->
        val tailLength = minOf(raf.length(), 65_557L).toInt()
        val tail = ByteArray(tailLength)
        raf.seek(raf.length() - tailLength)
        raf.readFully(tail)

        var eocd = -1
        for (i in tail.size - 22 downTo 0) {
            if (u32(tail, i) == 0x06054b50L) {
                eocd = i
                break
            }
        }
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
            val flags = u16(header, 8)
            if ((flags and 1) != 0) encrypted++
            val nameLength = u16(header, 28)
            val extraLength = u16(header, 30)
            val commentLength = u16(header, 32)
            raf.seek(raf.filePointer + nameLength + extraLength + commentLength)
        }
        return encrypted
    }
}

private fun u16(data: ByteArray, offset: Int): Int =
    (data[offset].toInt() and 0xff) or
        ((data[offset + 1].toInt() and 0xff) shl 8)

private fun u32(data: ByteArray, offset: Int): Long =
    (data[offset].toLong() and 0xff) or
        ((data[offset + 1].toLong() and 0xff) shl 8) or
        ((data[offset + 2].toLong() and 0xff) shl 16) or
        ((data[offset + 3].toLong() and 0xff) shl 24)
