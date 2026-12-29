from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QFileDialog,
    QHBoxLayout, QMessageBox, QLabel
)

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.ets2.create_skin_workspace import create_workspace


class SkinWorkspaceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Jetbus Livery Workspace")
        self.resize(760, 360)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Pilih folder hasil ekstraksi SCS, satu file .mat, dan tekstur kandidat. "
            "Aplikasi membuat workspace baru tanpa mengubah template sumber. Ini belum menjadi mod SCS siap pakai."
        ))
        form = QFormLayout()
        layout.addLayout(form)
        self.root = self._field(form, "Extracted template folder", "directory")
        self.material = self._field(form, "Material file (.mat)", "material")
        self.texture = self._field(form, "Candidate texture", "texture")
        self.destination = self._field(form, "New workspace folder", "destination")
        self.name = QLineEdit("My Jetbus 5 Livery")
        form.addRow("Project name", self.name)
        buttons = QHBoxLayout()
        create = QPushButton("Create texture workspace")
        create.clicked.connect(self.create)
        buttons.addWidget(create)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _field(self, form, label, kind):
        row = QHBoxLayout()
        edit = QLineEdit()
        row.addWidget(edit, 1)
        button = QPushButton("Browse")
        button.clicked.connect(lambda: self._browse(edit, kind))
        row.addWidget(button)
        form.addRow(label, row)
        return edit

    def _browse(self, edit, kind):
        if kind == "directory":
            value = QFileDialog.getExistingDirectory(self, "Select extracted template folder")
        elif kind == "material":
            value, _ = QFileDialog.getOpenFileName(self, "Select material", "", "SCS material (*.mat)")
        elif kind == "texture":
            value, _ = QFileDialog.getOpenFileName(
                self, "Select candidate texture", "", "Textures (*.dds *.tga *.png *.bmp *.jpg *.jpeg)"
            )
        else:
            value = QFileDialog.getExistingDirectory(self, "Select new empty workspace folder")
        if value:
            if kind in {"material", "texture"} and self.root.text().strip():
                try:
                    value = Path(value).resolve().relative_to(Path(self.root.text()).resolve()).as_posix()
                except ValueError:
                    QMessageBox.warning(self, "Invalid resource", "File harus berada di dalam extracted template folder.")
                    return
            edit.setText(value)

    def create(self):
        try:
            if not all(x.text().strip() for x in (self.root, self.material, self.texture, self.destination)):
                raise ValueError("Lengkapi folder template, material, tekstur, dan tujuan workspace.")
            result = create_workspace(
                self.root.text().strip(), self.material.text().strip(), self.texture.text().strip(),
                self.destination.text().strip(), self.name.text()
            )
            QMessageBox.information(
                self, "Workspace created",
                f"Workspace livery berhasil dibuat:\\n{self.destination.text()}\\n\\n"
                "Buka folder tersebut untuk mengedit salinan tekstur. Definisi SII dan material SCS belum dibuat."
            )
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Workspace creation failed", str(exc))
