from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)


class ModelPreview(QWidget):
    """Lightweight CPU mesh preview with per-mesh texture overrides."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.meshes = []
        self.texture = None
        self.mesh_textures = {}
        self.mesh_keys = []
        self.yaw = -0.55
        self.pitch = 0.22
        self.zoom = 1.0
        self.last_pos = None
        self.setMinimumSize(700, 560)

    def set_texture(self, image):
        self.texture = image.copy() if image is not None else None
        self.update()

    def set_mesh_texture(self, mesh_index, image):
        if image is None or image.isNull():
            self.mesh_textures.pop(mesh_index, None)
        else:
            self.mesh_textures[mesh_index] = image.copy()
        self.update()

    def load_model(self, path):
        import numpy as np
        import trimesh

        scene = trimesh.load(path, force="scene", process=False)
        meshes = []
        # dump() applies each scene-node transform to its mesh instance.
        for geometry in scene.dump(concatenate=False):
            if not (hasattr(geometry, "vertices") and hasattr(geometry, "faces") and len(geometry.faces)):
                continue
            visual = getattr(geometry, "visual", None)
            uv = getattr(visual, "uv", None)
            metadata = getattr(geometry, "metadata", {}) or {}
            name = str(metadata.get("name") or getattr(geometry, "name", "") or f"Mesh {len(meshes) + 1}")
            meshes.append((
                np.asarray(geometry.vertices),
                np.asarray(geometry.faces),
                None if uv is None else np.asarray(uv),
                name,
            ))
        if not meshes:
            raise ValueError("No polygon mesh was found in this model.")
        self.meshes = meshes
        counts = {}
        self.mesh_keys = []
        for mesh in meshes:
            name = mesh[3]
            counts[name] = counts.get(name, 0) + 1
            self.mesh_keys.append(f"{name}#{counts[name]}")
        self.mesh_textures.clear()
        self.update()
        return len(meshes)

    @staticmethod
    def _texture_array(image, np):
        if image is None or image.isNull():
            return None
        qimg = image.convertToFormat(QImage.Format.Format_RGBA8888)
        return np.frombuffer(bytes(qimg.bits()), dtype=np.uint8).reshape(
            qimg.height(), qimg.width(), 4
        ).copy()

    def paintEvent(self, event):
        import numpy as np
        from PIL import Image

        width, height = max(1, self.width()), max(1, self.height())
        background = np.full((height, width, 3), (23, 28, 36), dtype=np.uint8)
        depth_buffer = np.full((height, width), -np.inf, dtype=np.float32)

        if not self.meshes:
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor("#171c24"))
            painter.setPen(QColor("#d9e2ef"))
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter,
                "Import GLB / glTF / OBJ model\\nDrag to rotate • Wheel to zoom",
            )
            return

        all_vertices = np.concatenate([mesh[0] for mesh in self.meshes], axis=0)
        center = (all_vertices.min(axis=0) + all_vertices.max(axis=0)) / 2.0
        extent = max(float(np.max(all_vertices.max(axis=0) - all_vertices.min(axis=0))), 1e-5)
        scale = min(width, height) * 0.72 / extent * self.zoom
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)

        for mesh_index, (vertices, faces, uv, mesh_name) in enumerate(self.meshes):
            active_texture = self.mesh_textures.get(mesh_index, self.texture)
            texture_pixels = self._texture_array(active_texture, np)
            local = vertices - center
            rx = local[:, 0] * cy - local[:, 1] * sy
            ry0 = local[:, 0] * sy + local[:, 1] * cy
            ry = ry0 * cp - local[:, 2] * sp
            rz = ry0 * sp + local[:, 2] * cp
            projected = np.column_stack((
                width * 0.5 + rx * scale,
                height * 0.5 - ry * scale,
                rz,
            ))
            has_uv = texture_pixels is not None and uv is not None and len(uv) == len(vertices)

            for face in faces:
                indices = np.asarray(face[:3], dtype=np.int64)
                tri = projected[indices]
                min_x = max(0, int(math.floor(float(tri[:, 0].min()))))
                max_x = min(width - 1, int(math.ceil(float(tri[:, 0].max()))))
                min_y = max(0, int(math.floor(float(tri[:, 1].min()))))
                max_y = min(height - 1, int(math.ceil(float(tri[:, 1].max()))))
                if min_x > max_x or min_y > max_y:
                    continue

                x0, y0 = tri[0, 0], tri[0, 1]
                x1, y1 = tri[1, 0], tri[1, 1]
                x2, y2 = tri[2, 0], tri[2, 1]
                denominator = (y1-y2)*(x0-x2) + (x2-x1)*(y0-y2)
                if abs(float(denominator)) < 1e-9:
                    continue

                grid_x, grid_y = np.meshgrid(
                    np.arange(min_x, max_x + 1, dtype=np.float32) + 0.5,
                    np.arange(min_y, max_y + 1, dtype=np.float32) + 0.5,
                )
                w0 = ((y1-y2)*(grid_x-x2) + (x2-x1)*(grid_y-y2)) / denominator
                w1 = ((y2-y0)*(grid_x-x2) + (x0-x2)*(grid_y-y2)) / denominator
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                if not inside.any():
                    continue

                z = w0 * tri[0, 2] + w1 * tri[1, 2] + w2 * tri[2, 2]
                depth_region = depth_buffer[min_y:max_y+1, min_x:max_x+1]
                visible = inside & (z > depth_region)
                if not visible.any():
                    continue

                region = background[min_y:max_y+1, min_x:max_x+1]
                if has_uv:
                    tri_uv = np.asarray(uv[indices], dtype=np.float32)
                    tex_u = w0 * tri_uv[0, 0] + w1 * tri_uv[1, 0] + w2 * tri_uv[2, 0]
                    tex_v = w0 * tri_uv[0, 1] + w1 * tri_uv[1, 1] + w2 * tri_uv[2, 1]
                    tex_h, tex_w = texture_pixels.shape[:2]
                    sample_x = np.floor(np.mod(tex_u, 1.0) * tex_w).astype(np.int64) % tex_w
                    sample_y = np.floor((1.0 - np.mod(tex_v, 1.0)) * tex_h).astype(np.int64) % tex_h
                    sampled = texture_pixels[sample_y, sample_x, :3]
                    region[visible] = sampled[visible]
                else:
                    normal = np.cross(tri[1, :3] - tri[0, :3], tri[2, :3] - tri[0, :3])
                    light = abs(float(normal[2])) / max(float(np.linalg.norm(normal)), 1e-8)
                    shade = int(78 + light * 105)
                    region[visible] = (shade, min(220, shade + 14), min(235, shade + 25))
                depth_region[visible] = z[visible]

        rendered = Image.fromarray(background, mode="RGB")
        frame = QImage(rendered.tobytes(), width, height, width * 3, QImage.Format.Format_RGB888).copy()
        painter = QPainter(self)
        painter.drawImage(0, 0, frame)
        painter.setPen(QColor("#d9e2ef"))
        painter.drawText(14, 24, "Per-mesh UV texture preview • drag to orbit • wheel to zoom")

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
    def __init__(self, parent=None, texture_overrides=None):
        super().__init__(parent)
        self.texture_overrides = {key: image.copy() for key, image in (texture_overrides or {}).items() if image is not None and not image.isNull()}
        self.setWindowTitle("BUSModEts2 — 3D Model Preview")
        self.resize(1020, 800)
        layout = QVBoxLayout(self)
        self.preview = ModelPreview(self)
        layout.addWidget(self.preview, 1)
        layout.addWidget(QLabel("MODEL PARTS — select a mesh to assign its own texture"))
        self.mesh_list = QListWidget()
        self.mesh_list.setMaximumHeight(135)
        layout.addWidget(self.mesh_list)

        row = QHBoxLayout()
        self.info = QLabel("No model loaded.")
        row.addWidget(self.info, 1)
        import_button = QPushButton("Import 3D Model")
        import_button.clicked.connect(self.import_model)
        row.addWidget(import_button)
        assign_button = QPushButton("Assign texture to selected mesh")
        assign_button.clicked.connect(self.assign_mesh_texture)
        row.addWidget(assign_button)
        clear_button = QPushButton("Use canvas texture")
        clear_button.clicked.connect(self.clear_mesh_texture)
        row.addWidget(clear_button)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)

    def set_texture(self, image):
        self.preview.set_texture(image)

    def get_texture_overrides(self):
        return {key: image.copy() for key, image in self.texture_overrides.items()}

    def assign_mesh_texture(self):
        index = self.mesh_list.currentRow()
        if index < 0:
            QMessageBox.information(self, "Select mesh", "Select a model part first.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Assign texture to selected mesh", "",
            "Textures (*.png *.jpg *.jpeg *.webp *.bmp *.tga)",
        )
        if not path:
            return
        image = QImage(path)
        if image.isNull():
            QMessageBox.warning(self, "Texture error", "The selected texture could not be opened.")
            return
        key = self.preview.mesh_keys[index]
        self.preview.set_mesh_texture(index, image)
        self.texture_overrides[key] = image.copy()
        self.mesh_list.item(index).setText(f"{self.preview.meshes[index][3]} — {Path(path).name}")

    def clear_mesh_texture(self):
        index = self.mesh_list.currentRow()
        if index < 0:
            return
        self.preview.set_mesh_texture(index, None)
        self.texture_overrides.pop(self.preview.mesh_keys[index], None)
        self.mesh_list.item(index).setText(self.preview.meshes[index][3])

    def load_model_path(self, path):
        source = Path(path)
        if not source.is_file():
            raise FileNotFoundError(f"Model file not found: {source}")
        if source.suffix.lower() == ".fbx":
            blender, _ = QFileDialog.getOpenFileName(
                self, "Select Blender executable for FBX conversion", "", "Blender (blender.exe)",
            )
            if not blender:
                return
            script = Path(__file__).with_name("convert_fbx.py")
            with tempfile.TemporaryDirectory() as tmp:
                converted = Path(tmp) / "converted_model.glb"
                result = subprocess.run(
                    [blender, "--background", "--python", str(script), "--", str(source), str(converted)],
                    capture_output=True, text=True,
                )
                if result.returncode != 0 or not converted.is_file():
                    raise RuntimeError(result.stderr or result.stdout or "FBX conversion failed.")
                count = self.preview.load_model(str(converted))
        else:
            count = self.preview.load_model(str(source))
        self.mesh_list.clear()
        for index, mesh in enumerate(self.preview.meshes):
            key = self.preview.mesh_keys[index]
            self.mesh_list.addItem(QListWidgetItem(mesh[3]))
            if key in self.texture_overrides:
                self.preview.set_mesh_texture(index, self.texture_overrides[key])
        if self.mesh_list.count():
            self.mesh_list.setCurrentRow(0)
        self.info.setText(f"{source.name} • {count} mesh object(s)")
        return count

    def import_model(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import authorized 3D vehicle model", "",
            "3D Models (*.glb *.gltf *.obj *.fbx)",
        )
        if not path:
            return
        try:
            self.load_model_path(path)
        except Exception as exc:
            QMessageBox.critical(self, "Model import failed", str(exc))
