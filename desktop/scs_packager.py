from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QFileDialog,
    QHBoxLayout, QMessageBox, QDialogButtonBox, QLabel, QPlainTextEdit
)


class ScsPackagerDialog(QDialog):
    """Preflight and package an already-exported SCS Blender Tools project."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Advanced SCS Package Builder")
        self.resize(820, 560)
        self.repo_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        self.script = self.repo_root / "tools" / "ets2" / "build_scs_mod.py"
        self.validator = self.repo_root / "tools" / "ets2" / "validate_scs_project.py"

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Workflow: validate exported SCS resources → run the official SCS converter → "
            "verify PMD/PMG → create the .scs archive. A generic GLB/OBJ is not a complete "
            "ETS2 vehicle and must first be prepared/exported with SCS Blender Tools."
        ))
        form = QFormLayout()
        layout.addLayout(form)
        self.project = self._field(form, "SCS project base folder", directory=True)
        self.tools = self._field(form, "Official SCS Conversion Tools folder", directory=True)
        self.manifest = self._field(form, "manifest.sii", file=True)
        self.output = self._field(form, "Output .scs file", save=True)
        self.icon = self._field(form, "Mod icon (if manifest references it)", file=True, optional=True)
        self.description = self._field(form, "Description (if manifest references it)", file=True, optional=True)

        layout.addWidget(QLabel(
            "Preflight requires .pim and .pit exports. The final package must contain "
            "converted .pmd and .pmg model resources unless the source is intentionally "
            "a non-model resource pack."
        ))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Validation and packaging results will appear here.")
        layout.addWidget(self.log, 1)

        buttons = QHBoxLayout()
        self.validate_button = QPushButton("Run Preflight")
        self.validate_button.clicked.connect(self.validate)
        buttons.addWidget(self.validate_button)
        self.build_button = QPushButton("Validate and Build SCS")
        self.build_button.clicked.connect(self.build)
        buttons.addWidget(self.build_button)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _field(self, form, label, directory=False, file=False, save=False, optional=False):
        row = QHBoxLayout()
        edit = QLineEdit()
        row.addWidget(edit, 1)
        button = QPushButton("Browse")
        button.clicked.connect(lambda: self._browse(edit, directory, file, save))
        row.addWidget(button)
        if optional:
            edit.setPlaceholderText("Optional unless referenced by manifest.sii")
        form.addRow(label, row)
        return edit

    def _browse(self, edit, directory, file, save):
        if directory:
            value = QFileDialog.getExistingDirectory(self, "Select folder")
        elif save:
            value, _ = QFileDialog.getSaveFileName(
                self, "Save SCS mod", "MyBusLivery.scs", "SCS mod (*.scs)"
            )
        else:
            value, _ = QFileDialog.getOpenFileName(self, "Select file")
        if value:
            edit.setText(value)

    def _inputs(self):
        project = self.project.text().strip()
        manifest = self.manifest.text().strip()
        if not project or not manifest:
            raise ValueError("Select the SCS project folder and manifest.sii first.")
        args = [sys.executable, str(self.validator), "--project-base", project,
                "--manifest", manifest, "--json", str(Path(project) / "busmodets2-preflight.json")]
        if self.icon.text().strip():
            args += ["--icon", self.icon.text().strip()]
        if self.description.text().strip():
            args += ["--description", self.description.text().strip()]
        return args

    def validate(self):
        if not self.validator.is_file():
            QMessageBox.critical(self, "Missing validator", f"Validator not found: {self.validator}")
            return False
        try:
            result = subprocess.run(self._inputs(), capture_output=True, text=True, timeout=90)
            output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
            self.log.setPlainText(output[-30000:] or "Validator returned no report.")
            if result.returncode:
                QMessageBox.warning(self, "Preflight blocked", "Project belum siap. Periksa daftar error pada panel hasil.")
                return False
            return True
        except Exception as exc:
            self.log.setPlainText(str(exc))
            QMessageBox.critical(self, "Validation error", str(exc))
            return False

    def build(self):
        project = self.project.text().strip()
        tools = self.tools.text().strip()
        manifest = self.manifest.text().strip()
        output_path = self.output.text().strip()
        if not all((project, tools, manifest, output_path)):
            QMessageBox.warning(
                self, "Missing input",
                "Select project folder, conversion tools, manifest.sii, and output file."
            )
            return
        if not self.script.is_file():
            QMessageBox.critical(self, "Missing packager", f"Packager script not found: {self.script}")
            return
        if not self.validate():
            return
        args = [sys.executable, str(self.script), "--project-base", project,
                "--conversion-tools", tools, "--manifest", manifest, "--output", output_path]
        if self.icon.text().strip():
            args += ["--icon", self.icon.text().strip()]
        if self.description.text().strip():
            args += ["--description", self.description.text().strip()]
        self.build_button.setEnabled(False)
        self.validate_button.setEnabled(False)
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=660)
            output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
            self.log.setPlainText(output[-30000:] or "Packager returned no console output.")
            if result.returncode:
                QMessageBox.critical(self, "SCS build failed", output[-12000:] or "Packager returned an error.")
            else:
                QMessageBox.information(
                    self, "SCS archive created",
                    "Arsip berhasil dibuat dan CRC diverifikasi. Pengujian di dalam ETS2 tetap diperlukan."
                )
        except subprocess.TimeoutExpired:
            QMessageBox.critical(self, "SCS build timeout", "Packaging exceeded the 660-second dialog timeout.")
        except Exception as exc:
            QMessageBox.critical(self, "SCS build error", str(exc))
        finally:
            self.build_button.setEnabled(True)
            self.validate_button.setEnabled(True)
