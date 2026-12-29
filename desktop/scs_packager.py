from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QFileDialog,
    QHBoxLayout, QMessageBox, QDialogButtonBox, QLabel
)


class ScsPackagerDialog(QDialog):
    """GUI front-end for the repository's official SCS Conversion Tools wrapper."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Advanced SCS Package Builder")
        self.resize(760, 360)
        self.repo_root = Path(__file__).resolve().parent.parent
        self.script = self.repo_root / "tools" / "ets2" / "build_scs_mod.py"
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "This packages an already-exported SCS Blender Tools project. "
            "It does not convert a generic GLB into a complete ETS2 vehicle by itself."
        ))
        form = QFormLayout()
        layout.addLayout(form)
        self.project = self._field(form, "SCS project base folder", directory=True)
        self.tools = self._field(form, "Official SCS Conversion Tools folder", directory=True)
        self.manifest = self._field(form, "manifest.sii", file=True)
        self.output = self._field(form, "Output .scs file", save=True)
        self.icon = self._field(form, "Optional mod icon", file=True, optional=True)
        self.description = self._field(form, "Optional description", file=True, optional=True)
        layout.addWidget(QLabel("Required: exported SCS intermediate resources, valid manifest.sii, and official convert.cmd."))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        run = QPushButton("Validate and Build SCS")
        run.clicked.connect(self.build)
        layout.addWidget(run)

    def _field(self, form, label, directory=False, file=False, save=False, optional=False):
        row = QHBoxLayout()
        edit = QLineEdit()
        row.addWidget(edit, 1)
        button = QPushButton("Browse")
        button.clicked.connect(lambda: self._browse(edit, directory, file, save))
        row.addWidget(button)
        if optional:
            edit.setPlaceholderText("Optional")
        form.addRow(label, row)
        return edit

    def _browse(self, edit, directory, file, save):
        if directory:
            value = QFileDialog.getExistingDirectory(self, "Select folder")
        elif save:
            value, _ = QFileDialog.getSaveFileName(self, "Save SCS mod", "MyBusLivery.scs", "SCS mod (*.scs)")
        else:
            value, _ = QFileDialog.getOpenFileName(self, "Select file")
        if value:
            edit.setText(value)

    def build(self):
        required = [self.project.text().strip(), self.tools.text().strip(),
                    self.manifest.text().strip(), self.output.text().strip()]
        if not all(required):
            QMessageBox.warning(self, "Missing input", "Select project folder, conversion tools, manifest.sii, and output file.")
            return
        if not self.script.is_file():
            QMessageBox.critical(self, "Missing packager", f"Repository packager script not found: {self.script}")
            return
        args = [sys.executable, str(self.script), "--project-base", required[0],
                "--conversion-tools", required[1], "--manifest", required[2], "--output", required[3]]
        if self.icon.text().strip():
            args += ["--icon", self.icon.text().strip()]
        if self.description.text().strip():
            args += ["--description", self.description.text().strip()]
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=660)
            output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
            if result.returncode:
                QMessageBox.critical(self, "SCS build failed", output[-12000:] or "Packager returned an error.")
            else:
                QMessageBox.information(self, "SCS build complete", output[-12000:] or "SCS archive created.")
        except subprocess.TimeoutExpired:
            QMessageBox.critical(self, "SCS build timeout", "Packaging exceeded the desktop dialog timeout.")
        except Exception as exc:
            QMessageBox.critical(self, "SCS build error", str(exc))
