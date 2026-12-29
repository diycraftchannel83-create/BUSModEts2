from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QImage
from PySide6.QtWidgets import QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog, QMessageBox, QDialogButtonBox


class ModelPreview(QWidget):
    """Interactive CPU mesh preview for authorized GLB/glTF/OBJ vehicle models."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.meshes = []
        self.texture = None
        self.yaw = -0.55
        self.pitch = 0.22
        self.zoom = 1.0
        self.last_pos = None
        self.setMinimumSize(700, 560)

    def set_texture(self, image):
        self.texture = image.copy() if image is not None else None
        self.update()

    def load_model(self, path):
        import numpy as np
        import trimesh
        scene = trimesh.load(path, force="scene", process=False)
        meshes = []
        for geometry in scene.geometry.values():
            if hasattr(geometry, "vertices") and hasattr(geometry, "faces") and len(geometry.faces):
                uv = getattr(getattr(geometry, "visual", None), "uv", None)
                meshes.append((np.asarray(geometry.vertices), np.asarray(geometry.faces),
                               None if uv is None else np.asarray(uv)))
        if not meshes:
            raise ValueError("No polygon mesh was found in this model.")
        self.meshes = meshes
        self.update()
        return len(meshes)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#171c24"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.meshes:
            painter.setPen(QColor("#d9e2ef"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Import GLB / glTF / OBJ model\nDrag to rotate • Wheel to zoom")
            return
        import numpy as np
        points = np.concatenate([m[0] for m in self.meshes], axis=0)
        center = (points.min(axis=0) + points.max(axis=0)) / 2.0
        extent = max(float(np.max(points.max(axis=0) - points.min(axis=0))), 1e-5)
        scale = min(self.width(), self.height()) * 0.72 / extent * self.zoom
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        polygons = []
        for vertices, faces, uv in self.meshes:
            v = vertices - center
            x = v[:, 0] * cy - v[:, 1] * sy
            y0 = v[:, 0] * sy + v[:, 1] * cy
            y = y0 * cp - v[:, 2] * sp
            z = y0 * sp + v[:, 2] * cp
            screen = [(self.width()/2 + float(a)*scale, self.height()/2 - float(b)*scale, float(c))
                      for a, b, c in zip(x, y, z)]
            for face in faces:
                tri = [screen[int(idx)] for idx in face[:3]]
                face_color = None
                if self.texture is not None and uv is not None and len(face) >= 3:
                    coords = uv[np.asarray(face[:3], dtype=int)]
                    u = max(0.0, min(1.0, float(coords[:, 0].mean())))
                    v = max(0.0, min(1.0, float(coords[:, 1].mean())))
                    px = min(self.texture.width()-1, int(u * (self.texture.width()-1)))
                    py = min(self.texture.height()-1, int((1.0-v) * (self.texture.height()-1)))
                    face_color = self.texture.pixelColor(px, py)
                polygons.append((sum(p[2] for p in tri)/3.0, tri, face_color))
        polygons.sort(key=lambda item: item[0])
        for depth, tri, face_color in polygons:
            shade = max(65, min(205, int(145 + depth * 24)))
            if face_color is not None and face_color.alpha() > 0:
                painter.setBrush(face_color)
            else:
                painter.setBrush(QColor(shade, min(220, shade+14), min(235, shade+25)))
            painter.setPen(QPen(QColor("#10151d"), 0.6))
            painter.drawPolygon(QPolygonF([QPointF(p[0], p[1]) for p in tri]))
        painter.setPen(QColor("#aebdce"))
        painter.drawText(14, 24, "3D mesh preview • drag to orbit • wheel to zoom")

    def mousePressEvent(self, event):
        self.last_pos = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self.last_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            delta = pos - self.last_pos
            self.yaw += delta.x() * 0.009
            self.pitch = max(-1.45, min(1.45, self.pitch + delta.y() * 0.009))
            self.last_pos = pos
            self.update()

    def mouseReleaseEvent(self, event):
        self.last_pos = None

    def wheelEvent(self, event):
        self.zoom = max(0.2, min(5.0, self.zoom * (1.12 if event.angleDelta().y() > 0 else 0.89)))
        self.update()


class ModelPreviewDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("BUSModEts2 — 3D Model Preview")
        self.resize(980, 720)
        layout = QVBoxLayout(self)
        self.preview = ModelPreview(self)
        layout.addWidget(self.preview)
        row = QHBoxLayout()
        self.info = QLabel("No model loaded.")
        row.addWidget(self.info, 1)
        button = QPushButton("Import 3D Model")
        button.clicked.connect(self.import_model)
        row.addWidget(button)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        row.addWidget(close)
        layout.addLayout(row)

    def set_texture(self, image):
        self.preview.set_texture(image)

    def import_model(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import authorized 3D vehicle model", "",
                                               "3D Models (*.glb *.gltf *.obj *.fbx)")
        if not path:
            return
        try:
            source = Path(path)
            if source.suffix.lower() == ".fbx":
                blender, _ = QFileDialog.getOpenFileName(self, "Select Blender executable for FBX conversion", "",
                                                          "Blender (blender.exe)")
                if not blender:
                    return
                script = Path(__file__).with_name("convert_fbx.py")
                with tempfile.TemporaryDirectory() as tmp:
                    converted = Path(tmp) / "converted_model.glb"
                    result = subprocess.run([blender, "--background", "--python", str(script), "--",
                                             str(source), str(converted)], capture_output=True, text=True)
                    if result.returncode != 0 or not converted.is_file():
                        raise RuntimeError(result.stderr or result.stdout or "FBX conversion failed.")
                    count = self.preview.load_model(str(converted))
            else:
                count = self.preview.load_model(path)
            self.info.setText(f"{source.name} • {count} mesh object(s)")
        except Exception as exc:
            QMessageBox.critical(self, "Model import failed", str(exc))
