from .theme import semantic_button
from ..rendering.content import ScalarContentSource, available_content_keys, content_label
from pingu.runtime.resources import ByteLRUCache
import copy
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
import pyqtgraph as pg
from matplotlib.path import Path
from scipy.ndimage import (
    binary_fill_holes,
    gaussian_filter,
)

from ..algorithms.metrics import _build_plane_slice_region, _resolve_plane_roi_frame, _target_label_for_plane
from pingu.algorithms.geometry import _build_branch_grid, _extract_surface
from pingu.ui.editing.contours import (
    Livewire, finish_anchored_contour, new_contour_from_stroke, polygon_area,
    replace_contour_segment, spline_contour,
)
from pingu.ui.display.label_colors import label_color
from pingu.ui.display.slice_view import PLANE_SPECS, SliceView, make_colormap, make_label_overlay, plane_orientation_labels
from pingu.algorithms.flow.display import trace_planar_streamlines, project_streamline_slab, limit_polyline_length
from pingu.algorithms.flow.display import clip_flow_lines
from pingu.ui.display.viewer_display import OrthoDisplayMixin
from pingu.ui.display.plane_slices import PlaneSliceMixin


class ContourPhaseScope(QtWidgets.QWidget):
    toggled = QtCore.Signal(bool)

    def __init__(self):
        super().__init__()
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        group = QtWidgets.QButtonGroup(self)
        self.current = QtWidgets.QRadioButton("Current phase")
        self.all = QtWidgets.QRadioButton("All phases")
        for button in (self.current, self.all):
            row.addWidget(button)
            group.addButton(button)
        self.all.toggled.connect(self.toggled)
        self.current.setChecked(True)

    def setChecked(self, all_phases):
        (self.all if all_phases else self.current).setChecked(True)

    def isChecked(self):
        return self.all.isChecked()


class ReorderableSliceContainer(QtWidgets.QWidget):

    orderChanged = QtCore.Signal(list)

    def __init__(self, views, order=None, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.locked = False
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.vertical = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.lower = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        for split in (self.vertical, self.lower):
            split.setChildrenCollapsible(False)
            split.setHandleWidth(6)
        layout.addWidget(self.vertical)
        self.vertical.addWidget(self.lower)
        self._views = dict(views)
        self._order = []
        self._pinned_first = None
        self._plane_review = False
        self._maximized = None
        self._drag_name = None
        self._drag_start = None
        for name, view in self._views.items():
            view.setProperty("slice_name", str(name))
            view.title_label.setProperty("slice_name", str(name))
            view.title_label.installEventFilter(self)
        self.set_order(order or list(self._views), emit=False)
        self.vertical.setSizes([520,340])
        self.lower.setSizes([360,360])

    def order(self):
        return list(self._order)

    def set_order(self, order, *, emit=True):
        if self.locked:
            return
        normalized = list(dict.fromkeys(str(name) for name in order or [] if str(name) in self._views))
        normalized.extend(name for name in self._views if name not in normalized)
        if self._pinned_first in normalized:
            normalized.remove(self._pinned_first)
            normalized.insert(0, self._pinned_first)
        self._order = normalized
        self._layout_views()
        if emit:
            self.orderChanged.emit(self.order())

    def set_pinned_first(self, name=None):
        self._pinned_first = str(name) if name in self._views else None
        self.set_order(self._order, emit=False)

    def set_plane_review(self, enabled):
        if self._plane_review != enabled:
            self._plane_review = enabled
            self._layout_views()

    @property
    def plane_review(self):
        return self._plane_review

    def set_maximized(self, name):
        self._maximized = name
        self._layout_views()

    def _layout_views(self):
        widths, heights = self.lower.sizes(), self.vertical.sizes()
        for index, name in enumerate(self._order):
            view = self._views[name]
            target, position = (self.vertical, 0) if index == 0 else (self.lower, index-1)
            if target.indexOf(view) != position:
                target.insertWidget(position, view)
            view.setVisible(self._maximized in {None, name})
        self.lower.setVisible(self._maximized != self._order[0])
        for splitter, sizes in ((self.lower, widths), (self.vertical, heights)):
            if len(sizes) == 2 and all(sizes):
                splitter.setSizes(sizes)
            for index in range(1, splitter.count()):
                splitter.handle(index).setEnabled(not self.locked)

    def eventFilter(self, watched, event):
        if self.locked:
            return False
        if event.type() == QtCore.QEvent.Type.MouseButtonPress and event.button() == QtCore.Qt.MouseButton.LeftButton:
            name = watched.property("slice_name") or getattr(watched.parentWidget(), "property", lambda *_: None)("slice_name")
            if name:
                self._drag_name = str(name)
                self._drag_start = event.position().toPoint()
        elif event.type() == QtCore.QEvent.Type.MouseMove and event.buttons() & QtCore.Qt.MouseButton.LeftButton:
            if self._drag_name and self._drag_start is not None:
                if (event.position().toPoint() - self._drag_start).manhattanLength() >= QtWidgets.QApplication.startDragDistance():
                    drag_name = self._drag_name
                    self._drag_name = None
                    self._drag_start = None
                    drag = QtGui.QDrag(self)
                    mime = QtCore.QMimeData()
                    mime.setData("application/x-pingu-slice", drag_name.encode("utf-8"))
                    drag.setMimeData(mime)
                    drag.exec(QtCore.Qt.DropAction.MoveAction)
                    return True
        elif event.type() in (QtCore.QEvent.Type.MouseButtonRelease, QtCore.QEvent.Type.Leave):
            self._drag_name = None
            self._drag_start = None
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event):
        if not self.locked and event.mimeData().hasFormat("application/x-pingu-slice"):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if self.locked or not event.mimeData().hasFormat("application/x-pingu-slice"):
            event.ignore()
            return
        name = bytes(event.mimeData().data("application/x-pingu-slice")).decode("utf-8")
        if name not in self._order:
            event.ignore()
            return
        point = event.position().toPoint()
        target = len(self._order)
        for index, item_name in enumerate(self._order):
            view = self._views[item_name]
            rect = QtCore.QRect(view.mapTo(self, QtCore.QPoint()), view.size())
            if (rect.contains(point) if self._plane_review else point.y() < rect.center().y()):
                target = index
                break
        updated = list(self._order)
        updated.remove(name)
        updated.insert(min(target, len(updated)), name)
        self.set_order(updated)
        event.acceptProposedAction()


