from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from model_preview import ModelPreviewDialog
from scs_packager import ScsPackagerDialog
from scs_template_import import ScsTemplateDialog
from skin_workspace_dialog import SkinWorkspaceDialog

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QAction, QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QPushButton, QListWidget, QListWidgetItem, QFileDialog, QColorDialog,
    QSpinBox, QSlider, QLabel, QInputDialog, QMessageBox, QGraphicsView,
    QGraphicsScene, QGraphicsPixmapItem, QCheckBox, QComboBox, QSplitter,
    QToolBar
)


@dataclass
class Layer:
    name: str
    image: QImage
    visible: bool = True
    opacity: int = 100


def blank_image(width: int, height: int) -> QImage:
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    return image


class LiveryCanvas(QGraphicsView):
    def __init__(self, owner: "MainWindow"):
        super().__init__()
        self.owner = owner
        self.scene_obj = QGraphicsScene(self)
        self.setScene(self.scene_obj)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setBackgroundBrush(QColor("#20242b"))
        self.setMinimumSize(640, 560)
        self._drawing = False
        self._last = QPointF()
        self._pixmap_item = QGraphicsPixmapItem()
        self.scene_obj.addItem(self._pixmap_item)
        self.guide_item = QGraphicsPixmapItem()
        self.guide_item.setZValue(10)
        self.scene_obj.addItem(self.guide_item)
        self.refresh()

    def refresh(self):
        merged = self.owner.composite()
        self._pixmap_item.setPixmap(QPixmap.fromImage(merged))
        self._pixmap_item.setZValue(0)
        self.scene_obj.setSceneRect(QRectF(0, 0, merged.width(), merged.height()))
        if self.owner.guide is not None and hasattr(self.owner, "show_guide") and self.owner.show_guide.isChecked():
            guide = self.owner.guide.copy()
            guide.setDevicePixelRatio(1)
            self.guide_item.setPixmap(QPixmap.fromImage(guide))
            self.guide_item.setOpacity(self.owner.guide_opacity.value() / 100.0)
            self.guide_item.setVisible(True)
        else:
            self.guide_item.setVisible(False)
        self.fitInView(self.scene_obj.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.scene_obj.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def _image_pos(self, event):
        return self.mapToScene(event.position().toPoint())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True
            self._last = self._image_pos(event)
            self._paint_segment(self._last, self._last)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drawing and event.buttons() & Qt.MouseButton.LeftButton:
            point = self._image_pos(event)
            self._paint_segment(self._last, point)
            self._last = point
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = False
            self.owner.refresh_layer_list()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _paint_segment(self, start, end):
        layer = self.owner.active_layer()
        if layer is None:
            return
        painter = QPainter(layer.image)
        pen = QPen(self.owner.current_color, self.owner.brush_size.value(),
                   Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawLine(start, end)
        painter.end()
        self.refresh()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BUSModEts2 — Windows Livery Studio")
        self.resize(1440, 900)
        self.width_px, self.height_px = 2048, 2048
        self.layers: list[Layer] = [Layer("Base Paint", blank_image(self.width_px, self.height_px))]
        self.current_color = QColor("#e51d2a")
        self.guide: QImage | None = None
        self._undo_snapshot = None
        self.mesh_texture_overrides = {}

        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(8, 8, 8, 8)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("TOOLS"))
        self.btn_brush = QPushButton("Brush: Paint on canvas")
        self.btn_color = QPushButton("Choose paint color")
        self.btn_text = QPushButton("Add text")
        self.btn_image = QPushButton("Import logo / image")
        self.btn_guide = QPushButton("Load UV Guide")
        self.btn_model = QPushButton("Open 3D Model Preview")
        self.btn_scs_template = QPushButton("Import / Analyze SCS Template")
        self.btn_skin_workspace = QPushButton("Create Livery Workspace")
        self.btn_clear = QPushButton("Clear active layer")
        for button in (self.btn_brush, self.btn_color, self.btn_text, self.btn_image, self.btn_guide, self.btn_model, self.btn_scs_template, self.btn_skin_workspace, self.btn_clear):
            left_layout.addWidget(button)
        left_layout.addWidget(QLabel("Brush size"))
        self.brush_size = QSpinBox()
        self.brush_size.setRange(1, 180)
        self.brush_size.setValue(24)
        left_layout.addWidget(self.brush_size)
        left_layout.addWidget(QLabel("Canvas size"))
        size_row = QHBoxLayout()
        self.canvas_size = QComboBox()
        self.canvas_size.addItems(["2048 x 2048", "4096 x 4096", "1024 x 1024"])
        size_row.addWidget(self.canvas_size)
        self.btn_resize = QPushButton("Apply")
        size_row.addWidget(self.btn_resize)
        left_layout.addLayout(size_row)
        left_layout.addStretch(1)

        center = QWidget()
        center_layout = QVBoxLayout(center)
        self.canvas = LiveryCanvas(self)
        center_layout.addWidget(self.canvas)
        self.status = QLabel("Ready — create your livery on the transparent texture canvas.")
        center_layout.addWidget(self.status)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("LAYERS"))
        self.layer_list = QListWidget()
        right_layout.addWidget(self.layer_list, 1)
        self.btn_add_layer = QPushButton("＋ New blank layer")
        self.btn_up = QPushButton("Move layer up")
        self.btn_down = QPushButton("Move layer down")
        self.btn_delete = QPushButton("Delete layer")
        self.btn_toggle_visibility = QPushButton("Show / hide selected layer")
        for button in (self.btn_add_layer, self.btn_up, self.btn_down, self.btn_delete, self.btn_toggle_visibility):
            right_layout.addWidget(button)
        self.show_guide = QCheckBox("Show UV guide (not exported)")
        right_layout.addWidget(self.show_guide)
        right_layout.addWidget(QLabel("Guide opacity"))
        self.guide_opacity = QSlider(Qt.Orientation.Horizontal)
        self.guide_opacity.setRange(5, 100)
        self.guide_opacity.setValue(55)
        right_layout.addWidget(self.guide_opacity)
        right_layout.addWidget(QLabel("Layer opacity"))
        self.layer_opacity = QSlider(Qt.Orientation.Horizontal)
        self.layer_opacity.setRange(0, 100)
        self.layer_opacity.setValue(100)
        right_layout.addWidget(self.layer_opacity)
        splitter.addWidget(left)
        splitter.addWidget(center)
        splitter.addWidget(right)
        splitter.setSizes([220, 950, 250])
        outer.addWidget(splitter)
        self.setCentralWidget(root)

        self._build_toolbar()
        self.btn_color.clicked.connect(self.choose_color)
        self.btn_text.clicked.connect(self.add_text)
        self.btn_image.clicked.connect(self.import_image)
        self.btn_guide.clicked.connect(self.load_guide)
        self.btn_model.clicked.connect(self.open_model_preview)
        self.btn_scs_template.clicked.connect(self.open_scs_template)
        self.btn_skin_workspace.clicked.connect(self.open_skin_workspace)
        self.btn_clear.clicked.connect(self.clear_layer)
        self.btn_add_layer.clicked.connect(self.add_layer)
        self.btn_up.clicked.connect(lambda: self.move_layer(-1))
        self.btn_down.clicked.connect(lambda: self.move_layer(1))
        self.btn_delete.clicked.connect(self.delete_layer)
        self.btn_toggle_visibility.clicked.connect(self.toggle_layer_visibility)
        self.layer_list.currentRowChanged.connect(self.select_layer)
        self.layer_opacity.valueChanged.connect(self.set_layer_opacity)
        self.show_guide.toggled.connect(self.canvas.refresh)
        self.guide_opacity.valueChanged.connect(self.canvas.refresh)
        self.btn_resize.clicked.connect(self.resize_canvas)
        self.refresh_layer_list()
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #171a20; color: #e8edf4; font-size: 10pt; }
            QPushButton { background: #29313d; border: 1px solid #3c4858; padding: 8px; border-radius: 5px; }
            QPushButton:hover { background: #354254; }
            QListWidget, QSpinBox, QComboBox { background: #202630; border: 1px solid #3c4858; padding: 5px; }
            QSlider::groove:horizontal { background: #3a4655; height: 5px; }
            QSlider::handle:horizontal { background: #55b5e8; width: 13px; margin: -5px 0; border-radius: 6px; }
        """)

    def _build_toolbar(self):
        toolbar = QToolBar("Project")
        self.addToolBar(toolbar)
        for label, slot in [
            ("New", self.new_project), ("Open", self.open_project), ("Save", self.save_project),
            ("Export PNG", self.export_png), ("Export DDS", self.export_dds),
            ("Build SCS (advanced)", self.open_scs_packager)
        ]:
            action = QAction(label, self)
            action.triggered.connect(slot)
            toolbar.addAction(action)

    def active_layer(self):
        row = self.layer_list.currentRow()
        return self.layers[row] if 0 <= row < len(self.layers) else None

    def composite(self):
        result = blank_image(self.width_px, self.height_px)
        painter = QPainter(result)
        for layer in reversed(self.layers):
            if layer.visible:
                painter.setOpacity(layer.opacity / 100.0)
                painter.drawImage(0, 0, layer.image)
        painter.end()
        return result

    def refresh_layer_list(self):
        selected = self.layer_list.currentRow()
        self.layer_list.blockSignals(True)
        self.layer_list.clear()
        for layer in self.layers:
            prefix = "● " if layer.visible else "○ "
            item = QListWidgetItem(prefix + layer.name)
            self.layer_list.addItem(item)
        self.layer_list.blockSignals(False)
        if self.layers:
            self.layer_list.setCurrentRow(max(0, min(selected, len(self.layers) - 1)))
            layer = self.active_layer()
            if layer:
                self.layer_opacity.blockSignals(True)
                self.layer_opacity.setValue(layer.opacity)
                self.layer_opacity.blockSignals(False)
        self.canvas.refresh()

    def select_layer(self, row):
        layer = self.layers[row] if 0 <= row < len(self.layers) else None
        if layer:
            self.layer_opacity.blockSignals(True)
            self.layer_opacity.setValue(layer.opacity)
            self.layer_opacity.blockSignals(False)

    def set_layer_opacity(self, value):
        layer = self.active_layer()
        if layer:
            layer.opacity = value
            self.canvas.refresh()

    def choose_color(self):
        color = QColorDialog.getColor(self.current_color, self, "Choose livery color")
        if color.isValid():
            self.current_color = color
            self.btn_color.setText(f"Paint color: {color.name()}")

    def add_layer(self):
        name, ok = QInputDialog.getText(self, "New layer", "Layer name:", text=f"Layer {len(self.layers) + 1}")
        if ok and name.strip():
            self.layers.insert(0, Layer(name.strip(), blank_image(self.width_px, self.height_px)))
            self.refresh_layer_list()
            self.layer_list.setCurrentRow(0)

    def add_text(self):
        text, ok = QInputDialog.getText(self, "Add text", "Text to place:")
        if not ok or not text:
            return
        layer = self.active_layer()
        if layer is None:
            return
        size, ok = QInputDialog.getInt(self, "Text size", "Font size:", 140, 12, 700)
        if not ok:
            return
        painter = QPainter(layer.image)
        painter.setPen(self.current_color)
        font = QFont("Arial", size, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(QPointF(100, min(self.height_px - 100, self.height_px / 2)), text)
        painter.end()
        self.canvas.refresh()
        self.status.setText("Text added to the active layer.")

    def import_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import logo or image", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        image = QImage(path)
        if image.isNull():
            QMessageBox.warning(self, "Image error", "The selected image could not be opened.")
            return
        layer = self.active_layer()
        if layer is None:
            return
        image = image.scaled(min(self.width_px, 1200), min(self.height_px, 1200),
                             Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        painter = QPainter(layer.image)
        painter.drawImage((self.width_px - image.width()) // 2, (self.height_px - image.height()) // 2, image)
        painter.end()
        self.canvas.refresh()
        self.status.setText(f"Imported: {Path(path).name}")

    def open_model_preview(self, model_path=None):
        dialog = ModelPreviewDialog(self, self.mesh_texture_overrides)
        dialog.set_texture(self.composite())
        if model_path:
            try:
                dialog.load_model_path(model_path)
            except Exception as exc:
                QMessageBox.critical(self, "Model preview failed", str(exc))
                return
        if dialog.exec() == 1:
            self.mesh_texture_overrides = dialog.get_texture_overrides()
            self.status.setText(f"3D preview texture assignments: {len(self.mesh_texture_overrides)} mesh(es). Save project to keep them.")

    def open_scs_packager(self):
        ScsPackagerDialog(self).exec()

    def open_skin_workspace(self):
        dialog = SkinWorkspaceDialog(self)
        dialog.exec()

    def open_scs_template(self):
        ScsTemplateDialog(self).exec()

    def load_guide(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load UV guide", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        image = QImage(path)
        if image.isNull():
            QMessageBox.warning(self, "Guide error", "The UV guide could not be opened.")
            return
        self.guide = image.scaled(self.width_px, self.height_px, Qt.AspectRatioMode.IgnoreAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
        self.show_guide.setChecked(True)
        self.canvas.refresh()
        self.status.setText("UV guide loaded as a non-exported overlay.")

    def clear_layer(self):
        layer = self.active_layer()
        if layer and QMessageBox.question(self, "Clear layer", f"Clear '{layer.name}'?") == QMessageBox.StandardButton.Yes:
            layer.image.fill(Qt.GlobalColor.transparent)
            self.canvas.refresh()

    def move_layer(self, delta):
        row = self.layer_list.currentRow()
        target = row + delta
        if 0 <= row < len(self.layers) and 0 <= target < len(self.layers):
            self.layers[row], self.layers[target] = self.layers[target], self.layers[row]
            self.refresh_layer_list()
            self.layer_list.setCurrentRow(target)

    def toggle_layer_visibility(self):
        layer = self.active_layer()
        if layer:
            layer.visible = not layer.visible
            self.refresh_layer_list()

    def delete_layer(self):
        row = self.layer_list.currentRow()
        if len(self.layers) <= 1 or not 0 <= row < len(self.layers):
            QMessageBox.information(self, "Layer", "At least one layer must remain.")
            return
        del self.layers[row]
        self.refresh_layer_list()

    def resize_canvas(self):
        text = self.canvas_size.currentText().split(" x ")
        width, height = int(text[0]), int(text[1])
        if (width, height) == (self.width_px, self.height_px):
            return
        answer = QMessageBox.question(self, "Resize canvas", "Resize all existing layers to the new dimensions?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        for layer in self.layers:
            layer.image = layer.image.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation)
        self.width_px, self.height_px = width, height
        if self.guide:
            self.guide = self.guide.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio)
        self.canvas.refresh()
        self.status.setText(f"Canvas resized to {width} × {height}.")

    def new_project(self):
        if QMessageBox.question(self, "New project", "Start a new livery project? Unsaved changes will be lost.") != QMessageBox.StandardButton.Yes:
            return
        self.width_px = self.height_px = 2048
        self.layers = [Layer("Base Paint", blank_image(2048, 2048))]
        self.mesh_texture_overrides = {}
        self.guide = None
        self.show_guide.setChecked(False)
        self.refresh_layer_list()

    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save livery project", "NewLivery.bmlivery", "BUSMod Livery (*.bmlivery)")
        if not path:
            return
        if not path.lower().endswith(".bmlivery"):
            path += ".bmlivery"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                metadata = {"version": 2, "width": self.width_px, "height": self.height_px, "layers": [], "mesh_textures": {}}
                with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                    for index, layer in enumerate(self.layers):
                        filename = f"layers/layer_{index:03d}.png"
                        image_path = tmp_path / f"layer_{index:03d}.png"
                        if not layer.image.save(str(image_path), "PNG"):
                            raise RuntimeError("Could not save a layer image.")
                        archive.write(image_path, filename)
                        metadata["layers"].append({"name": layer.name, "file": filename,
                                                   "visible": layer.visible, "opacity": layer.opacity})
                    for index, (mesh_key, image) in enumerate(self.mesh_texture_overrides.items()):
                        if image is None or image.isNull():
                            continue
                        filename = f"mesh_textures/mesh_{index:03d}.png"
                        image_path = tmp_path / f"mesh_{index:03d}.png"
                        if not image.save(str(image_path), "PNG"):
                            raise RuntimeError(f"Could not save texture override for {mesh_key}.")
                        archive.write(image_path, filename)
                        metadata["mesh_textures"][mesh_key] = filename
                    archive.writestr("project.json", json.dumps(metadata, indent=2))
            self.status.setText(f"Project saved: {Path(path).name}")
        except Exception as exc:
            QMessageBox.critical(self, "Save failed", str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open livery project", "", "BUSMod Livery (*.bmlivery)")
        if not path:
            return
        try:
            with zipfile.ZipFile(path, "r") as archive:
                metadata = json.loads(archive.read("project.json"))
                width, height = int(metadata["width"]), int(metadata["height"])
                if not (1 <= width <= 8192 and 1 <= height <= 8192):
                    raise ValueError("Project canvas dimensions are outside the supported 1–8192 range.")
                archive_names = set(archive.namelist())
                loaded_mesh_textures = {}
                for mesh_key, filename in metadata.get("mesh_textures", {}).items():
                    if not isinstance(mesh_key, str) or not isinstance(filename, str):
                        raise ValueError("Invalid mesh texture metadata.")
                    normalized = filename.replace("\\", "/")
                    if normalized.startswith("/") or ".." in normalized.split("/") or normalized not in archive_names:
                        raise ValueError("Unsafe or missing mesh texture entry in project archive.")
                    image = QImage.fromData(archive.read(normalized), "PNG")
                    if image.isNull():
                        raise ValueError(f"Invalid mesh texture image for {mesh_key}.")
                    loaded_mesh_textures[mesh_key] = image
                loaded = []
                for entry in metadata["layers"]:
                    data = archive.read(entry["file"])
                    image = QImage.fromData(data, "PNG")
                    if image.isNull():
                        raise ValueError(f"Invalid image in layer: {entry['name']}")
                    loaded.append(Layer(entry["name"], image, bool(entry.get("visible", True)),
                                        int(entry.get("opacity", 100))))
            if not loaded:
                raise ValueError("Project contains no layers.")
            self.width_px, self.height_px, self.layers = width, height, loaded
            self.mesh_texture_overrides = loaded_mesh_textures
            self.guide = None
            self.show_guide.setChecked(False)
            self.refresh_layer_list()
            self.status.setText(f"Project opened: {Path(path).name}")
        except Exception as exc:
            QMessageBox.critical(self, "Open failed", str(exc))

    def export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export livery PNG", "livery_2048.png", "PNG Image (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        if self.composite().save(path, "PNG"):
            self.status.setText(f"PNG exported: {path}")
            QMessageBox.information(self, "Export complete", "Livery texture exported. The UV guide was not included.")
        else:
            QMessageBox.critical(self, "Export failed", "Could not write the PNG file.")

    def export_dds(self):
        texconv, _ = QFileDialog.getOpenFileName(self, "Select DirectXTex texconv.exe", "", "texconv.exe (texconv.exe)")
        if not texconv:
            return
        fmt, ok = QInputDialog.getItem(self, "DDS format", "Choose format (must match the target material):",
                                       ["BC3_UNORM", "BC1_UNORM", "BC7_UNORM", "R8G8B8A8_UNORM"], 0, False)
        if not ok:
            return
        output_dir = QFileDialog.getExistingDirectory(self, "Choose DDS output folder")
        if not output_dir:
            return
        try:
            with tempfile.TemporaryDirectory() as tmp:
                source = str(Path(tmp) / "livery_export.png")
                if not self.composite().save(source, "PNG"):
                    raise RuntimeError("Could not create the temporary livery texture.")
                result = subprocess.run([texconv, "-f", fmt, "-o", output_dir, source],
                                        capture_output=True, text=True, check=False)
                if result.returncode != 0:
                    raise RuntimeError(result.stderr or result.stdout or f"texconv exit code {result.returncode}")
            self.status.setText(f"DDS exported to {output_dir}")
            QMessageBox.information(self, "DDS export", "Current livery layers were converted to DDS. Confirm format and dimensions against the vehicle's skin profile.")
        except Exception as exc:
            QMessageBox.critical(self, "DDS export failed", str(exc))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("BUSModEts2 Livery Studio")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
