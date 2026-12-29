from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QPlainTextEdit
)

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.ets2.analyze_scs_template import inspect_archive
from tools.ets2.safe_extract_scs import safe_extract_scs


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
            report["source_path"] = str(Path(path).resolve())
            report["import_mode"] = "local-read-only-analysis"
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
            report = inspect_archive(self.archive_path)
            report["source_path"] = str(Path(self.archive_path).resolve())
            report["extracted_to"] = str(Path(destination).resolve())
            report["extracted_file_count"] = count
            report_path = Path(destination) / "busmodets2-template-report.json"
            report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
            QMessageBox.information(
                self, "Template imported",
                f"{count} file berhasil diekstrak ke:\\n{destination}\\n\\n"
                f"Laporan: {report_path.name}\\n"
                "Arsip sumber tetap utuh. Folder tujuan harus kosong."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Template extraction failed", str(exc))
