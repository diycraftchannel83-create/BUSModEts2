from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QTimer

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QPlainTextEdit
)

REPO_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.ets2.analyze_scs_template import inspect_archive
from tools.ets2.safe_extract_scs import safe_extract_scs
from tools.ets2.inspect_skin_definitions import inspect_directory


class ScsTemplateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import / Analyze SCS Template")
        self.resize(820, 620)
        self.archive_path = ""
        self.extracted_folder = ""
        self.native_preview_path = ""
        self.native_status_path = ""
        self.native_import_running = False
        self.report = None
        self.native_status_timer = QTimer(self)
        self.native_status_timer.setInterval(1500)
        self.native_status_timer.timeout.connect(self.poll_native_import_status)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Pilih arsip .scs/.zip. Analisis membaca definisi kendaraan, material, dan referensi "
            "tekstur tanpa mengubah arsip sumber. Petunjuk kanal material bersifat perkiraan."
        ))
        row = QHBoxLayout()
        self.select_button = QPushButton("Select SCS archive")
        self.select_button.clicked.connect(self.select_archive)
        row.addWidget(self.select_button)
        self.export_button = QPushButton("Export analysis JSON")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_report)
        row.addWidget(self.export_button)
        self.extract_button = QPushButton("Extract template to folder")
        self.extract_button.setEnabled(False)
        self.extract_button.clicked.connect(self.extract_archive)
        row.addWidget(self.extract_button)
        self.preview_button = QPushButton("Open 3D livery preview")
        self.preview_button.setEnabled(False)
        self.preview_button.setToolTip("Open a GLB, glTF, OBJ, or FBX vehicle model and edit its mesh textures.")
        self.preview_button.clicked.connect(self.open_extracted_preview)
        row.addWidget(self.preview_button)
        self.native_import_button = QPushButton("Import native PMG via Blender")
        self.native_import_button.setEnabled(False)
        self.native_import_button.setToolTip("Use the installed SCS Tools + ConverterPIX importer to convert a real PMG model into a GLB preview.")
        self.native_import_button.clicked.connect(self.start_native_scs_import)
        row.addWidget(self.native_import_button)
        self.native_preview_button = QPushButton("Open converted PMG preview")
        self.native_preview_button.setEnabled(False)
        self.native_preview_button.clicked.connect(self.open_native_preview)
        row.addWidget(self.native_preview_button)
        self.inspect_button = QPushButton("Inspect skin definitions")
        self.inspect_button.clicked.connect(self.inspect_definitions)
        row.addWidget(self.inspect_button)
        layout.addLayout(row)
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setPlaceholderText("Select an SCS archive to inspect its contents.")
        layout.addWidget(self.summary, 1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def _write_json(self, path: Path):
        path.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def select_archive(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select ETS2 SCS template", "", "ETS2 archives (*.scs *.zip);;All files (*)"
        )
        if not path:
            return
        try:
            report = inspect_archive(path)
            report["source_path"] = str(Path(path).resolve())
            report["import_mode"] = "local-read-only-analysis"
            self.archive_path = path
            self.extracted_folder = ""
            self.preview_button.setEnabled(False)
            self.native_preview_path = ""
            self.native_preview_button.setEnabled(False)
            self.native_import_button.setEnabled(True)
            self.report = report
            self.summary.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))
            self.export_button.setEnabled(True)
            self.extract_button.setEnabled(True)
        except Exception as exc:
            self.archive_path = ""
            self.extracted_folder = ""
            self.preview_button.setEnabled(False)
            self.native_preview_path = ""
            self.native_preview_button.setEnabled(False)
            self.native_import_button.setEnabled(False)
            self.report = None
            self.export_button.setEnabled(False)
            self.extract_button.setEnabled(False)
            QMessageBox.critical(self, "SCS analysis failed", str(exc))

    def export_report(self):
        if not self.report:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export SCS analysis report", "busmodets2-scs-analysis.json", "JSON (*.json)"
        )
        if not path:
            return
        try:
            self._write_json(Path(path))
            QMessageBox.information(self, "Report exported", f"Laporan analisis disimpan:\n{path}")
        except OSError as exc:
            QMessageBox.critical(self, "Report export failed", str(exc))

    def inspect_definitions(self):
        folder = QFileDialog.getExistingDirectory(self, "Select extracted SCS template folder")
        if not folder:
            return
        try:
            report = inspect_directory(folder)
            self.report = report
            self.summary.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))
            self.export_button.setEnabled(True)
            QMessageBox.information(
                self, "Definition inspection complete",
                f"Ditemukan {report['candidate_block_count']} blok kandidat dari "
                f"{report['definition_files_seen']} file definisi.\n"
                "Gunakan Export analysis JSON untuk menyimpan laporan. "
                "Kandidat harus diperiksa manual sebelum digunakan."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Definition inspection failed", str(exc))

    def extract_archive(self):
        if not self.archive_path:
            return
        destination = QFileDialog.getExistingDirectory(self, "Choose template extraction folder")
        if not destination:
            return
        try:
            count = safe_extract_scs(self.archive_path, destination)
            report = inspect_archive(self.archive_path)
            report["source_path"] = str(Path(self.archive_path).resolve())
            report["extracted_to"] = str(Path(destination).resolve())
            report["extracted_file_count"] = count
            self.report = report
            self.extracted_folder = str(Path(destination).resolve())
            self.preview_button.setEnabled(True)
            report_path = Path(destination) / "busmodets2-template-report.json"
            self._write_json(report_path)
            mapping_path = Path(destination) / "busmodets2-material-texture-map.json"
            mapping_path.write_text(
                json.dumps({
                    "archive": report["archive"],
                    "materials_with_texture_refs": report["materials_with_texture_refs"],
                    "material_texture_slot_count": report["material_texture_slot_count"],
                    "material_texture_map": report["material_texture_map"],
                    "notes": report["notes"],
                }, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            QMessageBox.information(
                self, "Template imported",
                f"{count} file berhasil diekstrak ke:\n{destination}\n\n"
                f"Laporan: {report_path.name}\n"
                f"Peta material/tekstur: {mapping_path.name}\n"
                "Arsip sumber tetap utuh. Folder tujuan harus kosong.\n"
                "Gunakan Open 3D livery preview untuk membuka model GLB/glTF/OBJ/FBX yang cocok dengan template."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Template extraction failed", str(exc))


    def start_native_scs_import(self):
        if not self.archive_path or not Path(self.archive_path).is_file():
            QMessageBox.information(self, "Select SCS archive", "Pilih arsip SCS terlebih dahulu.")
            return
        blender, _ = QFileDialog.getOpenFileName(
            self, "Select Blender 5.x executable", "",
            "Blender executable (blender.exe);;All files (*)",
        )
        if not blender:
            return
        try:
            version = subprocess.run(
                [blender, "--version"], capture_output=True, text=True, timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            version_text = (version.stdout or version.stderr).splitlines()[0]
            if version.returncode != 0 or "Blender 5." not in version_text:
                QMessageBox.warning(
                    self, "Blender 5.x required",
                    "Importer ConverterPIX yang digunakan membutuhkan Blender 5.x.\n"
                    f"Versi terdeteksi: {version_text or 'tidak diketahui'}",
                )
                return
        except Exception as exc:
            QMessageBox.critical(self, "Blender check failed", str(exc))
            return

        source_dir = Path(self.extracted_folder) if self.extracted_folder else Path(self.archive_path).parent
        output_dir = source_dir / "_busmodets2_native_preview"
        output_dir.mkdir(parents=True, exist_ok=True)
        script = REPO_ROOT / "tools" / "blender" / "import_scs_archive_to_glb.py"
        if not script.is_file():
            QMessageBox.critical(self, "Importer script missing", f"File tidak ditemukan:\n{script}")
            return

        self.native_status_path = str(output_dir / "blender_import_status.json")
        self.native_preview_path = str(output_dir / "scs_model_preview.glb")
        Path(self.native_status_path).write_text(
            json.dumps({"state": "starting", "message": "Launching Blender."}, indent=2),
            encoding="utf-8",
        )
        log_path = output_dir / "blender_import.log"
        try:
            with log_path.open("w", encoding="utf-8", errors="replace") as log:
                flags = (
                    getattr(subprocess, "DETACHED_PROCESS", 0)
                    | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                )
                subprocess.Popen(
                    [
                        blender, "--python", str(script), "--",
                        "--archive", str(Path(self.archive_path).resolve()),
                        "--output-dir", str(output_dir.resolve()),
                    ],
                    cwd=str(output_dir),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=flags,
                )
            self.native_import_running = True
            self.native_import_button.setEnabled(False)
            self.native_status_timer.start()
            self.summary.appendPlainText(
                "\nBlender ConverterPIX sedang disiapkan.\n"
                f"Log: {log_path}\n"
                "Di Blender, pilih file PMG bus pada browser ConverterPIX. "
                "Jika model memerlukan aset game, tambahkan base.scs dan base_share.scs melalui Add Archives to List."
            )
            QMessageBox.information(
                self, "Blender importer launched",
                "Blender sudah dijalankan. Pilih arsip yang diminta, lalu pilih model .pmg pada browser ConverterPIX.\n\n"
                "Setelah model selesai diimpor, Blender otomatis menyimpan file .blend dan mengekspor GLB untuk preview.",
            )
        except Exception as exc:
            self.native_import_running = False
            self.native_import_button.setEnabled(True)
            QMessageBox.critical(self, "Could not launch Blender", str(exc))

    def poll_native_import_status(self):
        if not self.native_status_path:
            self.native_status_timer.stop()
            return
        status_file = Path(self.native_status_path)
        if not status_file.is_file():
            return
        try:
            status = json.loads(status_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        state = status.get("state")
        if state == "success":
            self.native_status_timer.stop()
            self.native_import_running = False
            self.native_preview_path = status.get("glb", self.native_preview_path)
            self.native_preview_button.setEnabled(Path(self.native_preview_path).is_file())
            self.native_import_button.setEnabled(True)
            self.summary.appendPlainText(
                f"\nSCS PMG import selesai: {status.get('mesh_count', 0)} mesh.\n"
                f"Preview: {self.native_preview_path}\n"
                f"File Blender: {status.get('blend', '')}"
            )
        elif state == "error":
            self.native_status_timer.stop()
            self.native_import_running = False
            self.native_import_button.setEnabled(True)
            self.summary.appendPlainText("\nSCS PMG import gagal: " + str(status.get("message", "Unknown error")))
            QMessageBox.warning(
                self, "SCS PMG import failed",
                str(status.get("message", "Periksa blender_import.log pada folder preview.")),
            )

    def open_native_preview(self):
        path = Path(self.native_preview_path) if self.native_preview_path else None
        if path is None or not path.is_file():
            QMessageBox.information(self, "Preview not ready", "GLB hasil impor PMG belum tersedia.")
            return
        if self.parent() is None or not hasattr(self.parent(), "open_model_preview"):
            QMessageBox.warning(self, "Preview unavailable", "Jendela editor utama tidak tersedia.")
            return
        self.parent().open_model_preview(str(path))

    def open_extracted_preview(self):
        if not self.extracted_folder:
            QMessageBox.information(self, "Extract template first", "Ekstrak arsip SCS terlebih dahulu.")
            return
        if self.parent() is None or not hasattr(self.parent(), "open_model_preview"):
            QMessageBox.warning(self, "Preview unavailable", "Jendela editor utama tidak tersedia.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Select a 3D model matching the imported SCS vehicle",
            self.extracted_folder,
            "Previewable 3D models (*.glb *.gltf *.obj *.fbx)",
        )
        if not path:
            return
        self.parent().open_model_preview(path)
