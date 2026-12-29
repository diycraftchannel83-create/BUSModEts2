from __future__ import annotations

import json
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QPlainTextEdit
)

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.ets2.analyze_scs_template import inspect_archive


MAX_ENTRIES = 200_000
MAX_TOTAL_UNCOMPRESSED = 8 * 1024 * 1024 * 1024
MAX_SINGLE_FILE = 2 * 1024 * 1024 * 1024


def safe_extract_scs(archive_path: str, destination: str) -> int:
    """Extract a local SCS/ZIP archive with path, symlink and size safeguards."""
    target = Path(destination).resolve()
    target.mkdir(parents=True, exist_ok=True)
    written = 0
    with zipfile.ZipFile(archive_path, "r") as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            raise ValueError(f"Terlalu banyak entri: {len(infos)} (maksimum {MAX_ENTRIES}).")
        total = sum(info.file_size for info in infos)
        if total > MAX_TOTAL_UNCOMPRESSED:
            raise ValueError("Ukuran hasil ekstraksi melebihi batas aman 8 GiB.")
        for info in infos:
            raw_name = info.filename.replace("\\", "/")
            relative = PurePosixPath(raw_name)
            if relative.is_absolute() or not relative.parts or any(p in ("", ".", "..") for p in relative.parts):
                raise ValueError(f"Path arsip tidak aman: {info.filename}")
            if info.file_size > MAX_SINGLE_FILE:
                raise ValueError(f"File terlalu besar untuk diekstrak: {info.filename}")
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symlink tidak diizinkan: {info.filename}")
            output = (target / Path(*relative.parts)).resolve()
            if output != target and target not in output.parents:
                raise ValueError(f"Path keluar dari folder tujuan: {info.filename}")
            if info.is_dir():
                output.mkdir(parents=True, exist_ok=True)
                continue
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as source, output.open("wb") as sink:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    sink.write(chunk)
            written += 1
    return written


class ScsTemplateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import / Analyze SCS Template")
        self.resize(760, 560)
        self.archive_path = ""
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Pilih arsip .scs/.zip dari komputer. BUSModEts2 akan membaca struktur tanpa "
            "mengubah arsip sumber. Ekstraksi opsional dilakukan ke folder yang Anda pilih."
        ))
        row = QHBoxLayout()
        self.select_button = QPushButton("Select SCS archive")
        self.select_button.clicked.connect(self.select_archive)
        row.addWidget(self.select_button)
        self.extract_button = QPushButton("Extract template to folder")
        self.extract_button.setEnabled(False)
        self.extract_button.clicked.connect(self.extract_archive)
        row.addWidget(self.extract_button)
        layout.addLayout(row)
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setPlaceholderText("Select an SCS archive to inspect its contents.")
        layout.addWidget(self.summary, 1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def select_archive(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select ETS2 SCS template", "", "ETS2 archives (*.scs *.zip);;All files (*)"
        )
        if not path:
            return
        try:
            report = inspect_archive(path)
            self.archive_path = path
            self.summary.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))
            self.extract_button.setEnabled(True)
        except Exception as exc:
            self.archive_path = ""
            self.extract_button.setEnabled(False)
            QMessageBox.critical(self, "SCS analysis failed", str(exc))

    def extract_archive(self):
        if not self.archive_path:
            return
        destination = QFileDialog.getExistingDirectory(self, "Choose template extraction folder")
        if not destination:
            return
        try:
            count = safe_extract_scs(self.archive_path, destination)
            QMessageBox.information(
                self, "Template imported",
                f"{count} file berhasil diekstrak ke:\\n{destination}\\n\\n"
                "Arsip sumber tetap utuh. Tinjau struktur dan izin aset sebelum distribusi."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Template extraction failed", str(exc))