class OrthoViewer(PlaneSliceMixin, OrthoDisplayMixin, QtWidgets.QWidget):
    timeStepRequested = QtCore.Signal(int)
    planeRoiChanged = QtCore.Signal(int)
    planeRoiEditStarted = QtCore.Signal(int)
    planeRoiEditFinished = QtCore.Signal(int, bool)
    contentRenderRequested = QtCore.Signal(int)
    sharedImageStyleChanged = QtCore.Signal(dict)
    planeStepRequested = QtCore.Signal(str, int)
    planeTranslationStarted = QtCore.Signal(str)
    planeTranslationChanged = QtCore.Signal(str, float, float)
    planeTranslationFinished = QtCore.Signal(str)
    planeRotationStarted = QtCore.Signal(str)
    planeRotationChanged = QtCore.Signal(str, float)
    planeRotationFinished = QtCore.Signal(str)

    def __init__(self, workspace, parent=None):
        super().__init__(parent)
        self.workspace = workspace
        self._selected_plane_idx = None
        self._plane_rotation_enabled = False
        self.show_plane_metric_summary = True
        self._plane_browse_offsets = dict.fromkeys(("axial", "coronal", "sagittal"), 0.0)
        self._plane_rotation_reference = None
        self._plane_reference_bases = None
        self._plane_reference_fov = None
        self._plane_reference_id = None
        self._plane_gesture_active = False
        self._plane_translation_reference = None
        self._draft_plane_basis = None
        self._cache = {}
        from pingu.ui.display.gpu_sampling import CudaSliceSampler
        self._gpu_slice_sampler = CudaSliceSampler()
        self._overlay_rgba_cache = ByteLRUCache(64 * 1024 ** 2)
        self._playback_active = False
        self._pending_cursor = None
        self._cursor_refresh_timer = QtCore.QTimer(self)
        self._cursor_refresh_timer.setSingleShot(True)
        self._cursor_refresh_timer.setInterval(24)
        self._cursor_refresh_timer.timeout.connect(self._apply_pending_cursor)
        self._manual_levels = None
        self._current_volume = None
        self._current_title = ""
        self._updating_colorbar = False
        self._maximized_view = None
        self._slice_keys = {}
        self._colorbar_state = None
        self._noise_overlay_visible = False
        self._noise_overlay_opacity = 0.35
        self._streamline_cache = {}
        self._plane_region_surface_cache = {}
        self._contour_stroke = []
        self._contour_anchors = []
        self._livewire_segments = []
        self._livewire = None
        self._spline_drag_index = None
        self._edit_boundary = None
        self._edit_boundary_ready = False
        self._contour_display_override = None
        settings = QtCore.QSettings("PINGU", "PINGU")
        self._plane_display_smoothing_sigma = float(settings.value("plane/display_smoothing_sigma", 0.8))
        self._plane_display_smoothing_points = int(settings.value("plane/display_smoothing_points", 8))
        self._contour_snap_distance_mm = float(
            np.clip(float(settings.value("plane/contour_snap_distance_mm", 0.0)), 0.0, 50.0)
        )
        self._slice_default_view_fraction = float(
            np.clip(float(settings.value("plane/slice_default_view_fraction", 0.5)), 0.1, 1.0)
        )
        self._plane_roi_undo = []
        self._roi_transaction = None
        self._plane_roi_redo = []
        self._plane_roi_workspace = workspace
        self._plane_roi_planes = tuple(workspace.planes)
        self._initialize_display_settings()
        self._build_ui()
        self._sync_display_legacy_controls()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)

        ctrl = QtWidgets.QHBoxLayout()
        self.combo_content = QtWidgets.QComboBox()
        self.combo_content.setMinimumWidth(140)
        self.combo_content.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.combo_content.setMinimumContentsLength(12)
        self.combo_content.setPlaceholderText("Load data to view content")
        self.combo_content.currentIndexChanged.connect(self._on_content_changed)
        ctrl.addWidget(QtWidgets.QLabel("Content:"))
        ctrl.addWidget(self.combo_content, 1)
        self.btn_render_content = QtWidgets.QPushButton("3D Render")
        self.btn_render_content.setToolTip("Add this Content as a 3D Volume in Browser")
        self.btn_render_content.clicked.connect(lambda: self.contentRenderRequested.emit(int(self.combo_content.currentData())))
        ctrl.addWidget(self.btn_render_content)
        self._refresh_content_choices()
        self.btn_segmentation_overlay = QtWidgets.QCheckBox("Seg")
        self.btn_segmentation_overlay.setChecked(self.display_state()["segmentation"]["visible"])
        self.btn_segmentation_overlay.setToolTip("Show 2D segmentation overlay")
        self.btn_segmentation_overlay.toggled.connect(self._on_segmentation_display_toggled)
        self.slider_overlay_opacity = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_overlay_opacity.setRange(0, 100)
        self.slider_overlay_opacity.setFixedWidth(78)
        self.slider_overlay_opacity.setToolTip("Segmentation overlay opacity")
        self.slider_overlay_opacity.valueChanged.connect(self._on_overlay_opacity_changed)
        self.slider_overlay_opacity.setParent(self)
        self.slider_overlay_opacity.hide()
        self.label_overlay_opacity = QtWidgets.QLabel("35%")
        self.label_overlay_opacity.setMinimumWidth(34)
        self.label_overlay_opacity.setParent(self)
        self.label_overlay_opacity.hide()
        self.btn_noise_overlay = QtWidgets.QCheckBox("Noise mask")
        self.btn_noise_overlay.setChecked(False)
        self.btn_noise_overlay.setToolTip("Show excluded voxels (weak signal or unstable velocity) in red on orthogonal slices")
        self.btn_noise_overlay.toggled.connect(self._on_noise_overlay_toggled)
        self.slider_noise_overlay_opacity = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_noise_overlay_opacity.setRange(0, 100)
        self.slider_noise_overlay_opacity.setFixedWidth(78)
        self.slider_noise_overlay_opacity.setToolTip("Noise mask overlay opacity")
        self.slider_noise_overlay_opacity.setValue(0)
        self.slider_noise_overlay_opacity.valueChanged.connect(self._on_noise_overlay_opacity_changed)
        self.slider_noise_overlay_opacity.setParent(self)
        self.slider_noise_overlay_opacity.hide()
        self.label_noise_overlay_opacity = QtWidgets.QLabel("0%")
        self.label_noise_overlay_opacity.setMinimumWidth(34)
        self.label_noise_overlay_opacity.setParent(self)
        self.label_noise_overlay_opacity.hide()
        self.btn_reset_views = QtWidgets.QPushButton()
        self.btn_reset_views.setIcon(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_BrowserReload)
        )
        self.btn_reset_views.setToolTip("Reset slice zoom and display range (R)")
        self.btn_reset_views.setProperty("role", "icon")
        self.btn_reset_views.clicked.connect(self._reset_views)
        ctrl.addWidget(self.btn_reset_views)
        self.btn_display_settings = QtWidgets.QToolButton()
        self.btn_display_settings.setText("Display")
        self.btn_display_settings.setToolTip("Viewer Display Settings")
        self.btn_display_settings.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_FileDialogDetailedView))
        self.btn_display_settings.clicked.connect(self.open_display_settings)
        ctrl.addWidget(self.btn_display_settings)
        self.btn_edit_contour = QtWidgets.QToolButton()
        self.btn_edit_contour.setText("Edit contour")
        self.btn_edit_contour.setCheckable(True)
        self.btn_edit_contour.setEnabled(False)
        self.btn_edit_contour.toggled.connect(self._toggle_plane_roi_editor)
        self.combo_contour_tool = QtWidgets.QComboBox()
        self.combo_contour_tool.setAccessibleName("Contour tool")
        for mode in ("Freehand", "Spline", "Livewire"):
            self.combo_contour_tool.addItem(mode, mode.lower())
        self.combo_contour_tool.setToolTip(
            "Freehand: drag. Spline and Livewire: click to set anchors, then click the first anchor to close."
        )
        self.combo_contour_tool.currentIndexChanged.connect(self._contour_tool_changed)
        self.check_roi_all_frames = ContourPhaseScope()
        self.check_roi_all_frames.setChecked(True)
        self.check_roi_all_frames.setToolTip(
            "Current phase edits this phase. Missing phases may reuse this contour. "
            "All phases copies the drawn contour to every phase of this plane. "
            "Position and orientation apply to the full cycle."
        )
        self.check_roi_all_frames.toggled.connect(self._on_roi_scope_changed)
        self.btn_undo_plane_roi = QtWidgets.QToolButton()
        self.btn_undo_plane_roi.setText("Undo")
        self.btn_undo_plane_roi.clicked.connect(self._undo_plane_roi)
        self.btn_redo_plane_roi = QtWidgets.QToolButton()
        self.btn_redo_plane_roi.setText("Redo")
        self.btn_redo_plane_roi.clicked.connect(self._redo_plane_roi)
        self.btn_reset_plane_roi = QtWidgets.QToolButton()
        self.btn_reset_plane_roi.setText("Reset contour")
        self.btn_reset_plane_roi.setToolTip("Remove contour edits in the selected scope")
        self.btn_reset_plane_roi.clicked.connect(self._reset_plane_roi)
        self.btn_track_plane_roi = QtWidgets.QToolButton()
        self.btn_track_plane_roi.setText("Track phases")
        self.btn_track_plane_roi.setToolTip("Follow the current ROI through the cardiac cycle using magnitude images.")
        self.btn_track_plane_roi.clicked.connect(self._request_track_plane_roi)
        self.btn_apply_plane_roi = semantic_button(QtWidgets.QToolButton(), "apply")
        self.btn_apply_plane_roi.setText("Apply ROI")
        self.btn_apply_plane_roi.clicked.connect(self._apply_plane_roi)
        self.btn_cancel_plane_roi = semantic_button(QtWidgets.QToolButton(), "cancel")
        self.btn_cancel_plane_roi.setText("Cancel ROI / Esc")
        self.btn_cancel_plane_roi.clicked.connect(self._cancel_plane_roi)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        streamline_controls = QtWidgets.QGridLayout()
        self.check_planar_streamlines = QtWidgets.QCheckBox("2D streamlines")
        self.check_planar_streamlines.setToolTip("Integrate in-plane velocity; configure speed or fixed colors in Display → Flow")
        self.check_projected_streamlines = QtWidgets.QCheckBox("3D projection")
        self.check_projected_streamlines.setToolTip("Clip generated 3D streamlines to a nearby slab, then project onto the slice")
        self.label_streamline_status = QtWidgets.QLabel()
        self.label_streamline_status.setWordWrap(True)
        streamline_controls.addWidget(self.btn_segmentation_overlay, 0, 0)
        streamline_controls.addWidget(self.btn_noise_overlay, 0, 1)
        streamline_controls.addWidget(self.check_planar_streamlines, 0, 2)
        streamline_controls.addWidget(self.check_projected_streamlines, 0, 3)
        streamline_controls.addWidget(self.label_streamline_status, 1, 0, 1, 4)
        self.spin_streamline_density = QtWidgets.QDoubleSpinBox()
        self.spin_streamline_density.setRange(0.25, 3.0)
        self.spin_streamline_density.setSingleStep(0.25)
        self.spin_streamline_density.setValue(1.0)
        self.spin_streamline_density.setToolTip("2D seed density; 3D projection uses the existing 3D seeds")
        self.spin_streamline_slab = QtWidgets.QDoubleSpinBox()
        self.spin_streamline_slab.setRange(0.1, 100.0)
        self.spin_streamline_slab.setSingleStep(0.5)
        self.spin_streamline_slab.setValue(3.0)
        self.spin_streamline_slab.setSuffix(" mm")
        self.spin_streamline_slab.setToolTip("Full slab thickness, centered on each displayed slice")
        self.slider_streamline_opacity = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_streamline_opacity.setRange(0, 100)
        self.slider_streamline_opacity.setValue(85)
        self.slider_streamline_opacity.setToolTip("Opacity of both streamline overlays")
        for widget in (self.spin_streamline_density, self.spin_streamline_slab, self.slider_streamline_opacity):
            widget.setParent(self)
            widget.hide()
        layout.addLayout(streamline_controls)
        for check in (self.check_planar_streamlines, self.check_projected_streamlines):
            check.toggled.connect(self._on_streamline_display_changed)
        self.spin_streamline_density.valueChanged.connect(self._on_streamline_display_changed)
        self.spin_streamline_slab.valueChanged.connect(self._on_streamline_display_changed)
        self.slider_streamline_opacity.valueChanged.connect(self._on_streamline_opacity_changed)
        self._sync_streamline_controls()

        self.contour_controls = QtWidgets.QWidget()
        contour_layout = QtWidgets.QVBoxLayout(self.contour_controls)
        contour_layout.setContentsMargins(0, 0, 0, 0)
        contour_layout.addWidget(self.btn_edit_contour)
        self.roi_edit_tools = QtWidgets.QWidget()
        contour_ctrl = QtWidgets.QGridLayout(self.roi_edit_tools)
        contour_ctrl.setContentsMargins(0, 0, 0, 0)
        contour_ctrl.addWidget(self.btn_undo_plane_roi, 0, 0)
        contour_ctrl.addWidget(self.btn_redo_plane_roi, 0, 1)
        self.contour_options = QtWidgets.QToolButton()
        self.contour_options.setText("Contour tools")
        self.contour_options.setCheckable(True)
        self.contour_options.setArrowType(QtCore.Qt.RightArrow)
        self.contour_options.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        contour_ctrl.addWidget(self.contour_options, 5, 0, 1, 3)
        options = QtWidgets.QWidget()
        options_layout = QtWidgets.QGridLayout(options)
        options_layout.setContentsMargins(0, 0, 0, 0)
        options_layout.addWidget(self.combo_contour_tool, 0, 0, 1, 2)
        options_layout.addWidget(self.btn_reset_plane_roi, 1, 0)
        options_layout.addWidget(self.btn_track_plane_roi, 1, 1)
        contour_ctrl.addWidget(options, 6, 0, 1, 3)
        self.contour_options.toggled.connect(options.setVisible)
        self.contour_options.toggled.connect(lambda on: self.contour_options.setArrowType(
            QtCore.Qt.DownArrow if on else QtCore.Qt.RightArrow))
        options.hide()
        contour_ctrl.addWidget(self.check_roi_all_frames, 4, 0, 1, 3)
        contour_ctrl.addWidget(self.btn_apply_plane_roi, 2, 0, 1, 2)
        contour_ctrl.addWidget(self.btn_cancel_plane_roi, 2, 2)
        self.btn_track_plane_roi.hide()
        self.btn_apply_plane_roi.hide()
        self.btn_cancel_plane_roi.hide()
        contour_layout.addWidget(self.roi_edit_tools)
        self.roi_edit_tools.hide()
        self.contour_controls.hide()
        layout.addWidget(self.contour_controls)

        slider_layout = QtWidgets.QHBoxLayout()
        self.slider_x = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_y = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_z = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.label_x = QtWidgets.QLabel("LR:0")
        self.label_y = QtWidgets.QLabel("AP:0")
        self.label_z = QtWidgets.QLabel("FH:0")
        for lbl, sl in [(self.label_x, self.slider_x), (self.label_y, self.slider_y), (self.label_z, self.slider_z)]:
            sl.setRange(0, 0)
            sl.setTracking(False)
            sl.valueChanged.connect(self._on_slider_changed)
            slider_layout.addWidget(lbl)
            slider_layout.addWidget(sl)
        layout.addLayout(slider_layout)

        self.label_value = QtWidgets.QLabel("Voxel: -   Value: -")
        self.label_plane_metric = QtWidgets.QLabel("Flow —")
        self.label_plane_metric.setTextFormat(QtCore.Qt.PlainText)
        self.label_value.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
        values = QtWidgets.QHBoxLayout()
        values.addWidget(self.label_value, 1)
        values.addWidget(self.label_plane_metric)
        layout.addLayout(values)
        self.slice_views = {name: SliceView(name, self) for name in PLANE_SPECS}
        for view in self.slice_views.values():
            view.set_default_view_fraction(self._slice_default_view_fraction)
        stored_order = str(self.display_state()["view"]["order"])
        order = [name for name in stored_order.split(",") if name]
        self.view_grid = ReorderableSliceContainer(self.slice_views, order=order or list(self.slice_views))
        self.view_grid.orderChanged.connect(self._on_slice_order_changed)
        layout.addWidget(self.view_grid, 1)

        self.colorbar_widget = pg.GraphicsLayoutWidget()
        self.colorbar_widget.setBackground(self.palette().color(QtGui.QPalette.Window))
        self.colorbar_widget.setMinimumWidth(210)
        self.colorbar_widget.setMaximumWidth(510)
        self.colorbar_widget.ci.layout.setContentsMargins(10, 1, 10, 1)
        self.colorbar_widget.setToolTip("Right-click for slice color limits and colormap")
        self.colorbar_widget.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.colorbar_widget.customContextMenuRequested.connect(self._show_slice_colorbar_menu)
        self.colorbar_item = pg.ColorBarItem(
            values=(0.0, 1.0),
            width=18,
            colorMap=make_colormap("gray"),
            interactive=True,
            colorMapMenu=False,
            orientation="horizontal",
            pen=pg.mkPen(None),
        )
        self.colorbar_widget.addItem(self.colorbar_item)
        self.colorbar_item.sigLevelsChanged.connect(self._on_colorbar_levels_changed)
        self._velocity_colorbar_layout = QtWidgets.QGridLayout()
        self._velocity_colorbar_layout.addWidget(self.colorbar_widget, 0, 0, 1, 2, QtCore.Qt.AlignHCenter)
        layout.addLayout(self._velocity_colorbar_layout)

        self.slice_views["axial"].view_box.contourEditRequested.connect(self._draw_on_selected_plane)
        for view in self.slice_views.values():
            view.view_box.planeTranslationStarted.connect(self.planeTranslationStarted)
            view.view_box.planeTranslationChanged.connect(self.planeTranslationChanged)
            view.view_box.planeTranslationFinished.connect(self.planeTranslationFinished)
            view.view_box.planeRotationStarted.connect(self.planeRotationStarted)
            view.view_box.planeRotationChanged.connect(self.planeRotationChanged)
            view.view_box.planeRotationFinished.connect(self.planeRotationFinished)
            view.cursorRequested.connect(self._on_slice_cursor_requested)
            view.view_box.sigRangeChanged.connect(lambda *_args, name=view.spec.name: self._link_slice_range(name))
            view.hoverMoved.connect(self._on_slice_hovered)
            view.sliceStepRequested.connect(self._on_slice_step_requested)
            view.windowLevelDragged.connect(self._adjust_window_level)
            view.viewDoubleClicked.connect(self._toggle_maximized_view)
            view.contourStrokeStarted.connect(self._on_contour_stroke_started)
            view.contourStrokeMoved.connect(self._on_contour_stroke_moved)
            view.contourStrokeFinished.connect(self._on_contour_stroke_finished)

        plane_slice = self.slice_views["axial"]
        plane_slice.contourPointClicked.connect(self._on_contour_point_clicked)
        plane_slice.contourPointHovered.connect(self._on_livewire_cursor)
        plane_slice.contourAnchorDragged.connect(self._on_spline_anchor_dragged)
        plane_slice.contourAnchorUndoRequested.connect(self._undo_contour_anchor)

        self._reset_shortcut = QtGui.QShortcut(QtGui.QKeySequence("R"), self)
        self._reset_shortcut.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._reset_shortcut.activated.connect(self._reset_views)
        self._previous_shortcut = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_Left), self
        )
        self._previous_shortcut.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._previous_shortcut.activated.connect(lambda: self.timeStepRequested.emit(-1))
        self._next_shortcut = QtGui.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key.Key_Right), self
        )
        self._next_shortcut.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._next_shortcut.activated.connect(lambda: self.timeStepRequested.emit(1))

    def set_plane_rotation_enabled(self, enabled):
        self._plane_rotation_enabled = bool(enabled)
        if not enabled:
            self._plane_gesture_active = False
            self._plane_rotation_reference = None
            self._plane_translation_reference = None
            self._plane_reference_bases = self._plane_reference_fov = self._plane_reference_id = None
        else:
            self._ensure_plane_edit_reference()
        for name, view in self.slice_views.items():
            view.set_plane_translation(enabled)
            view.set_plane_rotation(enabled and name != "axial")

    def _plane_view_bases(self, normal):
        u, v = self._plane_axes(normal)
        bases = {"axial": (u, v), "coronal": (v, normal), "sagittal": (u, normal)}
        if self._plane_rotation_enabled and self._plane_reference_bases is not None:
            bases.update(self._plane_reference_bases)
        return bases

    def _ensure_plane_edit_reference(self):
        index = self._selected_plane_idx
        if not self._plane_rotation_enabled or index is None or not 0 <= index < len(self.workspace.planes):
            return
        plane = self.workspace.planes[index]
        if self._plane_reference_id == plane.plane_id:
            return
        self._plane_reference_bases = self._plane_reference_fov = None
        normal = np.asarray(plane.normal, dtype=float).copy()
        normal /= np.linalg.norm(normal)
        u, v = self._plane_axes(normal)
        self._plane_reference_fov = self._plane_orthogonal_geometry(plane, self.workspace.current_t)[1]
        self._plane_reference_bases = {"coronal": (v.copy(), normal.copy()),
                                       "sagittal": (u.copy(), normal.copy())}
        self._plane_reference_id = plane.plane_id

    def _update_plane_reference_guides(self, name, plane):
        from pingu.ui.panels.plane_slice_controls import SLICE_LINK_COLORS
        controls = self.slice_views[name].plane_controls
        if not self._plane_rotation_enabled or self._plane_reference_bases is None:
            controls.set_reference_guides([])
            return
        horizontal, vertical = self._plane_view_bases(plane.normal)[name]
        view_normal = np.cross(horizontal, vertical)
        guides = []
        for target, (first, second) in self._plane_reference_bases.items():
            if target == name:
                continue
            direction = np.cross(view_normal, np.cross(first, second))
            x, y = np.dot(direction, horizontal), np.dot(direction, vertical)
            if np.hypot(x, y) > 1e-8:
                guides.append((float(np.degrees(np.arctan2(y, x))), SLICE_LINK_COLORS[target]))
        controls.set_reference_guides(guides)

    def _on_slice_order_changed(self, order):
        if self._selected_plane_idx is not None and 0 <= int(self._selected_plane_idx) < len(self.workspace.planes):
            return
        self._save_slice_order(order)

    def _save_slice_order(self, order):
        self.workspace.render_settings["viewer_display"]["view"]["order"] = ",".join(order)
        self._sync_display_panel()
        QtCore.QSettings("PINGU", "PINGU").setValue(
            "ortho/slice_order", ",".join(str(name) for name in order)
        )

    def _sync_plane_view_order(self, *, force=False):
        has_plane = self._selected_plane_idx is not None and 0 <= int(self._selected_plane_idx) < len(self.workspace.planes)
        if self.view_grid.locked:
            return
        pinned = "axial" if has_plane else None
        if not force and self.view_grid._pinned_first == pinned:
            return
        self.view_grid.set_pinned_first(pinned)
        if not has_plane:
            self.view_grid.set_order(self.display_state()["view"]["order"].split(","), emit=False)

    def set_plane_review(self, enabled):
        if self.view_grid.plane_review == enabled:
            return
        self.view_grid.set_plane_review(enabled)
        if enabled and self._maximized_view is not None:
            self._toggle_maximized_view(self._maximized_view)
        self.refresh(update_plane=False)

    def set_playback_active(self, active):
        self._playback_active = bool(active)

    def _plane_voxel(self, plane, h, v):
        shape = self._get_volume_shape()
        if shape is None:
            return None
        if self._selected_plane_idx is not None and 0 <= int(self._selected_plane_idx) < len(self.workspace.planes):
            selected = self.workspace.planes[int(self._selected_plane_idx)]
            normal = np.asarray(selected.normal, dtype=float).reshape(3).copy()
            normal /= np.linalg.norm(normal) + 1e-12
            bases = self._plane_view_bases(normal)
            horizontal, vertical = bases[plane]
            view = self.slice_views[plane]
            offset_h = view._sample_origin[0] + int(h) * view._spacing[0]
            offset_v = view._sample_origin[1] + int(v) * view._spacing[1]
            point = (
                np.asarray(selected.center, dtype=float).reshape(3)
                + self._view_slice_offset(plane)
                + offset_h * horizontal
                + offset_v * vertical
            )
            voxel = np.rint(point / (self._get_resolution() + 1e-12)).astype(int)
            return tuple(int(np.clip(voxel[axis], 0, shape[axis] - 1)) for axis in range(3))
        cx, cy, cz = self.slider_x.value(), self.slider_y.value(), self.slider_z.value()
        if plane == "axial":
            return int(h), int(v), cz
        if plane == "coronal":
            return int(h), cy, int(v)
        if plane == "sagittal":
            return cx, int(h), int(v)
        return None

    def _on_slice_cursor_requested(self, plane, h, v):
        voxel = self._plane_voxel(plane, h, v)
        if voxel is not None:
            self._set_cursor(*voxel)

    def _on_slice_hovered(self, plane, h, v):
        voxel = self._plane_voxel(plane, h, v)
        if voxel is None or self._current_volume is None:
            return
        try:
            value = float(self._current_volume[voxel])
            self.label_value.setText(
                f"Voxel (LR, AP, FH): {tuple(int(x) for x in voxel)}   {self._current_title}: {value:.6g}"
            )
        except Exception:
            pass

    def _view_slice_direction(self, name):
        plane = self.workspace.planes[int(self._selected_plane_idx)]
        horizontal, vertical = self._plane_view_bases(plane.normal)[name]
        direction = np.cross(horizontal, vertical)
        return direction / max(float(np.linalg.norm(direction)), 1e-12)

    def _view_slice_offset(self, name):
        return self._plane_browse_offsets[name] * self._view_slice_direction(name)

    def _on_slice_step_requested(self, plane, delta):
        shape = self._get_volume_shape()
        if shape is None or not delta or self._roi_transaction is not None:
            return
        if self._selected_plane_idx is not None:
            if self._plane_rotation_enabled:
                self.planeStepRequested.emit(plane, int(delta))
            else:
                selected = self.workspace.planes[int(self._selected_plane_idx)]
                direction = self._view_slice_direction(plane)
                step = 1.0 / max(float(np.linalg.norm(direction / self._get_resolution())), 1e-12)
                center = np.asarray(selected.center, float)
                upper = (np.asarray(shape[:3])-1) * self._get_resolution()
                limits = [(min(-c/d, (u-c)/d), max(-c/d, (u-c)/d))
                          for c, u, d in zip(center, upper, direction) if abs(d) > 1e-10]
                lower, upper = max(v[0] for v in limits), min(v[1] for v in limits)
                if lower <= upper:
                    self._plane_browse_offsets[plane] = float(np.clip(
                        self._plane_browse_offsets[plane] + int(delta)*step, lower, upper))
                    self.refresh(update_plane=False)
            return
        cursor = [self.slider_x.value(), self.slider_y.value(), self.slider_z.value()]
        axis = PLANE_SPECS[plane].fixed_axis
        cursor[axis] = int(np.clip(cursor[axis] + int(delta), 0, shape[axis] - 1))
        self._set_cursor(*cursor)

    def _set_cursor(self, x, y, z, *, refresh=True):
        self.slider_x.blockSignals(True)
        self.slider_y.blockSignals(True)
        self.slider_z.blockSignals(True)
        self.slider_x.setValue(int(x))
        self.slider_y.setValue(int(y))
        self.slider_z.setValue(int(z))
        self.slider_x.blockSignals(False)
        self.slider_y.blockSignals(False)
        self.slider_z.blockSignals(False)
        self._update_labels()
        self.workspace.ortho_cursor = np.array([int(x), int(y), int(z)], dtype=int)
        if refresh:
            self.refresh(update_plane=False)

    def _plane_intersection_for_slice(self, plane, fixed_axis, fixed_index, shape, resolution):
        normal = np.asarray(plane.normal, dtype=float).reshape(3).copy()
        norm = float(np.linalg.norm(normal))
        if norm <= 1e-12:
            return None
        normal /= norm
        origin = np.asarray(getattr(self.workspace, "origin", np.zeros(3)), dtype=float).reshape(3)
        center = np.asarray(plane.center, dtype=float).reshape(3) + origin
        axes = [axis for axis in range(3) if axis != int(fixed_axis)]
        fixed_value = float(origin[int(fixed_axis)]) + float(fixed_index) * float(resolution[int(fixed_axis)])
        rhs = float(np.dot(normal, center)) - float(normal[int(fixed_axis)]) * fixed_value
        a, b = float(normal[axes[0]]), float(normal[axes[1]])
        if abs(a) + abs(b) < 1e-10:
            return None
        bounds = [
            (
                float(origin[axis]) - 0.5 * float(resolution[axis]),
                float(origin[axis]) + (int(shape[axis]) - 0.5) * float(resolution[axis]),
            )
            for axis in axes
        ]
        points = []
        for value in bounds[0]:
            if abs(b) > 1e-10:
                other = (rhs - a * value) / b
                if bounds[1][0] - 1e-6 <= other <= bounds[1][1] + 1e-6:
                    point = np.zeros(3, dtype=float)
                    point[int(fixed_axis)] = fixed_value
                    point[axes[0]] = value
                    point[axes[1]] = other
                    points.append(point)
        for value in bounds[1]:
            if abs(a) > 1e-10:
                other = (rhs - b * value) / a
                if bounds[0][0] - 1e-6 <= other <= bounds[0][1] + 1e-6:
                    point = np.zeros(3, dtype=float)
                    point[int(fixed_axis)] = fixed_value
                    point[axes[0]] = other
                    point[axes[1]] = value
                    points.append(point)
        unique = []
        for point in points:
            if not any(float(np.linalg.norm(point - old)) < 1e-5 for old in unique):
                unique.append(point)
        if len(unique) < 2:
            return None
        first, second = max(
            ((one, two) for i, one in enumerate(unique) for two in unique[i + 1:]),
            key=lambda pair: float(np.linalg.norm(pair[0] - pair[1])),
        )
        return [
            [float(first[axis] - origin[axis]) for axis in axes],
            [float(second[axis] - origin[axis]) for axis in axes],
        ]

    def update_slider_ranges(self):
        self._refresh_content_choices()
        shape = self._get_volume_shape()
        if shape is None:
            return
        self._slice_keys.clear()
        self._colorbar_state = None
        self.slider_x.blockSignals(True)
        self.slider_y.blockSignals(True)
        self.slider_z.blockSignals(True)
        self.slider_x.setRange(0, max(0, shape[0] - 1))
        self.slider_y.setRange(0, max(0, shape[1] - 1))
        self.slider_z.setRange(0, max(0, shape[2] - 1))
        self.slider_x.setValue(min(shape[0] // 2, self.slider_x.maximum()))
        self.slider_y.setValue(min(shape[1] // 2, self.slider_y.maximum()))
        self.slider_z.setValue(min(shape[2] // 2, self.slider_z.maximum()))
        self.slider_x.blockSignals(False)
        self.slider_y.blockSignals(False)
        self.slider_z.blockSignals(False)
        self._update_labels()
        self.workspace.ortho_cursor = np.array([self.slider_x.value(), self.slider_y.value(), self.slider_z.value()], dtype=int)
        self.refresh(update_plane=False)

    def _get_volume_shape(self):
        ws = self.workspace
        if ws.flow_raw is not None and ws.flow_raw.ndim == 5:
            return ws.flow_raw.shape[:3]
        if ws.mag_raw is not None and ws.mag_raw.ndim == 4:
            return ws.mag_raw.shape[:3]
        display_labels = self._display_labels_source()
        if display_labels is not None:
            return display_labels.shape[:3]
        if ws.segmask_3d is not None:
            return ws.segmask_3d.shape[:3]
        return None

    def _update_labels(self):
        self.label_x.setText(f"LR:{self.slider_x.value()}")
        self.label_y.setText(f"AP:{self.slider_y.value()}")
        self.label_z.setText(f"FH:{self.slider_z.value()}")

    def _on_slider_changed(self, _):
        self._update_labels()
        self._pending_cursor = np.array(
            [self.slider_x.value(), self.slider_y.value(), self.slider_z.value()],
            dtype=int,
        )
        self._cursor_refresh_timer.start()

    def _apply_pending_cursor(self):
        if self._pending_cursor is None:
            return
        cursor = np.asarray(self._pending_cursor, dtype=int)
        self._pending_cursor = None
        self.workspace.ortho_cursor = cursor.copy()
        self.refresh()

    def _on_content_changed(self, _):
        self._discard_anchored_contour()
        cfg = self.display_state()["image"]
        self._manual_levels = (cfg["low"], cfg["high"]) if cfg["range_mode"] == "manual" else None
        self.refresh(update_plane=False)

    def _stop_plane_roi_editor(self):
        if self._roi_transaction is not None:
            if self._unified_plane_session() is not None:
                self._roi_transaction = None
            else:
                self._cancel_plane_roi()
        self.roi_edit_tools.hide()
        self._contour_stroke = []
        self._discard_anchored_contour()
        self._edit_boundary = None
        self._edit_boundary_ready = False
        for view in self.slice_views.values():
            view.set_contour_editing(False)
            view.clear_contour_draft()
        if hasattr(self, "btn_edit_contour"):
            self.btn_edit_contour.blockSignals(True)
            self.btn_edit_contour.setChecked(False)
            self.btn_edit_contour.blockSignals(False)
        self._sync_velocity_colorbars()

    def _draw_on_selected_plane(self):
        parent = self.window()
        if (self._selected_plane_idx is not None and self.btn_edit_contour.isEnabled()
                and not self._playback_active and abs(self._plane_browse_offsets["axial"]) < 1e-8
                and getattr(parent, "_edit_mode", None) is None
                and getattr(parent, "_plane_edit_session", None) is None):
            if hasattr(parent, "tree_objects") and len(parent.tree_objects.selectedItems()) > 1:
                return
            self.btn_edit_contour.setChecked(True)

    def _toggle_plane_roi_editor(self, checked):
        parent = self.window()
        if hasattr(parent, '_toggle_plane_contour_tool'):
            parent._toggle_plane_contour_tool(checked)
            return
        if not checked:
            self._stop_plane_roi_editor()
            return
        plane_idx = self._selected_plane_idx
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            self._stop_plane_roi_editor()
            return

        if abs(self._plane_browse_offsets["axial"]) > 1e-8:
            self._stop_plane_roi_editor()
            self._show_contour_message("Return to the selected measurement slice (0 mm) to draw its contour.")
            return
        plane = self.workspace.planes[int(plane_idx)]
        parent = self.window()
        if getattr(parent, "_plane_edit_session", None):
            parent._finalize_plane_drag(int(plane_idx), calculate=False)
            if parent._plane_edit_session is not None:
                self._stop_plane_roi_editor()
                return
        jobs = getattr(parent, "_plane_jobs", None)
        if jobs is not None:
            jobs.cancel()
        if self._roi_transaction is None:
            self.planeRoiEditStarted.emit(int(plane_idx))
            self._roi_transaction = (plane, copy.deepcopy(self._snapshot_plane_roi(plane)))
            self._roi_edit_frame = int(self.workspace.current_t)
            self._roi_scope_base = copy.deepcopy(plane.roi_edit_operations)
            plane.placement["_roi_draft"] = True
            self._plane_roi_undo.clear()
            self._plane_roi_redo.clear()
            self.btn_apply_plane_roi.show()
            self.btn_cancel_plane_roi.show()

        self.roi_edit_tools.show()
        self._contour_tool_changed()
        self._edit_boundary = self._current_edit_boundary()
        self._edit_boundary_ready = True
        self._prewarm_contour_support_mesh(plane_idx, self._edit_boundary)

    def _unified_plane_session(self):
        parent = self.window()
        session = getattr(parent, '_plane_edit_session', None)
        return parent if session is not None and session['index'] == self._selected_plane_idx else None

    def _record_roi_draft(self, index, before):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._record_plane_roi_draft()
        else:
            self._plane_roi_undo.append((int(index), before))
            self._plane_roi_redo.clear()

    def _contour_basis_points(self, points, plane, *, to_display):
        points = np.asarray(points, dtype=float).reshape(-1, 2)
        display = self._plane_axes(plane.normal)
        canonical = self._canonical_plane_axes(plane.normal)
        source, target = (canonical, display) if to_display else (display, canonical)
        source = tuple(axis / np.linalg.norm(axis) for axis in source)
        target = tuple(axis / np.linalg.norm(axis) for axis in target)
        if all(np.allclose(a, b, rtol=0, atol=1e-12) for a, b in zip(source, target)):
            return points.copy()
        matrix = np.array([[np.dot(source[0], target[0]), np.dot(source[0], target[1])],
                           [np.dot(source[1], target[0]), np.dot(source[1], target[1])]])
        return points @ matrix

    def _prewarm_contour_support_mesh(self, plane_idx, boundary):
        metrics = getattr(self.workspace.derived, "plane_metrics", []) or []
        if not (len(metrics) == len(self.workspace.planes) and bool(metrics[int(plane_idx)])):
            return
        polygon = np.asarray(boundary, dtype=float).reshape(-1, 2) if boundary is not None else np.empty((0, 2))
        if len(polygon) < 3 or self._analysis_segmentation_inputs()[0] is None:
            return
        try:
            mask = np.asarray(self._analysis_segmentation_inputs()[0], dtype=bool)
            t = int(self.workspace.current_t)
            mask_t = mask[..., t] if mask.ndim == 4 else mask
            plane = copy.copy(self.workspace.planes[int(plane_idx)])
            plane.roi_edit_operations = {"0": [{"mode": "replace", "polygon": polygon.tolist()}]}
            _build_plane_slice_region(
                mask_t,
                plane,
                self._analysis_segmentation_inputs()[3],
                self.workspace.origin,
                select_connected=True,
                frame_index=0, voxel_centered=self.workspace.segmentation_analysis_binary is not None,
            )
        except Exception:
            return

    def _contour_spacing(self):
        return max(float(np.min(self._get_resolution())) * 0.75, 0.25)

    def _sync_roi_edit_phase(self):
        if self._roi_transaction is None or self._roi_edit_frame == int(self.workspace.current_t):
            return
        plane, _original = self._roi_transaction
        self._roi_edit_frame = int(self.workspace.current_t)
        self._roi_scope_base = copy.deepcopy(plane.roi_edit_operations)
        self._contour_stroke = []
        self._discard_anchored_contour()
        self._contour_display_override = self._edit_boundary = None
        self._edit_boundary_ready = False
        for view in self.slice_views.values():
            view.clear_contour_draft()

    def _contour_tool_changed(self, *_args):
        self._contour_stroke = []
        self._discard_anchored_contour()
        active = self._roi_transaction is not None
        mode = self.combo_contour_tool.currentData()
        self.slice_views["axial"].clear_contour_draft()
        self.slice_views["axial"].set_contour_editing(active, mode)
        self._sync_streamline_controls()
        self._sync_velocity_colorbars()
        if active and mode == "freehand":
            self._show_contour_message("Drag on the measurement slice to draw a loop or replace a boundary segment.")
        if active and mode != "freehand":
            self._show_contour_message("Click to place anchors. Click the first anchor or double-click to close.")

    def _show_contour_message(self, message):
        status_bar = getattr(self.window(), "statusBar", None)
        if status_bar is not None:
            status_bar().showMessage(message, 4500)

    def _discard_anchored_contour(self):
        if not self._contour_anchors:
            return False
        self._contour_anchors.clear()
        self._livewire_segments.clear()
        self._livewire = None
        self._spline_drag_index = None
        self.slice_views["axial"].clear_contour_draft()
        return True

    def _nearest_contour_anchor(self, point):
        pixel_size = self.slice_views["axial"].view_box.viewPixelSize()
        delta = (np.asarray(self._contour_anchors) - point) / np.maximum(np.abs(pixel_size), 1e-8)
        distances = np.linalg.norm(delta, axis=1)
        nearest = int(np.argmin(distances))
        return nearest if distances[nearest] <= 7.0 else None

    def _livewire_polyline(self, tail=()):
        segments = list(self._livewire_segments)
        if len(tail) > 1:
            segments.append(tail)
        if not segments:
            return self._contour_anchors
        return np.vstack([segments[0], *(segment[1:] for segment in segments[1:])])

    def _render_contour_anchors(self):
        view = self.slice_views["axial"]
        view.set_contour_anchors(self._contour_anchors)
        if self._livewire is None:
            points = spline_contour(self._contour_anchors, self._contour_spacing(), closed=False)
        else:
            points = self._livewire_polyline()
        view.set_contour_draft(points)

    def _on_contour_point_clicked(self, u, v, finish=False):
        self._sync_roi_edit_phase()
        mode = self.combo_contour_tool.currentData()
        if self._roi_transaction is None or mode == "freehand":
            return
        point = (float(u), float(v))
        anchors = self._contour_anchors
        if anchors:
            nearest = self._nearest_contour_anchor(point)
            if nearest is not None:
                if finish or (nearest == 0 and len(anchors) >= 3):
                    self._finish_anchored_contour()
                return
        elif finish:
            return

        if mode == "livewire":
            if not anchors:
                inputs = self.slice_views["axial"].contour_image()
                if inputs is None:
                    self._show_contour_message("Livewire needs a scalar image on the measurement slice.")
                    return
                self._livewire = Livewire(*inputs)
                if not self._livewire.set_anchor(point):
                    self._livewire = None
                    self._show_contour_message("Place an anchor inside the image.")
                    return
            else:
                path = self._livewire.path_to(point)
                if len(path) < 2:
                    self._show_contour_message("Choose a distinct anchor connected to the last one.")
                    return
                self._livewire_segments.append(path)
                self._livewire.set_anchor(point)
        anchors.append(point)
        self.slice_views["axial"].plot.setFocus(QtCore.Qt.FocusReason.MouseFocusReason)
        self._render_contour_anchors()
        if finish:
            self._finish_anchored_contour()

    def _on_livewire_cursor(self, u, v):
        if self._livewire is not None:
            path = self._livewire.path_to((u, v))
            self.slice_views["axial"].set_contour_draft(self._livewire_polyline(path))

    def _on_spline_anchor_dragged(self, start_u, start_v, u, v, start, finish):
        if not self._contour_anchors:
            return
        if start:
            self._spline_drag_index = self._nearest_contour_anchor((start_u, start_v))
        if self._spline_drag_index is not None:
            self._contour_anchors[self._spline_drag_index] = (u, v)
            self._render_contour_anchors()
        if finish:
            self._spline_drag_index = None

    def _undo_contour_anchor(self):
        if len(self._contour_anchors) <= 1:
            self._discard_anchored_contour()
            return
        self._contour_anchors.pop()
        if self._livewire is not None:
            self._livewire_segments.pop()
            self._livewire.set_anchor(self._contour_anchors[-1])
        self._render_contour_anchors()

    def _finish_anchored_contour(self):
        if not self._contour_anchors:
            return True
        if len(self._contour_anchors) < 3:
            self._show_contour_message("Place at least three anchors to close the contour.")
            return False
        spacing = self._contour_spacing()
        livewire = self._livewire is not None
        if livewire:
            closing = self._livewire.path_to(self._contour_anchors[0])
            if len(closing) < 2:
                self._show_contour_message("Livewire could not close the contour.")
                return False
            points = self._livewire_polyline(closing)[:-1]
        else:
            points = spline_contour(self._contour_anchors, spacing, closed=True)
        contour, message = finish_anchored_contour(points, spacing, livewire=livewire)
        if contour is None:
            self._show_contour_message(message)
            return False
        self._discard_anchored_contour()
        self._commit_contour(contour, message)
        return True

    def _on_contour_stroke_started(self, plane_name, u, v):
        self._sync_roi_edit_phase()
        if plane_name != "axial" or self._selected_plane_idx is None:
            return
        self._contour_stroke = [(float(u), float(v))]
        self.slice_views["axial"].set_contour_draft(self._contour_stroke)

    def _on_contour_stroke_moved(self, plane_name, u, v):
        if plane_name != "axial" or not self._contour_stroke:
            return
        point = np.asarray([float(u), float(v)], dtype=float)
        if np.linalg.norm(point - np.asarray(self._contour_stroke[-1])) < self._contour_spacing() * 0.25:
            return
        self._contour_stroke.append((float(u), float(v)))
        self.slice_views["axial"].set_contour_draft(self._contour_stroke)

    def _on_contour_stroke_finished(self, plane_name):
        if plane_name != "axial" or not self._contour_stroke:
            return
        stroke = np.asarray(self._contour_stroke, dtype=float)
        self._contour_stroke = []
        contour, message = self._build_contour_edit(stroke, validate=True)
        self.slice_views["axial"].clear_contour_draft()
        if contour is None:
            self._edit_boundary = None
            self._edit_boundary_ready = False
            if len(stroke) >= 2:
                self._show_contour_message(message)
            return
        self._commit_contour(contour, message)

    def _request_track_plane_roi(self):
        parent = self._unified_plane_session()
        if parent is None:
            return
        if self._contour_anchors:
            self._show_contour_message("Close the current contour before tracking phases.")
            return
        boundary = self._current_edit_boundary()
        if boundary is None:
            self._show_contour_message("Draw a closed reference contour before tracking phases.")
            return
        index = self._selected_plane_idx
        polygon = self._contour_basis_points(boundary, self.workspace.planes[index], to_display=False)
        parent._track_plane_roi(index, polygon)

    def _current_edit_boundary(self):
        plane_idx = self._selected_plane_idx
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return None
        plane = self.workspace.planes[int(plane_idx)]
        frame = int(self.workspace.current_t)
        operations = getattr(plane, "roi_edit_operations", {}) or {}
        frame_ops = list(operations.get(str(frame), []) or [])
        for operation in reversed(frame_ops):
            if str(operation.get("mode", "")) == "replace":
                polygon = np.asarray(operation.get("polygon", []), dtype=float)
                if polygon.ndim == 2 and polygon.shape[1] == 2 and len(polygon) >= 3:
                    return self._contour_basis_points(polygon, plane, to_display=True)
        contours = self._selected_plane_contours(
            plane,
            frame,
            self._plane_orthogonal_geometry(plane, frame)[1],
            self._contour_spacing(),
        )
        candidates = [item[0] for item in contours if item[1] == "#00f5d4"]
        if not candidates:
            return None
        return max(candidates, key=lambda item: abs(polygon_area(item)))

    def _build_contour_edit(self, stroke, *, validate):
        boundary = self._edit_boundary
        if not self._edit_boundary_ready and self._selected_plane_idx is not None:
            boundary = self._current_edit_boundary()
        spacing = self._contour_spacing()
        if boundary is None:
            return new_contour_from_stroke(stroke, spacing, validate=validate)
        snap_distance = self._contour_snap_distance_mm
        if snap_distance <= 0.0:
            snap_distance = max(2.5 * spacing, 1.5)
        return replace_contour_segment(
            boundary,
            stroke,
            spacing,
            snap_distance=snap_distance,
            validate=validate,
        )

    def _commit_contour(self, contour, message):
        self._sync_plane_roi_history()
        self._sync_roi_edit_phase()
        plane_idx = self._selected_plane_idx
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        plane = self.workspace.planes[int(plane_idx)]
        frame_key = str(int(self.workspace.current_t))
        boundary = np.asarray(self._edit_boundary, dtype=float).reshape(-1, 2) if self._edit_boundary is not None else np.empty((0, 2))
        display_contours = []
        if len(boundary) >= 3:
            display_contours.append((boundary, "#00f5d4", 1.6, False))
        legacy_polygon = np.asarray(getattr(plane, "roi_polygon_uv_mm", []) or [], dtype=float)
        if legacy_polygon.ndim == 2 and legacy_polygon.shape[1] == 2 and len(legacy_polygon) >= 3:
            legacy_polygon = self._contour_basis_points(legacy_polygon, plane, to_display=True)
            display_contours.append((np.vstack((legacy_polygon, legacy_polygon[0])), "#ffd43b", 1.2, True))
        self._contour_display_override = (
            int(plane_idx),
            int(self.workspace.current_t),
            display_contours,
            np.asarray(contour, dtype=float).copy(),
        )
        before = self._snapshot_plane_roi(plane)
        self._record_roi_draft(plane_idx, before)
        canonical_contour = self._contour_basis_points(contour, plane, to_display=False)
        operations = {
            str(key): [dict(item) for item in value]
            for key, value in dict(getattr(plane, "roi_edit_operations", {}) or {}).items()
        }
        if self._roi_transaction is not None:
            operations = self._scoped_contour_operations(canonical_contour)
        else:
            operations[frame_key] = [{"mode": "replace", "polygon": canonical_contour.tolist()}]
        plane.roi_edit_operations = operations
        self._edit_boundary = None
        self._edit_boundary_ready = False
        self._cache.pop("plane_region", None)
        self._cache.pop("plane_content", None)
        self._cache.pop("plane_contours", None)
        self._notify_plane_roi_change(int(plane_idx))

    def _scoped_contour_operations(self, contour):
        plane, original = self._roi_transaction
        operations = copy.deepcopy(getattr(self, '_roi_scope_base', original["roi_edit_operations"]))
        all_frames = self.check_roi_all_frames.isChecked()
        targets = range(self.workspace.time_count()) if all_frames else (int(self.workspace.current_t),)
        for frame in targets:
            operations[str(frame)] = [{"mode": "replace", "scope": "all" if all_frames else "frame",
                                       "polygon": np.asarray(contour, dtype=float).tolist()}]
        return operations

    def _on_roi_scope_changed(self, _checked):
        if self._roi_transaction is None:
            return
        plane, original = self._roi_transaction
        key = str(int(self.workspace.current_t))
        current = (plane.roi_edit_operations or {}).get(key, [])
        if current == original["roi_edit_operations"].get(key, []) or not current:
            return
        replacement = next((op for op in reversed(current) if op.get("mode") == "replace"), None)
        if replacement is None:
            return
        before = self._snapshot_plane_roi(plane)
        operations = self._scoped_contour_operations(replacement["polygon"])
        if operations == plane.roi_edit_operations:
            return
        self._record_roi_draft(self._selected_plane_idx, before)
        plane.roi_edit_operations = operations
        if before != self._snapshot_plane_roi(plane):
            for group in ("plane_region", "plane_content", "plane_contours", "plane_roi_history"):
                self._cache.pop(group, None)
            self._notify_plane_roi_change(int(self._selected_plane_idx))

    def _notify_plane_roi_change(self, index):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._plane_roi_preview_changed(index)
            return
        if self._roi_transaction is not None:
            self.refresh_plane_contours()
            self.label_plane_metric.setText("ROI preview")
        else:
            self.planeRoiChanged.emit(index)

    def _apply_plane_roi(self):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._finalize_plane_drag(parent._plane_edit_session['index'])
            return
        transaction = self._roi_transaction
        if transaction is None:
            return
        plane, before = transaction
        index = next((i for i, candidate in enumerate(self.workspace.planes) if candidate is plane), None)
        changed = before != self._snapshot_plane_roi(plane)
        plane.placement.pop("_roi_draft", None)
        self._roi_transaction = None
        self._stop_plane_roi_editor()
        self.btn_apply_plane_roi.hide()
        self.btn_cancel_plane_roi.hide()
        if index is not None:
            self.planeRoiEditFinished.emit(index, changed)
        self._plane_roi_undo.clear()
        self._plane_roi_redo.clear()
        self.refresh_plane_contours()

    def _cancel_plane_roi(self):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._cancel_plane_edit()
            return
        transaction = self._roi_transaction
        if transaction is None:
            return
        plane, before = transaction
        plane.roi_polygon_uv_mm = copy.deepcopy(before["roi_polygon_uv_mm"])
        plane.roi_edit_operations = copy.deepcopy(before["roi_edit_operations"])
        plane.placement.pop("_roi_draft", None)
        self._roi_transaction = None
        self._stop_plane_roi_editor()
        self.btn_apply_plane_roi.hide()
        self.btn_cancel_plane_roi.hide()
        self._plane_roi_undo.clear()
        self._plane_roi_redo.clear()
        for key in ("plane_region", "plane_content", "plane_contours", "plane_roi_history"):
            self._cache.pop(key, None)
        index = next((i for i, candidate in enumerate(self.workspace.planes) if candidate is plane), None)
        if index is not None:
            self.planeRoiEditFinished.emit(index, False)
            self.refresh_plane_contours()

    def _sync_plane_roi_history(self):
        planes = tuple(self.workspace.planes)
        previous = self._plane_roi_planes
        if self._plane_roi_workspace is self.workspace and len(previous) == len(planes) and all(
            old is new for old, new in zip(previous, planes)
        ):
            return
        index = self._selected_plane_idx
        same_cut = (self._plane_roi_workspace is self.workspace and index is not None
                    and 0 <= index < min(len(previous), len(planes))
                    and previous[index].plane_id == planes[index].plane_id
                    and np.array_equal(previous[index].center, planes[index].center)
                    and np.array_equal(previous[index].normal, planes[index].normal))
        self._stop_plane_roi_editor()
        self._plane_roi_undo.clear()
        self._plane_roi_redo.clear()
        self._plane_roi_workspace = self.workspace
        self._plane_roi_planes = planes
        self._contour_display_override = None
        for key in ("plane_region", "plane_content", "plane_contours"):
            self._cache.pop(key, None)
        if not same_cut:
            self._selected_plane_idx = None
            self._slice_keys.clear()

    def _snapshot_plane_roi(self, plane):
        return {
            "roi_polygon_uv_mm": list(getattr(plane, "roi_polygon_uv_mm", []) or []),
            "roi_edit_operations": {
                str(k): [dict(item) for item in value]
                for k, value in dict(getattr(plane, "roi_edit_operations", {}) or {}).items()
            },
        }

    def _restore_plane_roi(self, plane_idx, snapshot):
        plane = self.workspace.planes[int(plane_idx)]
        plane.roi_polygon_uv_mm = list(snapshot.get("roi_polygon_uv_mm", []) or [])
        plane.roi_edit_operations = {
            str(k): [dict(item) for item in value]
            for k, value in dict(snapshot.get("roi_edit_operations", {}) or {}).items()
        }
        self._cache.pop("plane_region", None); self._cache.pop("plane_content", None); self._cache.pop("plane_contours", None)
        self._contour_display_override = None
        if self._roi_transaction is not None:
            self._roi_scope_base = copy.deepcopy(plane.roi_edit_operations)
        self._notify_plane_roi_change(int(plane_idx))

    def _undo_plane_roi(self):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._undo_plane_change()
            return
        self._sync_plane_roi_history()
        if not self._plane_roi_undo:
            return
        plane_idx, snapshot = self._plane_roi_undo.pop()
        plane = self.workspace.planes[int(plane_idx)]
        self._plane_roi_redo.append((plane_idx, self._snapshot_plane_roi(plane)))
        self._restore_plane_roi(plane_idx, snapshot)

    def _redo_plane_roi(self):
        parent = self._unified_plane_session()
        if parent is not None:
            parent._redo_plane_change()
            return
        self._sync_plane_roi_history()
        if not self._plane_roi_redo:
            return
        plane_idx, snapshot = self._plane_roi_redo.pop()
        plane = self.workspace.planes[int(plane_idx)]
        self._plane_roi_undo.append((plane_idx, self._snapshot_plane_roi(plane)))
        self._restore_plane_roi(plane_idx, snapshot)

    def _reset_plane_roi(self):
        self._sync_plane_roi_history()
        plane_idx = self._selected_plane_idx
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        if self._roi_transaction is None:
            self.btn_edit_contour.setChecked(True)
        plane = self.workspace.planes[int(plane_idx)]
        frame_key = str(int(self.workspace.current_t))
        operations = dict(getattr(plane, "roi_edit_operations", {}) or {})
        all_frames = self.check_roi_all_frames.isChecked()
        if (all_frames and not operations) or (not all_frames and not operations.get(frame_key)):
            return
        before = self._snapshot_plane_roi(plane)
        self._record_roi_draft(plane_idx, before)
        if all_frames:
            operations.clear()
        else:
            operations.pop(frame_key, None)
        plane.roi_edit_operations = operations
        self._cache.pop("plane_region", None)
        self._cache.pop("plane_content", None)
        self._cache.pop("plane_contours", None)
        self._contour_display_override = None
        if self._roi_transaction is not None:
            self._roi_scope_base = copy.deepcopy(plane.roi_edit_operations)
        self._notify_plane_roi_change(int(plane_idx))

    def _on_overlay_opacity_changed(self, value):
        opacity = float(np.clip(float(value) / 100.0, 0.0, 1.0))
        self.workspace.segmentation.opacity = opacity
        self.workspace.render_settings["viewer_display"]["segmentation"]["opacity"] = opacity
        self.label_overlay_opacity.setText(f"{int(value)}%")
        for view in self.slice_views.values():
            view.overlay_item.setOpacity(opacity)
        for obj in self.workspace.scene_objects.values():
            if str(getattr(obj, "data_key", "")) == "segmask_raw_surface":
                obj.opacity = opacity
                scene = getattr(self.parent(), "scene", None)
                if scene is not None:
                    scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        self.refresh(update_plane=False)

    def _on_noise_overlay_toggled(self, checked):
        self._noise_overlay_visible = bool(checked)
        self.workspace.render_settings["viewer_display"]["noise"]["visible"] = bool(checked)
        if checked and self._noise_overlay_opacity <= 0.0:
            self._noise_overlay_opacity = 0.35
        self.workspace.render_settings["viewer_display"]["noise"]["opacity"] = self._noise_overlay_opacity
        self._slice_keys.clear()
        self.refresh(update_plane=False)
        self._apply_noise_overlay_opacity()

    def _on_noise_overlay_opacity_changed(self, value):
        self._noise_overlay_opacity = float(np.clip(float(value) / 100.0, 0.0, 1.0))
        self.workspace.render_settings["viewer_display"]["noise"]["opacity"] = self._noise_overlay_opacity
        self.btn_noise_overlay.setChecked(value > 0)
        self.label_noise_overlay_opacity.setText(f"{int(value)}%")
        self._apply_noise_overlay_opacity()

    def _apply_noise_overlay_opacity(self):
        for view in self.slice_views.values():
            view.noise_overlay_item.setOpacity(self._noise_overlay_opacity)

    def _sync_overlay_opacity_control(self):
        self.workspace.render_settings["viewer_display"]["segmentation"]["opacity"] = self.workspace.segmentation.opacity
        value = int(round(float(np.clip(getattr(self.workspace.segmentation, "opacity", 0.35), 0.0, 1.0)) * 100.0))
        self.slider_overlay_opacity.blockSignals(True)
        self.slider_overlay_opacity.setValue(value)
        self.slider_overlay_opacity.blockSignals(False)
        self.label_overlay_opacity.setText(f"{value}%")

    def _sync_noise_overlay_control(self):
        available = self._get_noise_region_3d() is not None
        self.btn_noise_overlay.blockSignals(True)
        self.btn_noise_overlay.setEnabled(available)
        if not available:
            self.btn_noise_overlay.setChecked(False)
            self._noise_overlay_visible = False
        self.btn_noise_overlay.blockSignals(False)
        self.slider_noise_overlay_opacity.setEnabled(available)
        self.slider_noise_overlay_opacity.blockSignals(True)
        value = int(round(self._noise_overlay_opacity * 100.0)) if self._noise_overlay_visible else 0
        self.slider_noise_overlay_opacity.setValue(value)
        self.slider_noise_overlay_opacity.blockSignals(False)
        self.label_noise_overlay_opacity.setText(f"{value}%")

    def _on_streamline_display_changed(self, *_):
        state = self.workspace.render_settings["viewer_display"]
        state["planar"].update(enabled=self.check_planar_streamlines.isChecked(), density=self.spin_streamline_density.value())
        state["projection"].update(enabled=self.check_projected_streamlines.isChecked(), slab=self.spin_streamline_slab.value())
        self.refresh(update_plane=False)

    def _on_streamline_opacity_changed(self, value):
        for mode in ("planar", "projection"):
            self.workspace.render_settings["viewer_display"][mode]["opacity"] = float(value) / 100.0
        for view in self.slice_views.values():
            for items in view.streamline_items.values():
                for item in items:
                    item.setOpacity(float(value) / 100.0)

    def _sync_streamline_controls(self):
        available = self.workspace.flow_raw is not None
        planar = available and any(self.display_state(name)["planar"]["enabled"] for name in PLANE_SPECS)
        projection = available and any(self.display_state(name)["projection"]["enabled"] for name in PLANE_SPECS)
        self.check_planar_streamlines.setEnabled(available)
        self.check_projected_streamlines.setEnabled(available)
        self.spin_streamline_density.setEnabled(planar)
        self.spin_streamline_slab.setEnabled(projection)
        self.slider_streamline_opacity.setEnabled(planar or projection)
        if projection and not self.workspace.streamline_active:
            text = "Generate Streamlines first"
        elif (planar or projection) and self._get_mask_3d() is None:
            text = "No segmentation: 2D uses the finite flow domain"
        else:
            text = "" if available else "Flow unavailable"
        self.label_streamline_status.setText(text)
        self.label_streamline_status.setVisible(bool(text))

    def _projection_streamline_mesh(self, t):
        from pingu.ui.display.streamline_jobs import streamline_requests
        manager = streamline_requests(self.workspace)
        previous = getattr(self, "_streamline_requests", None)
        if previous is not manager:
            if previous is not None:
                try:
                    previous.ready.disconnect(self._projection_mesh_ready)
                except (RuntimeError, TypeError):
                    pass
            manager.ready.connect(self._projection_mesh_ready)
            self._streamline_requests = manager
        mesh = manager.request(t)
        minimum = float(self.workspace.streamline_params.display_min_speed_cm_s)
        if mesh is None or minimum == 0:
            return mesh
        return self._cached("projection_display_speed", (id(mesh), minimum),
                            lambda: clip_flow_lines(mesh, minimum), max_items=12)

    def _projection_mesh_ready(self, phase):
        if self.workspace.streamline_active and int(self.workspace.current_t) == phase:
            self.refresh(update_plane=False)

    def _update_slice_streamlines(self, name, t, labels, selected_plane, center, fov_mm):
        view = self.slice_views[name]
        ws = self.workspace
        cfg = self.display_state(name)
        planar_cfg, projection_cfg = cfg["planar"], cfg["projection"]
        planar = planar_cfg["enabled"] and ws.flow_raw is not None
        projection = projection_cfg["enabled"] and ws.flow_raw is not None
        view._flow_clims = {}
        if not planar:
            view.set_streamlines("planar", None)
        if not projection:
            view.set_streamlines("projection", None)
        if not (planar or projection):
            return
        res = self._get_resolution()
        origin = np.asarray(ws.origin, dtype=float).reshape(3)
        frame = min(max(0, int(t)), ws.flow_raw.shape[3] - 1)
        if selected_plane is not None:
            normal = np.asarray(selected_plane.normal, dtype=float).copy()
            normal /= np.linalg.norm(normal) + 1e-12
            horizontal, vertical = self._plane_view_bases(normal)[name]
            world_center = origin + np.asarray(center, dtype=float)
        else:
            spec = PLANE_SPECS[name]
            horizontal, vertical = np.eye(3)[[spec.horizontal_axis, spec.vertical_axis]]
            fixed = (self.slider_x.value(), self.slider_y.value(), self.slider_z.value())[spec.fixed_axis]
            world_center = origin + 0.5 * res
            world_center[spec.fixed_axis] += fixed * res[spec.fixed_axis]
        geometry_key = (
            name, tuple(world_center), tuple(horizontal), tuple(vertical),
            tuple(view._shape), tuple(view._spacing), tuple(view._sample_origin),
        )
        if planar:
            key = (
                "planar", self._array_cache_token(ws.flow_raw), frame, geometry_key,
                None if labels is None else hash(np.asarray(labels > 0).tobytes()),
                planar_cfg["density"], planar_cfg["terminal_speed"], planar_cfg["max_steps"], planar_cfg["max_length"],
            )
            if key not in self._streamline_cache:
                flow = ws.flow_raw[..., frame, :]
                if selected_plane is not None:
                    sample_spacing = max(float(np.min(res)) * 0.75, 0.25)
                    components = [self._resample_basis(
                        flow[..., component], center, horizontal, vertical, fov_mm,
                        sample_spacing, order=1, cell_centered=False,
                    )[0] for component in range(3)]
                    samples = np.stack(components, axis=-1)
                else:
                    samples = np.take(flow, fixed, axis=spec.fixed_axis)
                vectors = np.stack((samples @ horizontal, samples @ vertical), axis=-1)
                curves = trace_planar_streamlines(
                    vectors, view._spacing, mask=None if labels is None else labels > 0,
                    offset=view._sample_origin, density=planar_cfg["density"],
                    terminal_speed=planar_cfg["terminal_speed"], max_steps=planar_cfg["max_steps"],
                )
                if planar_cfg["max_length"] > 0:
                    curves = [limit_polyline_length(curve, planar_cfg["max_length"]) for curve in curves]
                if len(self._streamline_cache) >= max(24, 6 * int(ws.time_count())):
                    self._streamline_cache.pop(next(iter(self._streamline_cache)))
                self._streamline_cache[key] = curves
            curves = self._streamline_cache[key]
            values = self._planar_curve_values(curves, frame, world_center, horizontal, vertical, planar_cfg["quantity"])
            clim = self._streamline_clim(planar_cfg, horizontal, vertical)
            view._flow_clims["planar"] = clim
            view.set_streamlines("planar", curves, planar_cfg["opacity"], values=values, style=planar_cfg, clim=clim)
        if projection:
            mesh = self._projection_streamline_mesh(frame)
            if mesh is None:
                view.set_streamlines("projection", None)
                return
            key = ("projection", id(mesh), frame, geometry_key, projection_cfg["slab"], projection_cfg["fraction"], projection_cfg["quantity"])
            cached = self._streamline_cache.get(key)
            if cached is None or cached[0] is not mesh:
                curves, vectors = project_streamline_slab(
                    mesh, world_center, horizontal, vertical, projection_cfg["slab"], return_vectors=True,
                    fraction=projection_cfg["fraction"],
                )
                basis = np.column_stack((horizontal, vertical))
                values = [np.linalg.norm(v @ basis if projection_cfg["quantity"] == "in_plane" else v, axis=-1) * 100.0 for v in vectors]
                if len(self._streamline_cache) >= max(24, 6 * int(ws.time_count())):
                    self._streamline_cache.pop(next(iter(self._streamline_cache)))
                cached = self._streamline_cache[key] = (mesh, curves, values)
            clim = self._streamline_clim(projection_cfg, horizontal, vertical)
            view._flow_clims["projection"] = clim
            view.set_streamlines("projection", cached[1], projection_cfg["opacity"], values=cached[2], style=projection_cfg, clim=clim)

    def _get_noise_region_3d(self):
        mask = getattr(self.workspace, "pcmra_render_mask", None)
        if mask is None:
            return None
        region = np.asarray(mask, dtype=bool)
        if region.ndim == 4:
            frame_index = min(max(0, int(self.workspace.current_t)), region.shape[3] - 1)
            region = region[..., frame_index]
        if region.ndim != 3:
            return None
        shape = self._get_volume_shape()
        if shape is None or tuple(region.shape) != tuple(shape):
            return None
        return self._cached_array_value("noise_region", np.asarray(mask), lambda: ~region,
            extra=(int(self.workspace.current_t) if np.asarray(mask).ndim == 4 else 0,), rgba=True)

    def _noise_region_overlay(self, region_2d, name=None):
        cfg = self.display_state(name)["noise"]
        override = self.workspace.render_settings["viewer_display"].get("views", {}).get(name, {}).get("noise", {})
        visible = override.get("visible", self._noise_overlay_visible)
        if not visible or region_2d is None:
            return None
        def build():
            region = np.asarray(region_2d, dtype=bool)
            rgba = np.zeros((*region.shape, 4), dtype=np.uint8)
            rgba[region] = QtGui.QColor(cfg["color"]).getRgb()
            return rgba
        return self._cached_array_value("noise_rgba", region_2d, build,
            extra=(cfg["color"], int(self.workspace.segmentation.revision)), rgba=True)

    def _available_content_keys(self):
        return available_content_keys(self.workspace, self._selected_plane_idx)

    def _refresh_content_choices(self):
        available = self._available_content_keys()
        self.btn_render_content.setEnabled(bool(available))
        combo = self.combo_content
        for index in range(combo.count()):
            combo.setItemText(index, content_label(self.workspace, combo.itemData(index)))
        existing = [combo.itemData(index) for index in range(combo.count())]
        if existing == available:
            combo.setEnabled(bool(available))
            return
        selected = combo.currentData()
        if selected not in available:
            selected = 3 if 3 in available else (available[0] if available else None)
        combo.blockSignals(True)
        combo.clear()
        for key in available:
            combo.addItem(content_label(self.workspace, key), key)
        combo.setCurrentIndex(combo.findData(selected) if selected is not None else -1)
        combo.setEnabled(bool(available))
        combo.blockSignals(False)
        self._manual_levels = None
        self._slice_keys.clear()

    def _reset_views(self):
        self._manual_levels = None
        for view in self.slice_views.values():
            view.reset_view()
        self.refresh(update_plane=False)

    def _toggle_maximized_view(self, plane):
        if self.view_grid.locked:
            return
        if self._maximized_view == plane:
            self._maximized_view = None
            self.view_grid.set_maximized(None)
            self.colorbar_widget.setVisible(self._current_volume is not None)
            return
        self._maximized_view = plane
        self.view_grid.set_maximized(plane)
        self.colorbar_widget.hide()

    def set_selected_plane(self, idx, *, geometry_preview=False):
        self._sync_plane_roi_history()
        if geometry_preview and idx == self._selected_plane_idx:
            if not self._plane_gesture_active:
                self._move_to_plane_center(idx, refresh=False)
            self.refresh(update_plane=False)
            return
        if (idx is not None and idx == self._selected_plane_idx and self._roi_transaction is not None
                and idx < len(self.workspace.planes) and self._roi_transaction[0] is self.workspace.planes[idx]):
            self.refresh(update_plane=False)
            return
        self._stop_plane_roi_editor()
        if idx != self._selected_plane_idx:
            self._plane_browse_offsets = dict.fromkeys(self._plane_browse_offsets, 0.0)
        self._selected_plane_idx = idx
        self._ensure_plane_edit_reference()
        has_plane = idx is not None and 0 <= int(idx) < len(self.workspace.planes)
        if has_plane and self._unified_plane_session() is None:
            with QtCore.QSignalBlocker(self.check_roi_all_frames):
                self.check_roi_all_frames.setChecked(True)
        self._sync_plane_view_order()
        self.btn_edit_contour.setEnabled(has_plane)
        self.contour_controls.setVisible(has_plane)
        self._refresh_content_choices()
        self._slice_keys.clear()
        for view in self.slice_views.values():
            view.plane_line.hide()
        self._move_to_plane_center(idx, refresh=False)
        self.refresh(update_plane=False)

    def focus_new_plane(self):
        index = self._selected_plane_idx
        if index is None or not 0 <= int(index) < len(self.workspace.planes):
            return
        self._move_to_plane_center(index, refresh=False)
        fov = self._plane_orthogonal_geometry(self.workspace.planes[int(index)], int(self.workspace.current_t))[1]
        fraction = min(self._slice_default_view_fraction, 80.0 / max(float(fov), 1.0))
        for view in self.slice_views.values():
            view.reset_view(zoom=fraction)

    def _move_to_plane_center(self, idx, *, refresh=True):
        ws = self.workspace
        if idx is None or idx >= len(ws.planes):
            return
        plane = ws.planes[idx]
        res = self._get_resolution()
        center_vox = np.asarray(plane.center, dtype=float) / (res + 1e-12)
        shape = self._get_volume_shape()
        if shape is None:
            return
        self._set_cursor(
            int(np.clip(np.round(center_vox[0]), 0, shape[0] - 1)),
            int(np.clip(np.round(center_vox[1]), 0, shape[1] - 1)),
            int(np.clip(np.round(center_vox[2]), 0, shape[2] - 1)),
            refresh=refresh,
        )

    def _get_resolution(self):
        ws = self.workspace
        if ws.resolution is not None and len(ws.resolution) >= 3:
            r = np.asarray(ws.resolution, dtype=float).reshape(-1)[:3]
            return np.where(r > 0, r, 1.0)
        return np.array([1.0, 1.0, 1.0])

    def _get_scalar_slice(self, t):
        if not hasattr(self, "_content_source") or self._content_source.workspace is not self.workspace:
            self._content_source = ScalarContentSource(self.workspace)
        self._content_source._cache = self._cache
        self._content_source._selected_plane_idx = self._selected_plane_idx
        return self._content_source.scalar_volume(t, self.combo_content.currentData())

    def _display_labels_source(self):
        return self.workspace.segmentation_surface_grid()[0]

    def _display_labels_for_frame(self, frame_index):
        display = self._display_labels_source()
        if display is None:
            return None
        if display.ndim == 4:
            index = min(max(0, int(frame_index)), display.shape[3] - 1)
            return display[..., index]
        return display

    def _get_mask_3d(self):
        ws = self.workspace
        display = self._display_labels_for_frame(ws.current_t)
        if display is not None:
            return display
        if ws.segmask_3d is not None:
            return ws.segmask_3d
        if ws.segmask_binary is not None and ws.segmask_binary.ndim == 4:
            key = (id(ws.segmask_binary), tuple(int(x) for x in ws.segmask_binary.shape))
            return self._cached("mask_3d", key, lambda: np.any(ws.segmask_binary, axis=3))
        return None

    def _label_color(self, label_id):
        return label_color(self.workspace.segmentation, label_id)

    def _filtered_display_labels(self, labels_2d, name=None):
        if labels_2d is None:
            return None
        cfg = self.display_state(name)["segmentation"]
        if not cfg["labels"].strip():
            return labels_2d
        allowed = [int(v.strip()) for v in cfg["labels"].split(",") if v.strip().isdigit()]
        return np.where(np.isin(labels_2d, allowed), labels_2d, 0)

    def _label_overlay(self, labels_2d, name=None):
        seg_state = self.workspace.segmentation
        cfg = self.display_state(name)["segmentation"]
        if not seg_state.visible or not cfg["visible"] or labels_2d is None or cfg["mode"] == "outline":
            return None
        def build():
            labels = self._filtered_display_labels(labels_2d, name)
            colors = {
                int(value): cfg["colors"].get(str(int(value)), self._label_color(int(value)))
                for value in np.unique(labels) if int(value) > 0
            }
            return make_label_overlay(labels, colors, cfg.get("opacity", seg_state.opacity))
        key = (int(seg_state.revision), cfg["labels"], float(cfg.get("opacity", seg_state.opacity)),
               tuple(sorted(cfg["colors"].items())), tuple(sorted(seg_state.label_colors.items())))
        return self._cached_array_value("label_rgba", labels_2d, build, extra=key, rgba=True)

    def _update_value_label(self, vol, title):
        if vol is None:
            self.label_value.setText("Voxel: -   Value: -")
            return
        x, y, z = self.slider_x.value(), self.slider_y.value(), self.slider_z.value()
        try:
            val = float(vol[x, y, z])
            self.label_value.setText(f"Voxel (LR, AP, FH): ({x}, {y}, {z})   {title}: {val:.6g}")
        except Exception:
            self.label_value.setText(f"Voxel (LR, AP, FH): ({x}, {y}, {z})   {title}: -")

    def _update_plane_metric_label(self):
        ws = self.workspace
        index = self._selected_plane_idx
        if index is None or not 0 <= index < len(ws.planes):
            self.label_plane_metric.setText("Flow —")
            return
        plane = ws.planes[index]
        parent = self.window()
        metrics = parent._plane_display_metric(index) if hasattr(parent, '_plane_display_metric') else plane.metrics
        metrics = metrics or {}
        preview = bool(metrics.get('_preview'))
        from ..core.plane_state import metric_validity
        validity = 'current' if preview else metric_validity(plane, metrics)
        if validity != "current":
            if self._unified_plane_session() is not None:
                pending = parent._plane_jobs.is_running or parent._plane_flow_timer.isActive()
                message = 'Updating flow preview…' if pending else 'Draw a contour for flow preview'
            else:
                message = "Recalculate flow" if validity == "stale" else "Flow unavailable"
            self.label_plane_metric.setText(message)
            return
        t = int(ws.current_t)
        valid = metrics.get("sample_valid_t", [])
        flow = metrics.get("flowrate_mL_s", [])
        measured = flow[t] if t < len(flow) and (t >= len(valid) or valid[t]) else None
        value = f"{measured:.4g} mL/s" if measured is not None and np.isfinite(measured) else "—"
        title = "Flow preview" if preview else "Flow"
        self.label_plane_metric.setText(f"{title}  {value}")

    def _on_colorbar_levels_changed(self):
        if self._updating_colorbar:
            return
        levels = self.colorbar_item.levels()
        if levels is None:
            return
        self._manual_levels = tuple(float(value) for value in levels)
        self._remember_manual_image_levels()
        for view in self.slice_views.values():
            view.image_item.setLevels(self._manual_levels)

    def _adjust_window_level(self, delta_x, delta_y):
        if self._current_volume is None:
            return
        levels = self._manual_levels
        if levels is None:
            finite = self._current_volume[np.isfinite(self._current_volume)]
            if finite.size == 0:
                return
            levels = (float(np.min(finite)), float(np.max(finite)))
        low, high = levels
        width = max(float(high - low), 1e-6)
        center = (float(low) + float(high)) / 2.0
        width *= float(np.exp(float(delta_x) * 0.012))
        center -= float(delta_y) * width * 0.004
        self._manual_levels = (center - width / 2.0, center + width / 2.0)
        self._remember_manual_image_levels()
        self._set_colorbar(make_colormap(self._slice_colormap(self.view_grid.order()[0])),
                           self._manual_levels, self._current_title)
        for view in self.slice_views.values():
            view.image_item.setLevels(self._manual_levels)
        self._update_value_label(self._current_volume, self._current_title)

    def _set_colorbar(self, colormap, levels, title):
        state = (
            id(colormap),
            tuple(float(value) for value in levels),
            str(title or ""),
        )
        if state == self._colorbar_state:
            return
        self._updating_colorbar = True
        try:
            self.colorbar_item.setColorMap(colormap)
            self.colorbar_item.setLevels(values=levels, update_items=False)
            self.colorbar_item.axis.setLabel(text=str(title or ""), color="#b8c2d0")
            if hasattr(self, "_display_axis_font"):
                self._style_colorbar_axis(self.colorbar_item.axis)
            self._colorbar_state = state
        finally:
            self._updating_colorbar = False

    def refresh(self, update_plane=True):
        self._sync_roi_edit_phase()
        previous = getattr(self, "_refresh_display_states", None)
        state = self.workspace.render_settings.get("viewer_display", {})
        stamp = (id(self.workspace), self.combo_content.currentData() if hasattr(self, "combo_content") else None)
        if (getattr(self, "_resolved_display_stamp", None) != stamp
                or getattr(self, "_resolved_display_snapshot", None) != state):
            self._resolved_display_stamp = stamp
            self._resolved_display_snapshot = copy.deepcopy(state)
            self._resolved_display_states = {}
        self._refresh_display_states = self._resolved_display_states
        try:
            return self._refresh_views(update_plane)
        finally:
            self._refresh_display_states = previous

    def _refresh_views(self, update_plane=True):
        self._sync_slice_sources(force=update_plane)
        self._sync_plane_roi_history()
        self._sync_plane_view_order()
        self._refresh_content_choices()
        ws = self.workspace
        for view in self.slice_views.values():
            view.plane_line.hide()
        self._sync_overlay_opacity_control()
        self._sync_noise_overlay_control()
        self._sync_streamline_controls()
        t = int(ws.current_t)
        if update_plane:
            self._slice_keys.clear()
        shape = self._get_volume_shape()
        if shape is None:
            self._current_volume = None
            self.colorbar_widget.hide()
            for view in self.slice_views.values():
                view.clear()
            return

        cx, cy, cz = self.slider_x.value(), self.slider_y.value(), self.slider_z.value()
        vol, title, style = self._get_scalar_slice(t)
        labels_3d = self._get_mask_3d()
        noise_region_3d = self._get_noise_region_3d()
        res = self._get_resolution()
        self._current_volume = vol
        self._current_title = title
        if vol is not None:
            if self._maximized_view is None:
                self.colorbar_widget.show()
            configured_cmap = self.display_state()["image"]["cmap"]
            self._current_cmap = style.get("cmap", "gray") if configured_cmap == "auto" else configured_cmap
            cmap = make_colormap(self._current_cmap)
            clim = style.get("clim", None)
            if clim is None:
                clim = self._scalar_fallback_range(vol)
            if self._manual_levels is not None:
                clim = self._manual_levels
            clim = tuple(float(value) for value in clim)
            per_slice = (self._manual_levels is None
                         and self.display_state()["image"]["range_mode"] == "slice"
                         and (clim[0] < 0 < clim[1] or self.combo_content.currentData() == 3)
                         and all(self.display_state(name)["image"]["range_mode"] == "slice"
                                 for name in self.slice_views))
            if not per_slice:
                if self._manual_levels is None:
                    clim = self._cached_image_levels(vol, clim)
                if self.display_state()["image"]["range_mode"] != "slice":
                    clim = self._image_display_range(vol, vol, clim, None)
            selected_plane = None
            if self._selected_plane_idx is not None and 0 <= int(self._selected_plane_idx) < len(ws.planes):
                selected_plane = ws.planes[int(self._selected_plane_idx)]
            orth_center = None
            orth_fov = None
            mode = "plane" if selected_plane is not None else "axis"
            if selected_plane is not None:
                display_labels = self._display_labels_for_frame(t)
                orth_center, orth_fov = self._plane_orthogonal_geometry(selected_plane, t)
                orthogonal = self._plane_orthogonal_slices(
                    vol, display_labels, noise_region_3d, selected_plane, center=orth_center, fov_mm=orth_fov,
                    spacing_mm=max(float(np.min(res)) * 0.75, 0.25),
                )
                orth_spacing = max(float(orth_fov) / max(int(orthogonal[0][0].shape[0]) - 1, 1), 1e-3)
                orth_extent = (
                    -0.5 * float(orth_fov) - 0.5 * orth_spacing,
                    0.5 * float(orth_fov) + 0.5 * orth_spacing,
                    -0.5 * float(orth_fov) - 0.5 * orth_spacing,
                    0.5 * float(orth_fov) + 0.5 * orth_spacing,
                )
                slices = {
                    name: (
                        item[0],
                        item[1],
                        item[2],
                        (item[0].shape[0] // 2, item[0].shape[1] // 2),
                        0,
                        (orth_spacing, orth_spacing),
                        item[3],
                        orth_extent,
                        (0.0, 0.0),
                    )
                    for name, item in zip(("axial", "coronal", "sagittal"), orthogonal)
                }
            else:
                plane_centers = {
                    "axial": None,
                    "coronal": None,
                    "sagittal": None,
                }
                if selected_plane is not None:
                    plane_center = np.asarray(selected_plane.center, dtype=float).reshape(3)
                    plane_centers = {
                        "axial": (plane_center[0], plane_center[1]),
                        "coronal": (plane_center[0], plane_center[2]),
                        "sagittal": (plane_center[1], plane_center[2]),
                    }
                slices = {
                    "axial": (vol[:, :, cz], None if labels_3d is None else labels_3d[:, :, cz], None if noise_region_3d is None else noise_region_3d[:, :, cz], (cx, cy), cz, (res[0], res[1]), "Axial", None, plane_centers["axial"]),
                    "coronal": (vol[:, cy, :], None if labels_3d is None else labels_3d[:, cy, :], None if noise_region_3d is None else noise_region_3d[:, cy, :], (cx, cz), cy, (res[0], res[2]), "Coronal", None, plane_centers["coronal"]),
                    "sagittal": (vol[cx, :, :], None if labels_3d is None else labels_3d[cx, :, :], None if noise_region_3d is None else noise_region_3d[cx, :, :], (cy, cz), cx, (res[1], res[2]), "Sagittal", None, plane_centers["sagittal"]),
                }
            first_view = self.view_grid.order()[0]
            def levels_for(image, name):
                levels = self._image_display_range(image, vol, clim, name)
                if per_slice and (levels == clim or not np.all(np.isfinite(levels))):
                    fallback = self._cached_image_levels(vol, clim)
                    return self._image_display_range(image, vol, fallback, name)
                return levels

            shared_levels = levels_for(slices[first_view][0], None) if self.view_grid.plane_review else None
            for plane, (image, labels, noise_region, cursor, fixed, view_spacing, view_title, extent, view_center) in slices.items():
                spec = PLANE_SPECS[plane]
                slice_key = (
                    mode, self.combo_content.currentData(), tuple(image.shape),
                    tuple(view_spacing), None if extent is None else tuple(extent),
                    None if view_center is None else tuple(view_center),
                    None if selected_plane is None else tuple(np.asarray(selected_plane.center)),
                    None if selected_plane is None else tuple(np.asarray(selected_plane.normal)),
                )
                previous_key = self._slice_keys.get(plane)
                view_levels = shared_levels if shared_levels is not None else levels_for(image, plane)
                if plane == first_view:
                    self._set_colorbar(make_colormap(self._slice_colormap(plane)), view_levels, title)
                noise_overlay = self._noise_region_overlay(noise_region, plane)
                if previous_key == slice_key:
                    self.slice_views[plane].update_image(
                        image, self._label_overlay(labels, plane), cursor, fixed, view_levels,
                        noise_overlay=noise_overlay,
                    )
                else:
                    self.slice_views[plane].set_slice(
                        image, self._label_overlay(labels, plane), view_spacing, cursor, fixed,
                        cmap, view_levels, extent=extent, view_center=view_center,
                        noise_overlay=noise_overlay,
                    )
                    self._slice_keys[plane] = slice_key
                stream_center = (orth_center + self._view_slice_offset(plane) if selected_plane is not None else orth_center)
                self._update_slice_streamlines(plane, t, labels, selected_plane, stream_center, orth_fov)
                if mode == "plane" and selected_plane is not None:
                    offset = self._plane_browse_offsets[plane]
                    self.slice_views[plane].set_title(view_title, f"{offset:+.1f} mm" if abs(offset) > 1e-8 else "selected plane")
                    normal = np.asarray(selected_plane.normal, dtype=float)
                    plane_axes = {name: plane_orientation_labels(*basis)
                                  for name, basis in self._plane_view_bases(normal).items()}
                    self.slice_views[plane].set_orientation_labels(*plane_axes[plane])
                else:
                    self.slice_views[plane].set_title(view_title, f"{spec.fixed_name} {int(fixed) + 1}")
                    self.slice_views[plane].set_orientation_labels()
                self.slice_views[plane].set_plane_intersection(
                    None if selected_plane is None or mode == "plane" else self._plane_intersection_for_slice(
                        selected_plane, spec.fixed_axis, fixed, shape, res
                    )
                )
                if self._plane_gesture_active:
                    self.slice_views[plane].clear_contours()
                elif not self._playback_active:
                    if mode == "plane" and plane == "axial" and abs(self._plane_browse_offsets[plane]) < 1e-8:
                        self.slice_views[plane].set_contours(
                            self._selected_plane_contours(
                                selected_plane,
                                t,
                                orth_fov,
                                max(float(np.min(res)) * 0.75, 0.25),
                            )
                        )
                    else:
                        self.slice_views[plane].clear_contours()
                self._style_slice(plane)
                geometry_handles = self._plane_rotation_enabled and selected_plane is not None
                rotating = geometry_handles and plane != "axial"
                angle = 0.0
                if rotating:
                    horizontal, vertical = self._plane_view_bases(selected_plane.normal)[plane]
                    nh, nv = np.dot(selected_plane.normal, horizontal), np.dot(selected_plane.normal, vertical)
                    rotating = np.hypot(nh, nv) > 1e-8
                    angle = np.degrees(np.arctan2(-nh, nv))
                self.slice_views[plane].set_plane_translation(geometry_handles)
                self.slice_views[plane].set_plane_rotation(rotating, angle)
                self._update_plane_reference_guides(plane, selected_plane)
                seg_cfg = self.display_state(plane)["segmentation"]
                boundary_labels = self._filtered_display_labels(labels, plane) if seg_cfg["visible"] and seg_cfg["mode"] in {"outline", "both"} else None
                colors = {int(v): seg_cfg["colors"].get(str(int(v)), self._label_color(int(v))) for v in np.unique(boundary_labels) if v > 0} if boundary_labels is not None else {}
                self.slice_views[plane].set_segmentation_boundaries(boundary_labels, colors, seg_cfg["line_width"], seg_cfg.get("opacity", self.workspace.segmentation.opacity))
        else:
            self.colorbar_widget.hide()
            self._colorbar_state = None
            for view in self.slice_views.values():
                view.clear()

        self._update_value_label(vol, title)
        self._update_plane_metric_label()
        self._sync_velocity_colorbars()

    def refresh_plane_contours(self):
        plane_idx = self._selected_plane_idx
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        try:
            if abs(self._plane_browse_offsets["axial"]) > 1e-8:
                self.slice_views["axial"].clear_contours()
                return
            plane = self.workspace.planes[int(plane_idx)]
            t = int(self.workspace.current_t)
            override = self._contour_display_override
            if override is not None and override[0] == int(plane_idx) and override[1] == t:
                display_contours = override[2]
                polygon = np.asarray(override[3], dtype=float).reshape(-1, 2)
                if display_contours is not None and len(polygon) >= 3:
                    polygon = np.vstack((polygon, polygon[0]))
                    updated = list(display_contours)
                    cyan = [i for i, item in enumerate(updated) if item[1] == "#00f5d4"]
                    if cyan:
                        replace_index = max(cyan, key=lambda i: abs(polygon_area(updated[i][0])))
                        updated[replace_index] = (polygon, "#00f5d4", 1.6, False)
                    else:
                        updated.append((polygon, "#00f5d4", 1.6, False))
                    self.slice_views["axial"].set_contours(updated)
                    self._contour_display_override = None
                    return
            fov_mm = self._plane_orthogonal_geometry(plane, t)[1]
            spacing_mm = max(float(np.min(self._get_resolution())) * 0.75, 0.25)
            contours = self._selected_plane_contours(plane, t, fov_mm, spacing_mm)
            self.slice_views["axial"].set_contours(contours)
        except Exception:
            return

    def _plane_axes(self, normal):
        if self._draft_plane_basis is not None:
            u, v = self._draft_plane_basis
            n = np.asarray(normal)/max(np.linalg.norm(normal), 1e-12)
            if np.dot(np.cross(u, v), n) > 1-1e-8:
                return u.copy(), v.copy()
        return self._canonical_plane_axes(normal)

    @staticmethod
    def _canonical_plane_axes(normal):
        normal = np.asarray(normal, dtype=float)
        normal = normal / (np.linalg.norm(normal) + 1e-12)
        reference = np.eye(3, dtype=float)[int(np.argmin(np.abs(normal)))]
        u = np.cross(reference, normal)
        u = u / (np.linalg.norm(u) + 1e-12)
        v = np.cross(normal, u)
        v = v / (np.linalg.norm(v) + 1e-12)
        return u, v

    def _analysis_segmentation_inputs(self):
        ws = self.workspace
        from pingu.algorithms.geometry import measurement_segmentation
        arrays = (ws.segmask_binary, ws.segmask_labels, ws.segmask_raw, ws.segmask_labels_3d,
                  ws.segmentation_analysis_binary, ws.segmentation_analysis_labels,
                  ws.segmentation_analysis_labels_3d, ws.branch_labels, ws.geometry_branch_labels)
        key = (id(ws), int(ws.segmentation.revision), tuple(self._array_cache_token(array) for array in arrays),
               tuple(ws.resolution), ws.segmentation.active_source)
        geometry = self._cached("plane_analysis_segmentation", key,
                                lambda: measurement_segmentation(ws), max_items=1)
        return geometry.binary, geometry.labels, geometry.branches, geometry.spacing

    def _display_plane_region(self, plane, t):
        return self._effective_plane_region(plane, t, display_only=True)

    def _effective_plane_region(self, plane, t, *, return_source=False, display_only=False):
        from ..core.plane_state import requires_manual_contour, has_manual_contour
        if requires_manual_contour(plane) and not has_manual_contour(plane):
            return (None, None) if return_source else None
        ws = self.workspace
        mask, labels, branches, seg_spacing = self._analysis_segmentation_inputs()
        manual_canvas = mask is None
        if manual_canvas:
            from pingu.algorithms.geometry import measurement_segmentation
            geometry = measurement_segmentation(ws, manual_planes=[plane])
            mask, labels, branches, seg_spacing = geometry.binary, geometry.labels, geometry.branches, geometry.spacing
        if mask is None:
            return (None, None) if return_source else None
        mask = np.asarray(mask, dtype=bool)
        if mask.ndim not in (3, 4):
            return (None, None) if return_source else None
        plane_seg_label = int(getattr(plane, "segmentation_label", 0) or 0)
        key = (id(plane), id(mask), id(labels), id(branches), ws.segmentation.revision,
               getattr(plane, "geometry_revision", 0), getattr(plane, "roi_revision", 0),
               tuple(plane.center), tuple(plane.normal), tuple(seg_spacing), tuple(ws.origin),
               int(plane.label), plane_seg_label,
               repr(getattr(plane, "roi_polygon_uv_mm", []) or []),
               repr(getattr(plane, "roi_edit_operations", {}) or {}))
        history = {} if display_only else self._cached("plane_roi_history", key, dict, max_items=8)
        branch_grid = self._cached(
            "plane_branch_grid", (id(branches), tuple(seg_spacing), tuple(ws.origin)),
            lambda: _build_branch_grid(branches, seg_spacing, np.asarray(ws.origin)-0.5*np.asarray(seg_spacing) if ws.segmentation_analysis_binary is not None else ws.origin), max_items=1,
        )
        target = _target_label_for_plane(plane, branches, np.asarray(seg_spacing), ws.origin)

        voxel_centered = manual_canvas or ws.segmentation_analysis_binary is not None
        grid_origin = np.asarray(ws.origin) - 0.5 * np.asarray(seg_spacing) if voxel_centered else ws.origin

        def build(frame):
            from ..algorithms.metrics.sampling import _build_plane_support_mesh

            mask_phase = min(frame, mask.shape[3] - 1) if mask.ndim == 4 else None
            mask_t = mask[..., mask_phase] if mask_phase is not None else mask
            operations = (getattr(plane, "roi_edit_operations", {}) or {}).get(str(frame), ())
            support = None
            if not manual_canvas and not operations and not requires_manual_contour(plane):
                label_phase = min(frame, labels.shape[3] - 1) if labels is not None and labels.ndim == 4 else None
                source = (id(ws), ws.segmentation.revision, self._array_cache_token(mask),
                          self._array_cache_token(labels), mask_phase, label_phase,
                          plane_seg_label, tuple(seg_spacing), tuple(grid_origin))
                if display_only:
                    bucket = self._cached("display_plane_support", int(t),
                                          lambda: ByteLRUCache(32 * 1024 ** 2), max_items=1)
                else:
                    bucket = self._cache.get("plane_vessel_support")
                    if bucket is None:
                        bucket = self._cache["plane_vessel_support"] = ByteLRUCache(32 * 1024 ** 2)
                if source not in bucket:
                    label_t = labels[..., label_phase] if label_phase is not None else labels
                    if plane_seg_label > 0 and label_t is not None and label_t.shape == mask_t.shape:
                        mask_t = mask_t & (label_t == plane_seg_label)
                    bucket[source] = _build_plane_support_mesh(mask_t, seg_spacing, grid_origin)
                support = bucket[source]
                if support is None:
                    return None
            elif plane_seg_label > 0 and labels is not None:
                labels_t = np.asarray(labels)
                if labels_t.ndim == 4:
                    labels_t = labels_t[..., min(frame, labels_t.shape[3] - 1)]
                if labels_t.shape == mask_t.shape:
                    mask_t = mask_t & (labels_t == plane_seg_label)
            return _build_plane_slice_region(
                mask_t, plane, seg_spacing, ws.origin, support_mesh=support,
                branch_grid=branch_grid, target_label=target,
                select_connected=True, frame_index=frame, voxel_centered=voxel_centered,
            )

        from pingu.algorithms.planes.contour import interpolate_plane_regions
        frame = max(0, int(t))
        region, source = _resolve_plane_roi_frame(history, plane, frame, build,
            time_count=max(1, ws.time_count()),
            interpolate=lambda a, b, w: interpolate_plane_regions(a, b, w, plane,
                mask.shape[:3], seg_spacing, ws.origin, voxel_centered=manual_canvas or ws.segmentation_analysis_binary is not None))
        if history['_roi_frame_provenance'][frame]['mode'] == 'interpolated':
            source = None
        return (region, source) if return_source else region

    def _plane_region_coordinates(self, region, plane):
        if region is None or getattr(region, "n_points", 0) == 0:
            return None
        normal = np.asarray(plane.normal, dtype=float)
        u, v = self._plane_axes(normal)
        center_world = np.asarray(plane.center, dtype=float) + np.asarray(self.workspace.origin, dtype=float)
        relative = np.asarray(region.points, dtype=float) - center_world.reshape(1, 3)
        return np.dot(relative, u), np.dot(relative, v), u, v

    def _region_surface(self, region):
        if region is None or getattr(region, "n_points", 0) == 0:
            return None
        cache_key = id(region)
        cached = self._plane_region_surface_cache.get(cache_key)
        if cached is not None and cached[0] is region:
            return cached[1]
        if getattr(region, "faces", None) is not None:
            surface = region
        else:
            try:
                surface = _extract_surface(region)
            except Exception:
                return None
        if surface is None or surface.n_points == 0:
            return None
        if len(self._plane_region_surface_cache) >= 24:
            self._plane_region_surface_cache.pop(next(iter(self._plane_region_surface_cache)))
        self._plane_region_surface_cache[cache_key] = (region, surface)
        return surface

    def _plane_region_boundary_contours(self, region, plane):
        surface = self._region_surface(region)
        if surface is None:
            return []
        edges = surface.extract_feature_edges(
            boundary_edges=True,
            feature_edges=False,
            manifold_edges=False,
            non_manifold_edges=False,
        ).strip()
        projected = self._plane_region_coordinates(edges, plane)
        if projected is None:
            return []
        coord_u, coord_v, _u, _v = projected
        points = np.column_stack((coord_u, coord_v))
        lines = np.asarray(edges.lines, dtype=np.int64)
        contours = []
        cursor = 0
        while cursor < len(lines):
            count = int(lines[cursor])
            point_ids = lines[cursor + 1:cursor + 1 + count]
            if count >= 3:
                contours.append(points[point_ids])
            cursor += count + 1
        return contours

    def _smooth_plane_display_mask(self, binary, axis_mm):
        binary = np.asarray(binary, dtype=bool)
        values = binary.astype(np.float32)
        area_pixels = int(np.count_nonzero(binary))
        if area_pixels == 0:
            return values
        grid_spacing_mm = float(abs(axis_mm[-1] - axis_mm[0]) / max(len(axis_mm) - 1, 1))
        base_sigma = max(0.8, 1.0 / max(grid_spacing_mm, 1e-6))
        extra_sigma = max(0.0, float(self._plane_display_smoothing_sigma))
        diameter_pixels = 2.0 * np.sqrt(area_pixels / np.pi)
        sigma = min(float(np.hypot(base_sigma, extra_sigma)), 0.1 * diameter_pixels)
        return gaussian_filter(values, sigma=sigma)

    def _sample_smooth_region_mask(self, region, plane, fov_mm, sample_spacing_mm):
        surface = self._region_surface(region)
        projected = self._plane_region_coordinates(surface, plane)
        if projected is None:
            return None
        coord_u, coord_v, _u, _v = projected
        raw_faces = getattr(surface, "faces", None)
        if raw_faces is None:
            return None
        faces = np.asarray(raw_faces, dtype=np.int64).reshape(-1)
        if faces.size == 0:
            return None
        low = max(-.5 * fov_mm, min(np.min(coord_u), np.min(coord_v)) - 4.)
        high = min(.5 * fov_mm, max(np.max(coord_u), np.max(coord_v)) + 4.)
        if high <= low:
            return None
        spacing = max(min(float(sample_spacing_mm), .25), .001)
        sample_count = int(np.clip(np.ceil((high - low) / spacing) + 1, 65, 257))
        axis_mm = np.linspace(low, high, sample_count)
        binary = np.zeros((sample_count, sample_count), dtype=bool)
        cursor = 0
        while cursor < len(faces):
            count = int(faces[cursor])
            point_ids = faces[cursor + 1:cursor + 1 + count]
            cursor += count + 1
            if count < 3 or np.any(point_ids < 0) or np.any(point_ids >= len(coord_u)):
                continue
            polygon = np.column_stack((coord_u[point_ids], coord_v[point_ids]))
            lo_u = max(0, int(np.searchsorted(axis_mm, np.min(polygon[:, 0]), side="left")) - 1)
            hi_u = min(sample_count, int(np.searchsorted(axis_mm, np.max(polygon[:, 0]), side="right")) + 1)
            lo_v = max(0, int(np.searchsorted(axis_mm, np.min(polygon[:, 1]), side="left")) - 1)
            hi_v = min(sample_count, int(np.searchsorted(axis_mm, np.max(polygon[:, 1]), side="right")) + 1)
            if lo_u >= hi_u or lo_v >= hi_v:
                continue
            grid_u, grid_v = np.meshgrid(axis_mm[lo_u:hi_u], axis_mm[lo_v:hi_v], indexing="ij")
            if polygon_area(polygon) < 0.0:
                polygon = polygon[::-1]
            inside = Path(polygon).contains_points(
                np.column_stack((grid_u.ravel(), grid_v.ravel())), radius=1e-7,
            )
            binary[lo_u:hi_u, lo_v:hi_v] |= inside.reshape(grid_u.shape)
        if not np.any(binary):
            return None
        binary = binary_fill_holes(binary)
        return self._smooth_plane_display_mask(binary, axis_mm), axis_mm

    def open_plane_display_settings(self):
        return self.open_display_settings()

    def reset_state(self):
        self._plane_browse_offsets = dict.fromkeys(self._plane_browse_offsets, 0.0)
        self.set_plane_rotation_enabled(False)
        self._draft_plane_basis = None
        from pingu.ui.display.display_settings import merge_display, saved_display_defaults
        self.workspace.render_settings["viewer_display"] = merge_display(
            saved_display_defaults(), self.workspace.render_settings.get("viewer_display", {}))
        self._stop_plane_roi_editor()
        self._selected_plane_idx = None
        self._sync_plane_view_order(force=True)
        self._cache.clear()
        self._gpu_slice_sampler.clear()
        self._overlay_rgba_cache.clear()
        self._plane_region_surface_cache.clear()
        self._manual_levels = None
        self._current_volume = None
        self._current_title = ""
        self._noise_overlay_visible = False
        self._noise_overlay_opacity = 0.35
        self._streamline_cache.clear()
        self._streamline_values_cache.clear()
        state = self.workspace.render_settings.get("viewer_display", {})
        for mode in ("planar", "projection"):
            state.setdefault(mode, {})["enabled"] = False
        state.setdefault("noise", {})["visible"] = False
        for check in (self.check_planar_streamlines, self.check_projected_streamlines):
            check.blockSignals(True)
            check.setChecked(False)
            check.blockSignals(False)
        self._sync_streamline_controls()
        self._slice_keys.clear()
        self._colorbar_state = None
        self._plane_roi_undo.clear()
        self._plane_roi_redo.clear()
        self._plane_roi_workspace = self.workspace
        self._plane_roi_planes = tuple(self.workspace.planes)
        self._contour_display_override = None
        self.label_value.setText("Voxel: -   Value: -")
        self.label_plane_metric.setText("Flow —")
        self.contour_controls.hide()
        self.btn_edit_contour.setEnabled(False)
        self.btn_noise_overlay.blockSignals(True)
        self.btn_noise_overlay.setChecked(False)
        self.btn_noise_overlay.blockSignals(False)
        self.slider_noise_overlay_opacity.blockSignals(True)
        self.slider_noise_overlay_opacity.setValue(0)
        self.slider_noise_overlay_opacity.blockSignals(False)
        self.label_noise_overlay_opacity.setText("0%")
        self._sync_display_legacy_controls()
        self._sync_display_panel()
        self._refresh_content_choices()
        for view in self.slice_views.values():
            view.clear()
