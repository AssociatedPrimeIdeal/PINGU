from PySide6 import QtCore, QtWidgets
from vtkmodules.vtkInteractionWidgets import vtkHandleWidget, vtkPointHandleRepresentation3D
import numpy as np
import pyvista as pv

from pingu.core.models import ObjectKind
from pingu.rendering.content import ScalarContentSource
from pingu.rendering.style import pcmra_colormap


class ContentRenderControls(QtWidgets.QGroupBox):
    settingsChanged = QtCore.Signal(dict)
    positionChanged = QtCore.Signal(int, float)
    interactionChanged = QtCore.Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFlat(True)
        self._loading = False
        form = QtWidgets.QFormLayout(self)
        form.setContentsMargins(0, 4, 0, 4)
        self.mode = QtWidgets.QComboBox()
        self.mode.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.mode.setMinimumContentsLength(10)
        for label, value in (("Volume", "composite"), ("Maximum intensity", "maximum"),
                             ("Orthogonal planes", "slices")):
            self.mode.addItem(label, value)
        self.mode.currentIndexChanged.connect(self._changed)
        form.addRow("Render", self.mode)
        self.show_planes = QtWidgets.QPushButton("Show 3 orthogonal planes")
        self.show_planes.clicked.connect(self._show_all_planes)
        form.addRow(self.show_planes)
        self.show_planes.setToolTip("Show all three LR/AP/FH cuts and their 3D drag handles")
        self.cmap = QtWidgets.QComboBox()
        self.cmap.addItems(["gray", "turbo", "RdBu_r", "magma", "viridis", "Reds"])
        self.cmap.currentTextChanged.connect(self._changed)
        form.addRow("Colormap", self.cmap)
        self.planes = []
        self.positions = []
        for axis, label in enumerate(("LR", "AP", "FH")):
            row = QtWidgets.QHBoxLayout()
            checkbox = QtWidgets.QCheckBox(label)
            checkbox.setToolTip("Open this cut directly from Volume/MIP; in cut mode, show or hide it")
            checkbox.toggled.connect(lambda checked, a=axis: self._axis_toggled(a, checked))
            slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(0, 1000)
            slider.setToolTip(f"{label} slice position; moving it from Volume/MIP opens this cut")
            slider.valueChanged.connect(lambda value, a=axis: self._position_changed(a, value))
            slider.sliderPressed.connect(lambda: self.interactionChanged.emit(True))
            slider.sliderReleased.connect(lambda: self.interactionChanged.emit(False))
            row.addWidget(checkbox)
            row.addWidget(slider, 1)
            self.planes.append(checkbox)
            self.positions.append(slider)
            form.addRow(row)
        self.handles = QtWidgets.QCheckBox("Drag colored axes in 3D")
        self.handles.toggled.connect(self._changed)
        form.addRow(self.handles)
        self.threshold = QtWidgets.QDoubleSpinBox()
        self.threshold.setRange(0, 0.99)
        self.threshold.setSingleStep(0.01)
        self.threshold.valueChanged.connect(self._changed)
        form.addRow("Cutoff", self.threshold)
        self.threshold.setToolTip("Make normalized values below this cutoff transparent.")
        self.shade = QtWidgets.QCheckBox("Volume shading")
        self.shade.toggled.connect(self._changed)
        form.addRow(self.shade)
        self.hide()

    def set_object(self, obj, settings=None):
        self._loading = True
        self.setVisible(obj is not None)
        if obj is not None:
            self.mode.setCurrentIndex(max(0, self.mode.findData(settings["mode"])))
            if self.cmap.findText(obj.cmap) < 0:
                self.cmap.addItem(obj.cmap)
            self.cmap.setCurrentText(obj.cmap)
            for axis in range(3):
                self.planes[axis].setChecked(settings["planes"][axis])
                self.positions[axis].setValue(round(1000 * settings["positions"][axis]))
            self.handles.setChecked(settings["handles"])
            self.threshold.setValue(settings["threshold"])
            self.shade.setChecked(settings["shade"])
        self._loading = False
        self._sync_enabled()

    def _sync_enabled(self):
        slices = self.mode.currentData() == "slices"
        for check, slider in zip(self.planes, self.positions):
            check.setEnabled(True)
            slider.setEnabled(not slices or check.isChecked())
        self.handles.setEnabled(slices)
        self.shade.setEnabled(not slices)

    def _activate_planes(self, axis=None):
        self._loading = True
        self.mode.setCurrentIndex(self.mode.findData("slices"))
        for index, check in enumerate(self.planes):
            check.setChecked(axis is None or index == axis)
        self.handles.setChecked(True)
        self._loading = False
        self._changed()

    def _show_all_planes(self):
        self._activate_planes()

    def _axis_toggled(self, axis, checked):
        if self._loading:
            return
        if self.mode.currentData() != "slices":
            self._activate_planes(axis)
        else:
            self._changed()

    def _changed(self, *_):
        self._sync_enabled()
        if self._loading:
            return
        if not any(check.isChecked() for check in self.planes):
            self.planes[0].blockSignals(True)
            self.planes[0].setChecked(True)
            self.planes[0].blockSignals(False)
            self._sync_enabled()
        self.settingsChanged.emit(dict(mode=self.mode.currentData(), cmap=self.cmap.currentText(),
                                       planes=[check.isChecked() for check in self.planes],
                                       handles=self.handles.isChecked(), threshold=self.threshold.value(),
                                       shade=self.shade.isChecked()))

    def _position_changed(self, axis, value):
        if not self._loading:
            if self.mode.currentData() != "slices":
                self._activate_planes(axis)
            self.positionChanged.emit(axis, value / 1000.0)

    def set_positions(self, positions):
        self._loading = True
        for slider, value in zip(self.positions, positions):
            slider.setValue(round(1000 * value))
        self._loading = False


