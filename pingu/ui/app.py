from collections import deque
from dataclasses import dataclass
from functools import partial
from pathlib import Path
import copy
import json
import os
import signal
import sys
import time
import traceback

os.environ["QT_API"] = "pyside6"

from PySide6 import QtCore, QtGui, QtWidgets
import numpy as np

from ..algorithms import (
    augment_plane_metrics_with_derived,
    filter_paths_by_segmentation,
    save_plane_pixelwise_h5,
)
from pingu.ui.display.measurement_view import initialize_review, style_generated_objects, PLANE_COLOR
from ..config import (
    BACKGROUND_COLOR,
    apply_config_bundle_to_workspace,
    bundle_to_pingu_kwargs,
    load_config_bundle,
)
from ..core.models import ObjectKind, StepId, Workspace
from ..core.pipeline import PipelineEngine
from ..core.plane_state import (
    invalidate_planes,
    metric_validity,
    mutation_snapshot,
    plane_signature,
    refresh_plane_consistency,
    remove_planes,
    selected_metric,
    workspace_signature,
)
from ..core.preprocessing import missing_background_correction, supports_joint_model
from ..core.workflow import (
    execution_order, stage_plan as _workflow_stage_plan, stage_steps as _workflow_run_all_steps,
)
from ..rendering.style import plane_display_size
from .ortho_viewer import OrthoViewer
from .theme import (
    SemanticButtonBox,
    apply_application_theme,
    configure_high_dpi,
    interface_accent,
    interface_icon,
    semantic_button,
    standard_icon,
)
from .viewer import SceneController
from pingu.io.planes import assign_plane_names, named_plane_metrics, save_plane_positions
from pingu.runtime.tasks import TaskCancelled, check_cancelled
from pingu.ui.editing.geometry_editing import GeometryEditingMixin
from pingu.ui.editing.plane_editing import PlaneEditingMixin, _PlaneCommand
from pingu.ui.editing.plane_interaction import PlaneDragHandles, PlaneSelectionMixin
from pingu.ui.editing.segmentation import SegmentationActionsMixin
from pingu.ui.panels.action_settings import ActionSettingsMixin, action_sections
from pingu.ui.panels.browser import (
    ContextStack,
    _BROWSER_GROUP_ROLE,
    _BROWSER_NODE_ROLE,
    _BROWSER_PATH_INDEX_ROLE,
    _parse_grouped_index,
    _parse_path_index,
    _parse_pathline_index,
    _parse_plane_index,
)
from pingu.ui.panels.inputs import InputActionsMixin
from pingu.ui.panels.measurements import SelectionInfoPanel, consistency_rows
from pingu.ui.panels.plots import MeasurementPlotsMixin, _ANALYSIS_MODE_ITEMS, _flowrate_display_curve
from pingu.ui.panels.progress import TaskProgressDialog
from pingu.ui.panels.review import ReviewMixin
from pingu.ui.panels.workspace_layout import FrameNavigationFilter, StageShortcuts, WorkspaceLayoutMixin
from pingu.ui.workers import _FunctionTaskWorker, _PathlineTaskWorker, _PipelineTaskWorker


_BACKGROUND_PHASE_METHOD_ITEMS = [
    ("MSAC", "msac"),
    ("WRLS + ARTO", "wrls_arto"),
]


_WORKFLOW_STAGES = [
    ("Preprocessing", "correction"),
    ("Centerline & Planes", "centerline"),
    ("Planes & Measurements", "hemodynamics"),
]

_WORKFLOW_STEPS = {
    "correction": {StepId.SEGMENT_AND_BGC, StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC, StepId.REMOVE_NOISE, StepId.GENERATE_PCMRA},
    "centerline": {
        StepId.GENERATE_SKELETON,
        StepId.EDIT_SKELETON,
        StepId.GENERATE_GRAPH,
        StepId.EDIT_GRAPH,
        StepId.GENERATE_PLANES,
    },
    "hemodynamics": {
        StepId.COMPUTE_PLANE_METRICS,
        StepId.COMPUTE_PWV,
        StepId.COMPUTE_DERIVED_METRICS,
        StepId.GENERATE_STREAMLINES,
        StepId.PLANE_STREAMLINES,
    },
}

_WORKFLOW_ACTIONS = {
    "correction": "Prepare Case",
    "centerline": "Build Centerlines && Planes",
    "hemodynamics": "Calculate Metrics",
}

_STAGE_SHORTCUTS = {
    "correction": ("Edit Segmentation…", StepId.UNWRAP_PHASE, StepId.REMOVE_NOISE),
    "centerline": (StepId.EDIT_SKELETON, StepId.EDIT_GRAPH, StepId.GENERATE_PLANES),
    "hemodynamics": (StepId.COMPUTE_PLANE_METRICS, StepId.COMPUTE_DERIVED_METRICS, StepId.COMPUTE_PWV),
}
_STAGE_SHORTCUT_STYLE = {
    "Edit Segmentation…": ("Edit segmentation", "planes", "edit"),
    StepId.UNWRAP_PHASE: ("Unwrap phase", "wave", "measure"),
    StepId.REMOVE_NOISE: ("Noise removal", "wave", "measure"),
    StepId.EDIT_SKELETON: ("Edit skeleton", "skeleton", "edit"),
    StepId.EDIT_GRAPH: ("Edit graph", "graph", "edit"),
    StepId.GENERATE_PLANES: ("Place planes", "planes", "geometry"),
    StepId.COMPUTE_PLANE_METRICS: ("Basic metrics", "metrics", "measure"),
    StepId.COMPUTE_DERIVED_METRICS: ("Advanced metrics", "metrics", "measure"),
    StepId.COMPUTE_PWV: ("Set up PWV", "wave", "measure"),
}

_WORKFLOW_STEP_ORDER = (
    StepId.SEGMENT_AND_BGC, StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC,
    StepId.REMOVE_NOISE, StepId.GENERATE_PCMRA, StepId.GENERATE_SKELETON,
    StepId.EDIT_SKELETON, StepId.GENERATE_GRAPH, StepId.EDIT_GRAPH, StepId.GENERATE_PLANES,
    StepId.COMPUTE_PLANE_METRICS, StepId.COMPUTE_DERIVED_METRICS, StepId.GENERATE_STREAMLINES,
    StepId.PLANE_STREAMLINES, StepId.COMPUTE_PWV,
)


class _StagePlanMenu(QtWidgets.QMenu):
    def mouseReleaseEvent(self, event):
        row = self.actionAt(event.position().toPoint())
        if row and row.isCheckable() and row.isEnabled() and event.button() == QtCore.Qt.LeftButton:
            row.toggle()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        row = self.activeAction()
        if row and row.isEnabled() and row.isCheckable() and event.key() == QtCore.Qt.Key_Space:
            row.toggle()
            event.accept()
            return
        super().keyPressEvent(event)


class _StepActionsMenu(QtWidgets.QMenu):
    parametersRequested = QtCore.Signal(object)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.RightButton:
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.RightButton:
            action = self.actionAt(event.position().toPoint())
            if action and action.isEnabled() and not action.isSeparator() and not action.menu():
                self.close()
                self.parametersRequested.emit(action)
            event.accept()
        else:
            super().mouseReleaseEvent(event)


@dataclass
class _VideoExportOptions:
    out_dir: str
    export_plane: bool
    export_wss: bool
    export_tke: bool
    export_pg: bool
    export_streamlines: bool


