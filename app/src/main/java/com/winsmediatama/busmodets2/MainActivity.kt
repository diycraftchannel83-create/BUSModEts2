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
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import java.util.zip.ZipInputStream

data class ArchiveReport(
    val fileName: String,
    val entries: List<String>,
    val modelFiles: Int,
    val materialFiles: Int,
    val textureFiles: Int,
    val definitionFiles: Int,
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
                    error = e.message ?: "Tidak dapat membaca file."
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
                Text("Editor livery bus ETS2 multi-model. Tahap awal: impor dan audit arsip mod.")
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
                Text("Jetbus 2/3 • Legacy SR2 • Double Decker • Avante • Discovery • Scorpion X • Skyliner • Profil kustom")
            }
            error?.let { message ->
                item { Text("Gagal: $message", color = MaterialTheme.colorScheme.error) }
            }
            report?.let { result ->
                item {
                    ElevatedCard(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text(result.fileName, style = MaterialTheme.typography.titleMedium)
                            Text(if (result.isZipReadable) "Arsip terbaca sebagai ZIP-compatible" else "Arsip belum dapat dibaca sebagai ZIP")
                            Text("Model: ${result.modelFiles} • Material: ${result.materialFiles}")
                            Text("Tekstur: ${result.textureFiles} • Definisi: ${result.definitionFiles}")
                            Text(result.note, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
                item { Text("Daftar aset terdeteksi", style = MaterialTheme.typography.titleMedium) }
                items(result.entries) { entry -> Text(entry, style = MaterialTheme.typography.bodySmall) }
            }
            item {
                Text("Catatan", style = MaterialTheme.typography.titleSmall)
                Text("Pratinjau 3D dan ekspor SCS belum aktif pada versi fondasi ini. Aset model ETS2 perlu diproses menjadi GLB/glTF dan profil UV/material harus cocok dengan mod sumber.")
            }
        }
    }
}

private fun inspectScs(context: Context, uri: Uri): ArchiveReport {
    val displayName = uri.lastPathSegment?.substringAfterLast('/') ?: "bus-mod.scs"
    val names = mutableListOf<String>()
    var readable = false

    context.contentResolver.openInputStream(uri).use { input ->
        requireNotNull(input) { "File tidak dapat dibuka." }
        ZipInputStream(input).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                readable = true
                if (!entry.isDirectory) names += entry.name
                zip.closeEntry()
            }
        }
    }

    val model = names.count { it.endsWith(".pmd", true) || it.endsWith(".pmg", true) || it.endsWith(".pim", true) }
    val material = names.count { it.endsWith(".mat", true) || it.endsWith(".tobj", true) }
    val texture = names.count { it.endsWith(".dds", true) || it.endsWith(".tga", true) || it.endsWith(".png", true) }
    val definitions = names.count { it.endsWith(".sii", true) || it.endsWith(".sui", true) }

    val note = if (readable) {
        "Nama file berhasil dibaca. Ini belum memvalidasi isi model, shader, UV, atau kompatibilitas ETS2."
    } else {
        "Arsip tidak terbaca melalui ZIP stream Android. Mod mungkin memerlukan ekstraksi memakai alat SCS di desktop."
    }

    return ArchiveReport(
        fileName = displayName,
        entries = names.take(250),
        modelFiles = model,
        materialFiles = material,
        textureFiles = texture,
        definitionFiles = definitions,
        isZipReadable = readable,
        note = note
    )
}