def content_data_key(content):
    return {3: "magnitude_volume", 4: "pcmra_volume"}.get(int(content), f"content_volume_{int(content)}")


class ContentRenderingMixin:
    def _initialize_content_rendering(self):
        self._content_source = ScalarContentSource(self.workspace)
        self._content_widgets = []
        self._content_axis_actors = []
        self._content_widget_uid = None
        self._content_selected_uid = None
        self._content_position_callback = None
        self._content_widget_dragging = False
        self._content_slice_templates = {}

    def _ensure_content_source(self):
        if self._content_source.workspace is not self.workspace:
            self._content_source = ScalarContentSource(self.workspace)
            self._content_slice_templates.clear()
        return self._content_source

    @staticmethod
    def is_content_render(obj):
        key = str(getattr(obj, "data_key", ""))
        return key in {"magnitude_volume", "pcmra_volume"} or key.startswith("content_volume_")

    def content_render_settings(self, data_key):
        content = {"magnitude_volume": 3, "pcmra_volume": 4}.get(data_key)
        if content is None:
            content = int(data_key.rsplit("_", 1)[-1])
        defaults = dict(content=content, mode="composite", planes=[True, True, True],
                        positions=[0.5, 0.5, 0.5], handles=True, threshold=0.05, shade=False,
                        plane_index=None)
        return self.workspace.render_settings.setdefault("content_renders", {}).setdefault(data_key, defaults)

    def add_content_render(self, content, *, plane_index=None):
        self._ensure_content_source()
        key = content_data_key(content)
        cfg = self.content_render_settings(key)
        self._content_source._selected_plane_idx = plane_index
        values, title, style = self._content_source.scalar_volume(self.workspace.current_t, int(content))
        if values is None:
            self.logger("Selected Content has no volume to render")
            return None
        cfg["plane_index"] = plane_index
        obj = next((obj for obj in self.workspace.scene_objects.values() if obj.data_key == key), None)
        if obj is None:
            cmap = pcmra_colormap(self.workspace) if key == "pcmra_volume" else style["cmap"]
            uid = self.workspace.add_object(name=f"{title} · 3D Volume", kind=ObjectKind.AUX,
                                            data_key=key, visible=True, opacity=0.85,
                                            scalars=title, cmap=cmap, dynamic=True)
            obj = self.workspace.scene_objects[uid]
        obj.visible = True
        obj.scalars = title
        if not self.prepare_render_cycles([obj], retry=True):
            return None
        self.readd_object(obj, refresh_scalar_bar=False)
        self.select_content_render(obj.uid)
        getattr(self, "request_render", self.plotter.render)()
        return obj

    def update_content_render(self, uid, **settings):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None or not self.is_content_render(obj):
            return
        self.content_render_settings(obj.data_key).update(settings)
        if "cmap" in settings:
            obj.cmap = settings["cmap"]
        self._clear_content_widgets()
        self.readd_object(obj, refresh_scalar_bar=False)
        self._sync_content_widgets()
        getattr(self, "request_render", self.plotter.render)()

    def _content_slice_dataset(self, key, grid):
        cfg = self.content_render_settings(key)
        if cfg["mode"] != "slices":
            return grid
        shape = np.asarray(grid.dimensions, dtype=int) - 2
        spacing = np.asarray(self.workspace.resolution, dtype=float)
        origin = np.asarray(self.workspace.origin, dtype=float)
        center = origin + np.asarray(cfg["positions"]) * np.maximum(shape - 1, 0) * spacing
        name = grid.active_scalars_name
        dims = tuple(grid.dimensions)
        values = np.asarray(grid.point_data[name]).reshape(dims, order="F")
        points, cells, scalars = [], [], []
        offset = 0
        for axis, enabled in enumerate(cfg["planes"]):
            if not enabled:
                continue
            key = (dims, tuple(grid.spacing), tuple(grid.origin), axis)
            template = self._content_slice_templates.get(key)
            if template is None:
                others = [index for index in range(3) if index != axis]
                a, b = np.meshgrid(np.arange(dims[others[0]]), np.arange(dims[others[1]]), indexing="ij")
                coords = np.zeros((a.size, 3), dtype=float)
                for indices, other in ((a, others[0]), (b, others[1])):
                    coords[:, other] = grid.origin[other] + indices.ravel(order="F") * grid.spacing[other]
                width, height = a.shape
                i = (np.arange(width - 1)[:, None] + width * np.arange(height - 1)[None, :]).ravel()
                faces = np.column_stack((np.full(i.size, 4), i, i + 1, i + 1 + width, i + width))
                template = coords, faces
                if len(self._content_slice_templates) >= 6:
                    self._content_slice_templates.clear()
                self._content_slice_templates[key] = template
            coords, faces = template[0].copy(), template[1].copy()
            coords[:, axis] = center[axis]
            faces[:, 1:] += offset
            offset += len(coords)
            position = 1 + float(cfg["positions"][axis]) * (dims[axis] - 3)
            lower = int(np.floor(position))
            upper = min(lower + 1, dims[axis] - 2)
            weight = np.float32(position - lower)
            index = [slice(None)] * 3
            index[axis] = lower
            cut = values[tuple(index)]
            if weight > 0:
                index[axis] = upper
                cut = (1 - weight) * cut + weight * values[tuple(index)]
            points.append(coords)
            cells.append(faces.ravel())
            scalars.append(cut.ravel(order="F"))
        if not points:
            return None
        result = pv.PolyData(np.concatenate(points), np.concatenate(cells))
        result.point_data[name] = np.concatenate(scalars)
        result.field_data.update(dict(grid.field_data))
        return result

    def _build_content_volume(self, key):
        self._ensure_content_source()
        cfg = self.content_render_settings(key)
        self._content_source._selected_plane_idx = cfg.get("plane_index")
        values, title, style = self._content_source.scalar_volume(self.workspace.current_t, cfg["content"])
        if values is None:
            return None
        def build():
            clean = np.nan_to_num(np.asarray(values, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
            grid = self._voxel_centered_grid(clean, title)
            if style.get("clim") is not None:
                grid.field_data["Content display range"] = style["clim"]
            return grid
        source = self._content_source.frame_source_key(cfg["content"], cfg.get("plane_index"))
        grid = self._cached(key, (self.workspace.current_t, source), build)
        return self._content_slice_dataset(key, grid)

    def select_content_render(self, uid):
        self._content_selected_uid = uid
        self._sync_content_widgets()

    def _clear_content_widgets(self):
        if self._content_widget_dragging:
            self.set_interaction_preview(False, render=False)
        self._content_widget_dragging = False
        for widget, _, _ in self._content_widgets:
            widget.Off()
            widget.RemoveAllObservers()
            widget.SetInteractor(None)
        self._content_widgets.clear()
        for actor in self._content_axis_actors:
            self._detach_actor(actor)
        self._content_axis_actors.clear()
        self._content_widget_uid = None

    def _content_geometry(self, obj):
        shape = self._ensure_content_source()._get_volume_shape()
        if shape is None:
            return None
        spacing = np.asarray(self.workspace.resolution, dtype=float)
        lower = np.asarray(self.workspace.origin, dtype=float)
        span = np.maximum(np.asarray(shape) - 1, 0) * spacing
        return lower, span

    def _sync_content_widgets(self):
        obj = self.workspace.scene_objects.get(self._content_selected_uid)
        enabled = obj is not None and self.is_content_render(obj) and obj.visible
        cfg = self.content_render_settings(obj.data_key) if enabled else None
        enabled = enabled and cfg["mode"] == "slices" and cfg["handles"] and any(cfg["planes"])
        if not enabled:
            self._clear_content_widgets()
            return
        if self._content_widget_uid == obj.uid:
            return
        self._clear_content_widgets()
        geometry = self._content_geometry(obj)
        iren = getattr(self.plotter, "iren", None)
        interactor = getattr(iren, "interactor", iren)
        if geometry is None or interactor is None:
            return
        self._content_widget_uid = obj.uid
        self.plotter._pingu_content_widget_dispatch = self._dispatch_content_widget_event
        lower, span = geometry
        center = lower + np.asarray(cfg["positions"]) * span
        length = max(float(np.max(span)) * 0.15, 1.0)
        renderer = self.plotter.renderer
        if self._selection_on_top(obj.uid):
            self._ensure_scene_layers()
            renderer = self._selection_renderer
        for axis, color in enumerate(("#ff595e", "#63d471", "#4ea8ff")):
            if not cfg["planes"][axis] or span[axis] <= 0:
                continue
            rep = vtkPointHandleRepresentation3D()
            rep.SetHandleSize(13)
            rep.SetTranslationAxis(axis)
            rep.SetRenderer(renderer)
            rep.GetProperty().SetColor(pv.Color(color).float_rgb)
            rep.GetSelectedProperty().SetColor(1, 1, 1)
            widget = vtkHandleWidget()
            widget.SetInteractor(interactor)
            widget.SetDefaultRenderer(renderer)
            widget.SetCurrentRenderer(renderer)
            widget.SetRepresentation(rep)
            widget.AddObserver("InteractionEvent", lambda w, e, a=axis: self._on_content_axis_drag(obj.uid, a, w))
            widget.AddObserver("StartInteractionEvent", lambda w, e: self._content_interaction_state(True))
            widget.AddObserver("EndInteractionEvent", lambda w, e: self._content_interaction_state(False))
            widget.On()
            self._content_widgets.append((widget, rep, axis))
            line = pv.Line(center, center + np.eye(3)[axis] * length)
            actor = self.plotter.add_mesh(self._transform_display_dataset(line), color=color, line_width=4,
                                          lighting=False, pickable=False, render=False, reset_camera=False)
            self._content_axis_actors.append(actor)
            self._place_selected_prop(actor, obj.uid, self.plotter.renderer)
        self._position_content_widgets(obj)

    def _content_interaction_state(self, active):
        self._content_widget_dragging = active
        self.set_interaction_preview(active)
        if not active and self._content_selected_uid in self.workspace.scene_objects:
            self.prepare_render_cycles([self.workspace.scene_objects[self._content_selected_uid]])

    def _dispatch_content_widget_event(self, event):
        if not self._content_widgets:
            return False
        iren = getattr(self.plotter, "iren", None)
        interactor = getattr(iren, "interactor", iren)
        active = self._content_widget_dragging
        if event == "press":
            x, y = interactor.GetEventPosition()
            if not any(rep.ComputeInteractionState(x, y) for _, rep, _ in self._content_widgets):
                return False
            interactor.InvokeEvent("LeftButtonPressEvent")
            return self._content_widget_dragging
        if active:
            interactor.InvokeEvent("MouseMoveEvent" if event == "move" else "LeftButtonReleaseEvent")
        return active

    def _position_content_widgets(self, obj):
        geometry = self._content_geometry(obj)
        if geometry is None:
            return
        lower, span = geometry
        center = lower + np.asarray(self.content_render_settings(obj.data_key)["positions"]) * span
        length = max(float(np.max(span)) * 0.15, 1.0)
        for (_, rep, axis), actor in zip(self._content_widgets, self._content_axis_actors):
            endpoint = center + np.eye(3)[axis] * length
            rep.SetWorldPosition(self.world_to_display_point(endpoint))
            actor.GetMapper().dataset.points[:] = np.stack((self.world_to_display_point(center), self.world_to_display_point(endpoint)))

    def _on_content_axis_drag(self, uid, axis, widget):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None or not obj.visible:
            return
        lower, span = self._content_geometry(obj)
        endpoint = self.display_to_world_point(widget.GetRepresentation().GetWorldPosition())
        length = max(float(np.max(span)) * 0.15, 1.0)
        self.set_content_axis_position(uid, axis, (endpoint[axis] - length - lower[axis]) / max(span[axis], 1e-12))

    def set_content_axis_position(self, uid, axis, fraction):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None or not self.is_content_render(obj):
            return
        cfg = self.content_render_settings(obj.data_key)
        cfg["positions"][axis] = float(np.clip(fraction, 0.0, 1.0))
        if self._content_widget_dragging:
            self._render_cycles.pop(obj.data_key, None)
        else:
            self.prepare_render_cycles([obj])
        self._update_dynamic_object(obj)
        self._position_content_widgets(obj)
        if self._content_position_callback is not None:
            self._content_position_callback(uid, list(cfg["positions"]))
        getattr(self, "request_render", self.plotter.render)()