class MainWindow(
    MeasurementPlotsMixin,
    SegmentationActionsMixin,
    InputActionsMixin,
    PlaneSelectionMixin,
    GeometryEditingMixin,
    WorkspaceLayoutMixin,
    ReviewMixin,
    PlaneEditingMixin,
    ActionSettingsMixin,
    QtWidgets.QMainWindow,
):
    def __init__(self, config_dir=None):
        super().__init__()
        self.setWindowTitle("PINGU")
        icon_path = Path(__file__).with_name("assets") / "pingu-logo.png"
        self.setWindowIcon(QtGui.QIcon(str(icon_path)))
        self.setAcceptDrops(True)
        self.resize(1800, 980)
        self.setMinimumSize(1280, 700)
        self._config_bundle = load_config_bundle(config_dir)
        apply_application_theme(QtWidgets.QApplication.instance(),
                                self._config_bundle.get("ui", {}).get("theme", "dark"))
        self.workspace = Workspace()
        self.workspace._defer_preprocess_qc = True
        apply_config_bundle_to_workspace(self.workspace, self._config_bundle)
        initialize_review(self.workspace)
        self.pipeline = PipelineEngine()
        self.scene = None
        self._play_timer = QtCore.QTimer(self)
        self._play_timer.setSingleShot(True)
        self._play_timer.timeout.connect(self._on_play_tick)
        self._playback_frame_times_ms = deque(maxlen=24)
        self._playback_render_times_ms = deque(maxlen=24)
        self._playback_last_tick_started_at = None
        self._timeline_scrub_timer = QtCore.QTimer(self)
        self._timeline_scrub_timer.setSingleShot(True)
        self._timeline_scrub_timer.setInterval(30)
        self._timeline_scrub_timer.timeout.connect(self._apply_pending_timeline_value)
        self._pending_timeline_value = None
        self._keyboard_navigation_active = False
        self._edit_mode = None
        self._edit_group_name = ""
        self._edit_info_label = None
        self._edit_btn_edge = None
        self._edit_panel = None
        self._edit_btn_save = None
        self._edit_btn_cancel = None
        self._edit_visibility_snapshot = None
        self._edit_segmentation_visible_snapshot = None
        self._plane_drag_active = False
        self._plane_drag_index = None
        self._plane_widget_initializing = False
        self._plane_drag_metrics_dirty = False
        self._plane_edit_enabled = False
        self._initialize_plane_transactions()
        self._plane_handles = None
        self._plane_edit_had_metrics = False
        self._plane_axis_u = None
        self._plane_axis_v = None
        self._selected_plane_index = -1
        self._plane_selection_order = []
        self._plane_pressure_result = None
        self._pipeline_thread = None
        self._dicom_conversion_thread = None
        self._dicom_conversion_worker = None
        self._dicom_conversion_progress = None
        self._pipeline_worker = None
        self._pipeline_progress_dialog = None
        self._pipeline_task_label = ""
        self._pathline_thread = None
        self._pathline_worker = None
        self._pathline_progress_dialog = None
        self._pathline_selected_plane_idx = None
        self._labeler_process = None
        self._labeler_export_running = False
        self._labeler_segmentation_path = ""
        self._labeler_segmentation_mtime_ns = None
        self._labeler_process_output = {"stdout": "", "stderr": ""}
        self._last_quality_report = None
        self._active_input_case = None
        self._input_signature = None
        self._build_ui()
        self._bind_scene()
        self._frame_navigation_filter = FrameNavigationFilter(
            self, self._queue_keyboard_time_step, self._finish_keyboard_time_step)
        self._esc_shortcut = QtGui.QShortcut(QtCore.Qt.Key_Escape, self)
        self._esc_shortcut.setContext(QtCore.Qt.ApplicationShortcut)
        self._esc_shortcut.activated.connect(self._force_exit_edit)
        QtCore.QTimer.singleShot(0, self._setup_focus_behavior)
        self.ortho_viewer.timeStepRequested.connect(self._on_ortho_time_step)
        self.ortho_viewer.planeRoiChanged.connect(self._on_plane_roi_changed)
        self.ortho_viewer.planeRoiEditStarted.connect(self._begin_roi_transaction)
        self.ortho_viewer.planeRoiEditFinished.connect(self._finish_roi_transaction)
        self._refresh_all()

    def _setup_focus_behavior(self):
        try:
            self.plotter.setFocusPolicy(QtCore.Qt.ClickFocus)
        except Exception:
            pass

    def _build_ui(self):
        self._build_menu()
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        workflow_row = QtWidgets.QHBoxLayout()
        workflow_row.setSpacing(8)
        self.btn_open_case = QtWidgets.QToolButton()
        self.btn_open_case.setText("Open case")
        self.btn_open_case.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        open_menu = QtWidgets.QMenu(self.btn_open_case)
        for action in self._input_case_actions[:3]:
            open_menu.addAction(action)
        self.btn_open_case.setMenu(open_menu)
        workflow_row.addWidget(self.btn_open_case)
        self.workflow_tabs = QtWidgets.QTabBar()
        self.workflow_tabs.setDocumentMode(True)
        self.workflow_tabs.setExpanding(True)
        self.workflow_tabs.setDrawBase(False)
        for label, _stage_key in _WORKFLOW_STAGES:
            self.workflow_tabs.addTab(label.replace("&", "&&"))
        workflow_row.addWidget(self.workflow_tabs, 1)
        self.btn_import_segmentation = QtWidgets.QPushButton("Import Segmentation…")
        self.btn_import_segmentation.setEnabled(False)
        self.btn_import_segmentation.clicked.connect(self._on_import_segmentation)
        self.stage_qc_button = QtWidgets.QToolButton()
        self.stage_qc_button.setObjectName("missingResults")
        self.stage_qc_button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.stage_qc_button.clicked.connect(self._toggle_stage_qc_panel)
        self.stage_qc_button.hide()
        workflow_row.addWidget(self.stage_qc_button)
        self._stage_qc_timer = QtCore.QTimer(self)
        self._stage_qc_timer.setSingleShot(True)
        self._stage_qc_timer.timeout.connect(self._refresh_stage_qc)
        self._stage_qc_key = self._stage_qc_future_key = None
        self._stage_qc_future = self._stage_qc_executor = None
        root.addLayout(workflow_row)

        self.workspace_pages = QtWidgets.QStackedWidget()
        self.workspace_pages.setObjectName('workspacePages')
        root.addWidget(self.workspace_pages, 1)
        self.workspace_page = QtWidgets.QWidget()
        self.workspace_pages.addWidget(self.workspace_page)
        workspace_layout = QtWidgets.QVBoxLayout(self.workspace_page)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(8)
        self.empty_workspace = QtWidgets.QWidget(self.workspace_page)
        empty = QtWidgets.QVBoxLayout(self.empty_workspace)
        empty.setAlignment(QtCore.Qt.AlignCenter)
        empty.setSpacing(12)
        logo = QtWidgets.QLabel()
        logo.setPixmap(self.windowIcon().pixmap(80, 80))
        empty.addWidget(logo, alignment=QtCore.Qt.AlignCenter)
        title = QtWidgets.QLabel("Open a 4D Flow case")
        title.setStyleSheet("font-size: 23px; font-weight: 600;")
        title.setAlignment(QtCore.Qt.AlignCenter)
        empty.addWidget(title)
        buttons = QtWidgets.QHBoxLayout()
        for label, callback in (("Open H5…", self._on_load_h5),
                                ("Import DICOM…", self._on_load_dicom),
                                ("Open Workspace…", self._on_open_workspace)):
            button = QtWidgets.QPushButton(label)
            if callback == self._on_load_h5:
                button.setProperty("role", "primary")
            button.clicked.connect(callback)
            buttons.addWidget(button)
        empty.addLayout(buttons)
        hint = QtWidgets.QLabel("Drop an H5 file or DICOM folder here")
        hint.setAlignment(QtCore.Qt.AlignCenter)
        empty.addWidget(hint)
        guide = QtWidgets.QToolButton()
        guide.setText("Demo guide")
        guide.setCursor(QtCore.Qt.PointingHandCursor)
        guide.setIcon(interface_icon("document", interface_accent("geometry", self)))
        guide.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        guide.setToolTip("Open the demo walkthrough in your browser.")
        guide.clicked.connect(self._open_demo_guide)
        empty.addWidget(guide, alignment=QtCore.Qt.AlignCenter)
        workspace_layout.addWidget(self.empty_workspace, 1)
        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.workspace_splitter = splitter
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        splitter.setObjectName("workspaceColumns")
        workspace_layout.addWidget(splitter, 1)
        left = QtWidgets.QWidget()
        left.setMinimumWidth(220)
        left_lay = QtWidgets.QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(6)
        self.left_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.left_splitter.setChildrenCollapsible(False)
        self.left_splitter.setHandleWidth(6)
        browser_panel = QtWidgets.QWidget()
        browser_layout = QtWidgets.QVBoxLayout(browser_panel)
        browser_layout.setContentsMargins(0, 0, 0, 0)
        self._build_browser(browser_layout)
        self.left_splitter.addWidget(browser_panel)
        left_lay.addWidget(self.left_splitter)
        mid = QtWidgets.QWidget()
        mid.setMinimumWidth(220)
        mid_lay = QtWidgets.QVBoxLayout(mid)
        mid_lay.setContentsMargins(0, 0, 0, 0)
        mid_lay.setSpacing(6)
        if os.environ.get("PINGU_SSH_RENDERING") == "1":
            from pingu.ui.display.remote_plotter import RemotePlotter
            self.plotter = RemotePlotter(self)
        else:
            from pyvistaqt import QtInteractor
            self.plotter = QtInteractor(self, auto_update=False)
        self.plotter.setFocusPolicy(QtCore.Qt.ClickFocus)
        mid_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.mid_splitter = mid_splitter
        mid_splitter.setChildrenCollapsible(False)
        mid_splitter.setHandleWidth(6)
        plotter_panel = QtWidgets.QWidget()
        plotter_layout = QtWidgets.QVBoxLayout(plotter_panel)
        plotter_layout.setContentsMargins(0, 0, 0, 0)
        plotter_layout.setSpacing(3)
        self._build_geometry_toolbar(plotter_layout)
        plotter_layout.addWidget(self.plotter, 1)
        range_bar = QtWidgets.QGridLayout()
        range_bar.setVerticalSpacing(2)
        range_bar.addWidget(QtWidgets.QLabel("Window"), 0, 0)
        self.slider_render_window = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_render_window.setRange(1, 1000)
        self.slider_render_window.setEnabled(False)
        self.slider_render_window.setToolTip("Adjust window width")
        range_bar.addWidget(self.slider_render_window, 0, 1)
        self.label_render_window = QtWidgets.QLabel("—")
        self.label_render_window.setMinimumWidth(52)
        range_bar.addWidget(self.label_render_window, 0, 2)
        range_bar.addWidget(QtWidgets.QLabel("Level"), 1, 0)
        self.slider_render_level = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_render_level.setRange(0, 1000)
        self.slider_render_level.setEnabled(False)
        self.slider_render_level.setToolTip("Adjust window level")
        range_bar.addWidget(self.slider_render_level, 1, 1)
        self.label_render_level = QtWidgets.QLabel("—")
        self.label_render_level.setMinimumWidth(52)
        range_bar.addWidget(self.label_render_level, 1, 2)
        self.btn_reset_render_range = QtWidgets.QPushButton("Auto")
        self.btn_reset_render_range.setToolTip("Restore the automatic range for the selected scalar object")
        self.btn_reset_render_range.setEnabled(False)
        self.btn_reset_render_range.clicked.connect(self._reset_selected_render_range)
        range_bar.addWidget(self.btn_reset_render_range, 0, 3, 2, 1)
        range_bar.setColumnStretch(1, 1)
        self.slider_render_window.valueChanged.connect(self._on_render_range_changed)
        self.slider_render_level.valueChanged.connect(self._on_render_range_changed)
        self.render_range_controls = QtWidgets.QWidget()
        self.render_range_controls.setLayout(range_bar)
        self.appearance_layout.addWidget(self.render_range_controls)
        mid_splitter.addWidget(plotter_panel)
        step_and_params = QtWidgets.QWidget()
        sp_lay = QtWidgets.QVBoxLayout(step_and_params)
        sp_lay.setContentsMargins(0, 0, 0, 0)
        sp_lay.setSpacing(4)
        self.review_panel = QtWidgets.QScrollArea()
        self.review_panel.setWidgetResizable(True)
        self.review_panel.setFrameShape(QtWidgets.QFrame.NoFrame)
        self._build_review_params()
        sp_lay.addWidget(self.review_panel, 1)
        mid_splitter.addWidget(step_and_params)
        mid_splitter.setStretchFactor(0, 1)
        mid_splitter.setStretchFactor(1, 0)
        mid_splitter.setSizes([640, 100])
        mid_lay.addWidget(mid_splitter, 1)
        self.image_workspace = QtWidgets.QWidget()
        image_layout = QtWidgets.QVBoxLayout(self.image_workspace)
        image_layout.setContentsMargins(0, 0, 0, 0)
        image_layout.setSpacing(6)
        view_header = QtWidgets.QHBoxLayout()
        self._build_stage_actions(view_header)
        image_layout.addLayout(view_header)
        self.image_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.image_splitter.setChildrenCollapsible(False)
        self.image_splitter.setHandleWidth(8)
        self.image_splitter.setObjectName("imageColumns")
        image_layout.addWidget(self.image_splitter, 1)
        self.locator_panel = mid
        self.ortho_viewer = OrthoViewer(self.workspace, self)
        self.ortho_viewer.show_plane_metric_summary = False
        self.ortho_viewer.setMinimumWidth(385)
        self.ortho_viewer.sharedImageStyleChanged.connect(self._on_shared_plane_palette_changed)
        self.ortho_viewer.contentRenderRequested.connect(self._on_content_render_requested)
        self.ortho_viewer.planeStepRequested.connect(self._step_plane_from_2d)
        self.ortho_viewer.planeTranslationStarted.connect(self._begin_plane_2d_translation)
        self.ortho_viewer.planeTranslationChanged.connect(self._move_plane_from_2d)
        self.ortho_viewer.planeTranslationFinished.connect(self._finish_plane_2d_translation)
        self.ortho_viewer.planeRotationStarted.connect(self._begin_plane_2d_rotation)
        self.ortho_viewer.planeRotationChanged.connect(self._rotate_plane_from_2d)
        self.ortho_viewer.planeRotationFinished.connect(self._finish_plane_2d_rotation)
        self.image_splitter.addWidget(self.ortho_viewer)
        self.image_splitter.addWidget(mid)
        self.image_splitter.setStretchFactor(0, 1)
        self.image_splitter.setStretchFactor(1, 1)
        self.image_splitter.setSizes([590, 490])
        self.ortho_viewer.set_plane_review(True)
        splitter.addWidget(left)
        splitter.addWidget(self.image_workspace)
        self.details_panel = QtWidgets.QWidget()
        self.details_panel.setMinimumWidth(304)
        self.details_panel.setMaximumWidth(540)
        self.details_layout = QtWidgets.QVBoxLayout(self.details_panel)
        self.details_layout.setContentsMargins(0, 0, 0, 0)
        self.details_layout.setSpacing(6)
        splitter.addWidget(self.details_panel)
        splitter.setSizes([252, 1010, 422])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        self._setup_layout_controls()
        self._build_timeline(image_layout)

        self.selection_tabs = ContextStack(self._browser_parking)
        self.selection_tabs.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Maximum)
        sel_w = QtWidgets.QWidget()
        sel_lay = QtWidgets.QVBoxLayout(sel_w)
        sel_lay.setContentsMargins(0, 0, 0, 0)
        sel_lay.setSpacing(8)
        self._build_selection_info(sel_lay)
        path_w = QtWidgets.QWidget()
        path_lay = QtWidgets.QVBoxLayout(path_w)
        path_lay.setContentsMargins(0, 0, 0, 0)
        self.text_path_info = SelectionInfoPanel()
        path_lay.addWidget(self.text_path_info)
        layer_w = QtWidgets.QWidget()
        layer_lay = QtWidgets.QVBoxLayout(layer_w)
        layer_lay.setContentsMargins(0, 0, 0, 0)
        self.text_layer_info = SelectionInfoPanel()
        layer_lay.addWidget(self.text_layer_info)
        self.selection_tabs.addWidget(sel_w)
        self.selection_tabs.addWidget(path_w)
        self.selection_tabs.addWidget(layer_w)
        log_w = QtWidgets.QWidget()
        log_lay = QtWidgets.QVBoxLayout(log_w)
        log_lay.setContentsMargins(6, 6, 6, 6)
        self._build_log(log_lay)
        self._build_segmentation_dock()
        self.segmentation_dock.hide()
        self._finish_compact_workspace(log_w)
        self.workflow_tabs.currentChanged.connect(self._on_workflow_stage_changed)
        self._on_workflow_stage_changed(self.workflow_tabs.currentIndex())


    def _open_demo_guide(self):
        from .panels.action_settings import _manual_url

        url = _manual_url("guide")
        if not QtGui.QDesktopServices.openUrl(url):
            QtWidgets.QMessageBox.information(self, "Demo guide", f"Open the guide in a browser.\n{url.toString()}")

    def _build_stage_actions(self, parent):
        self.steps_group = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(self.steps_group)
        row.setContentsMargins(0, 0, 0, 0)
        self.step_actions = {}
        step_tooltips = {
            StepId.GENERATE_PCMRA: "Compute PC-MRA from current working velocity and create its 3D rendering layer.",
            StepId.SEGMENT_AND_BGC: "Reuse available preprocessing results and use the joint model for missing segmentation or background correction.",
            StepId.UNWRAP_PHASE: "Unwrap phase with the selected method. For DV, choose LV, HV, Both or Off in settings.",
            StepId.RECONSTRUCT_DUAL_VENC: "Reconstruct DV from current LV and HV after optional phase unwrapping.",
            StepId.EDIT_SKELETON: "Edit skeleton points. Done updates centerlines; Cancel discards this session.",
            StepId.EDIT_GRAPH: "Edit nodes and connections. Done preserves your graph and updates paths and planes.",
            StepId.COMPUTE_PWV: "Compute PWV for the configured PWV groups.",
            StepId.PLANE_STREAMLINES: "Generate time-resolved pathlines for the selected plane or planes in a background task.",
        }
        for step in _WORKFLOW_STEP_ORDER:
            label = "Basic Metrics" if step == StepId.COMPUTE_PLANE_METRICS else step.label
            if label == "WSS / TKE / Relative Pressure":
                label = "WSS / TKE / Pressure / Vortex"
            if step == StepId.COMPUTE_PWV:
                label = "Set up PWV…"
            action = QtGui.QAction(label.replace(" & ", " && "), self.steps_group)
            action.setToolTip(step_tooltips.get(step, step.label))
            callback = self._configure_pwv if step == StepId.COMPUTE_PWV else partial(self._run_single_step, step)
            action.triggered.connect(callback)
            self.step_actions[step] = action
        self.extra_stage_actions = {}
        for text, callback in (
                ("Input Calibration…", lambda: self._open_action_settings("input", self._reload_input_case)),
                ("Edit Segmentation…", self._edit_segmentation_from_workflow),
                ("Post-process Segmentation…", self._preview_transient_islands),
                ("Regenerate BGC…", lambda: self._open_action_settings("regenerate_bgc", self._regenerate_background_correction))):
            action = QtGui.QAction(text, self.steps_group)
            action.triggered.connect(callback)
            self.extra_stage_actions[text] = action
        self.btn_analyze_case = QtWidgets.QToolButton()
        self.btn_analyze_case.setText("Analyze case")
        self.btn_analyze_case.setIcon(standard_icon(self, "SP_MediaPlay", color="#ffffff"))
        self.btn_analyze_case.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.btn_analyze_case.setProperty("role", "primary")
        self.btn_analyze_case.setMinimumHeight(34)
        self.btn_analyze_case.setToolTip(
            "Run default preprocessing, build centerlines and planes, and calculate basic measurements.\n"
            "Use Prepare Case to run only the preprocessing steps selected in its menu.")
        self.btn_analyze_case.clicked.connect(self._analyze_new_case)
        row.addWidget(self.btn_analyze_case)
        self.btn_run_all = QtWidgets.QToolButton()
        self.btn_run_all.setIcon(standard_icon(self, "SP_MediaPlay", color="#ffffff"))
        self.btn_run_all.setProperty("role", "primary")
        self.btn_run_all.setMinimumHeight(34)
        self.btn_run_all.setSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.btn_run_all.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.btn_run_all.setPopupMode(QtWidgets.QToolButton.MenuButtonPopup)
        self.stage_plan_menu = _StagePlanMenu(self.btn_run_all)
        self.stage_plan_menu.aboutToShow.connect(self._populate_stage_plan_menu)
        self.btn_run_all.setMenu(self.stage_plan_menu)
        self.btn_run_all.setToolTip("Run missing or outdated steps. Open the arrow to see the plan.")
        self.btn_run_all.clicked.connect(self._run_all_pipeline)
        self._attach_action_settings(self.btn_run_all, "run_all", self._run_all_pipeline)
        row.addWidget(self.btn_run_all)
        self.btn_stage_actions = QtWidgets.QToolButton()
        self.btn_stage_actions.setText("Actions")
        self.btn_stage_actions.setIcon(standard_icon(self, "SP_FileDialogListView"))
        self.btn_stage_actions.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.btn_stage_actions.setToolTip("More actions for this stage")
        self.btn_stage_actions.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        self.stage_actions_menu = _StepActionsMenu(self.btn_stage_actions)
        self.stage_actions_menu.parametersRequested.connect(self._open_step_parameters)
        self.stage_actions_menu.setToolTipsVisible(True)
        self.stage_actions_menu.aboutToShow.connect(self._populate_stage_actions_menu)
        self.btn_stage_actions.setMenu(self.stage_actions_menu)
        self.file_menu.insertSeparator(self._input_case_actions[2])
        calibration = self.extra_stage_actions["Input Calibration…"]
        reload_action = QtGui.QAction("Reload Input", self)
        reload_action.triggered.connect(self._reload_input_case)
        import_action = QtGui.QAction("Import Segmentation…", self)
        import_action.triggered.connect(self._on_import_segmentation)
        self.input_tools = [calibration, reload_action, import_action]
        for action in self.input_tools:
            self.file_menu.insertAction(self._input_case_actions[2], action)
        self.file_menu.insertSeparator(self._input_case_actions[2])
        row.addWidget(self.btn_import_segmentation)
        self.stage_shortcut_buttons = {}
        for key, (caption, icon, tone) in _STAGE_SHORTCUT_STYLE.items():
            action = self.step_actions[key] if isinstance(key, StepId) else self.extra_stage_actions[key]
            action.setIconText(caption)
            action.setIcon(interface_icon(icon, interface_accent(tone, self)))
            button = QtWidgets.QToolButton()
            button.setProperty("role", "stageAction")
            button.setDefaultAction(action)
            button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
            button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda _, action=action: self._open_step_parameters(action))
            self.stage_shortcut_buttons[key] = button
        self.stage_shortcuts = StageShortcuts(self.stage_shortcut_buttons.values(), self.btn_stage_actions)
        row.addWidget(self.stage_shortcuts, 1)
        parent.addWidget(self.steps_group, 1)

    def _reset_noise_removal(self):
        if self._pipeline_running_guard("resetting noise removal"):
            return
        self.workspace.pcmra_render_mask = None
        self.workspace.pcmra_render_weight = None
        self.workspace._noise_render_signature = None
        self.workspace.noise_removal_result = {}
        if self.workspace.measurement_noise_mask is not None:
            from ..core.plane_state import invalidate_planes
            invalidate_planes(self.workspace, [plane.plane_id for plane in self.workspace.planes], "Measurement noise mask reset")
            self._mark_action_settings_pending((StepId.COMPUTE_PLANE_METRICS,))
        self.workspace.measurement_noise_mask = None
        self.workspace.measurement_noise_result = {}
        self.workspace._measurement_noise_signature = None
        self._refresh_analysis_panel()
        self._refresh_selection_info()
        self.workspace.remove_object_by_data_key("noise_region")
        self.workspace.pipeline.completed.pop(StepId.REMOVE_NOISE.value, None)
        self.scene.invalidate_cache("pcmra_volume")
        self.scene.invalidate_cache("noise_region")
        self.scene.sync_from_workspace(rebuild_prefixes=("pcmra_volume", "noise_region"))
        self.ortho_viewer.refresh()
        self._refresh_browser()
        self._refresh_workflow_status()

    def _apply_render_settings_to_scene_objects(self):
        ws = self.workspace
        render_cfg = dict(getattr(ws, "render_settings", {}) or {})
        mapping = {
            "segmask_raw_surface": (None, "shared_colorbar_show", "shared_colorbar_bar_cfg"),
            "wss_surface_live": ("wss_clim", "wss_show_scalar_bar", "wss_bar_cfg"),
            "tke_volume": ("tke_clim", "tke_show_scalar_bar", "tke_bar_cfg"),
            "pressure_gradient_volume": ("pressure_gradient_clim", "pressure_gradient_show_scalar_bar", "pressure_gradient_bar_cfg"),
            "relative_pressure_volume": ("relative_pressure_clim", "relative_pressure_show_scalar_bar", "relative_pressure_bar_cfg"),
            "streamlines_live": ("streamline_clim", "streamline_show_scalar_bar", "streamline_bar_cfg"),
            "vorticity_magnitude_volume": (None, "shared_colorbar_show", "shared_colorbar_bar_cfg"),
            "dissipation_volume": (None, "shared_colorbar_show", "shared_colorbar_bar_cfg"),
            "q_criterion_volume": (None, "shared_colorbar_show", "shared_colorbar_bar_cfg"),
            "swirling_strength_volume": (None, "shared_colorbar_show", "shared_colorbar_bar_cfg"),
        }
        touched = False
        for obj in ws.scene_objects.values():
            keys = mapping.get(str(getattr(obj, "data_key", "") or ""))
            if keys is None:
                continue
            clim_key, show_key, bar_key = keys
            if clim_key is not None:
                obj.clim = render_cfg.get(clim_key)
            obj.show_scalar_bar = bool(render_cfg.get(show_key, True))
            obj.scalar_bar_cfg = dict(render_cfg.get(bar_key, render_cfg.get("shared_colorbar_bar_cfg", {})) or {})
            if obj.data_key == "pressure_gradient_volume":
                obj.opacity = float(ws.derived_params.pressure_gradient_layer_opacity)
            elif obj.data_key == "relative_pressure_volume":
                obj.opacity = float(ws.derived_params.relative_pressure_layer_opacity)
            self.scene.readd_object(obj)
            touched = True
        if touched:
            self._refresh_browser()
            self._refresh_scene()
            self.ortho_viewer.refresh()

    def _workflow_stage_key(self, index=None):
        if index is None:
            index = self.workflow_tabs.currentIndex()
        if not (0 <= int(index) < len(_WORKFLOW_STAGES)):
            return "correction"
        return _WORKFLOW_STAGES[int(index)][1]

    def _workflow_stage_state(self, stage_key, current_count=None):
        ws = self.workspace
        available = ws.availability
        pending = set(ws.input_state.metadata.get("gui_pending_settings", []))
        if ws.data_loaded and any(step.value in pending and not ws.pipeline.is_done(step)
                                  for step in _WORKFLOW_STEPS.get(stage_key, ())):
            return "Needs review"
        if stage_key == "correction":
            if not ws.data_loaded:
                return "Not ready"
            if ws.needs_dual_venc_reconstruction() or not available.has_segmentation:
                return "Needs review"
            plan = _workflow_stage_plan("correction", ws)
            return "Optional" if any(status == "Run" for _, status, _ in plan) else "Ready"
        if stage_key == "centerline":
            if len(ws.planes) > 0:
                return "Ready"
            if len(ws.centerline_paths) > 0 or len(ws.graph.points) > 0:
                return "Needs review"
            return "Not ready"
        if stage_key == "hemodynamics":
            if not ws.planes:
                return "Not ready"
            if current_count is None:
                from pingu.core.plane_state import selected_metric
                current_count = sum(bool(selected_metric(ws, i)) for i in range(len(ws.planes)))
            if current_count == len(ws.planes):
                return "Ready"
            return f"Needs review · {current_count}/{len(ws.planes)} current. Run Basic metrics."
        return "Not ready"

    def _refresh_case_title(self):
        ws = self.workspace
        title = "PINGU"
        if ws.data_loaded:
            case = (Path(ws.paths.flow_path).name if ws.paths.flow_path else
                    getattr(self._active_input_case, "display_name", None) or "4D Flow case")
            title += f" — {case} / {ws.input_state.source_group or '(root)'}"
            dual = ws.input_state.metadata.get("dual_venc", {})
            if dual.get("enabled"):
                mode = str(dual.get("selected_mode", dual.get("mode", "dv"))).upper()
                working = str(dual.get("working_source", mode)).upper()
                title += f" · {mode}" if mode == working else f" · {mode} ({working} preview)"
        self.setWindowTitle(title)
        self.setWindowFilePath(str(ws.paths.flow_path or "") if ws.data_loaded else "")

    def _refresh_workflow_status(self):
        self._refresh_case_title()
        for action in self._input_case_actions:
            if action.text() in {"Save Workspace", "Save Workspace As…"}:
                action.setEnabled(self.workspace.data_loaded)
            elif action.text() == "Save Segmentation As…":
                action.setEnabled(self.workspace.get_active_segmentation() is not None or self._has_working_segmentation())
        if not hasattr(self, "workflow_tabs"):
            return
        available = self.workspace.availability
        current_count = self._refresh_review_menu()
        for index, (_label, stage_key) in enumerate(_WORKFLOW_STAGES):
            status = self._workflow_stage_state(stage_key, current_count)
            if stage_key == "hemodynamics" and available.has_input and not available.has_tke:
                status += " · TKE requires an input with signal or TKE data."
            self.workflow_tabs.setTabToolTip(index, status)
        reasons = {}
        if not available.has_input:
            reasons.update(dict.fromkeys(self.step_actions, "Load a 4D Flow case first."))
        else:
            if not available.has_segmentation:
                reasons[StepId.GENERATE_SKELETON] = "Import, generate, or activate a segmentation."
            if not available.has_velocity:
                reasons[StepId.COMPUTE_PLANE_METRICS] = "Run Dual-VENC Reconstruction first."
            if not available.has_wrapped_phase and not available.needs_dual_venc_reconstruction:
                reasons[StepId.UNWRAP_PHASE] = "Wrapped phase is unavailable for this input."
        for step, action in self.step_actions.items():
            reason = reasons.get(step, "")
            action.setEnabled(not reason)
            tooltip = action.toolTip()
            previous_reason = getattr(action, "_availability_reason", "")
            if previous_reason:
                tooltip = tooltip.removeprefix(previous_reason + "\n")
            if not hasattr(action, "_settings_base_tooltip"):
                action._settings_base_tooltip = tooltip
            action._availability_reason = reason
            action.setToolTip(f"{reason}\n{tooltip}" if reason else tooltip)
        self._refresh_stage_actions()
        self._schedule_result_check()

    def _refresh_stage_actions(self):
        stage = self._workflow_stage_key()
        ws = self.workspace
        loaded = ws.data_loaded
        has_stage_action = stage in _WORKFLOW_ACTIONS
        analyze = stage == "correction" and self._analysis_available()
        self.btn_analyze_case.setVisible(analyze)
        role = "stageAction" if analyze else "primary"
        if self.btn_run_all.property("role") != role:
            self.btn_run_all.setProperty("role", role)
            self.btn_run_all.setIcon(
                QtGui.QIcon() if analyze else standard_icon(self, "SP_MediaPlay", color="#ffffff"))
            self.btn_run_all.style().unpolish(self.btn_run_all)
            self.btn_run_all.style().polish(self.btn_run_all)
        self.btn_run_all.setVisible(has_stage_action)
        if has_stage_action:
            self.btn_run_all.setText(_WORKFLOW_ACTIONS[stage])
        self.btn_stage_actions.setVisible(has_stage_action)
        shortcuts = _STAGE_SHORTCUTS.get(stage, ())
        for key in shortcuts:
            has_settings = (key == "Edit Segmentation…" or
                            key in (StepId.EDIT_GRAPH, StepId.EDIT_SKELETON) or isinstance(key, StepId) and key != StepId.COMPUTE_PWV and bool(action_sections(key, ws)))
            button = self.stage_shortcut_buttons[key]
            tip = button.defaultAction().toolTip()
            if has_settings:
                tip += "\nRight-click for step settings."
            button.setToolTip(tip)
        self.stage_shortcuts.set_buttons(self.stage_shortcut_buttons[key] for key in shortcuts)
        needs_segmentation = loaded and not ws.availability.has_segmentation
        self.btn_import_segmentation.setVisible(stage in {"correction", "centerline"} and needs_segmentation)
        self.btn_import_segmentation.setToolTip(
            "Optional. Import an existing mask or let Analyze case generate one."
            if analyze else "Import a vessel mask to build centerlines and planes.")
        self.steps_group.setVisible(loaded and self._edit_mode is None)
        self._sync_input_tools()
        self.empty_workspace.setVisible(not loaded)
        self.workspace_splitter.setVisible(loaded)
        if loaded and has_stage_action:
            plan = _workflow_stage_plan(stage, ws)
            choices = self._stage_choices(stage)
            selected = sum(status != "Skip" and choices.get((step, status), status == "Run")
                           for step, status, _ in plan)
            tip = f"{selected} step{'s' if selected != 1 else ''} selected" if selected else "No steps selected. Open the arrow to review or rerun steps."
            if stage == "correction":
                tip += "\nRun preprocessing only. Use the arrow to choose steps."
            self.btn_run_all.setToolTip(tip + "\n" + "\n".join(
                f"{status} · {self.step_actions[step].text().replace('&&', '&')}  {reason}"
                for step, status, reason in plan))

    def _sync_input_tools(self):
        if not hasattr(self, "input_tools"):
            return
        enabled = self.workspace.data_loaded and self._edit_mode is None and not self._labeler_busy()
        for action in self.input_tools:
            action.setEnabled(enabled)

    def _on_workflow_stage_changed(self, index):
        stage_key = self._workflow_stage_key(index)
        self._set_completeness_visible(False)
        if stage_key != "correction":
            self.segmentation_dock.hide()
        self.workspace_pages.setCurrentWidget(self.workspace_page)
        self._sync_workspace_docks(self.workspace_pages.currentIndex())
        self._refresh_workflow_status()


    def _build_selection_info(self, parent):
        self.text_plane_info = SelectionInfoPanel()
        parent.addWidget(self.text_plane_info)
        self.ortho_viewer.btn_edit_contour.setProperty("role", "primary")
        parent.addWidget(self.ortho_viewer.btn_edit_contour)
        plane_actions = QtWidgets.QHBoxLayout()
        self.btn_add_plane = QtWidgets.QPushButton('Add Plane', self._browser_parking)
        self.btn_add_plane.clicked.connect(self._add_manual_plane)
        self.btn_add_plane.hide()
        self.btn_edit_plane = semantic_button(QtWidgets.QPushButton('Apply'), "apply")
        self.btn_edit_plane.clicked.connect(self._toggle_selected_plane_edit)
        plane_actions.addWidget(self.btn_edit_plane)
        parent.addLayout(plane_actions)
        self.plane_controls = QtWidgets.QWidget()
        details_layout = QtWidgets.QVBoxLayout(self.plane_controls)
        details_layout.setContentsMargins(0, 0, 4, 0)
        self._build_plane_transaction_controls(details_layout, source_layout=parent, actions_layout=plane_actions)
        parent.addWidget(self.ortho_viewer.contour_controls)
        parent.addWidget(self.plane_controls)
        self.btn_plane_details = QtWidgets.QToolButton()
        self.btn_plane_details.setText("Plane details")
        self.btn_plane_details.setCheckable(True)
        self.btn_plane_details.setChecked(False)
        self.btn_plane_details.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.btn_plane_details.setArrowType(QtCore.Qt.RightArrow)
        self.btn_plane_details.toggled.connect(self._queue_detail_refresh)
        parent.addWidget(self.btn_plane_details)

    def _build_plane_display_controls(self, parent):
        self.combo_plane_material = QtWidgets.QComboBox()
        self.combo_plane_material.setAccessibleName("Plane content")
        self.combo_plane_material.setMaxVisibleItems(10)
        self.combo_plane_material.setToolTip("Choose Default for the plain plane, or display a 2D View field inside the contour.")
        self.combo_plane_material.currentIndexChanged.connect(self._on_plane_material_changed)
        material_row = QtWidgets.QHBoxLayout()
        material_row.addWidget(self.combo_plane_material, 1)
        self.chk_fit_plane = QtWidgets.QCheckBox("Fit lumen")
        self.chk_fit_plane.toggled.connect(self._on_plane_fit_changed)
        material_row.addWidget(self.chk_fit_plane)
        parent.addLayout(material_row)
        inner_row = QtWidgets.QHBoxLayout()
        self.chk_plane_inner = QtWidgets.QCheckBox("Show inner contour")
        self.chk_plane_inner.toggled.connect(self._on_plane_inner_changed)
        inner_row.addWidget(self.chk_plane_inner)
        self.chk_mean_plane = QtWidgets.QCheckBox("Size from mean mask")
        self.chk_mean_plane.setToolTip("Use a stable circle from the vessel mask over all phases. Change Size for a fixed outline.")
        self.chk_mean_plane.toggled.connect(self._on_plane_mean_changed)
        inner_row.addWidget(self.chk_mean_plane)
        inner_row.addStretch(1)
        parent.addLayout(inner_row)
        from pingu.ui.display.display_settings import DISPLAY_COLORMAPS
        self.plane_cmap_row = QtWidgets.QWidget()
        palette_layout = QtWidgets.QHBoxLayout(self.plane_cmap_row)
        palette_layout.setContentsMargins(0, 0, 0, 0)
        palette_layout.addWidget(QtWidgets.QLabel("Colormap"))
        self.combo_plane_cmap = QtWidgets.QComboBox()
        self.combo_plane_cmap.setAccessibleName("Plane image colormap")
        self.combo_plane_cmap.addItem("Content default", "auto")
        for cmap in DISPLAY_COLORMAPS:
            self.combo_plane_cmap.addItem(cmap, cmap)
        palette_layout.addWidget(self.combo_plane_cmap, 1)
        self.combo_plane_cmap.currentIndexChanged.connect(self._on_plane_palette_selected)
        parent.addWidget(self.plane_cmap_row)
        plane_display_row = QtWidgets.QHBoxLayout()
        self.combo_plane_style = QtWidgets.QComboBox()
        for key in ("ring", "diamond", "square"):
            self.combo_plane_style.addItem(key.title(), key)
        self.combo_plane_style.setAccessibleName("Plane outline")
        self.combo_plane_style.currentIndexChanged.connect(self._on_plane_style_changed)
        plane_display_row.addWidget(self.combo_plane_style)
        plane_display_row.addWidget(QtWidgets.QLabel("Size"))
        self.slider_plane_size = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider_plane_size.setRange(10, 2000)
        self.slider_plane_size.setToolTip("Resize every plane outline immediately; metric regions stay unchanged")
        self.spin_plane_size = QtWidgets.QDoubleSpinBox()
        self.spin_plane_size.setRange(1.0, 200.0)
        self.spin_plane_size.setDecimals(1)
        self.spin_plane_size.setSingleStep(1.0)
        self.spin_plane_size.setSuffix(" mm")
        plane_display_row.addWidget(self.slider_plane_size, 1)
        plane_display_row.addWidget(self.spin_plane_size)
        parent.addLayout(plane_display_row)
        self.chk_plane_selected_only = QtWidgets.QCheckBox("Only selected plane")
        self.chk_plane_selected_only.setToolTip("Show the selected planes; Ctrl-click plane names in the Browser to select more")
        parent.addWidget(self.chk_plane_selected_only)
        self.slider_plane_size.valueChanged.connect(lambda value: self._on_plane_display_size_changed(value / 10.0))
        self.spin_plane_size.valueChanged.connect(self._on_plane_display_size_changed)
        self.chk_plane_selected_only.toggled.connect(self._on_plane_selected_only_changed)
        self._sync_plane_display_controls()

    def _sync_plane_display_controls(self):
        if not hasattr(self, "spin_plane_size"):
            return
        cfg = self.workspace.render_settings.get("plane_render_cfg", {}) or {}
        size = plane_display_size(self.workspace)
        from ..rendering.content import available_content_keys, content_label
        from pingu.ui.display.plane_materials import material_overlay
        checked = cfg.get("show_inner_contour", False)
        choice = material_overlay(cfg.get("material", "glass"), cfg.get("inner_content", "material"))
        ortho = getattr(self, "ortho_viewer", None)
        available = available_content_keys(self.workspace, ortho._selected_plane_idx if ortho is not None else None)
        items = [("Default", "outline"), *((content_label(self.workspace, key), key) for key in available)]
        missing = isinstance(choice, int) and choice not in available
        if missing:
            items.append((f"{content_label(self.workspace, choice)} (unavailable)", choice))
        combo = self.combo_plane_material
        with QtCore.QSignalBlocker(self.chk_plane_inner), QtCore.QSignalBlocker(combo):
            self.chk_plane_inner.setChecked(checked)
            if items != [(combo.itemText(i), combo.itemData(i)) for i in range(combo.count())]:
                combo.clear()
                for title, value in items:
                    combo.addItem(title, value)
                if missing:
                    combo.model().item(combo.count() - 1).setEnabled(False)
            combo.setCurrentIndex(combo.findData(choice))
        self._sync_plane_palette()
        with QtCore.QSignalBlocker(self.chk_fit_plane):
            self.chk_fit_plane.setChecked(cfg.get("fit_lumen", False))
        with QtCore.QSignalBlocker(self.chk_mean_plane):
            self.chk_mean_plane.setChecked(cfg.get("size_from_mean_mask", False))
        with QtCore.QSignalBlocker(self.combo_plane_style):
            self.combo_plane_style.setCurrentIndex(self.combo_plane_style.findData(cfg.get("outline_style", "ring")))
        values = ((self.spin_plane_size, size), (self.slider_plane_size, round(size * 10)),
                  (self.chk_plane_selected_only, bool(cfg.get("selected_only", False))))
        for widget, value in values:
            previous = widget.blockSignals(True)
            try:
                if widget is self.chk_plane_selected_only:
                    widget.setChecked(value)
                else:
                    widget.setValue(value)
            finally:
                widget.blockSignals(previous)

    def _plane_overlay_content(self):
        from pingu.ui.display.plane_materials import material_overlay
        cfg = self.workspace.render_settings.get("plane_render_cfg", {})
        return material_overlay(cfg.get("material", "glass"), cfg.get("inner_content", "material"))

    def _sync_plane_palette(self):
        from pingu.ui.display.display_settings import shared_image_cmap
        content = self._plane_overlay_content()
        self.plane_cmap_row.setVisible(self.chk_plane_inner.isChecked() and isinstance(content, int))
        settings = self.workspace.render_settings.get("viewer_display", {})
        name = shared_image_cmap(settings, content)
        combo = self.combo_plane_cmap
        with QtCore.QSignalBlocker(combo):
            if combo.findData(name) < 0:
                combo.addItem(name, name)
            combo.setCurrentIndex(combo.findData(name))

    def _on_plane_palette_selected(self):
        content = self._plane_overlay_content()
        if isinstance(content, int):
            self.ortho_viewer._set_slice_image_style(content=content, cmap=self.combo_plane_cmap.currentData())

    def _on_shared_plane_palette_changed(self, previous_settings):
        from pingu.ui.display.display_settings import shared_image_cmap
        if not hasattr(self, "combo_plane_cmap"):
            return
        content = self._plane_overlay_content()
        current_settings = self.workspace.render_settings.get("viewer_display", {})
        palette_changed = shared_image_cmap(previous_settings, content) != shared_image_cmap(current_settings, content)
        smoothing_changed = (previous_settings.get("contours", {}).get("smoothing", .8)
                             != current_settings.get("contours", {}).get("smoothing", .8))
        if palette_changed:
            self._sync_plane_palette()
        if (self.scene is not None and self.chk_plane_inner.isChecked()
                and (smoothing_changed or (palette_changed and isinstance(content, int)))):
            self.scene.refresh_plane_materials()
            self.scene.request_render()

    def _on_plane_inner_changed(self, *_):
        show = self.chk_plane_inner.isChecked()
        values = dict(show_inner_contour=show)
        if self.scene is None:
            self.workspace.render_settings.setdefault("plane_render_cfg", {}).update(values)
        else:
            self.scene.set_plane_display_settings(**values)
        self._sync_plane_palette()

    def _on_plane_fit_changed(self, checked):
        if self.scene is not None:
            self.scene.set_plane_display_settings(fit_lumen=checked)
        else:
            cfg = self.workspace.render_settings.setdefault("plane_render_cfg", {})
            cfg["fit_lumen"] = checked
            if checked:
                cfg["size_from_mean_mask"] = False
        self._sync_plane_display_controls()

    def _on_plane_mean_changed(self, checked):
        if self.scene is not None:
            self.scene.set_plane_display_settings(size_from_mean_mask=checked)
        else:
            cfg = self.workspace.render_settings.setdefault("plane_render_cfg", {})
            cfg["size_from_mean_mask"] = checked
            if checked:
                cfg.update(fit_lumen=False, outline_style="ring")
        self._sync_plane_display_controls()

    def _on_plane_material_changed(self):
        choice = self.combo_plane_material.currentData()
        show = isinstance(choice, int)
        with QtCore.QSignalBlocker(self.chk_plane_inner):
            self.chk_plane_inner.setChecked(show)
        preset = {3: "magnitude", 5: "speed"}.get(choice)
        values = dict(material=preset or "glass", inner_content="material" if preset else choice,
                      show_inner_contour=show)
        if self.scene is not None:
            self.scene.set_plane_display_settings(**values)
        else:
            self.workspace.render_settings.setdefault("plane_render_cfg", {}).update(values)
        self._sync_plane_palette()

    def _on_plane_style_changed(self):
        style = self.combo_plane_style.currentData()
        if self.scene is not None:
            self.scene.set_plane_display_settings(style=style)
        else:
            cfg = self.workspace.render_settings.setdefault("plane_render_cfg", {})
            cfg["outline_style"] = style
            if style != "ring":
                cfg["size_from_mean_mask"] = False
        self._sync_plane_display_controls()

    def _on_plane_display_size_changed(self, size_mm):
        if self.scene is None:
            self.workspace.render_settings.setdefault("plane_render_cfg", {}).update(
                plane_size_mm=float(size_mm), fit_lumen=False, size_from_mean_mask=False)
        else:
            self.scene.set_plane_display_settings(size_mm=float(size_mm), render=False)
        self._sync_plane_display_controls()
        if self._plane_edit_enabled and 0 <= int(self._selected_plane_index) < len(self.workspace.planes):
            self._position_plane_handles()
        if self.scene is not None:
            self.plotter.render()

    def _on_plane_selected_only_changed(self, enabled):
        if self.scene is None:
            self.workspace.render_settings.setdefault("plane_render_cfg", {})["selected_only"] = bool(enabled)
        else:
            self.scene.set_plane_display_settings(selected_only=enabled)

    def _build_log(self, parent):
        self.console = QtWidgets.QTextEdit()
        self.console.setReadOnly(True)
        parent.addWidget(self.console)


    def _build_menu(self):
        mb = self.menuBar()
        mf = mb.addMenu("File")
        self.file_menu = mf
        self._input_case_actions = []
        shortcuts = {"Open Workspace…": "Ctrl+O", "Save Workspace": "Ctrl+S",
                     "Save Workspace As…": "Ctrl+Shift+S"}
        for label, slot in [
            ("Load H5", self._on_load_h5),
            ("Load DICOM", self._on_load_dicom),
            ("Open Workspace…", self._on_open_workspace),
            ("Save Workspace", self._on_save_workspace),
            ("Save Workspace As…", lambda: self._on_save_workspace(save_as=True)),
            ("Save Segmentation As…", self._on_save_active_segmentation),
            ("Clear Workspace", self._on_close_workspace),
            ("Exit", self.close),
        ]:
            a = QtGui.QAction(label, self)
            if label in shortcuts:
                a.setShortcut(QtGui.QKeySequence(shortcuts[label]))
            a.triggered.connect(slot)
            mf.addAction(a)
            if label != "Exit":
                self._input_case_actions.append(a)
        self._build_geometry_edit_menu(mb)
        ms = mb.addMenu("Settings")
        self.settings_menu = ms
        results_folder = ms.addAction("Results Folder…")
        results_folder.triggered.connect(self._on_choose_results_folder)
        self.prepare_engine_action = QtGui.QAction("Prepare TensorRT Engine…", self)
        ms.addAction(self.prepare_engine_action)
        self.prepare_engine_action.setObjectName("prepareTensorRTEngine")
        self.prepare_engine_action.triggered.connect(self._prepare_joint_engine)
        a = QtGui.QAction("3D Background Color...", self)
        a.triggered.connect(self._open_background_color_settings)
        ms.addAction(a)
        a = QtGui.QAction("Viewer Display Settings...", self)
        a.triggered.connect(lambda: self.ortho_viewer.open_plane_display_settings())
        ms.addAction(a)
        a = QtGui.QAction("3D Colorbar Layout...", self)
        a.triggered.connect(lambda: self._open_action_settings("render"))
        ms.addAction(a)
        mv = mb.addMenu("View")
        self.view_menu = mv
        for label, slot in [("Reset Camera", lambda: self.scene.reset_camera()),
                            ("Toggle Axes", lambda: self.scene.toggle_axes())]:
            a = QtGui.QAction(label, self)
            a.triggered.connect(slot)
            mv.addAction(a)

    def _prepare_joint_engine(self):
        if self._pipeline_running_guard("preparing TensorRT") or self._pathline_running_guard("preparing TensorRT"):
            return
        from pingu.ui.panels.engine_setup import EngineSetupDialog
        dialog = EngineSetupDialog(self)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def _on_content_render_requested(self, content):
        try:
            had_scene = bool(self.scene._tracked_actors)
            obj = self.scene.add_content_render(content, plane_index=self.ortho_viewer._selected_plane_idx)
            if obj is None:
                self.statusBar().showMessage("Selected Content has no 3D volume available; see Log.", 8000)
                return
            self._refresh_browser()
            item = self._find_browser_item_by_uid(obj.uid)
            if item is not None:
                self.tree_objects.setCurrentItem(item, 0, QtCore.QItemSelectionModel.ClearAndSelect)
                self.tree_objects.scrollToItem(item)
            self._refresh_content_render_controls()
            if not had_scene:
                self.scene.reset_camera()
            self._refresh_render_range_control()
            message = (f"3D volume shown: {obj.name}. Open Appearance in the right panel."
                       if obj.actor is not None else f"3D rendering failed for {obj.name}; see Log.")
            self.log(message)
            self.statusBar().showMessage(message, 8000)
        except Exception as exc:
            self._show_blocking_error(f"3D RENDER ERROR: {type(exc).__name__}: {exc}")
            self.log(traceback.format_exc())
            self.statusBar().showMessage(f"3D rendering failed: {exc}; see Log.", 8000)

    def _refresh_content_render_controls(self):
        objects = self._browser_selected_objects()
        obj = objects[0] if len(objects) == 1 and self.scene.is_content_render(objects[0]) else None
        self.content_render_controls.set_object(obj, self.scene.content_render_settings(obj.data_key) if obj else None)
        self.scene._content_position_callback = self._on_content_drag_position
        self.scene.select_content_render(obj.uid if obj else None)

    def _on_content_render_settings(self, settings):
        uid = self._selected_uid()
        if uid is not None:
            self.scene.update_content_render(uid, **settings)
            self._refresh_render_range_control()

    def _on_content_render_position(self, axis, fraction):
        uid = self._selected_uid()
        if uid is not None:
            self.scene.set_content_axis_position(uid, axis, fraction)

    def _on_content_drag_position(self, uid, positions):
        if self._selected_uid() == uid:
            self.content_render_controls.set_positions(positions)

    def _open_background_color_settings(self):
        if self.scene is None:
            return
        try:
            current = QtGui.QColor(str(self.scene.plotter.background_color.hex_rgb))
        except Exception:
            current = QtGui.QColor(BACKGROUND_COLOR)
        color = QtWidgets.QColorDialog.getColor(current, self, "3D Background Color")
        if color.isValid():
            value = color.name()
            self.scene.set_background(value)
            self._config_bundle.setdefault("ui", {})["background_color"] = value


    def _selected_plane_indices(self):
        selected = []
        for item in self.tree_objects.selectedItems():
            for leaf in self._iter_browser_leaf_items(item):
                uid = leaf.data(0, QtCore.Qt.UserRole)
                obj = self.workspace.scene_objects.get(uid) if uid else None
                if obj is None or obj.kind != ObjectKind.PLANE:
                    continue
                plane_index = _parse_plane_index(obj.data_key)
                if plane_index is not None:
                    selected.append(int(plane_index))
        return sorted(set(selected))

    def _file_action_blocked(self, action):
        if (self._labeler_case_change_blocked() or self._pipeline_running_guard(action)
                or self._dicom_conversion_guard(action) or self._pathline_running_guard(action)):
            return True
        if self._edit_mode is not None or self.workspace.segmentation.dirty:
            self.statusBar().showMessage("Apply or cancel the current edit first.", 5000)
            return True
        return False

    def _on_save_workspace(self, checked=False, *, save_as=False):
        from pingu.io.workspace import save_workspace_file

        ws = self.workspace
        if not ws.data_loaded or self._file_action_blocked("saving the workspace"):
            return
        case_folder = self._case_results_path()
        path = ws.paths.workspace_path
        if save_as or not path or Path(path).suffix.lower() != ".pingu":
            suggested = Path(path).with_suffix(".pingu") if path else case_folder / "workspace.pingu"
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save Workspace", str(suggested),
                                                            "PINGU workspace (*.pingu)")
            if not path:
                return
            if not path.lower().endswith(".pingu"):
                path = str(Path(path).with_suffix(".pingu")) if path.lower().endswith(".aflow") else path + ".pingu"
                if Path(path).exists():
                    answer = QtWidgets.QMessageBox.question(
                        self, "Replace workspace?", f"Replace the existing workspace {path}?",
                        QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
                    if answer != QtWidgets.QMessageBox.Yes:
                        return
        self._on_pause()
        self._sync_params_to_ws()
        try:
            if Path(path).parent.resolve() == case_folder.resolve():
                path = str(Path(self.pipeline._output_dir(ws)) / Path(path).name)
            self._run_modal_task("Save Workspace", "Saving case data and edits…",
                                 lambda progress, log: save_workspace_file(path, ws))
        except TaskCancelled:
            return
        except Exception as exc:
            self._show_blocking_error(str(exc), title="Could not save workspace")
            return
        ws.paths.workspace_path = str(Path(path).resolve())
        self.statusBar().showMessage(f"Workspace saved: {ws.paths.workspace_path}", 8000)
        self.log(f"Workspace saved: {ws.paths.workspace_path}")

    def _on_open_workspace(self):
        from ..core.preprocessing import case_source
        from pingu.io.workspace import load_workspace_file

        if self._file_action_blocked("opening a workspace"):
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Open Workspace", str(self._case_results_path()),
                                                        "PINGU workspace (*.pingu);;Other workspace files (*.aflow *.json)")
        if not path:
            return
        def load(progress, log):
            pending = load_workspace_file(path)
            if not pending.data_loaded:
                raise ValueError("The saved workspace contains no loaded case.")
            pending._defer_preprocess_qc = True
            source = case_source(pending) if pending.paths.flow_path or pending.paths.segmask_path else None
            return pending, source, SceneController.prepare_segmentation_cache(pending)
        try:
            self._on_pause()
            pending, source, prepared = self._run_modal_task("Open Workspace", "Restoring case data and edits…", load)
            cursor = np.array(pending.ortho_cursor, dtype=int)
            self._install_loaded_workspace(pending, source, prepared)
            self.ortho_viewer._set_cursor(*cursor)
            self._input_signature = self._current_input_signature()
            self.log(f"Opened workspace: {path}")
            self.statusBar().showMessage(f"Opened workspace: {path}", 8000)
        except TaskCancelled:
            return
        except Exception as exc:
            self._show_blocking_error(str(exc), title="Could not open workspace")

    def _on_export_plane_coordinates(self):
        if self._pipeline_running_guard("exporting plane coordinates"):
            return
        if self._edit_mode is not None or self._plane_edit_session is not None:
            self.statusBar().showMessage("Finish the current edit before exporting planes.", 5000)
            return
        if not self.workspace.data_loaded or not self.workspace.planes:
            self.log("No planes are available to export.")
            return
        plane_indices = self._selected_plane_indices()
        selection_scope = "Selected" if plane_indices else "All"
        if not plane_indices:
            plane_indices = list(range(len(self.workspace.planes)))
        out_path = self._select_case_export_path(
            f"Export {len(plane_indices)} {selection_scope} Planes", "plane_positions.json",
            "Plane coordinates (*.json)",
        )
        if not out_path:
            return
        try:
            save_plane_positions(
                self.workspace,
                out_path,
                source_path=str(self.workspace.paths.flow_path or self.workspace.paths.segmask_path or ""),
                plane_indices=plane_indices,
            )
            self._record_export_result("plane_positions.json")
            self.log(f"Exported {len(plane_indices)} plane coordinates: {out_path}")
            self.statusBar().showMessage(f"Exported {len(plane_indices)} plane coordinates", 8000)
        except Exception as exc:
            self._record_export_result("plane_positions.json", exc)
            self._show_blocking_error(f"PLANE EXPORT ERROR: {type(exc).__name__}: {exc}")

    def _on_export_plane_measurements(self):
        from pingu.io.case_output import atomic_json_write
        from ..core.plane_state import current_plane_metrics

        if self._pipeline_running_guard("exporting plane measurements"):
            return
        metrics = current_plane_metrics(self.workspace)
        total = len(self.workspace.planes)
        if not metrics:
            self.statusBar().showMessage("No current measurements. Run Basic metrics first.", 8000)
            return
        title = "Export Plane Measurements"
        if len(metrics) < total:
            title = f"Export {len(metrics)} of {total} planes — missing or outdated measurements excluded"
        path = self._select_case_export_path(title, "plane_metrics.json", "JSON (*.json)")
        if path:
            try:
                atomic_json_write(path, named_plane_metrics(self.workspace, metrics))
                self._record_export_result("plane_metrics.json")
                self.statusBar().showMessage(f"Exported measurements for {len(metrics)}/{total} planes: {path}", 8000)
            except Exception as exc:
                self._record_export_result("plane_metrics.json", exc)
                self._show_blocking_error(f"PLANE EXPORT ERROR: {type(exc).__name__}: {exc}")

    def _bind_scene(self):
        self.scene = SceneController(self.plotter, self.workspace, self.log)
        self.scene.plane_region_provider = self.ortho_viewer._display_plane_region
        self.scene.on_group_changed = self.tree_objects.set_active_group
        self.scene.prepare_cycle_task = self._run_modal_task
        background = str(self._config_bundle.get("ui", {}).get("background_color") or BACKGROUND_COLOR)
        self.scene.set_background(background)
        self.scene.initialize()
        self.scene.enable_plane_picking(self._on_3d_plane_picked, menu_callback=self._open_3d_plane_context_menu)
        self.scene.enable_path_picking(self._on_3d_path_picked, menu_callback=self._open_3d_path_context_menu)


    def _on_3d_plane_picked(self, uid, plane_idx, additive=False):
        self._select_view_plane(uid, additive=additive)

    def _on_3d_path_picked(self, uid, path_idx, additive=False):
        if self._edit_mode is not None or self._plane_edit_enabled:
            return
        if uid is None or path_idx is None:
            self.workspace.selected_path_index = -1
            self._selected_plane_index = -1
            self._clear_plane_drag_widgets()
            self.scene.highlight_plane(None)
            self.scene.highlight_path(None)
            self.scene.show_forks_for_path(-1)
            self.ortho_viewer.set_selected_plane(None)
            self._clear_browser_selection()
            self._set_plane_info_text("")
            self._set_path_info_text("")
            self._refresh_analysis_panel()
            return
        if additive:
            item = self._find_browser_item_by_uid(uid)
            if item is not None:
                self.tree_objects.setCurrentItem(item, 0, QtCore.QItemSelectionModel.Toggle | QtCore.QItemSelectionModel.Rows)
                self.tree_objects.scrollToItem(item)
                ids = self._selected_pwv_indices()
                self.statusBar().showMessage("Selected paths: " + ", ".join(map(str, ids)), 5000)
            return
        self.workspace.selected_path_index = int(path_idx)
        self._selected_plane_index = -1
        self._clear_plane_drag_widgets()
        self.scene.highlight_plane(None)
        self.scene.highlight_path(uid)
        self.scene.show_forks_for_path(int(path_idx))
        self.ortho_viewer.set_selected_plane(None)
        self._select_browser_item_by_uid(uid)
        self._set_plane_info_text("")
        self._log_selected_path_info(int(path_idx))
        self.selection_tabs.setCurrentIndex(1)
        self._refresh_analysis_panel()

    def _find_uid_by_data_key(self, data_key):
        for uid, obj in self.workspace.scene_objects.items():
            if obj.data_key == data_key:
                return uid
        return None

    def _find_uid_by_indexed_data_key(self, prefix, index):
        target = int(index)
        for uid, obj in self.workspace.scene_objects.items():
            parsed = _parse_grouped_index(obj.data_key, prefix)
            if parsed is not None and int(parsed) == target:
                return uid
        return None

    def _group_name_for_plane(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return ""
        return str(getattr(self.workspace.planes[int(plane_idx)], "group_name", "") or "")

    def _plane_data_key(self, prefix, plane_idx):
        group_name = self._group_name_for_plane(plane_idx)
        if group_name:
            return f"{prefix}_{group_name}_{int(plane_idx)}"
        return f"{prefix}_{int(plane_idx)}"


    def _plane_widget_distance(self):
        return max(4.0, plane_display_size(self.workspace) * 0.9)

    def _refresh_plane_edit_controls(self):
        geometry_editing = self._edit_mode in {"skeleton", "graph"}
        selected = 0 <= int(self._selected_plane_index) < len(self.workspace.planes)
        editing = bool(self._plane_edit_enabled and selected)
        if hasattr(self, "btn_edit_plane"):
            self.btn_add_plane.setEnabled(bool(self.workspace.data_loaded) and not editing and not geometry_editing)
            self.btn_edit_plane.setEnabled(selected and not geometry_editing)
            self.btn_edit_plane.setVisible(editing)
        if hasattr(self, "plane_edit_tools"):
            self.btn_add_plane.setVisible(False)
            self.combo_plane_add_source.hide()
            self.btn_undo_plane.setVisible(not geometry_editing and (bool(self._plane_draft_undo) if editing else self._plane_undo_stack.canUndo()))
            self.btn_redo_plane.setVisible(not geometry_editing and (bool(self._plane_draft_redo) if editing else self._plane_undo_stack.canRedo()))
            self.btn_cancel_plane_edit.setVisible(editing)
            self.plane_geometry_toggle.setVisible(editing)
            self.plane_edit_tools.setVisible(editing and self.plane_geometry_toggle.isChecked())
            self.combo_plane_add_source.setEnabled(not editing)
            self.btn_undo_plane.setEnabled(bool(self._plane_draft_undo) if editing else self._plane_undo_stack.canUndo())
            self.btn_redo_plane.setEnabled(bool(self._plane_draft_redo) if editing else self._plane_undo_stack.canRedo())
            self.btn_cancel_plane_calculation.setVisible(self._plane_jobs.is_running)
        if hasattr(self, 'spin_next_plane_offset'):
            blocker = QtCore.QSignalBlocker(self.spin_next_plane_offset)
            self.spin_next_plane_offset.setValue(self._next_plane_offset())
            del blocker

        viewer = self.ortho_viewer
        contour_available = selected and not geometry_editing
        viewer.btn_edit_contour.setEnabled(contour_available)
        viewer.btn_edit_contour.setVisible(contour_available and not editing)
        viewer.contour_controls.setVisible(editing and viewer._roi_transaction is not None)
        viewer.show_plane_metric_summary = editing
        viewer.label_plane_metric.setVisible(editing and viewer.display_state()["guides"]["values"])
        can_track = editing and viewer._roi_transaction is not None and self.workspace.time_count() > 1
        viewer.btn_track_plane_roi.setVisible(can_track)
        plane_id = self.workspace.planes[int(self._selected_plane_index)].plane_id if can_track else None
        viewer.btn_track_plane_roi.setEnabled(can_track and not self._plane_jobs.is_tracking(plane_id))
        self._queue_detail_refresh()

        self._update_geometry_edit_actions()
        if hasattr(self, 'ortho_viewer'):
            self.ortho_viewer._update_plane_metric_label()

    def _position_plane_handles(self):
        if self._plane_handles is None or self._plane_drag_index is None:
            return
        plane = self.workspace.planes[int(self._plane_drag_index)]
        self._plane_handles.update(
            self.scene.world_to_display_point(np.asarray(plane.center) + self.workspace.origin),
            self.scene.world_to_display_vector(self._plane_axis_u),
            self.scene.world_to_display_vector(self._plane_axis_v), self._plane_widget_distance(),
            normal=self.scene.world_to_display_vector(plane.normal))


    def _dispose_plane_handles(self):
        self.ortho_viewer.set_plane_rotation_enabled(False)
        self.ortho_viewer._draft_plane_basis = None
        self.ortho_viewer._plane_rotation_reference = None
        self.ortho_viewer._plane_translation_reference = None
        if self._plane_handles is not None:
            self._plane_handles.close()
            self._plane_handles = None
        if self.scene is not None:
            self.scene._plane_selection_locked = False
        self._plane_drag_active = False
        self._plane_drag_index = None
        self._plane_widget_initializing = False
        self._plane_drag_metrics_dirty = False
        self._plane_edit_enabled = False
        self._plane_edit_had_metrics = False
        self._plane_axis_u = None
        self._plane_axis_v = None
        self._refresh_plane_edit_controls()

    def _persist_plane_outputs(self, include_pixelwise=True):
        from pingu.io.case_output import atomic_json_write
        ws = self.workspace
        session = self._plane_edit_session
        if session is not None:
            ws = ws.copy_for_task()
            if session['kind'] == 'add':
                del ws.planes[session['index']]
            else:
                ws.planes[session['index']] = copy.deepcopy(session['original'])
            refresh_plane_consistency(ws)
            include_pixelwise = False
        elif self.ortho_viewer._roi_transaction is not None:
            return
        out_dir = self.pipeline._output_dir(ws)
        metrics = [dict(selected_metric(ws, i, current_only=False) or {}) for i in range(len(ws.planes))]
        for i, (plane, metric) in enumerate(zip(ws.planes, metrics)):
            if metric:
                metric.update(plane_id=plane.plane_id, plane_index=i, validity=metric_validity(plane, metric))
        ws.derived.plane_metrics = metrics
        qc = copy.deepcopy(ws.derived.plane_qc)
        atomic_json_write(os.path.join(out_dir, "plane_metrics.json"), named_plane_metrics(ws, metrics))
        atomic_json_write(os.path.join(out_dir, "plane_qc.json"), qc)
        if not include_pixelwise:
            from ..algorithms.metrics.export import refresh_pixelwise_validity
            try:
                refresh_pixelwise_validity(os.path.join(out_dir, "plane_metrics_pixelwise.h5"), ws)
            except OSError as exc:
                self.log(f"Could not update previous pixelwise-export validity: {exc}")
        if include_pixelwise and metrics and len(metrics) == len(ws.planes):
            plane_pixelwise_path = os.path.join(out_dir, "plane_metrics_pixelwise.h5")
            try:
                _, plane_pixelwise = augment_plane_metrics_with_derived(
                    metrics,
                    ws.planes,
                    ws.segmask_binary,
                    ws.resolution,
                    ws.origin,
                    branch_labels_3d=ws.branch_labels,
                    segmentation_labels_3d=ws.segmask_labels_3d,
                    segmentation_labels_4d=ws.segmask_labels,
                    tke_array=ws.derived.tke_array,
                    pressure_gradient_array=ws.derived.pressure_gradient_array,
                    relative_pressure_array=ws.derived.relative_pressure_array,
                    wss_surfaces=ws.derived.wss_surfaces,
                    field_spacing=ws.resolution,
                )
                for payload in plane_pixelwise:
                    payload["measurement_noise"] = dict(ws.measurement_noise_result)
                save_plane_pixelwise_h5(plane_pixelwise_path, plane_pixelwise, rr_ms=ws.rr, source_format=ws.input_state.source_format)
                ws.derived.plane_pixelwise_file = plane_pixelwise_path
            except Exception:
                pass
        try:
            self.pipeline._save_planes_json(ws)
            save_plane_positions(ws, os.path.join(out_dir, "plane_positions.json"), source_path=ws.paths.flow_path)
        except Exception as exc:
            self.log(f"Could not save planes: {exc}")

    def _finish_direct_plane_change(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        if self._plane_edit_enabled and not self._plane_drag_metrics_dirty:
            return
        self._plane_drag_index = int(plane_idx)
        uid = self._find_uid_by_indexed_data_key("plane", int(plane_idx))
        if uid is not None:
            self.scene.update_plane_geometry(uid, render=False)
        if int(plane_idx) in self.workspace.active_pathline_plane_indices:
            self.workspace.pathline_cache.pop(int(plane_idx), None)
            pathline_uid = self._find_uid_by_indexed_data_key("pathline", int(plane_idx))
            if pathline_uid is not None:
                pathline_obj = self.workspace.scene_objects.get(pathline_uid)
                if pathline_obj is not None:
                    self.scene.invalidate_cache(pathline_obj.data_key)
                    self.scene.readd_object(pathline_obj, refresh_scalar_bar=False)
        self.ortho_viewer.set_selected_plane(int(plane_idx))
        if self._plane_edit_enabled and not self._plane_edit_had_metrics:
            self._persist_plane_outputs(include_pixelwise=False)
            self._plane_drag_metrics_dirty = False
            self._refresh_selection_info()
            return
        if self.workspace.flow_raw is None or self.workspace.segmask_binary is None:
            self._persist_plane_outputs(include_pixelwise=False)
            self._plane_drag_metrics_dirty = False
            return
        if self._plane_drag_metrics_dirty or len(self.workspace.derived.plane_metrics) != len(self.workspace.planes):
            self._recompute_dragged_plane_metrics(persist=True)
        else:
            self._persist_plane_outputs(include_pixelwise=False)

    def _on_plane_roi_changed(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        invalidate_planes(self.workspace, [self.workspace.planes[int(plane_idx)].plane_id], "Measurement ROI changed", roi=True)
        self._last_quality_report = None
        self._selected_plane_index = int(plane_idx)
        self._plane_drag_index = int(plane_idx)
        self._plane_drag_metrics_dirty = True
        self._persist_plane_outputs(include_pixelwise=False)
        self.ortho_viewer._selected_plane_idx = int(plane_idx)
        self.ortho_viewer.refresh_plane_contours()
        self._recompute_dragged_plane_metrics(persist=True, frame_only=False)

    def _install_plane_handles(self, plane_idx):
        if self._edit_mode is not None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return
        if self._plane_drag_active and int(self._plane_drag_index) == int(plane_idx):
            return
        if self._play_timer.isActive():
            self._on_pause()
        self._dispose_plane_handles()
        plane = self.workspace.planes[int(plane_idx)]
        origin = np.asarray(self.workspace.origin, dtype=float).reshape(3)
        normal = np.asarray(plane.normal, dtype=float).reshape(3)
        if np.linalg.norm(normal) <= 1e-12:
            normal = np.array([1.0, 0.0, 0.0], dtype=float)
        normal = normal / np.linalg.norm(normal)
        axis_u, axis_v = self._plane_axes(normal)
        self._plane_axis_u = axis_u
        self._plane_axis_v = axis_v
        metrics = self.workspace.derived.plane_metrics
        self._plane_edit_had_metrics = bool(plane.metrics) or (
            len(metrics) == len(self.workspace.planes) and bool(metrics[int(plane_idx)]))

        def _center_cb(new_center):
            self._update_plane_from_drag(
                plane_idx,
                center=self.scene.display_to_world_point(new_center) - origin,
            )

        def _end_cb():
            self._end_plane_gesture()
            if self._plane_drag_metrics_dirty:
                self.ortho_viewer.set_selected_plane(int(plane_idx))
                self._log_selected_plane_metric(plane_idx)
            self.plotter.render()

        try:
            self._plane_widget_initializing = True
            self._plane_handles = PlaneDragHandles(
                self.plotter, self.scene, (_center_cb,),
                on_start=self._begin_plane_gesture,
                on_end=_end_cb)
            self._plane_drag_active = True
            self._plane_drag_index = int(plane_idx)
            self._plane_edit_enabled = True
            self.scene._plane_selection_locked = True
            self._position_plane_handles()
            self._plane_handles.enable()
            self.plotter.render()
        except Exception as e:
            self._dispose_plane_handles()
            self.log(f"Plane drag widget error: {type(e).__name__}: {e}")
        finally:
            self._plane_widget_initializing = False
            self._refresh_plane_edit_controls()

    def _log_selected_plane_metric(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            self._set_plane_info_text("")
            return
        plane = self.workspace.planes[int(plane_idx)]
        plane_name = plane.display_name or f"Plane {int(plane_idx)}"
        metric = self._plane_display_metric(int(plane_idx))
        if not metric:
            state = metric_validity(plane)
            self._set_plane_info_text(f"{plane_name} | Path {plane.path_index}\n" +
                ("Preview / Needs recalculation" if state == "stale" else "Not calculated") + " · —")
            return
        t = int(np.clip(self.workspace.current_t, 0, max(0, self.workspace.time_count() - 1)))
        valid = metric.get("sample_valid_t", [])
        if t < len(valid) and not valid[t]:
            reasons = metric.get("sample_invalid_reason_t", [])
            reason = reasons[t] if t < len(reasons) and reasons[t] else "Sample unavailable"
            message = f"Phase {t + 1}/{self.workspace.time_count()} · {reason}"
            self._set_plane_info_text(f"{plane_name}\n{message}", summary=(plane_name, message, [], ""))
            return
        fr = metric.get("flowrate_mL_s", [])
        ar = metric.get("area_mm2", [])
        mv = metric.get("meanv_cm_s_t", [])
        def display(value, digits):
            return "—" if value is None or not np.isfinite(float(value)) else f"{float(value):.{digits}f}"
        flow_t = display(fr[t] if len(fr) > t else None, 4)
        area_t = display(ar[t] if len(ar) > t else None, 3)
        meanv_t = display(mv[t] if len(mv) > t else None, 3)
        complete = not valid or all(valid)
        peak = display(metric.get("peakv_cm_s") if complete else None, 3)
        net = display(metric.get("netflow_mL_beat") if complete else None, 4)
        path_dir = metric.get("path_direction", "")
        header = f"{plane_name} | Path {int(metric.get('path_index', plane.path_index))}"
        if path_dir:
            header += f" {path_dir}"
        path_ic_value = metric.get("path_ic")
        path_ic_text = "undefined" if path_ic_value is None else f"{float(path_ic_value):.3f}"
        text_block = (
            f"{header}\n"
            f"t={t}  Flow Rate={flow_t} mL/s  Area={area_t} mm^2  Mean Velocity={meanv_t} cm/s\n"
            f"Peak Velocity={peak} cm/s  Net Flow={net} mL/beat  IC={path_ic_text}"
        )
        if not complete:
            text_block += "\nCycle summary not assessable: some phases have missing ROI samples."
        carried = metric.get("roi_carried_forward_t", [])
        sources = metric.get("roi_source_frame_t", [])
        interpolated = metric.get("roi_interpolated_t", [])
        endpoints = metric.get("roi_source_frames_t", [])
        if t < len(interpolated) and interpolated[t] and t < len(endpoints):
            text_block += f"\nROI interpolated between phases {endpoints[t]}; velocity sampled at phase {t}."
        elif t < len(carried) and carried[t] and t < len(sources):
            text_block += f"\nROI held from the only available phase {sources[t]}; velocity sampled at phase {t}."
        notes = "\n".join(text_block.splitlines()[3:])
        path_index = int(metric.get("path_index", plane.path_index))
        ic_rows = consistency_rows(self.workspace, path_index, metric) if path_index >= 0 else []
        for name, value, _unit in ic_rows[1:]:
            text_block += f"\n{name}: {value}"
        self._set_plane_info_text(text_block, summary=(
            plane_name, " · ".join(filter(None, [f"Path {path_index}" if path_index >= 0 else "", path_dir])),
            [("Net flow", display(metric.get("netflow_mL_beat") if complete else None, 2), "mL/beat"),
             ("Flow rate", display(fr[t] if len(fr) > t else None, 2), "mL/s"),
             ("Area", display(ar[t] if len(ar) > t else None, 2), "mm²"),
             ("Mean velocity", display(mv[t] if len(mv) > t else None, 2), "cm/s"),
             ("Peak velocity", display(metric.get("peakv_cm_s") if complete else None, 2), "cm/s"),
             *ic_rows], notes))

    def _log_selected_path_info(self, path_idx):
        if not (0 <= int(path_idx) < len(self.workspace.path_info)):
            self._set_path_info_text("")
            return
        info = self.workspace.path_info[int(path_idx)]
        owner_label = 0
        plane_qc = getattr(getattr(self.workspace, "derived", None), "plane_qc", {})
        if isinstance(plane_qc, dict):
            layout_paths = plane_qc.get("paths")
            if not isinstance(layout_paths, list):
                layout = plane_qc.get("plane_layout", {})
                layout_paths = layout.get("paths") if isinstance(layout, dict) else None
            for item in layout_paths or []:
                if not isinstance(item, dict) or int(item.get("path_index", -1)) != int(path_idx):
                    continue
                try:
                    owner_label = int(item.get("owner_label", 0) or 0)
                except (TypeError, ValueError):
                    owner_label = 0
                break
        if owner_label <= 0:
            values = []
            for plane in getattr(self.workspace, "planes", []):
                if int(getattr(plane, "path_index", -1)) != int(path_idx):
                    continue
                try:
                    value = int(getattr(plane, "segmentation_label", 0) or 0)
                except (TypeError, ValueError):
                    value = 0
                if value > 0:
                    values.append(value)
            if values:
                owner_label = int(max(set(values), key=values.count))
        if owner_label <= 0 and getattr(self.workspace, "segmask_labels_3d", None) is not None:
            paths = getattr(self.workspace, "centerline_paths", [])
            if 0 <= int(path_idx) < len(paths):
                try:
                    _unused_paths, fallback_qc = filter_paths_by_segmentation(
                        [paths[int(path_idx)]],
                        self.workspace.segmask_labels_3d,
                        spacing=self.workspace.resolution,
                        origin=self.workspace.origin,
                        path_info=[info],
                        inter_time=int(getattr(self.workspace.plane_gen_params, "inter_time", 10) or 10),
                    )
                    owner_label = int((fallback_qc[0] if fallback_qc else {}).get("owner_label", 0) or 0)
                except Exception:
                    owner_label = 0
        paths = getattr(self.workspace, "centerline_paths", [])
        if getattr(self.workspace, "segmask_labels_3d", None) is not None and 0 <= int(path_idx) < len(paths):
            try:
                _current_paths, current_qc = filter_paths_by_segmentation(
                    [paths[int(path_idx)]],
                    self.workspace.segmask_labels_3d,
                    spacing=self.workspace.resolution,
                    origin=self.workspace.origin,
                    path_info=[info],
                    inter_time=int(getattr(self.workspace.plane_gen_params, "inter_time", 10) or 10),
                )
                current_owner = int((current_qc[0] if current_qc else {}).get("owner_label", 0) or 0)
                if current_owner > 0:
                    owner_label = current_owner
            except Exception:
                pass
        label_map = dict(getattr(getattr(self.workspace, "skeleton_params", None), "label_map", {}) or {})
        id_to_name = {}
        for name, value in label_map.items():
            try:
                id_to_name[int(value)] = str(name)
            except (TypeError, ValueError):
                continue
        owner_name = id_to_name.get(owner_label, "unknown") if owner_label > 0 else "unknown"
        incoming = [int(x) for x in info.get("incoming_path_ids", [])]
        outgoing = [int(x) for x in info.get("outgoing_path_ids", [])]
        forks = []
        for fork in self.workspace.forks:
            if int(path_idx) in fork.get("left", []) or int(path_idx) in fork.get("right", []):
                forks.append(f"node={int(fork.get('node', -1))} L={fork.get('left', [])} R={fork.get('right', [])}")
        fork_txt = " ; ".join(forks) if forks else "none"
        text_block = (
            f"Path {int(path_idx)} | label={owner_name} (id={owner_label}) | dir={info.get('direction_text', '')}\n"
            f"start_node={int(info.get('start_node', -1))}  end_node={int(info.get('end_node', -1))}\n"
            f"incoming: {incoming if incoming else 'none'}  outgoing: {outgoing if outgoing else 'none'}\n"
            f"forks: {fork_txt}"
        )
        hierarchy = info.get("hierarchy", {})
        if hierarchy:
            text_block += (f"\nGroup level: {hierarchy.get('group_level')} ({hierarchy.get('level_status')})"
                           f" | label-local levels: {hierarchy.get('label_local_levels', {})}"
                           f"\nParents: {hierarchy.get('parent_path_indices', [])}"
                           f" | children: {hierarchy.get('child_path_indices', [])}"
                           f" | loop: {hierarchy.get('loop_id') or 'none'}")
        rows = [
            ("Label", f"{owner_name} ({owner_label})", ""),
            ("Nodes", f"{int(info.get('start_node', -1))} → {int(info.get('end_node', -1))}", ""),
            ("Incoming", ", ".join(map(str, incoming)) or "—", ""),
            ("Outgoing", ", ".join(map(str, outgoing)) or "—", ""),
        ]
        ic_rows = consistency_rows(self.workspace, int(path_idx))
        rows.extend(ic_rows)
        text_block += "\n" + " · ".join(f"{name}: {value}" for name, value, _unit in ic_rows)
        if hierarchy:
            rows.extend([
                ("Group level", str(hierarchy.get("group_level", "—")), ""),
                ("Parents", ", ".join(map(str, (hierarchy.get("parent_path_indices") or []))) or "—", ""),
                ("Children", ", ".join(map(str, (hierarchy.get("child_path_indices") or []))) or "—", ""),
                ("Loop", str(hierarchy.get("loop_id") or "—"), ""),
            ])
        fork_notes = []
        for fork in self.workspace.forks:
            if int(path_idx) in fork.get("left", []) or int(path_idx) in fork.get("right", []):
                left = ", ".join(map(str, fork.get("left", []))) or "—"
                right = ", ".join(map(str, fork.get("right", []))) or "—"
                fork_notes.append(f"Fork {int(fork.get('node', -1))} · Left {left} · Right {right}")
        notes = "\n".join(fork_notes)
        if hierarchy:
            levels = hierarchy.get("label_local_levels") or {}
            if not isinstance(levels, dict):
                levels = {}
            formatted = []
            for label, level in levels.items():
                name = id_to_name.get(int(label), label) if str(label).isdigit() else label
                formatted.append(f"{name}: {level}")
            extra = [str(hierarchy.get("level_status") or "")]
            if formatted:
                extra.append("Label levels · " + "; ".join(formatted))
            notes = "\n".join(value for value in [notes, *extra] if value)
        self._set_path_info_text(text_block, summary=(
            f"Path {int(path_idx)}", str(info.get("direction_text", "")), rows, notes))

    def _select_browser_item_by_uid(self, uid):
        self.tree_objects.blockSignals(True)
        item = self._find_browser_item_by_uid(uid)
        if item is not None:
            parent = item.parent()
            while parent is not None:
                parent.setExpanded(True)
                parent = parent.parent()
            self.tree_objects.setCurrentItem(item)
            item.setExpanded(True)
            self.tree_objects.blockSignals(False)
            self.scene.set_selected_layers([obj.uid for obj in self._browser_selected_objects()], render=False)
            self._sync_context_panels()
            return
        self.tree_objects.blockSignals(False)

    def _clear_browser_selection(self):
        self.tree_objects.blockSignals(True)
        self.tree_objects.clearSelection()
        self.tree_objects.blockSignals(False)
        self._sync_context_panels()

    def _set_plane_info_text(self, text, summary=None):
        msg = str(text).strip() if text else "No plane selected."
        if summary is None:
            self.text_plane_info.setPlainText(msg)
        else:
            self.text_plane_info.set_summary(*summary, plain_text=msg)
        self._queue_detail_refresh()

    def _set_path_info_text(self, text, summary=None):
        msg = str(text).strip() if text else "No path selected."
        if summary is None:
            self.text_path_info.setPlainText(msg)
        else:
            self.text_path_info.set_summary(*summary, plain_text=msg)
        self._queue_detail_refresh()

    def _dicom_conversion_guard(self, action_text):
        if getattr(self, "_dicom_conversion_thread", None) is not None:
            self.log(f"DICOM conversion is running. Wait before {action_text}.")
            return True
        return False

    def _refresh_selection_info(self):
        self._schedule_result_check()
        self._refresh_selection_details()

    def _refresh_selection_details(self):
        if not (0 <= int(self._selected_plane_index) < len(self.workspace.planes)):
            self._selected_plane_index = -1
            self._set_plane_info_text("")
        else:
            self._log_selected_plane_metric(int(self._selected_plane_index))
        path_idx = int(getattr(self.workspace, "selected_path_index", -1))
        if not (0 <= path_idx < len(self.workspace.path_info)):
            self.workspace.selected_path_index = -1
            self._set_path_info_text("")
        else:
            self._log_selected_path_info(path_idx)
        self._refresh_plane_edit_controls()
        self._sync_context_panels()
        self._refresh_analysis_panel()

    def log(self, text):
        self.console.append(str(text))

    def _create_progress_dialog(self, title, label_text):
        if (self._play_timer.isActive() or self.ortho_viewer._playback_active
                or getattr(self.scene, "_playback_active", False)):
            self._on_pause()
        self._timeline_scrub_timer.stop()
        self._pending_timeline_value = None
        dlg = TaskProgressDialog(title, label_text, self)
        dlg.show()
        QtWidgets.QApplication.processEvents()
        return dlg

    def _bind_task_progress(self, dialog, worker):
        worker.cancel_token = dialog.cancel_token

    def _run_modal_task(self, title, message, function):
        dialog = self._create_progress_dialog(title, message)
        worker = _FunctionTaskWorker(function)
        self._bind_task_progress(dialog, worker)
        thread = QtCore.QThread(self)
        worker.moveToThread(thread)
        loop = QtCore.QEventLoop(self)
        outcome = {}
        worker.progress.connect(dialog.update_progress)
        worker.log_message.connect(self.log)
        worker.finished.connect(lambda result: outcome.update(result=result), QtCore.Qt.DirectConnection)
        worker.failed.connect(lambda error: outcome.update(error=error), QtCore.Qt.DirectConnection)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(loop.quit)
        thread.started.connect(worker.run)
        thread.start()
        loop.exec()
        thread.wait()
        thread.deleteLater()
        self._close_progress_dialog(dialog)
        dialog.cancel_token.check()
        if "error" in outcome:
            raise RuntimeError(outcome["error"])
        return outcome.get("result")

    def _close_progress_dialog(self, dialog):
        if dialog is None:
            return
        try:
            if hasattr(dialog, "finish"):
                dialog.finish()
            else:
                dialog.close()
            dialog.deleteLater()
        except Exception:
            pass


    def _rebuild_plane_objects(self):
        self._clear_plane_drag_widgets()
        ws = self.workspace
        assign_plane_names(ws)
        plane_render_cfg = dict((getattr(ws, "render_settings", {}) or {}).get("plane_render_cfg", {}) or {})
        default_cfg = plane_render_cfg.get("default", {}) if isinstance(plane_render_cfg.get("default"), dict) else {}
        groups_cfg = plane_render_cfg.get("groups", {}) if isinstance(plane_render_cfg.get("groups"), dict) else {}
        ws.clear_pathlines()
        ws.pathline_colors = {}
        ws.remove_objects_by_prefix("plane_")
        for group_name, group_state in ws.multilabel_groups.items():
            group_state["planes"] = []
            group_state["plane_index_offset"] = 0
            ws.multilabel_groups[group_name] = group_state
        seen_groups = set()
        for i in range(len(ws.planes)):
            plane = ws.planes[i]
            group_name = str(getattr(plane, "group_name", "") or "")
            group_render_cfg = groups_cfg.get(group_name, {}) if group_name and isinstance(groups_cfg.get(group_name), dict) else {}
            merged_render_cfg = dict(default_cfg)
            merged_render_cfg.update(group_render_cfg)
            plane_color = str(merged_render_cfg.get("plane_color", "") or "")
            if "focus_active_group" in ws.render_settings:
                plane_color = PLANE_COLOR
                merged_render_cfg["plane_opacity"] = 1.
            if not plane_color:
                plane_color = ws.skeleton_params.scene_color_for_group(group_name, "plane") if group_name else "yellow"
            try:
                plane_opacity = float(merged_render_cfg.get("plane_opacity", 0.75))
            except Exception:
                plane_opacity = 0.75
            plane_opacity = max(0.0, min(1.0, plane_opacity))
            if group_name in ws.multilabel_groups:
                state = ws.multilabel_groups[group_name]
                if group_name not in seen_groups:
                    state["plane_index_offset"] = int(i)
                    seen_groups.add(group_name)
                state.setdefault("planes", []).append(plane)
                ws.multilabel_groups[group_name] = state
            ws.add_object(
                name=plane.display_name,
                kind=ObjectKind.PLANE,
                data_key=self._plane_data_key("plane", i),
                group_name=group_name,
                browser_color=ws.skeleton_params.browser_color_for_group(group_name) if group_name else "",
                visible=True,
                opacity=plane_opacity,
                color=plane_color,
                line_width=2,
            )
        self.scene.invalidate_cache("plane_")
        self.scene.sync_from_workspace()

    def _refresh_all(self):
        self._sync_segmentation_scene_object()
        self._refresh_browser()
        self._refresh_render_range_control()
        self._refresh_timeline()
        self._sync_params_to_ui()
        self._refresh_selection_info()
        self._refresh_segmentation_ui()
        self._refresh_pwv_plot()
        self._refresh_workflow_status()
        self._refresh_scene()


    def _render_category_objects(self, category):
        if category == "planes":
            return [obj for obj in self.workspace.scene_objects.values() if obj.kind == ObjectKind.PLANE]
        if category == "paths":
            return [obj for obj in self.workspace.scene_objects.values() if obj.kind == ObjectKind.BRANCH]
        if category == "pathlines":
            return [
                obj for obj in self.workspace.scene_objects.values()
                if str(getattr(obj, "data_key", "") or "").startswith("pathline_")
            ]
        return []

    def _sync_render_category_visibility_controls(self):
        for category, checkbox in (
            ("planes", getattr(self, "chk_all_planes_visible", None)),
            ("paths", getattr(self, "chk_all_paths_visible", None)),
            ("pathlines", getattr(self, "chk_all_pathlines_visible", None)),
        ):
            if checkbox is None:
                continue
            objects = self._render_category_objects(category)
            checkbox.blockSignals(True)
            checkbox.setEnabled(bool(objects))
            if not objects or all(bool(getattr(obj, "visible", False)) for obj in objects):
                checkbox.setCheckState(QtCore.Qt.Checked if objects else QtCore.Qt.Unchecked)
            elif not any(bool(getattr(obj, "visible", False)) for obj in objects):
                checkbox.setCheckState(QtCore.Qt.Unchecked)
            else:
                checkbox.setCheckState(QtCore.Qt.PartiallyChecked)
            checkbox.blockSignals(False)
            button = self.layer_buttons[category]
            button.setEnabled(bool(objects))
            visible = sum(bool(obj.visible) for obj in objects)
            button.setChecked(visible > 0)
            button.setToolTip(f"{visible}/{len(objects)} visible · " +
                              ("Hide all" if visible else "Show all"))

    def _set_render_category_visibility(self, category, visible):
        objects = self._render_category_objects(category)
        if not objects:
            self._sync_render_category_visibility_controls()
            return
        previous = self.tree_objects.blockSignals(True)
        try:
            for obj in objects:
                obj.visible = bool(visible)
                self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
                item = self._find_browser_item_by_uid(obj.uid)
                if item is not None:
                    item.setCheckState(0, QtCore.Qt.Checked if visible else QtCore.Qt.Unchecked)
            for obj in objects:
                item = self._find_browser_item_by_uid(obj.uid)
                if item is not None:
                    self._sync_browser_parent_states(item)
        finally:
            self.tree_objects.blockSignals(previous)
        self._sync_render_category_visibility_controls()
        self._refresh_browser_opacity_control()
        self._refresh_scene()

    def _selected_uid(self):
        items = self.tree_objects.selectedItems()
        if not items:
            return None
        return items[0].data(0, QtCore.Qt.UserRole)

    def _browser_selected_objects(self):
        objects = []
        seen = set()
        for item in self.tree_objects.selectedItems():
            for leaf in self._iter_browser_leaf_items(item):
                uid = leaf.data(0, QtCore.Qt.UserRole)
                obj = self.workspace.scene_objects.get(uid) if uid else None
                if obj is not None and obj.uid not in seen:
                    objects.append(obj)
                    seen.add(obj.uid)
        return objects

    def _refresh_browser_opacity_control(self):
        objects = self._browser_selected_objects()
        self._refresh_layer_appearance(objects)
        if not objects:
            self.slider_browser_opacity.blockSignals(True)
            self.slider_browser_opacity.setEnabled(False)
            self.slider_browser_opacity.setValue(100)
            self.slider_browser_opacity.blockSignals(False)
            self.label_browser_opacity.setText("Opacity: —")
            return
        values = [float(np.clip(getattr(obj, "opacity", 1.0), 0.0, 1.0)) for obj in objects]
        value = int(round(values[0] * 100.0))
        mixed = any(abs(current - values[0]) > 1e-6 for current in values[1:])
        self.slider_browser_opacity.blockSignals(True)
        self.slider_browser_opacity.setEnabled(True)
        self.slider_browser_opacity.setValue(value)
        self.slider_browser_opacity.blockSignals(False)
        self.label_browser_opacity.setText(
            f"Opacity: {value}%" + (" (mixed)" if mixed else "")
        )

    def _set_browser_opacity_for_items(self, items, value):
        try:
            opacity = float(np.clip(float(value), 0.0, 1.0))
        except (TypeError, ValueError):
            return
        objects = []
        seen = set()
        for item in items or []:
            for leaf in self._iter_browser_leaf_items(item):
                uid = leaf.data(0, QtCore.Qt.UserRole)
                obj = self.workspace.scene_objects.get(uid) if uid else None
                if obj is not None and obj.uid not in seen:
                    objects.append(obj)
                    seen.add(obj.uid)
        for obj in objects:
            obj.opacity = opacity
            if obj.data_key == "segmask_raw_surface":
                self.workspace.segmentation.opacity = opacity
            self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        if objects:
            self.ortho_viewer.refresh()
            self._refresh_segmentation_ui()
            self._refresh_browser_opacity_control()
            self._refresh_scene()

    def _on_browser_opacity_changed(self, value):
        self._set_browser_opacity_for_items(
            self.tree_objects.selectedItems(), float(value) / 100.0
        )

    def _selected_render_object(self):
        for obj in self._browser_selected_objects():
            if obj.data_key == "noise_region" or obj.data_key.startswith("segmask_"):
                continue
            if obj.scalars or obj.data_key == "pcmra_volume":
                return obj
        return None

    def _render_object_range(self, obj):
        cycle = self.scene._render_cycles.get(obj.data_key)
        if cycle is not None and cycle[1] is not None:
            return cycle[1][self.workspace.current_t][2]
        return self.scene.layer_control_range(obj, self.scene._build_dataset(obj.data_key))

    def _refresh_render_range_control(self):
        obj = self._selected_render_object()
        self.render_range_controls.setVisible(obj is not None)
        auto_range = self._render_object_range(obj) if obj is not None else None
        clim = tuple(obj.clim) if obj is not None and obj.clim is not None else auto_range
        if clim is None:
            self.slider_render_window.setEnabled(False)
            self.slider_render_level.setEnabled(False)
            self.btn_reset_render_range.setEnabled(False)
            self.label_render_window.setText("—")
            self.label_render_level.setText("—")
            return
        if auto_range is None:
            auto_range = clim
        auto_low, auto_high = (float(value) for value in auto_range)
        auto_width = max(auto_high - auto_low, 1e-12)
        width = max(float(clim[1]) - float(clim[0]), 1e-12)
        level = (float(clim[0]) + float(clim[1])) * 0.5
        width_slider_value = int(round(np.clip((width / auto_width - 0.01) / 1.99, 0.0, 1.0) * 999.0)) + 1
        level_slider_value = int(round(np.clip((level - (auto_low - auto_width)) / (3.0 * auto_width), 0.0, 1.0) * 1000.0))
        self.slider_render_window.blockSignals(True)
        self.slider_render_level.blockSignals(True)
        self.slider_render_window.setValue(width_slider_value)
        self.slider_render_level.setValue(level_slider_value)
        self.slider_render_window.blockSignals(False)
        self.slider_render_level.blockSignals(False)
        self.slider_render_window.setEnabled(True)
        self.slider_render_level.setEnabled(True)
        self.btn_reset_render_range.setEnabled(True)
        scale = 1e-3 if obj.data_key == "pressure_gradient_volume" else 1.0
        suffix = " kPa/m" if scale != 1.0 else ""
        self.label_render_window.setText(f"{width*scale:.4g}{suffix}")
        self.label_render_level.setText(f"{level*scale:.4g}{suffix}")

    def _on_render_range_changed(self, _value):
        obj = self._selected_render_object()
        if obj is None:
            return
        auto_range = self._render_object_range(obj)
        if auto_range is None:
            return
        auto_low, auto_high = (float(value) for value in auto_range)
        auto_width = max(auto_high - auto_low, 1e-12)
        width = auto_width * (0.01 + 1.99 * self.slider_render_window.value() / 999.0)
        level = auto_low - auto_width + 3.0 * auto_width * self.slider_render_level.value() / 1000.0
        low = level - width * 0.5
        high = level + width * 0.5
        if high <= low:
            return
        obj.clim = (low, high)
        scale = 1e-3 if obj.data_key == "pressure_gradient_volume" else 1.0
        suffix = " kPa/m" if scale != 1.0 else ""
        self.label_render_window.setText(f"{width*scale:.4g}{suffix}")
        self.label_render_level.setText(f"{level*scale:.4g}{suffix}")
        self.scene.readd_object(obj, refresh_scalar_bar=False)
        self.scene.render_all()

    def _reset_selected_render_range(self):
        obj = self._selected_render_object()
        if obj is None:
            return
        obj.clim = None
        self.scene.readd_object(obj, refresh_scalar_bar=False)
        self.scene.render_all()
        self._refresh_render_range_control()

    def _on_selection_on_top_changed(self, checked):
        self.scene.set_selected_layers([obj.uid for obj in self._browser_selected_objects()], on_top=checked)

    def _apply_browser_selection(self):
        if self._plane_edit_enabled:
            current_uid = self._find_uid_by_indexed_data_key("plane", self._plane_drag_index)
            self._select_browser_item_by_uid(current_uid)
            self.statusBar().showMessage("Apply or cancel the current plane draft before changing selection.", 5000)
            return
        item = self._sync_plane_selection_order()
        group = item
        while group is not None and group.parent() is not None:
            group = group.parent()
        self.scene.focus_group(group.text(0) if group is not None else None)
        self.scene.set_selected_layers([obj.uid for obj in self._browser_selected_objects()], render=False)
        self._refresh_content_render_controls()
        self._refresh_browser_opacity_control()
        self._refresh_render_range_control()
        uid = item.data(0, QtCore.Qt.UserRole) if item is not None else None
        node_type = item.data(0, _BROWSER_NODE_ROLE) if item is not None else None
        self.scene.select_scalar_bar_object(uid)
        if self.selection_tabs.currentIndex() != 2:
            selected_object = self.workspace.scene_objects.get(uid)
            if node_type in {"path", "path_reference"} or (selected_object and selected_object.kind == ObjectKind.BRANCH):
                self.selection_tabs.setCurrentIndex(1)
            elif selected_object and (selected_object.kind == ObjectKind.PLANE or _parse_pathline_index(selected_object.data_key) is not None):
                self.selection_tabs.setCurrentIndex(0)
        if uid is None and node_type in {"path", "path_reference"}:
            path_idx = item.data(0, _BROWSER_PATH_INDEX_ROLE)
            try:
                path_idx = int(path_idx)
            except (TypeError, ValueError):
                path_idx = -1
            path_uid = self._find_uid_by_indexed_data_key("smooth_path", path_idx)
            self.workspace.selected_path_index = path_idx if 0 <= path_idx < len(self.workspace.path_info) else -1
            self._selected_plane_index = -1
            self._clear_plane_drag_widgets()
            self.scene.highlight_plane(None)
            self.scene.highlight_path(path_uid)
            self.scene.show_forks_for_path(self.workspace.selected_path_index)
            self.ortho_viewer.set_selected_plane(None)
            self._set_plane_info_text("")
            if self.workspace.selected_path_index >= 0:
                self._log_selected_path_info(self.workspace.selected_path_index)
            else:
                self._set_path_info_text("")
            self._refresh_analysis_panel()
            return
        obj = self.workspace.scene_objects.get(uid) if uid else None
        pathline_idx = _parse_pathline_index(obj.data_key) if obj else None
        if pathline_idx is not None:
            plane_uid = self._find_uid_by_indexed_data_key("plane", int(pathline_idx))
            self.workspace.selected_path_index = -1
            self.scene.highlight_path(None)
            self.scene.show_forks_for_path(-1)
            if 0 <= int(pathline_idx) < len(self.workspace.planes):
                self._selected_plane_index = int(pathline_idx)
                self.ortho_viewer.set_selected_plane(int(pathline_idx))
                self._clear_plane_drag_widgets()
                self._set_path_info_text("")
                self._log_selected_plane_metric(int(pathline_idx))
            else:
                self._selected_plane_index = -1
                self._clear_plane_drag_widgets()
                self.ortho_viewer.set_selected_plane(None)
                self._refresh_selection_info()
            self.scene.highlight_plane(plane_uid)
        elif obj and obj.kind == ObjectKind.PLANE:
            pidx = _parse_plane_index(obj.data_key)
            self.workspace.selected_path_index = -1
            self.scene.highlight_path(None)
            self.scene.show_forks_for_path(-1)
            if pidx is not None:
                self._selected_plane_index = int(pidx)
                self.ortho_viewer.set_selected_plane(int(pidx))
                self._clear_plane_drag_widgets()
                self._set_path_info_text("")
                self._log_selected_plane_metric(int(pidx))
            self.scene.highlight_plane(uid)
        elif obj and obj.kind == ObjectKind.BRANCH:
            pidx = _parse_path_index(obj.data_key)
            self._selected_plane_index = -1
            self.scene.highlight_plane(None)
            self._clear_plane_drag_widgets()
            self.scene.highlight_path(uid)
            self._set_plane_info_text("")
            self.ortho_viewer.set_selected_plane(None)
            if pidx is not None:
                self.workspace.selected_path_index = int(pidx)
                self.scene.show_forks_for_path(int(pidx))
                self._log_selected_path_info(int(pidx))
            else:
                self.workspace.selected_path_index = -1
                self.scene.show_forks_for_path(-1)
        else:
            self._selected_plane_index = -1
            self.workspace.selected_path_index = -1
            self._clear_plane_drag_widgets()
            self.scene.highlight_plane(None)
            self.scene.highlight_path(None)
            self.scene.show_forks_for_path(-1)
            self.ortho_viewer.set_selected_plane(None)
            self._refresh_selection_info()

    def _on_tree_item_changed(self, item, column):
        with QtCore.QSignalBlocker(self.tree_objects):
            checked = item.checkState(0) == QtCore.Qt.Checked
            refresh_segmentation = self._set_browser_item_visibility(item, checked)
            self._sync_browser_parent_states(item)
        if refresh_segmentation:
            self._refresh_segmentation_ui()
        self._sync_render_category_visibility_controls()
        self._refresh_scene()

    def _on_browser_ctx_menu(self, pos):
        item = self.tree_objects.itemAt(pos)
        if item is None:
            return
        uid = item.data(0, QtCore.Qt.UserRole)
        obj = self.workspace.scene_objects.get(uid)
        if obj is not None and obj.kind == ObjectKind.PLANE:
            self._show_plane_context_menu(uid, self.tree_objects.viewport().mapToGlobal(pos))
            return
        menu = QtWidgets.QMenu(self)
        if uid is None:
            node_type = item.data(0, _BROWSER_NODE_ROLE)
            path_idx = item.data(0, _BROWSER_PATH_INDEX_ROLE)
            if node_type == "path":
                act_show = menu.addAction("Show Path Contents")
                act_hide = menu.addAction("Hide Path Contents")
                self._add_path_pwv_actions(menu, path_idx)
                act_generate = menu.addAction("Generate Pathlines for This Path")
                act_del_all = menu.addAction("Delete Path Contents")
            else:
                act_show = menu.addAction("Show All")
                act_hide = menu.addAction("Hide All")
                act_generate = None
                act_del_all = menu.addAction("Delete All")
            action = menu.exec(self.tree_objects.viewport().mapToGlobal(pos))
            if action == act_show:
                self._set_group_vis(item, True)
            elif action == act_hide:
                self._set_group_vis(item, False)
            elif act_generate is not None and action == act_generate:
                try:
                    path_idx = int(path_idx)
                except (TypeError, ValueError):
                    path_idx = -1
                plane_indices = [
                    idx for idx, plane in enumerate(self.workspace.planes)
                    if int(getattr(plane, "path_index", -1)) == path_idx
                    and self._browser_plane_group_name(idx) == str(item.data(0, _BROWSER_GROUP_ROLE) or "Global")
                ]
                self._trigger_pathlines(plane_indices=plane_indices, selected_plane_idx=plane_indices[0] if plane_indices else None)
            elif action == act_del_all:
                self._on_delete_object(items=[item])
        else:
            if obj and obj.kind == ObjectKind.BRANCH:
                self._add_path_pwv_actions(menu, self._browser_path_index_for_object(obj))
            act_toggle = menu.addAction("Toggle Visibility")
            act_opacity = menu.addAction("Set Opacity…")
            act_reset_opacity = menu.addAction("Reset Opacity (100%)")
            act_reset_window_level = None
            act_del = menu.addAction("Delete")
            obj = self.workspace.scene_objects.get(uid)
            act_pathline_color = None
            pathline_idx = _parse_pathline_index(obj.data_key) if obj else None
            if obj and str(getattr(obj, "data_key", "")) == "pcmra_volume":
                act_reset_window_level = menu.addAction("Reset PC-MRA Window/Level")
            if pathline_idx is not None:
                act_pathline_color = menu.addAction("Set Pathline Color")
            action = menu.exec(self.tree_objects.viewport().mapToGlobal(pos))
            if action == act_toggle:
                if obj:
                    self._set_browser_item_visibility(item, not obj.visible)
                    self._sync_browser_parent_states(item)
                    self._refresh_scene()
            elif action == act_opacity:
                obj = self.workspace.scene_objects.get(uid)
                if obj is not None:
                    value, accepted = QtWidgets.QInputDialog.getDouble(
                        self,
                        "Set Opacity",
                        f"Opacity for {obj.name} (0–100%):",
                        float(np.clip(obj.opacity, 0.0, 1.0)) * 100.0,
                        0.0,
                        100.0,
                        1,
                    )
                    if accepted:
                        self._set_browser_opacity_for_items([item], value / 100.0)
            elif action == act_reset_opacity:
                self._set_browser_opacity_for_items([item], 1.0)
            elif act_reset_window_level is not None and action == act_reset_window_level:
                self.scene.reset_volume_window_level()
            elif action == act_del:
                self._on_delete_object(context_uid=uid)
            elif act_pathline_color is not None and action == act_pathline_color and pathline_idx is not None:
                self._choose_pathline_color(pathline_idx)

    def _trigger_pathlines(self, plane_indices=None, selected_plane_idx=None, *, prepare_segmentation=True):
        if self._pathline_running_guard("starting another pathline task"):
            return
        if self._pipeline_running_guard("starting pathlines"):
            return
        self._sync_params_to_ws()
        self._refresh_automatic_pathline_colors()
        if plane_indices is None:
            plane_indices = list(range(len(self.workspace.planes)))
        valid_indices = sorted({int(idx) for idx in plane_indices if 0 <= int(idx) < len(self.workspace.planes)})
        if not valid_indices:
            self.log("No valid planes selected for Pathlines.")
            return
        if self.workspace.flow_raw is None or (self.workspace.streamline_params.pathline_seed_region == "segmentation" and self.workspace.segmask_raw is None):
            self.log("Pathlines require velocity and the selected seed region.")
            return
        active_indices = {
            int(idx)
            for idx in self.workspace.active_pathline_plane_indices
            if 0 <= int(idx) < len(self.workspace.planes)
            and self._find_uid_by_indexed_data_key("pathline", int(idx)) is not None
        }
        pending_indices = set(self.workspace.input_state.metadata.get("gui_pending_pathline_planes", []))
        missing_indices = [idx for idx in valid_indices if idx not in active_indices or idx in pending_indices]
        if not missing_indices:
            selected_idx = (
                int(selected_plane_idx)
                if selected_plane_idx is not None and int(selected_plane_idx) in active_indices
                else valid_indices[0]
            )
            self._select_pathline_for_plane(selected_idx)
            self.log(
                f"Pathline for plane {selected_idx} is already generated; selected the existing object."
            )
            self.statusBar().showMessage(
                f"Pathline for plane {selected_idx} is already generated", 5000
            )
            return
        self._pathline_progress_dialog = self._create_progress_dialog(
            "Generate Pathlines",
            "Preparing segmentation for pathline integration...",
        )
        self._pathline_progress_dialog.setRange(0, 1)
        self._pathline_progress_dialog.setValue(0)
        QtWidgets.QApplication.processEvents()
        if prepare_segmentation and self.workspace.segmask_raw is not None:
            try:
                self.pipeline.preprocess(self.workspace)
            except Exception as exc:
                self._show_blocking_error(f"Pathline preparation failed: {type(exc).__name__}: {exc}")
                self._close_progress_dialog(self._pathline_progress_dialog)
                self._pathline_progress_dialog = None
                return
        if self.workspace.streamline_params.pathline_seed_region == "segmentation" and self.workspace.segmask_binary is None:
            self.log("Pathlines require a valid preprocessed segmentation.")
            self._close_progress_dialog(self._pathline_progress_dialog)
            self._pathline_progress_dialog = None
            return
        self._start_pathline_task(missing_indices, selected_plane_idx=selected_plane_idx)

    def _refresh_automatic_pathline_colors(self):
        for obj in self.workspace.scene_objects.values():
            pathline_idx = _parse_pathline_index(obj.data_key)
            if pathline_idx is None or int(pathline_idx) in self.workspace.pathline_colors:
                continue
            color = self.workspace.pathline_color_for_plane(pathline_idx)
            if obj.color == color:
                continue
            obj.color = color
            self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)

    def _select_pathline_for_plane(self, plane_idx):
        uid = self._find_uid_by_indexed_data_key("pathline", int(plane_idx))
        if uid is None:
            return False
        obj = self.workspace.scene_objects.get(uid)
        made_visible = False
        if obj is not None and not obj.visible:
            obj.visible = True
            made_visible = True
            self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        if made_visible:
            self._refresh_browser()
        self._select_browser_item_by_uid(uid)
        self._on_browser_select()
        self._refresh_scene()
        return True

    def _pathline_running_guard(self, action_text):
        if self._pathline_thread is None:
            return False
        self.log(f"Pathlines are running. Wait for them to finish before {action_text}.")
        return True

    def _start_pathline_task(self, plane_indices, *, selected_plane_idx=None):
        ws = self.workspace
        if ws.flow_raw is None or (ws.streamline_params.pathline_seed_region == "segmentation" and ws.segmask_binary is None):
            return False
        params = ws.streamline_params
        self._on_pause()
        if self._pathline_progress_dialog is None:
            self._pathline_progress_dialog = self._create_progress_dialog(
                "Generate Pathlines",
                "Preparing pathline integration...",
            )
        else:
            self._pathline_progress_dialog.setLabelText("Starting pathline integration...")
        pathline_frame_steps = min(
            int(ws.flow_raw.shape[3]) + 1,
            max(1, int(params.pathline_max_steps)),
        )
        if params.pathline_release_mode == 'continuous':
            pathline_frame_steps *= int(ws.flow_raw.shape[3])
        progress_total = max(1, len(plane_indices) * pathline_frame_steps)
        self._pathline_progress_dialog.setRange(0, progress_total)
        self._pathline_progress_dialog.setValue(0)
        self._pathline_thread = QtCore.QThread(self)
        self._pathline_worker = _PathlineTaskWorker(
            ws.flow_raw,
            ws.segmask_binary if params.pathline_seed_region == "segmentation" else np.ones(ws.flow_raw.shape[:3], bool),
            ws.branch_labels,
            ws.planes,
            plane_indices,
            time_index=int(ws.current_t) if params.pathline_seed_region == "contour" else 0,
            spacing=ws.resolution,
            origin=ws.origin,
            rr=ws.rr,
            params={
                "pathline_seed_ratio": params.pathline_seed_ratio,
                "pathline_max_steps": params.pathline_max_steps,
                "pathline_min_seeds": params.pathline_min_seeds,
                "pathline_seed_mode": getattr(params, "pathline_seed_mode", "fixed"),
                "pathline_max_seeds": getattr(params, "pathline_max_seeds", 250),
                "pathline_terminal_speed": params.pathline_terminal_speed,
                "pathline_release_mode": params.pathline_release_mode,
                "pathline_rng_seed": params.pathline_rng_seed,
                "pathline_temporal_cache_mb": getattr(params, "pathline_temporal_cache_mb", 512.0),
                "pathline_seed_region": params.pathline_seed_region,
                "pathline_seed_distribution": params.pathline_seed_distribution,
                "pathline_grid_spacing_mm": params.pathline_grid_spacing_mm,
                "pathline_integration_step_mm": params.pathline_integration_step_mm,
                "input_signature": workspace_signature(ws, include_analysis=False),
                "plane_signatures": {int(i): plane_signature(ws.planes[int(i)]) for i in plane_indices},
            },
            seed_segmentation=ws.segmask_binary, segmentation_labels=ws.segmask_labels,
        )
        self._bind_task_progress(self._pathline_progress_dialog, self._pathline_worker)
        self._pathline_worker.moveToThread(self._pathline_thread)
        self._pathline_thread.started.connect(self._pathline_worker.run)
        self._pathline_worker.progress.connect(self._on_pathline_progress)
        self._pathline_selected_plane_idx = selected_plane_idx
        self._pathline_worker.finished.connect(
            self._on_pathline_finished,
            QtCore.Qt.QueuedConnection,
        )
        self._pathline_worker.failed.connect(self._on_pathline_failed)
        self._pathline_worker.finished.connect(self._pathline_thread.quit)
        self._pathline_worker.failed.connect(self._pathline_thread.quit)
        self._pathline_thread.finished.connect(self._pathline_worker.deleteLater)
        self._pathline_thread.finished.connect(self._cleanup_pathline_task)
        self.statusBar().showMessage("Generating pathlines...")
        self._pathline_thread.start()
        return True

    def _on_pathline_progress(self, payload):
        data = dict(payload or {})
        dialog = self._pathline_progress_dialog
        if dialog is not None and dialog.isVisible():
            dialog.update_progress(data)

    def _on_pathline_finished(self, payload):
        if self._pathline_progress_dialog is not None and self._pathline_progress_dialog.cancel_token.cancelled:
            self._on_pathline_failed("Cancelled")
            return
        selected_plane_idx = self._pathline_selected_plane_idx
        self._pathline_selected_plane_idx = None
        data = dict(payload or {})
        if data.get("input_signature") is not None and data["input_signature"] != workspace_signature(self.workspace, include_analysis=False):
            self._on_pathline_failed("Input changed; discarded obsolete pathline result")
            return
        if any(not 0 <= int(index) < len(self.workspace.planes) or plane_signature(self.workspace.planes[int(index)]) != signature
               for index, signature in (data.get("plane_signatures") or {}).items()):
            self._on_pathline_failed("Plane or contour changed; discarded obsolete pathline result")
            return
        indices = [int(idx) for idx in data.get("plane_indices", [])]
        meshes = dict(data.get("meshes", {}) or {})
        seed_payload = {
            int(plane_idx): np.asarray(seeds, dtype=float)
            for plane_idx, seeds in dict(data.get("seeds", {}) or {}).items()
            if seeds is not None
        }
        for idx in indices:
            self.workspace.pathline_cache.pop(idx, None)
        self.scene.trigger_pathlines(indices, precomputed=meshes)
        pending_indices = set(self.workspace.input_state.metadata.get("gui_pending_pathline_planes", [])) - set(indices)
        self.workspace.input_state.metadata["gui_pending_pathline_planes"] = sorted(pending_indices)
        if not pending_indices and set(self.workspace.active_pathline_plane_indices) >= set(range(len(self.workspace.planes))):
            self.workspace.pipeline.mark_done(StepId.PLANE_STREAMLINES)
        self.workspace.pathline_seed_cache.update(seed_payload)
        counts = self.workspace.input_state.metadata.setdefault("flow_seed_counts", {}).setdefault("pathlines", {})
        for index, seeds in seed_payload.items():
            counts[self.workspace.planes[index].plane_id] = len(seeds)
        self.workspace.pipeline.errors.pop(StepId.PLANE_STREAMLINES.value, None)
        self._refresh_all()
        if selected_plane_idx is not None and 0 <= int(selected_plane_idx) < len(self.workspace.planes):
            self._selected_plane_index = int(selected_plane_idx)
            self.ortho_viewer.set_selected_plane(int(selected_plane_idx))
            self._clear_plane_drag_widgets()
            self.scene.highlight_plane(self._find_uid_by_indexed_data_key("plane", int(selected_plane_idx)))
            self._set_path_info_text("")
            self._log_selected_plane_metric(int(selected_plane_idx))
            self._select_pathline_for_plane(int(selected_plane_idx))
        elapsed = float(data.get("elapsed_sec", 0.0))
        backends = sorted({str(mesh.field_data.get('IntegrationBackend', ['cached'])[0])
            for phases in meshes.values() for mesh in phases.values() if mesh is not None})
        self.log(f"Generated pathlines for {len(indices)} plane(s) in {elapsed:.2f}s; {', '.join(backends)}.")
        reasons = sorted({str(mesh.field_data['IntegrationFallbackReason'][0])
            for phases in meshes.values() for mesh in phases.values()
            if mesh is not None and 'IntegrationFallbackReason' in mesh.field_data})
        for reason in reasons:
            self.log(f'Pathline CPU fallback: {reason}')
        incomplete = [index for index, phases in meshes.items() for mesh in phases.values()
                      if mesh is not None and not bool(np.asarray(mesh.field_data.get("CompletedCycle", [1]))[0])]
        if incomplete:
            self.log(f"Pathlines stopped at Maximum steps before the full cycle for planes {incomplete}; increase Maximum steps or Integration step (mm).")
        self.statusBar().showMessage(f"Pathlines completed in {elapsed:.2f}s", 8000)
        self._close_progress_dialog(self._pathline_progress_dialog)
        self._pathline_progress_dialog = None

    def _on_pathline_failed(self, error_text):
        self._pathline_selected_plane_idx = None
        if str(error_text) == "Cancelled":
            self.log("Pathlines cancelled; no new trajectories were applied.")
            self.statusBar().showMessage("Pathlines cancelled", 8000)
        else:
            text = str(error_text).strip()
            self._close_progress_dialog(self._pathline_progress_dialog)
            message = text.splitlines()[-1] if text else "Pathline generation failed."
            step = StepId.PLANE_STREAMLINES.value
            self.workspace.pipeline.errors[step] = {"step": step, "message": message, "output_status": "failed"}
            self._show_blocking_error(message, title="Pathlines failed", details=text)
            self.statusBar().showMessage("Pathlines failed", 10000)

    def _cleanup_pathline_task(self):
        self._close_progress_dialog(self._pathline_progress_dialog)
        self._pathline_progress_dialog = None
        if self._pathline_thread is not None:
            self._pathline_thread.deleteLater()
        self._pathline_worker = None
        self._pathline_thread = None
        self._pathline_selected_plane_idx = None
        self._schedule_result_check()

    def _set_pathline_color(self, pathline_idx, color):
        pathline_idx = int(pathline_idx)
        color_name = str(color or "").strip()
        if not color_name:
            return
        self.workspace.set_pathline_color_for_plane(pathline_idx, color_name)
        uid = self._find_uid_by_indexed_data_key("pathline", pathline_idx)
        if uid is None:
            return
        obj = self.workspace.scene_objects.get(uid)
        if obj is None:
            return
        obj.color = color_name
        obj.scalars, obj.show_scalar_bar = None, False
        self.scene.readd_object(obj, refresh_scalar_bar=False)
        self._refresh_browser()
        self._refresh_scene()

    def _choose_pathline_color(self, pathline_idx):
        current = self.workspace.pathline_color_for_plane(pathline_idx)
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(current), self, f"Select Pathline {int(pathline_idx)} Color")
        if not color.isValid():
            return
        self._set_pathline_color(pathline_idx, color.name())

    def _set_group_vis(self, group_item, visible):
        self.tree_objects.blockSignals(True)
        refresh_segmentation = self._set_browser_item_visibility(group_item, visible)
        self._sync_browser_parent_states(group_item)
        self.tree_objects.blockSignals(False)
        if refresh_segmentation:
            self._refresh_segmentation_ui()
        self._refresh_browser()
        self._refresh_scene()

    def _on_delete_object(self, *, items=None, context_uid=None):
        if self._pipeline_running_guard("deleting scene objects"):
            return
        before = mutation_snapshot(self.workspace)
        previous_planes = list(self.workspace.planes)
        if items is None:
            items = self.tree_objects.selectedItems()
        if context_uid is not None:
            target = self._find_browser_item_by_uid(context_uid)
            if target is None:
                return
            if target not in items:
                items = [target]
        if not items:
            return
        plane_indices_removed = []
        pathline_indices_removed = []
        clear_streamlines = False
        uids = []
        for item in items:
            uids.extend(self._collect_browser_uids(item))
        uids = list(dict.fromkeys(uids))
        if not uids:
            return
        log_message = f"Deleted {len(uids)} selected object{'s' if len(uids) != 1 else ''}"
        for current_uid in uids:
            obj = self.workspace.scene_objects.get(current_uid)
            if obj and obj.kind == ObjectKind.PLANE:
                pidx = _parse_plane_index(obj.data_key)
                if pidx is not None:
                    plane_indices_removed.append(pidx)
            if obj and obj.data_key == "streamlines_live":
                clear_streamlines = True
            pidx = _parse_pathline_index(obj.data_key) if obj else None
            if pidx is not None:
                pathline_indices_removed.append(pidx)
            self.scene.remove_object(current_uid)
        self.log(log_message)
        if clear_streamlines:
            self.workspace.clear_streamlines()
        if pathline_indices_removed:
            removed = {int(idx) for idx in pathline_indices_removed}
            for idx in removed:
                self.workspace.pathline_cache.pop(int(idx), None)
                self.workspace.pathline_colors.pop(int(idx), None)
            self.workspace.active_pathline_plane_indices = [int(idx) for idx in self.workspace.active_pathline_plane_indices if int(idx) not in removed]
        if plane_indices_removed:
            remove_planes(self.workspace, [previous_planes[i].plane_id for i in set(plane_indices_removed)])
            refresh_plane_consistency(self.workspace)
            self._last_quality_report = None
            self._sync_plane_scene(previous_planes)
            self._plane_undo_stack.push(_PlaneCommand(self, before, mutation_snapshot(self.workspace), "Delete planes"))
            self._persist_plane_outputs(include_pixelwise=False)
        self._selected_plane_index = -1
        self.workspace.selected_path_index = -1
        self.scene.highlight_plane(None)
        self.scene.highlight_path(None)
        self.scene.show_forks_for_path(-1)
        self._refresh_browser()
        self._refresh_selection_info()


    def _refresh_scene(self):
        try:
            self.scene.render_all()
        except Exception as e:
            self.log(f"VIEW ERROR: {type(e).__name__}: {e}")


    def _rendering_kwargs(self):
        rendering_cfg = bundle_to_pingu_kwargs(self._config_bundle)
        runtime_cfg = dict(getattr(self.workspace, "render_settings", {}) or {})
        rendering_cfg.update(copy.deepcopy(runtime_cfg))
        for obj in self.workspace.scene_objects.values():
            prefix = {"wss_surface_live": "wss", "tke_volume": "tke",
                      "pressure_gradient_volume": "pressure_gradient",
                      "relative_pressure_volume": "relative_pressure",
                      "streamlines_live": "streamline"}.get(obj.data_key)
            if prefix:
                rendering_cfg[f"{prefix}_clim"] = obj.clim
                rendering_cfg[f"{prefix}_show_scalar_bar"] = obj.show_scalar_bar
        return {
            "render_background_color": str(rendering_cfg.get("render_background_color") or BACKGROUND_COLOR),
            "fps": int(rendering_cfg.get("fps", 12)),
            "browser_companion": True,
            "plane_rotation_frames": int(rendering_cfg.get("plane_rotation_frames", 180)),
            "camera_view": str(rendering_cfg.get("camera_view", "right")),
            "camera_distance_scale": float(rendering_cfg.get("camera_distance_scale", 1.5)),
            "rotate_dynamic_video": bool(rendering_cfg.get("rotate_dynamic_video", True)),
            "dynamic_rotation_frames": int(rendering_cfg.get("dynamic_rotation_frames", 180)),
            "dynamic_rotation_elevation_deg": rendering_cfg.get("dynamic_rotation_elevation_deg", 10.0),
            "dynamic_time_repeat": int(rendering_cfg.get("dynamic_time_repeat", 3)),
            "add_plane_idx": bool(rendering_cfg.get("add_plane_idx", True)),
            "add_path_idx": bool(rendering_cfg.get("add_path_idx", False)),
            "plane_video_cfg": dict(rendering_cfg.get("plane_video_cfg", {})),
            "plane_render_cfg": copy.deepcopy(rendering_cfg.get("plane_render_cfg", {})),
            "window_size": tuple(rendering_cfg.get("window_size", (1600, 1200))),
            "render_style_cfg": copy.deepcopy(rendering_cfg.get("render_style_cfg", {})),
            "shared_colorbar_show": bool(rendering_cfg.get("shared_colorbar_show", True)),
            "shared_colorbar_bar_cfg": dict(rendering_cfg.get("shared_colorbar_bar_cfg", {})),
            "wss_clim": None if rendering_cfg.get("wss_clim") is None else tuple(rendering_cfg["wss_clim"]),
            "wss_show_scalar_bar": bool(rendering_cfg.get("wss_show_scalar_bar", True)),
            "wss_bar_cfg": dict(rendering_cfg.get("wss_bar_cfg", {})),
            "tke_clim": None if rendering_cfg.get("tke_clim") is None else tuple(rendering_cfg["tke_clim"]),
            "tke_show_scalar_bar": bool(rendering_cfg.get("tke_show_scalar_bar", True)),
            "tke_bar_cfg": dict(rendering_cfg.get("tke_bar_cfg", {})),
            "pressure_gradient_clim": None if rendering_cfg.get("pressure_gradient_clim", None) is None else tuple(rendering_cfg.get("pressure_gradient_clim", (-1.0, 1.0))),
            "pressure_gradient_show_scalar_bar": bool(rendering_cfg.get("pressure_gradient_show_scalar_bar", True)),
            "pressure_gradient_bar_cfg": dict(rendering_cfg.get("pressure_gradient_bar_cfg", {})),
            "relative_pressure_clim": None if rendering_cfg.get("relative_pressure_clim", None) is None else tuple(rendering_cfg.get("relative_pressure_clim", (-1.0, 1.0))),
            "relative_pressure_show_scalar_bar": bool(rendering_cfg.get("relative_pressure_show_scalar_bar", True)),
            "relative_pressure_bar_cfg": dict(rendering_cfg.get("relative_pressure_bar_cfg", {})),
            "streamline_clim": None if rendering_cfg.get("streamline_clim", None) is None else tuple(rendering_cfg.get("streamline_clim")),
            "streamline_show_scalar_bar": bool(rendering_cfg.get("streamline_show_scalar_bar", True)),
            "streamline_bar_cfg": dict(rendering_cfg.get("streamline_bar_cfg", {})),
        }

    def _update_video_export_summary(self, out_dir, requested_flags, video_outputs, video_times, total_time_sec):
        from pingu.batch.processing import merge_video_export
        from pingu.io.case_output import atomic_json_write, video_summary_target
        from pingu.core.preprocessing import case_source

        case = self._active_input_case
        if case is None and (self.workspace.paths.flow_path or self.workspace.paths.segmask_path):
            case = case_source(self.workspace)
        summary_path, summary = video_summary_target(out_dir, case)
        if Path(summary_path).name != "summary.json":
            self.log("Kept the existing case summary. Writing a separate video summary for this export.")
        merge_video_export(summary, requested_flags, video_outputs, video_times, total_time_sec,
                           workspace=self.workspace)
        atomic_json_write(summary_path, summary)
        return summary_path

    def _prompt_video_export_options(self):
        default_dir = self._case_results_path()
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("Export Videos")
        layout = QtWidgets.QVBoxLayout(dialog)
        form = QtWidgets.QFormLayout()

        path_edit = QtWidgets.QLineEdit(str(default_dir))
        browse_btn = QtWidgets.QPushButton("Browse...")
        path_row = QtWidgets.QHBoxLayout()
        path_row.addWidget(path_edit, 1)
        path_row.addWidget(browse_btn)
        path_widget = QtWidgets.QWidget()
        path_widget.setLayout(path_row)
        form.addRow("Output Directory", path_widget)

        check_plane = QtWidgets.QCheckBox("Plane")
        check_wss = QtWidgets.QCheckBox("WSS")
        check_tke = QtWidgets.QCheckBox("TKE")
        check_pg = QtWidgets.QCheckBox("Relative Pressure")
        check_streamlines = QtWidgets.QCheckBox("Streamlines")
        check_plane.setChecked(True)

        video_box = QtWidgets.QGroupBox("Export Items")
        video_layout = QtWidgets.QVBoxLayout(video_box)
        for widget in [check_plane, check_wss, check_tke, check_pg, check_streamlines]:
            video_layout.addWidget(widget)
        form.addRow(video_box)
        layout.addLayout(form)

        hint = QtWidgets.QLabel("WSS, TKE, and relative-pressure videos require derived data. Streamlines require velocity and the selected seed region; Full FOV needs no segmentation.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        layout.addWidget(buttons)

        def _browse_dir():
            chosen = QtWidgets.QFileDialog.getExistingDirectory(dialog, "Choose Video Output Directory",
                                                                path_edit.text().strip() or str(default_dir))
            if chosen:
                path_edit.setText(chosen)

        browse_btn.clicked.connect(_browse_dir)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return None
        out_dir = str(path_edit.text().strip() or default_dir)
        if not any([check_plane.isChecked(), check_wss.isChecked(), check_tke.isChecked(), check_pg.isChecked(), check_streamlines.isChecked()]):
            self.log("Video export cancelled: no video items selected.")
            return None
        if Path(out_dir).resolve() == default_dir.resolve():
            try:
                out_dir = self.pipeline._output_dir(self.workspace)
            except OSError as exc:
                self._record_export_result("metric_videos", exc)
                self._show_blocking_error(f"Unable to write to the results folder: {exc}", title="Export Videos")
                return None
        return _VideoExportOptions(
            out_dir=out_dir,
            export_plane=check_plane.isChecked(),
            export_wss=check_wss.isChecked(),
            export_tke=check_tke.isChecked(),
            export_pg=check_pg.isChecked(),
            export_streamlines=check_streamlines.isChecked(),
        )

    def _on_export_videos(self):
        from datetime import datetime

        if self._pipeline_running_guard("exporting videos") or self._dicom_conversion_guard("exporting videos"):
            return
        if not self.workspace.data_loaded:
            self._show_blocking_error("No data loaded. Use File > Load H5 or File > Load DICOM.")
            return
        options = self._prompt_video_export_options()
        if options is None:
            return
        self._sync_params_to_ws()
        requested = {"plane": bool(options.export_plane), "wss": bool(options.export_wss),
                     "tke": bool(options.export_tke), "pg": bool(options.export_pg),
                     "streamlines": bool(options.export_streamlines)}
        render_config = self._rendering_kwargs()
        workspace = self.workspace.copy_for_task()
        started = time.perf_counter()
        export_time = datetime.now()
        def export(progress, log):
            from ..rendering.jobs import export_videos_in_process
            if workspace.segmask_binary is None and workspace.segmask_raw is not None:
                self.pipeline.preprocess(workspace)
            check_cancelled()
            if requested["wss"] or requested["tke"] or requested["pg"]:
                progress({"stage": "video_prepare", "message": "Computing derived data for video export…"})
                if workspace.segmask_raw is None:
                    raise ValueError("derived videos require segmentation")
                self.pipeline._ensure_derived_metrics(workspace, save_pixelwise=False,
                    refresh_scene_objects=False, compute_wss=requested["wss"],
                    compute_tke=requested["tke"], compute_pressure_gradient=requested["pg"])
            check_cancelled()
            return export_videos_in_process(workspace, options.out_dir, render_config, requested, progress,
                                            export_time=export_time)
        try:
            result = self._run_modal_task("Export Videos", "Preparing video export…", export)
            self.workspace.__dict__.update(vars(workspace))
            for name, output in result["outputs"].items():
                self.log(f"[Video Export] {name}: {output or 'skipped: upstream data unavailable'}"
                         f" | time={result['times'].get(name, 0):.2f}s")
            summary_path = self._update_video_export_summary(options.out_dir, requested,
                result["outputs"], result["times"], time.perf_counter() - started)
            self.log(f"[Video Export] summary updated: {summary_path}")
            from pingu.reports.media import register_report_videos
            register_report_videos(self.workspace, result['outputs'], render_config,
                camera_behavior='rotation' if render_config['rotate_dynamic_video'] else 'fixed')
            for name, error in result.get('errors', {}).items():
                self.log(f'Video playback unavailable ({name}): {error}')
                record = self.workspace.input_state.metadata.get('report_videos', {}).get(name)
                if record is not None:
                    record['browser_error'] = error
            self._record_export_result("metric_videos", result.get("errors"))
        except TaskCancelled:
            self.log("Video export cancelled.")
        except Exception as e:
            self._record_export_result("metric_videos", e)
            self._show_blocking_error(f"VIDEO EXPORT ERROR: {type(e).__name__}: {e}")
            self.log(traceback.format_exc())

    def _on_close_workspace(self):
        if self._labeler_case_change_blocked():
            return
        if self._pipeline_running_guard("clearing the workspace"):
            return
        if self._pathline_thread is not None:
            self.log("Pathlines are running. Wait for them to finish before clearing the workspace.")
            return
        if self._edit_mode is not None:
            self._exit_interactive_edit(False)
        self._clear_plane_drag_widgets()
        self._cleanup_labeler_exchange()
        self.workspace.reset_all()
        self._active_input_case = None
        self._plane_undo_stack.clear()
        self._last_quality_report = None
        apply_config_bundle_to_workspace(self.workspace, self._config_bundle)
        initialize_review(self.workspace)
        self._selected_plane_index = -1
        self.scene.reset_display_reference()
        self.scene.reset_scene()
        self.ortho_viewer.reset_state()
        self._refresh_all()
        self.log("Workspace cleared")

    def _pipeline_running_guard(self, action_text, *, allow_plane_drafts=False):
        if getattr(self, "_scene_export_running", False):
            self.log("Current-view video export is running; cancel or wait before " + action_text + ".")
            return True
        if not allow_plane_drafts and getattr(self.ortho_viewer, "_roi_transaction", None) is not None:
            self.log("Apply or cancel the plane draft before " + action_text + ".")
            return True
        if not allow_plane_drafts and self._plane_edit_session is not None and action_text not in {"editing a plane", "adding a plane"}:
            self.log("Apply or cancel the plane draft before " + action_text + ".")
            return True
        if self._plane_jobs.is_running and action_text not in {"editing a plane", "adding a plane"}:
            self.log("Plane measurements are updating; wait or cancel before " + action_text + ".")
            return True
        if getattr(self, "_dicom_conversion_thread", None) is not None:
            self.log(f"DICOM conversion is running. Wait before {action_text}.")
            return True
        if self._pipeline_thread is None:
            return False
        self.log(f"A pipeline task is running. Wait for it to finish before {action_text}.")
        return True

    def _start_pipeline_task(self, steps, task_label, *, step_options=None):
        if self._pipeline_running_guard("starting another pipeline task"):
            return False
        steps = list(steps)
        if not steps:
            return False
        params = self.workspace.plane_gen_params
        if (StepId.GENERATE_PLANES in steps and str(params.positions_file or "").strip()
                and params.import_mode != "restore" and StepId.COMPUTE_PLANE_METRICS not in steps):
            steps.insert(steps.index(StepId.GENERATE_PLANES) + 1, StepId.COMPUTE_PLANE_METRICS)
        self._stage_qc_timer.stop()
        self.stage_qc_button.hide()
        self._set_completeness_visible(False)
        self._pipeline_task_label = str(task_label).replace("&&", "&")
        self._previous_scene_uids = set(self.workspace.scene_objects)
        self._pipeline_task_steps = execution_order(steps)
        self._pipeline_progress_dialog = self._create_progress_dialog(
            self._pipeline_task_label,
            f"Preparing {self._pipeline_task_label}...",
        )
        self._pipeline_progress_dialog.setRange(0, len(steps))
        self._pipeline_progress_dialog.setValue(0)
        self._pipeline_thread = QtCore.QThread(self)
        self._pipeline_worker = _PipelineTaskWorker(
            self.pipeline, self.workspace, steps, self.scene.segmentation_cache(), step_options)
        self._bind_task_progress(self._pipeline_progress_dialog, self._pipeline_worker)
        self._pipeline_worker.moveToThread(self._pipeline_thread)
        self._pipeline_thread.started.connect(self._pipeline_worker.run)
        self._pipeline_worker.progress.connect(self._on_pipeline_progress)
        self._pipeline_worker.finished.connect(self._on_pipeline_finished)
        self._pipeline_worker.failed.connect(self._on_pipeline_failed)
        self._pipeline_worker.finished.connect(self._pipeline_thread.quit)
        self._pipeline_worker.failed.connect(self._pipeline_thread.quit)
        self._pipeline_thread.finished.connect(self._pipeline_worker.deleteLater)
        self._pipeline_thread.finished.connect(self._cleanup_pipeline_task)
        self.statusBar().showMessage(f"Running {self._pipeline_task_label}...")
        self._pipeline_thread.start()
        return True

    def _on_pipeline_progress(self, payload):
        data = dict(payload or {})
        dialog = self._pipeline_progress_dialog
        if dialog is not None and dialog.isVisible():
            dialog.update_progress(data)
        step = data.get("step")
        if data.get("stage") == "start" and step is not None:
            self.log(f"[{self._pipeline_task_label}] Running {step.label}...")
        elif data.get("stage") == "done" and step is not None:
            self.log(
                f"[{step.label}] {float(data.get('elapsed_sec', 0.0)):.2f}s - "
                f"{data.get('result_message', '')}"
            )

    def _finish_pipeline_scene_refresh(self, steps, *, segmentation_cache=None):
        if self._pipeline_progress_dialog is not None and self._pipeline_progress_dialog.isVisible():
            self._pipeline_progress_dialog.setLabelText("Refreshing views...")
        steps = set(steps or [])
        previous = getattr(self, "_previous_scene_uids", None)
        if previous is not None:
            style_generated_objects(self.workspace, previous, generated_planes=StepId.GENERATE_PLANES in steps)
            self._previous_scene_uids = None
        prefix_map = {
            StepId.SEGMENT_AND_BGC: ("segmask_raw_surface", "segmask_pre_surface", "segmask_group_",
                                     "phase_wrap_mask", "phase_wrap_count"),
            StepId.BACKGROUND_CORRECTION: ("phase_wrap_mask", "phase_wrap_count"),
            StepId.REMOVE_NOISE: ("noise_region", "pcmra_volume"),
            StepId.GENERATE_PCMRA: ("pcmra_volume",),
            StepId.UNWRAP_PHASE: ("phase_wrap_mask", "phase_wrap_count"),
            StepId.GENERATE_SKELETON: ("segmask_group_", "skeleton_"),
            StepId.GENERATE_GRAPH: ("segmask_group_", "skeleton_", "graph_", "forks_", "path_"),
            StepId.GENERATE_PLANES: ("smooth_path_", "plane_", "pathline_", "pwv_planes"),
            StepId.GENERATE_STREAMLINES: ("streamlines_live",),
            StepId.COMPUTE_PWV: ("pwv_planes",),
            StepId.COMPUTE_DERIVED_METRICS: (
                "wss_surface_live",
                "tke_volume",
                "pressure_gradient_volume",
                "relative_pressure_volume",
                "vorticity_magnitude_volume",
                "q_criterion_volume",
                "swirling_strength_volume",
                "dissipation_volume",
            ),
        }
        rebuild_prefixes = []
        for step in steps:
            rebuild_prefixes.extend(prefix_map.get(step, ()))
        if any(
            obj.actor is None and obj.data_key.startswith("segmask_group_")
            for obj in self.workspace.scene_objects.values()
        ):
            rebuild_prefixes.append("segmask_group_")
        rebuild_prefixes = tuple(dict.fromkeys(rebuild_prefixes))
        if steps & {StepId.GENERATE_SKELETON, StepId.GENERATE_GRAPH, StepId.GENERATE_PLANES}:
            self._clear_plane_drag_widgets()
            self._selected_plane_index = -1
            self._pathline_selected_plane_idx = None
            self.ortho_viewer.set_selected_plane(None)
        for prefix in rebuild_prefixes:
            self.scene.invalidate_cache(prefix, keep_prepared=True)
        if segmentation_cache is not None:
            self.scene.adopt_segmentation_cache(segmentation_cache)
        self._sync_segmentation_scene_object()
        self.scene.sync_from_workspace(rebuild_prefixes=rebuild_prefixes)
        self._refresh_browser()
        self._refresh_timeline()
        if steps & {
            StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC,
            StepId.BACKGROUND_CORRECTION, StepId.SEGMENT_AND_BGC,
            StepId.GENERATE_PLANES,
            StepId.REMOVE_NOISE,
            StepId.COMPUTE_PLANE_METRICS,
            StepId.COMPUTE_PWV,
            StepId.COMPUTE_DERIVED_METRICS,
        }:
            self._refresh_plane_curve_metric_options()
            self._refresh_analysis_panel()
        self._refresh_selection_info()
        self._refresh_segmentation_ui()
        self._refresh_workflow_status()
        if StepId.REMOVE_NOISE in steps and self.workspace.pcmra_render_mask is not None:
            self.ortho_viewer.btn_noise_overlay.setChecked(StepId.GENERATE_PLANES not in steps)
        self._refresh_render_range_control()
        self.ortho_viewer.refresh()
        if StepId.GENERATE_PCMRA in steps and self.workspace.pcmra_array is not None:
            self.ortho_viewer.combo_content.setCurrentIndex(self.ortho_viewer.combo_content.findData(4))
            if StepId.GENERATE_PLANES not in steps:
                self._on_content_render_requested(4)
        if StepId.GENERATE_PLANES in steps and self.workspace.planes:
            for obj in self.workspace.scene_objects.values():
                if obj.data_key == "pcmra_volume" and obj.visible:
                    obj.visible = False
                    self.scene.apply_object_properties(obj, render=False)
            self._refresh_browser()
            self.scene.reset_camera()

    def _on_pipeline_finished(self, payload):
        if self._pipeline_progress_dialog is not None and self._pipeline_progress_dialog.cancel_token.cancelled:
            self._on_pipeline_failed("Cancelled")
            return
        self._last_quality_report = None
        task_label = self._pipeline_task_label
        data = dict(payload or {})
        try:
            completed_steps = [item[0] for item in data.get("results", []) if item]
            self._finish_pipeline_scene_refresh(completed_steps,
                segmentation_cache=data.get("segmentation_cache"))
            if task_label == "Analyze case" and self.workspace.planes:
                self._select_workflow_page("hemodynamics")
                first = self._find_uid_by_indexed_data_key("plane", 0)
                self._select_browser_item_by_uid(first)
                self._on_browser_select()
            elapsed = float(data.get("elapsed_sec", 0.0))
            self.log(f"[{task_label}] Completed in {elapsed:.2f}s")
            report = data.get("analysis_report") or {}
            if report.get("status") == "complete":
                self.log(f"Analysis HTML saved: {report['file']} ({float(report.get('elapsed_sec', 0.0)):.2f}s)")
            elif report.get("status") == "failed":
                self.log(f"REPORT EXPORT ERROR: {report.get('error', 'Unknown error')}; completed measurements were retained.")
            hint = ""
            if task_label == "Analyze case" or StepId.GENERATE_PLANES in completed_steps:
                if not self.workspace.planes:
                    hint = "No planes placed. Open Review & Export → Result completeness."
                elif StepId.COMPUTE_PLANE_METRICS in completed_steps:
                    hint = "Check the selected plane in Browser, then open Review & Export → View QC Report."
                else:
                    hint = "Check the planes, then run Planes & Measurements → Basic metrics."
            elif StepId.COMPUTE_PLANE_METRICS in completed_steps:
                hint = "Select a plane in Browser, then open Review & Export → View QC Report."
            elif StepId.SEGMENT_AND_BGC in completed_steps:
                hint = ("Check the mask, then open Centerline & Planes."
                        if self.workspace.availability.has_segmentation else
                        "Use File → Import Segmentation before automatic plane placement.")
            message = f"{task_label} completed in {elapsed:.2f}s"
            self.statusBar().showMessage(f"{message} · {hint}" if hint else message, 12000)
        except Exception:
            self.log(f"VIEW REFRESH ERROR: {traceback.format_exc()}")

    def _show_blocking_error(self, message, *, title="Cannot continue", details=""):
        self.log(str(message))
        if details and str(details) != str(message):
            self.log(str(details))
        dialog = getattr(self, '_blocking_error_dialog', None)
        if dialog is not None and dialog.isVisible():
            dialog.setText(str(message))
            if details:
                dialog.setDetailedText(str(details))
            dialog.raise_()
            return
        progress = getattr(self, '_pipeline_progress_dialog', None)
        if progress is not None:
            progress.hide()
        dialog = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Critical, title, str(message),
                                      QtWidgets.QMessageBox.Ok, self)
        dialog.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        if details:
            dialog.setDetailedText(str(details))
        self._blocking_error_dialog = dialog
        dialog.finished.connect(lambda _result: setattr(self, '_blocking_error_dialog', None))
        dialog.open()

    def _on_pipeline_failed(self, error_text):
        if str(error_text) == "Cancelled":
            steps = list(getattr(self._pipeline_worker, "completed_steps", []))
            if steps:
                self._finish_pipeline_scene_refresh(steps)
            self.log(f"{self._pipeline_task_label} cancelled; completed steps were retained.")
            self.statusBar().showMessage("Task cancelled", 8000)
            return
        correction_steps = {StepId.SEGMENT_AND_BGC, StepId.BACKGROUND_CORRECTION, StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC, StepId.REMOVE_NOISE, StepId.GENERATE_PCMRA}
        partial_steps = correction_steps.intersection(getattr(self, "_pipeline_task_steps", []))
        if partial_steps:
            self._finish_pipeline_scene_refresh(partial_steps)
        details = str(error_text).strip()
        lines = [line.strip() for line in details.splitlines() if line.strip()]
        summary = lines[-1] if lines else "Analysis failed."
        steps = getattr(self, "_pipeline_task_steps", ())
        completed = len(getattr(self._pipeline_worker, "completed_steps", ()))
        if completed < len(steps):
            step = steps[completed].value
            self.workspace.pipeline.errors[step] = {"step": step, "message": summary, "output_status": "failed"}
            self._last_quality_report = None
            self._stage_qc_timer.start(200)
        self._show_blocking_error(summary, title=f"{self._pipeline_task_label} failed", details=details)
        self.statusBar().showMessage(f"{self._pipeline_task_label} failed", 10000)

    def _cleanup_pipeline_task(self):
        self._close_progress_dialog(self._pipeline_progress_dialog)
        self._pipeline_progress_dialog = None
        if self._pipeline_thread is not None:
            self._pipeline_thread.deleteLater()
        self._pipeline_worker = None
        self._pipeline_thread = None
        self._previous_scene_uids = None
        self._pipeline_task_label = ""
        self._schedule_result_check()

    def _run_single_step(self, step, *, step_options=None):
        if self._dicom_conversion_guard("running pipeline steps"):
            return
        if self._pathline_running_guard("running pipeline steps"):
            return
        if self._pipeline_running_guard("running another pipeline step",
                                        allow_plane_drafts=step == StepId.COMPUTE_PLANE_METRICS):
            return
        if not self.workspace.data_loaded:
            self._show_blocking_error("No data loaded. Use File > Load H5 or File > Load DICOM.")
            return
        if self._edit_mode is not None:
            if step == StepId.EDIT_SKELETON and self._edit_mode == "skeleton":
                self._exit_interactive_edit(True)
                return
            if step == StepId.EDIT_GRAPH and self._edit_mode == "graph":
                self._exit_interactive_edit(True)
                return
            self.log("Finish the current edit with Done or Cancel first.")
            return
        try:
            self._sync_params_to_ws()
            if self.workspace.needs_dual_venc_reconstruction() and (
                    step in {StepId.REMOVE_NOISE, StepId.GENERATE_PCMRA}
                    or step not in _WORKFLOW_STEPS["correction"] | {StepId.BACKGROUND_CORRECTION}):
                self._show_blocking_error("Run Dual-VENC Reconstruction before Noise Removal or analysis. Open Preprocessing → Dual-VENC Reconstruction, run it, then retry.")
                return
            if step == StepId.UNWRAP_PHASE:
                self._prepare_unwrap_action()
            if step == StepId.COMPUTE_PWV:
                self._show_measurements("pwv")
            if step == StepId.COMPUTE_PLANE_METRICS and not self._commit_plane_edits_for_metrics():
                return
            self._clear_plane_drag_widgets()
            if step == StepId.EDIT_SKELETON:
                self._start_skeleton_interactive_edit()
                return
            if step == StepId.EDIT_GRAPH:
                self._start_graph_interactive_edit()
                return
            if step == StepId.GENERATE_STREAMLINES:
                if self.scene.trigger_streamlines() is False:
                    return
                self.workspace.pipeline.mark_done(StepId.GENERATE_STREAMLINES)
                self._sync_params_to_ui()
                self._refresh_browser()
                self._refresh_workflow_status()
                return
            if step == StepId.PLANE_STREAMLINES:
                self._on_plane_streamlines_step()
                return
            label = "Regenerate BGC" if step == StepId.BACKGROUND_CORRECTION else step.label
            kwargs = {"step_options": {step: step_options}} if step_options else {}
            self._start_pipeline_task([step], label, **kwargs)
        except Exception as e:
            self._show_blocking_error(f"{type(e).__name__}: {e}", details=traceback.format_exc())

    def _revert_phase_unwrap(self):
        if self._pipeline_running_guard("restoring loaded flow"):
            return
        if self.workspace.flow_input is None or "flow_unwrapped" not in (self.workspace.phase_unwrap_result or {}):
            self.log("No active phase-unwrapping result is available to revert.")
            return
        result = self.pipeline.revert_phase_unwrap(self.workspace)
        self.log(result.message)
        self._finish_pipeline_scene_refresh([StepId.UNWRAP_PHASE])

    def _stage_choices(self, stage):
        if getattr(self, "_stage_choice_workspace", None) is not self.workspace:
            self._stage_choice_workspace = self.workspace
            self._stage_step_choices = {}
        return self._stage_step_choices.setdefault(stage, {})

    def _populate_stage_plan_menu(self):
        menu = self.stage_plan_menu
        menu.clear()
        stage = self._workflow_stage_key()
        for step, status, reason in _workflow_stage_plan(stage, self.workspace):
            name = self.step_actions[step].text().replace("&&", "&")
            label = f"{status} · {name}"
            if reason:
                label += f" ({reason})"
            row = menu.addAction(label.replace("&", "&&"))
            row.setCheckable(True)
            choices = self._stage_choices(stage)
            row.setEnabled(status != "Skip" and not (step == StepId.SEGMENT_AND_BGC and status == "Reuse"))
            row.setChecked(status != "Skip" and choices.get((step, status), status == "Run"))
            row.toggled.connect(lambda checked, key=(step, status): choices.update({key: checked}))
            row.toggled.connect(self._refresh_stage_actions)
        menu.addSeparator()
        if stage == "correction" and self._analysis_available():
            automatic = menu.addAction("Analyze case through basic measurements")
            automatic.triggered.connect(self._analyze_new_case)
        rerun = menu.addAction("Rerun Stage")
        rerun.setEnabled(any(status == "Run" for _, status, _ in
                             _workflow_stage_plan(stage, self.workspace, rerun=True)))
        rerun.triggered.connect(partial(self._run_all_pipeline, rerun=True))
        menu.addAction("Settings…", lambda: self._open_action_settings("run_all", self._run_all_pipeline))

    def _open_step_parameters(self, action):
        for step, candidate in self.step_actions.items():
            if candidate is action:
                if step in (StepId.EDIT_GRAPH, StepId.EDIT_SKELETON):
                    self._edit_geometry_shortcuts("graph" if step == StepId.EDIT_GRAPH else "skeleton")
                elif step == StepId.COMPUTE_PWV:
                    self._configure_pwv()
                elif action_sections(step, self.workspace):
                    self._open_action_settings(step, partial(self._run_single_step, step))
                else:
                    self.statusBar().showMessage("This interactive action has no parameters.", 4000)
                return
        if action.text() == "Regenerate BGC…":
            self._open_action_settings("regenerate_bgc", self._regenerate_background_correction)
        elif action.text() == "Input Calibration…":
            self._open_action_settings("input", self._reload_input_case)
        elif action.text() == "Post-process Segmentation…":
            self._preview_transient_islands()
        elif action.text() == "Edit Segmentation…":
            self._open_action_settings("labeler", self._edit_segmentation_from_workflow)
        else:
            self.statusBar().showMessage("This action has no separate parameters.", 4000)

    def _populate_stage_actions_menu(self):
        menu = self.stage_actions_menu
        menu.clear()
        stage = self._workflow_stage_key()
        shown = {key for key, button in self.stage_shortcut_buttons.items() if not button.isHidden()}
        settings = []
        for step in _WORKFLOW_STEP_ORDER:
            if step not in _WORKFLOW_STEPS[stage] or step in shown:
                continue
            if step == StepId.RECONSTRUCT_DUAL_VENC and not self.workspace.uses_dual_venc_reconstruction():
                continue
            action = self.step_actions[step]
            menu.addAction(action)
            if step in (StepId.EDIT_GRAPH, StepId.EDIT_SKELETON) or step != StepId.COMPUTE_PWV and action_sections(step, self.workspace):
                settings.append(action)
        if stage == "correction":
            if menu.actions():
                menu.addSeparator()
            menu.addAction(self.prepare_engine_action)
            self.extra_stage_actions["Post-process Segmentation…"].setEnabled(self.workspace.has_segmentation())
            self.extra_stage_actions["Regenerate BGC…"].setEnabled(
                not self.workspace.input_state.metadata.get("phase_is_corrected"))
            for key, action in self.extra_stage_actions.items():
                if key != "Input Calibration…" and key not in shown:
                    menu.addAction(action)
            if "Edit Segmentation…" not in shown:
                settings.append(self.extra_stage_actions["Edit Segmentation…"])
        if settings:
            submenu = menu.addMenu("Step parameters")
            for action in settings:
                item = submenu.addAction(action.icon(), action.text(), partial(self._open_step_parameters, action))
                item.setEnabled(action.isEnabled())

    def _can_analyze_new_case(self):
        ws = self.workspace
        return bool(ws.data_loaded and not ws.planes and not ws.centerline_paths
                    and not len(ws.graph.points) and not ws.pipeline.is_done(StepId.GENERATE_SKELETON)
                    and (ws.skeleton_points is None or len(ws.skeleton_points) == 0))

    def _analysis_available(self):
        return self._can_analyze_new_case() and (
            self.workspace.availability.has_segmentation or supports_joint_model(self.workspace))

    def _analyze_new_case(self):
        ws = self.workspace
        if not ws.data_loaded or self._file_action_blocked("analyzing this case"):
            return
        if not self._can_analyze_new_case():
            self.statusBar().showMessage("Geometry already exists. Continue with the individual stages.", 6000)
            return
        self._sync_params_to_ws()
        if not ws.availability.has_segmentation and not supports_joint_model(ws):
            self._show_blocking_error("Use File > Import Segmentation before analyzing this input.")
            return
        plan = _workflow_stage_plan("correction", ws)
        choices = self._stage_choices("correction")
        if any((step, state) in choices and choices[step, state] != (state == "Run")
               for step, state, _ in plan):
            answer = QtWidgets.QMessageBox.question(
                self, "Analyze case",
                "Analyze case uses the default preprocessing plan. To run your selected steps, "
                "choose No, then click Prepare Case.\n\nContinue with the default plan?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                return
        steps = [step for step, state, _ in plan if state == "Run"]
        steps.extend([StepId.GENERATE_SKELETON, StepId.GENERATE_GRAPH,
                      StepId.GENERATE_PLANES, StepId.COMPUTE_PLANE_METRICS])
        self._start_pipeline_task(steps, "Analyze case")

    def _run_all_pipeline(self, _checked=False, *, rerun=False):
        if self._dicom_conversion_guard("running the stage"):
            return
        if self._pathline_running_guard("running the stage"):
            return
        if self._pipeline_running_guard("running the stage",
                                        allow_plane_drafts=self._workflow_stage_key() == "hemodynamics"):
            return
        if not self.workspace.data_loaded:
            self._show_blocking_error("No data loaded. Use File > Load H5 or File > Load DICOM.")
            return
        if self._edit_mode is not None:
            self.log("Finish current interactive edit first.")
            return
        self._sync_params_to_ws()
        stage_key = self._workflow_stage_key()
        if stage_key != "correction" and self.workspace.needs_dual_venc_reconstruction():
            self._show_blocking_error("Run Dual-VENC Reconstruction before analysis. Open Preprocessing → Dual-VENC Reconstruction, run it, then retry.")
            return
        plan = _workflow_stage_plan(stage_key, self.workspace, rerun=rerun)
        choices = self._stage_choices(stage_key)
        steps = [step for step, status, _ in plan if status != "Skip" and
                 (status == "Run" if rerun else choices.get((step, status), status == "Run"))]
        if not steps:
            skipped = next((reason for _, status, reason in plan if status == "Skip"), "")
            self.statusBar().showMessage("No steps selected." if choices else skipped or "Stage results are current.", 8000)
            return
        if stage_key == "hemodynamics" and not self._commit_plane_edits_for_metrics():
            return
        self._clear_plane_drag_widgets()
        self._start_pipeline_task(steps, _WORKFLOW_ACTIONS[stage_key].replace("&&", "&"))

    def _on_plane_streamlines_step(self):
        ws = self.workspace
        if len(ws.planes) == 0:
            self.log("No planes available for Pathlines.")
            return
        self._trigger_pathlines(plane_indices=list(range(len(ws.planes))))

    def _get_spacing_xyz_from_resolution(self):
        r = np.asarray(self.workspace.resolution, dtype=float).reshape(-1)
        if r.size >= 3:
            return np.array([float(r[0]), float(r[1]), float(r[2])], dtype=float)
        return np.array([1.0, 1.0, 1.0], dtype=float)

    def _display_edit_points(self, points):
        values = np.asarray(points, dtype=float).reshape(-1, 3)
        if self.scene is None:
            return values.copy()
        origin = np.asarray(self.workspace.origin, dtype=float).reshape(1, 3)
        return self.scene.world_to_display_points(values + origin)

    def _display_to_edit_point(self, point):
        value = np.asarray(point, dtype=float).reshape(3)
        if self.scene is None:
            return value.copy()
        origin = np.asarray(self.workspace.origin, dtype=float).reshape(3)
        return self.scene.display_to_world_point(value) - origin

    def _snapshot_edit_visibility(self):
        self._edit_segmentation_visible_snapshot = bool(
            getattr(getattr(self.workspace, "segmentation", None), "visible", True)
        )
        self._edit_visibility_snapshot = {
            str(uid): (
                str(getattr(obj, "data_key", "") or ""),
                str(getattr(obj, "group_name", "") or ""),
                bool(getattr(obj, "visible", True)),
            )
            for uid, obj in self.workspace.scene_objects.items()
        }

    def _restore_edit_visibility(self):
        snapshot = dict(self._edit_visibility_snapshot or {})
        by_key = {
            (data_key, group_name): visible
            for data_key, group_name, visible in snapshot.values()
        }
        for uid, obj in self.workspace.scene_objects.items():
            entry = snapshot.get(str(uid))
            if entry is None:
                entry_visible = by_key.get(
                    (str(getattr(obj, "data_key", "") or ""), str(getattr(obj, "group_name", "") or "")),
                    None,
                )
            else:
                entry_visible = entry[2]
            if entry_visible is not None:
                obj.visible = bool(entry_visible)
                self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        if hasattr(self.workspace, "segmentation") and self._edit_segmentation_visible_snapshot is not None:
            self.workspace.segmentation.visible = bool(self._edit_segmentation_visible_snapshot)
        self._edit_visibility_snapshot = None
        self._edit_segmentation_visible_snapshot = None
        self._refresh_browser()

    def _edit_group_candidates(self, mode):
        field = "skeleton_points" if mode == "skeleton" else "graph"
        candidates = []
        for group_name in self.workspace.group_order:
            group_state = self.workspace.multilabel_groups.get(group_name, {})
            value = group_state.get(field)
            point_count = len(value) if mode == "skeleton" and value is not None else len(getattr(value, "points", []))
            if point_count:
                candidates.append(str(group_name))
        return candidates

    def _choose_edit_group(self, mode):
        candidates = self._edit_group_candidates(mode)
        if not candidates:
            return None
        selected_uid = self._selected_uid()
        selected_object = self.workspace.scene_objects.get(selected_uid) if selected_uid else None
        selected_group = str(getattr(selected_object, "group_name", "") or "")
        if selected_group in candidates:
            return selected_group
        selected_plane_group = self._group_name_for_plane(self._selected_plane_index)
        if selected_plane_group in candidates:
            return selected_plane_group
        if len(candidates) == 1:
            return candidates[0]
        group_name, accepted = QtWidgets.QInputDialog.getItem(
            self,
            f"Edit {mode.title()}",
            "Vessel group:",
            candidates,
            0,
            False,
        )
        return str(group_name) if accepted else ""

    def _start_skeleton_interactive_edit(self):
        group_name = self._choose_edit_group("skeleton")
        if group_name == "":
            return
        if group_name is not None:
            points = self.workspace.multilabel_groups[group_name].get("skeleton_points")
            self._enter_interactive_edit("skeleton", points, edges=None, group_name=group_name)
            return
        if not self.workspace.group_order and self.workspace.skeleton_points is not None and len(self.workspace.skeleton_points):
            self._enter_interactive_edit("skeleton", self.workspace.skeleton_points, edges=None)
            return
        self.log("Edit Skeleton: no skeleton points are available for a vessel group.")

    def _start_graph_interactive_edit(self):
        group_name = self._choose_edit_group("graph")
        if group_name == "":
            return
        if group_name is not None:
            graph = self.workspace.multilabel_groups[group_name].get("graph")
            self._enter_interactive_edit("graph", graph.points, graph.edges, group_name=group_name)
            return
        if not self.workspace.group_order and self.workspace.graph is not None and len(self.workspace.graph.points):
            self._enter_interactive_edit("graph", self.workspace.graph.points, self.workspace.graph.edges)
            return
        self.log("Edit Graph: no graph nodes are available for a vessel group.")


    def closeEvent(self, event):
        if getattr(self, "_scene_export_running", False):
            progress = getattr(self, '_view_export_progress', None)
            if progress is not None:
                progress.cancel()
            event.ignore()
            return
        self.ortho_viewer._cancel_plane_roi()
        pressure_jobs = getattr(self, '_pressure_jobs', None)
        if pressure_jobs is not None and not pressure_jobs.close():
            self.log("Stopping pressure comparison; close again after it stops.")
            event.ignore()
            return
        if not self._plane_jobs.close():
            self.log("Stopping plane calculation; close again after it stops.")
            event.ignore()
            return
        if self._plane_edit_session is not None:
            self._cancel_plane_edit()
        self._timeline_scrub_timer.stop()
        self._frame_navigation_filter.held.clear()
        if self._dicom_conversion_thread is not None:
            self.log("Wait for DICOM conversion to finish before closing the GUI.")
            event.ignore()
            return
        if self._labeler_export_running:
            self.log("Wait for the Labeler export to finish before closing PINGU.")
            event.ignore()
            return
        if (
            self._labeler_process is not None
            and self._labeler_process.state() != QtCore.QProcess.ProcessState.NotRunning
        ):
            self.log("Close SpatioTemporal Labeler before closing PINGU so its result can be imported.")
            event.ignore()
            return
        if self._pipeline_thread is not None:
            self.log("A pipeline task is running. Wait for it to finish before closing the GUI.")
            event.ignore()
            return
        if self._pathline_thread is not None:
            self.log("Pathlines are running. Wait for them to finish before closing the GUI.")
            event.ignore()
            return
        try:
            if self._edit_mode is not None:
                self._exit_interactive_edit(False)
            self._clear_plane_drag_widgets()
        except Exception:
            pass
        self._cleanup_labeler_exchange()
        self._stage_qc_timer.stop()
        if self._stage_qc_executor is not None:
            self._stage_qc_executor.shutdown(wait=False, cancel_futures=True)
        self.scene._clear_content_widgets()
        self.scene._close_interaction_rendering()
        self.scene.cancel_pending_render()
        for dialog in list(getattr(self, '_html_document_dialogs', {}).values()):
            dialog.close()
        for pane in list(getattr(self, '_html_document_panes', {}).values()):
            pane.shutdown()
        self.plotter.close()
        event.accept()


def main(config_dir=None):
    from .html_view import configure_html_runtime
    configure_html_runtime()
    configure_high_dpi()
    app = QtWidgets.QApplication(sys.argv)
    apply_application_theme(app)
    signal.signal(signal.SIGINT, lambda *_args: app.quit())
    signal_timer = QtCore.QTimer()
    signal_timer.timeout.connect(lambda: None)
    signal_timer.start(100)
    w = MainWindow(config_dir=config_dir)
    available = w.screen().availableGeometry().size()
    if w.width() > available.width() or w.height() > available.height():
        w.showMaximized()
    else:
        w.show()
    w.raise_()
    w.activateWindow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
