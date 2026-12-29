from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton,
    QFileDialog, QHBoxLayout, QMessageBox, QLabel
)

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.ets2.create_skin_workspace import create_workspace


class SkinWorkspaceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Jetbus Livery Workspace")
        self.resize(780, 410)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Pilih folder hasil ekstraksi SCS terlebih dahulu, lalu material .mat dan tekstur kandidat. "
            "Workspace dibuat terpisah; template sumber tidak diubah dan hasilnya belum menjadi mod SCS siap pakai."
        ))
        form = QFormLayout()
        layout.addLayout(form)
        self.root = self._field(form, "Extracted template folder", "directory")
        self.material = self._field(form, "Material file (.mat)", "material")
        self.texture = self._field(form, "Candidate texture", "texture")
        self.destination = self._field(form, "New workspace folder", "destination")
        self.name = QLineEdit("My Jetbus 5 Livery")
        form.addRow("Project name", self.name)
        self.include_canvas = QCheckBox("Export current editor canvas into workspace as livery_canvas.png")
        self.include_canvas.setChecked(True)
        form.addRow("Canvas export", self.include_canvas)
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

    def _relative_to_root(self, value: str) -> str:
        root_text = self.root.text().strip()
        if not root_text:
            raise ValueError("Pilih extracted template folder terlebih dahulu.")
        try:
            return Path(value).resolve().relative_to(Path(root_text).resolve()).as_posix()
        except ValueError as exc:
            raise ValueError("File material/tekstur harus berada di dalam extracted template folder.") from exc

    def _normalize_resource_fields(self):
        for edit in (self.material, self.texture):
            value = edit.text().strip()
            if value and Path(value).is_absolute():
                edit.setText(self._relative_to_root(value))

    def _browse(self, edit, kind):
        if kind == "directory":
            value = QFileDialog.getExistingDirectory(self, "Select extracted template folder")
            if value:
                self.root.setText(value)
                # Convert previously selected absolute paths when the root is chosen later.
                try:
                    self._normalize_resource_fields()
                except ValueError:
                    pass
                return
        elif kind == "material":
            if not self.root.text().strip():
                QMessageBox.information(self, "Select template first", "Pilih extracted template folder terlebih dahulu.")
                return
            value, _ = QFileDialog.getOpenFileName(
                self, "Select material", self.root.text(), "SCS material (*.mat)"
            )
        elif kind == "texture":
            if not self.root.text().strip():
                QMessageBox.information(self, "Select template first", "Pilih extracted template folder terlebih dahulu.")
                return
            value, _ = QFileDialog.getOpenFileName(
                self, "Select candidate texture", self.root.text(),
                "Textures (*.dds *.tga *.png *.bmp *.jpg *.jpeg)"
            )
        else:
            value = QFileDialog.getExistingDirectory(self, "Select new empty workspace folder")
        if value:
            if kind in {"material", "texture"}:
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
            self._normalize_resource_fields()
            result = create_workspace(
                self.root.text().strip(), self.material.text().strip(), self.texture.text().strip(),
                self.destination.text().strip(), self.name.text()
            )
            if self.include_canvas.isChecked() and self.parent() is not None and hasattr(self.parent(), "composite"):
                canvas_path = Path(self.destination.text().strip()) / "livery_canvas.png"
                if not self.parent().composite().save(str(canvas_path), "PNG"):
                    raise RuntimeError("Workspace dibuat, tetapi canvas PNG gagal disimpan.")
                result["editor_canvas_export"] = canvas_path.name
                result["warnings"].append(
                    "livery_canvas.png is the current editor canvas; confirm UV layout and target texture dimensions before use."
                )
                metadata_path = Path(self.destination.text().strip()) / "skin-project.json"
                metadata_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                readme_path = Path(self.destination.text().strip()) / "README.txt"
                with readme_path.open("a", encoding="utf-8") as stream:
                    stream.write("\nCurrent editor canvas export: livery_canvas.png\n")
            QMessageBox.information(
                self, "Workspace created",
                f"Workspace livery berhasil dibuat:\n{self.destination.text()}\n\n"
                f"Pemeriksaan referensi material: {result['selected_texture_reference_status']}\n"
                f"Referensi tekstur ditemukan: {len(result['matching_material_references'])}\n"
                "Periksa peringatan pada skin-project.json. Canvas editor disimpan terpisah jika opsi export aktif. "
                "Definisi SII dan material SCS belum dibuat."
            )
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Workspace creation failed", str(exc))
