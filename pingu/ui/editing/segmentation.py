from pathlib import Path
import importlib.util
import json
import os
import sys

from PySide6 import QtCore, QtGui, QtWidgets
import numpy as np

from pingu.algorithms import (
    load_segmentation_file,
    save_segmentation_file,
    segmentation_timestamp,
)
from pingu.algorithms.segmentation.devices import detected_cuda_devices, parse_device_spec
from pingu.core.models import ObjectKind, StepId
from pingu.io.grid import workspace_grid
from pingu.runtime.tasks import TaskCancelled
from pingu.ui.display.label_colors import default_label_color, label_color
from pingu.ui.editing.labeler import export_labeler_exchange, labeler_features
from pingu.ui.theme import SemanticButtonBox, semantic_button, semantic_question
from pingu.ui.viewer import SceneController


class SegmentationDeviceSelector(QtWidgets.QComboBox):
    selectionChanged = QtCore.Signal()

    def __init__(self, parent=None, *, devices=None):
        super().__init__(parent)
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)
        self._selected = 'auto'
        self._keep_open = False
        self.addItem('Auto', 'auto')
        self.addItem('CPU', 'cpu')
        for card in detected_cuda_devices() if devices is None else devices:
            self.addItem(f"GPU {card['index']} · {card['name']} · {card['total_bytes'] / 1024 ** 3:g} GiB",
                         card['device'])
        self.view().pressed.connect(self._toggle)
        self.view().installEventFilter(self)
        self.currentIndexChanged.connect(lambda *_: self._sync_text())
        self.setValue('auto')

    def value(self):
        return self._selected

    def eventFilter(self, watched, event):
        if (watched is self.view() and event.type() == QtCore.QEvent.KeyPress
                and event.key() in {QtCore.Qt.Key_Space, QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter}):
            self._toggle(self.view().currentIndex())
            return True
        return super().eventFilter(watched, event)

    def setValue(self, value):
        specification = parse_device_spec(value)
        if specification.startswith('cuda:'):
            for index in specification[5:].split(','):
                device = 'cuda:' + index
                if self.findData(device) < 0:
                    self.addItem(f'GPU {index}', device)
        self._selected = specification
        self._sync_checks()

    def _toggle(self, index):
        selected = self.itemData(index.row())
        self._keep_open = selected.startswith('cuda:')
        if selected in {'auto', 'cpu'}:
            self._selected = selected
        else:
            chosen = set(self._selected[5:].split(',')) if self._selected.startswith('cuda:') else set()
            number = selected[5:]
            chosen.symmetric_difference_update({number})
            self._selected = ('cuda:' + ','.join(sorted(chosen, key=int))) if chosen else 'auto'
        self._sync_checks()
        self.selectionChanged.emit()

    def _sync_checks(self):
        selected = ({'cuda:' + x for x in self._selected[5:].split(',')}
                    if self._selected.startswith('cuda:') else {self._selected})
        for index in range(self.count()):
            item = self.model().item(index)
            item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
            item.setData(QtCore.Qt.Checked if self.itemData(index) in selected else QtCore.Qt.Unchecked,
                         QtCore.Qt.CheckStateRole)
        self._sync_text()

    def _sync_text(self):
        if self._selected in {'auto', 'cpu'}:
            text = 'Auto' if self._selected == 'auto' else 'CPU'
        else:
            text = 'GPU ' + ', '.join(self._selected[5:].split(','))
        self.lineEdit().setText(text)

    def hidePopup(self):
        if self._keep_open:
            self._keep_open = False
            return
        super().hidePopup()
        self._sync_text()


SOURCE_LABELS = {
    "original": "Original",
    "imported": "Imported",
    "threshold": "Saved threshold mask",
    "auto": "Auto",
}


class SegmentationDock(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        source_group = QtWidgets.QGroupBox("Source")
        source_form = QtWidgets.QFormLayout(source_group)
        self.combo_source = QtWidgets.QComboBox()
        self.check_visible = QtWidgets.QCheckBox()
        self.check_visible.setChecked(True)
        self.slider_opacity = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider_opacity.setRange(0, 100)
        self.slider_opacity.setValue(15)
        self.provenance_toggle = QtWidgets.QToolButton()
        self.provenance_toggle.setText("Provenance")
        self.provenance_toggle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.provenance_toggle.setCheckable(True)
        self.provenance_toggle.setArrowType(QtCore.Qt.RightArrow)
        self.provenance_toggle.toggled.connect(self._toggle_provenance)
        self.provenance_toggle.hide()
        self.text_provenance = QtWidgets.QPlainTextEdit()
        self.text_provenance.setReadOnly(True)
        self.text_provenance.setMaximumHeight(100)
        self.text_provenance.hide()
        source_actions = QtWidgets.QWidget()
        source_actions_layout = QtWidgets.QHBoxLayout(source_actions)
        source_actions_layout.setContentsMargins(0, 0, 0, 0)
        source_actions_layout.setSpacing(4)
        self.btn_import = QtWidgets.QPushButton("Import...")
        self.btn_save = semantic_button(QtWidgets.QPushButton("Save..."), "apply")
        self.btn_import.setIcon(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_DialogOpenButton)
        )
        self.btn_save.setIcon(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_DialogSaveButton)
        )
        source_actions_layout.addWidget(self.btn_import)
        source_actions_layout.addWidget(self.btn_save)
        source_form.addRow("Active Source", self.combo_source)
        source_form.addRow("Visible", self.check_visible)
        source_form.addRow("Opacity", self.slider_opacity)
        source_form.addRow(source_actions)
        source_form.addRow(self.provenance_toggle)
        source_form.addRow(self.text_provenance)
        layout.addWidget(source_group)

        labels_group = QtWidgets.QGroupBox("Labels")
        labels_layout = QtWidgets.QVBoxLayout(labels_group)
        self.table_labels = QtWidgets.QTableWidget(0, 4)
        self.table_labels.setHorizontalHeaderLabels(["Label", "Name", "Voxels", "Color"])
        header = self.table_labels.horizontalHeader()
        for column in (0, 2, 3):
            header.setSectionResizeMode(column, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        self.table_labels.verticalHeader().setVisible(False)
        self.table_labels.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table_labels.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.table_labels.setEditTriggers(
            QtWidgets.QAbstractItemView.DoubleClicked
            | QtWidgets.QAbstractItemView.EditKeyPressed
            | QtWidgets.QAbstractItemView.SelectedClicked
        )
        labels_layout.addWidget(self.table_labels)
        self.btn_add_label = QtWidgets.QPushButton("Add label…")
        labels_layout.addWidget(self.btn_add_label, alignment=QtCore.Qt.AlignRight)
        layout.addWidget(labels_group, 1)

        actions_group = QtWidgets.QGroupBox("Edit")
        actions_layout = QtWidgets.QVBoxLayout(actions_group)
        self.btn_external_editor = QtWidgets.QPushButton("Open in SpatioTemporal Labeler")
        self.btn_external_editor.setIcon(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_FileDialogDetailedView)
        )
        self.btn_external_editor.setProperty("role", "primary")
        self.btn_external_editor.setToolTip(
            "Open PC-MRA and the active segmentation. Right-click to choose additional cached images."
        )
        actions_layout.addWidget(self.btn_external_editor)
        layout.addWidget(actions_group)

        cleanup_group = QtWidgets.QGroupBox("4D Connected Components")
        cleanup_form = QtWidgets.QFormLayout(cleanup_group)
        self.check_cleanup_4d = QtWidgets.QCheckBox("Enable cleanup")
        self.combo_cleanup_4d_mode = QtWidgets.QComboBox()
        self.combo_cleanup_4d_mode.addItem("Remove below volume", "absolute")
        self.combo_cleanup_4d_mode.addItem("Keep largest per label", "largest")
        self.spin_cleanup_4d_volume = QtWidgets.QDoubleSpinBox()
        self.spin_cleanup_4d_volume.setRange(0.0, 1e9)
        self.spin_cleanup_4d_volume.setDecimals(2)
        self.spin_cleanup_4d_volume.setSuffix(" mm^3")
        self.btn_apply_cleanup_4d = semantic_button(QtWidgets.QPushButton("Apply / Rebuild"), "apply")
        cleanup_form.addRow("Mode", self.combo_cleanup_4d_mode)
        cleanup_form.addRow("Minimum volume", self.spin_cleanup_4d_volume)
        cleanup_form.addRow("", self.check_cleanup_4d)
        cleanup_form.addRow("", self.btn_apply_cleanup_4d)
        layout.addWidget(cleanup_group)

        self.label_status = QtWidgets.QLabel("No active segmentation")
        self.label_status.setWordWrap(True)
        layout.addWidget(self.label_status)

    def set_provenance(self, text):
        self.text_provenance.setPlainText(text)
        self.provenance_toggle.setVisible(bool(text))
        if not text:
            self.provenance_toggle.setChecked(False)
        self._toggle_provenance(self.provenance_toggle.isChecked())

    def _toggle_provenance(self, expanded):
        self.provenance_toggle.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.text_provenance.setVisible(expanded and bool(self.text_provenance.toPlainText()))


class SegmentationActionsMixin:
    def _build_segmentation_dock(self):
        self.segmentation_dock = QtWidgets.QDockWidget("Segmentation", self)
        self.segmentation_dock.setObjectName("SegmentationDock")
        self.segmentation_panel = SegmentationDock(self)
        self.segmentation_dock.setWidget(self.segmentation_panel)
        self.segmentation_dock.visibilityChanged.connect(
            lambda visible: self._refresh_segmentation_ui(force=True) if visible else None)
        self.addDockWidget(QtCore.Qt.RightDockWidgetArea, self.segmentation_dock)
        self.segmentation_panel.combo_source.currentIndexChanged.connect(self._on_segmentation_source_changed)
        self.segmentation_panel.check_visible.toggled.connect(self._on_segmentation_visibility_changed)
        self.segmentation_panel.slider_opacity.valueChanged.connect(self._on_segmentation_opacity_changed)
        self.segmentation_panel.btn_import.clicked.connect(self._on_import_segmentation)
        self.segmentation_panel.btn_save.clicked.connect(self._on_save_active_segmentation)
        self.segmentation_panel.table_labels.itemSelectionChanged.connect(self._on_segmentation_label_selected)
        self.segmentation_panel.table_labels.itemChanged.connect(self._on_segmentation_label_item_changed)
        self.segmentation_panel.table_labels.cellActivated.connect(self._on_segmentation_color_cell_activated)
        self.segmentation_panel.btn_add_label.clicked.connect(self._on_add_segmentation_label)
        self.segmentation_panel.btn_external_editor.clicked.connect(self._open_external_segmentation_editor)
        self._attach_action_settings(self.segmentation_panel.btn_external_editor, "labeler", self._open_external_segmentation_editor)
        self.segmentation_panel.btn_apply_cleanup_4d.clicked.connect(self._on_apply_4d_cleanup)

    def _edit_segmentation_from_workflow(self):
        if (self._pipeline_running_guard("editing segmentation")
                or self._dicom_conversion_guard("editing segmentation")
                or self._pathline_running_guard("editing segmentation")):
            return
        self.segmentation_dock.show()
        self.segmentation_dock.raise_()
        if (self.workspace.has_segmentation()
                and importlib.util.find_spec("spatiotemporal_labeler") is not None):
            self._open_external_segmentation_editor()

    def _regenerate_background_correction(self):
        meta = self.workspace.input_state.metadata
        self._run_single_step(StepId.BACKGROUND_CORRECTION, step_options={
            "bgc_method": meta.get("bgc_regenerate_method", "joint"),
            "exclude_vessels": bool(meta.get("bgc_regenerate_exclude", False)),
        })

    def _preview_transient_islands(self):
        from pingu.algorithms.segmentation.masks import COMPONENT_MODES, remove_transient_islands

        ws = self.workspace
        labels = ws.get_active_segmentation()
        if labels is None:
            return
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("Post-process Segmentation")
        form = QtWidgets.QFormLayout(dialog)
        mode_choice = QtWidgets.QComboBox(dialog)
        for text, value in COMPONENT_MODES:
            mode_choice.addItem(text, value)
        mode_choice.setCurrentIndex(max(0, mode_choice.findData(ws.segmentation.transient_island_mode)))
        volume = QtWidgets.QDoubleSpinBox(dialog)
        volume.setRange(0, 1e6)
        volume.setDecimals(3)
        volume.setValue(ws.segmentation.transient_island_max_volume_mm3)
        volume.setToolTip("In 4D, the threshold applies to the component's largest volume in any one phase.")
        form.addRow("Connected components", mode_choice)
        form.addRow("Maximum island volume (mm³)", volume)
        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.button(QtWidgets.QDialogButtonBox.Ok).setText("Preview")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        try:
            if dialog.exec() != QtWidgets.QDialog.Accepted:
                return
            mode, threshold = mode_choice.currentData(), volume.value()
        finally:
            dialog.deleteLater()
        try:
            cleaned, removed = self._run_modal_task(
                "Post-process Segmentation", "Checking connected components…",
                lambda _progress, _log: remove_transient_islands(labels, ws.resolution, threshold, mode=mode),
            )
        except TaskCancelled:
            return
        except Exception as exc:
            self._show_blocking_error(str(exc))
            return
        if not removed:
            ws.segmentation.transient_island_mode = mode
            ws.segmentation.transient_island_max_volume_mm3 = threshold
            self.statusBar().showMessage("No components matched the volume threshold.", 8000)
            return
        counts = np.count_nonzero(labels != cleaned, axis=(0, 1, 2))
        phases = ", ".join(f"{t + 1} ({count})" for t, count in enumerate(counts) if count)
        choice = QtWidgets.QMessageBox.question(
            self, "Apply Segmentation Cleanup",
            f"Remove {removed} isolated voxels?\nPhases (voxels): {phases}",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No,
        )
        if choice != QtWidgets.QMessageBox.Yes:
            return
        source = ws.segmentation.active_source
        provenance = ws.get_active_segmentation_provenance()
        provenance.update(source="manual_cleanup", edited_from=source, created_at=segmentation_timestamp(),
                          removed_voxels=removed, transient_island_mode=mode,
                          transient_island_max_volume_mm3=threshold)
        candidate = ws.copy_for_task()
        candidate.segmentation.transient_island_mode = mode
        candidate.segmentation.transient_island_max_volume_mm3 = threshold
        target = "imported" if source in ("", "original") else source
        candidate.set_segmentation_source(target, cleaned, provenance=provenance)
        try:
            self._commit_segmentation_source_change(
                target, f"Removed {removed} transient segmentation voxels.", candidate=candidate,
            )
        except Exception as exc:
            self._show_blocking_error(f"Segmentation cleanup failed: {exc}")

    def _on_apply_4d_cleanup(self):
        if (self._pipeline_running_guard("rebuilding segmentation")
                or self._dicom_conversion_guard("rebuilding segmentation")
                or self._pathline_running_guard("rebuilding segmentation")):
            return
        if not self.workspace.data_loaded or self.workspace.segmask_raw is None:
            self.log("Load a 4D segmentation before applying connected-component cleanup.")
            return
        ws = self.workspace
        if (ws.planes or ws.centerline_paths or len(ws.graph.points) or ws.skeleton_points is not None
                or ws.derived.artifact_signatures or ws.derived.pwv_results or ws.derived.plane_metrics
                or ws.streamline_active or ws.pathline_cache):
            answer = QtWidgets.QMessageBox.question(self, "Rebuild segmentation",
                f"Rebuilding clears the current skeleton, graph, {len(ws.planes)} planes, "
                "their measurements, derived fields and trajectories. Continue?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                return
        candidate = ws.copy_for_task()
        self._sync_params_to_ws(workspace=candidate)

        def rebuild(progress, log):
            candidate.reset_segmentation_results()
            self.pipeline.preprocess(candidate)
            return SceneController.prepare_segmentation_cache(candidate)

        try:
            prepared = self._run_modal_task("Rebuild Segmentation", "Cleaning segmentation…", rebuild)
            ws.__dict__.update(vars(candidate))
            self._plane_undo_stack.clear()
            self._clear_plane_drag_widgets()
            self._selected_plane_index = -1
            self.ortho_viewer.set_selected_plane(None)
            self.scene.invalidate_cache()
            self.scene.adopt_segmentation_cache(prepared)
            self.scene.sync_from_workspace()
            self._refresh_all()
            self.log("Applied 4D connected-component cleanup and rebuilt segmentation surfaces.")
        except TaskCancelled:
            self.log("Segmentation rebuild cancelled.")
        except Exception as exc:
            self._show_blocking_error(f"4D cleanup failed: {type(exc).__name__}: {exc}")

    def _segmentation_object_name(self):
        source = self.workspace.segmentation.active_source or "active"
        return f"segmentation ({SOURCE_LABELS.get(source, source.title())})"

    def _ensure_segmentation_label_metadata(self, labels=None):
        seg = self.workspace.segmentation
        if labels is None:
            labels = self._segmentation_labels_for_ui()
        if labels is None:
            return
        label_values = [int(x) for x in np.unique(labels) if int(x) != 0]
        for label_id in label_values:
            key = str(int(label_id))
            seg.label_names.setdefault(key, f"Label {int(label_id)}")
            seg.label_colors.setdefault(key, default_label_color(label_id, seg.label_names[key]))
        if seg.active_label <= 0:
            seg.active_label = label_values[0] if label_values else 1

    def _has_working_segmentation(self):
        seg = self.workspace.segmentation
        return seg.working_labels_3d is not None or seg.working_labels_4d is not None

    def _segmentation_labels_for_ui(self):
        ws = self.workspace
        labels, _ = ws.segmentation_surface_grid()
        if labels is None:
            return None
        if ws.segmentation.edit_all_timepoints and ws.segmentation.working_labels_4d is None:
            if labels.shape[3] == 1 or labels.strides[3] == 0:
                return labels[..., 0]
            from pingu.algorithms.centerline.preprocess import majority_vote_labels_3d
            cached = getattr(self, "_segmentation_panel_vote", None)
            if cached is None or cached[0] is not labels or cached[1] != ws.segmentation.revision:
                cached = (labels, ws.segmentation.revision, majority_vote_labels_3d(labels))
                self._segmentation_panel_vote = cached
            return cached[2]
        frame = min(max(0, int(ws.current_t)), labels.shape[3] - 1)
        return labels[..., frame]

    def _sync_segmentation_scene_object(self):
        ws = self.workspace
        uid = self._find_uid_by_data_key("segmask_raw_surface")
        creating_raw_surface = uid is None
        seg = ws.get_active_segmentation()
        if seg is None:
            if uid is not None:
                self.scene.remove_object(uid)
            return
        self._ensure_segmentation_label_metadata(seg)
        render_cfg = dict(getattr(ws, "render_settings", {}) or {})
        shared_bar_cfg = dict(render_cfg.get("shared_colorbar_bar_cfg", {}) or {})
        show_shared_colorbar = bool(render_cfg.get("shared_colorbar_show", True))
        if uid is None:
            uid = ws.add_object(
                name=self._segmentation_object_name(),
                kind=ObjectKind.SEGMENTATION,
                data_key="segmask_raw_surface",
                visible=bool(ws.segmentation.visible),
                opacity=float(ws.segmentation.opacity),
                scalars="label",
                cmap="tab10",
                dynamic=True,
                show_scalar_bar=show_shared_colorbar,
                scalar_bar_title="Label",
                scalar_bar_cfg=shared_bar_cfg,
            )
        obj = ws.scene_objects.get(uid)
        if obj is None:
            return
        has_grouped_surfaces = any(
            str(getattr(item, "data_key", "")).startswith("segmask_group_")
            for item in ws.scene_objects.values()
        )
        obj.name = self._segmentation_object_name()
        if creating_raw_surface or not has_grouped_surfaces or not ws.segmentation.visible:
            obj.visible = bool(ws.segmentation.visible) and not has_grouped_surfaces
        obj.opacity = float(ws.segmentation.opacity)
        obj.scalars = "label"
        obj.cmap = "tab10"
        obj.dynamic = True
        obj.show_scalar_bar = show_shared_colorbar
        obj.scalar_bar_title = "Label"
        obj.scalar_bar_cfg = shared_bar_cfg

    def _refresh_segmentation_ui(self, force=False):
        panel = self.segmentation_panel
        ws = self.workspace
        seg = ws.segmentation
        self._sync_segmentation_action_state()
        if not force and not panel.isVisible():
            return
        labels = self._segmentation_labels_for_ui()
        key = (id(labels), int(seg.revision), repr(seg.label_names), repr(seg.label_colors),
               seg.active_source, int(seg.active_label), float(seg.opacity), bool(seg.visible),
               repr(ws.get_active_segmentation_provenance()))
        if not force and getattr(self, "_segmentation_panel_signature", None) == key:
            return
        self._segmentation_panel_signature = key
        self._ensure_segmentation_label_metadata(labels)

        panel.combo_source.blockSignals(True)
        panel.combo_source.clear()
        for source in ws.segmentation_source_names():
            panel.combo_source.addItem(SOURCE_LABELS.get(source, source.title()), source)
        if seg.active_source:
            idx = panel.combo_source.findData(seg.active_source)
            if idx >= 0:
                panel.combo_source.setCurrentIndex(idx)
        panel.combo_source.blockSignals(False)

        panel.check_visible.blockSignals(True)
        panel.check_visible.setChecked(bool(seg.visible))
        panel.check_visible.blockSignals(False)
        panel.slider_opacity.blockSignals(True)
        panel.slider_opacity.setValue(int(round(float(seg.opacity) * 100.0)))
        panel.slider_opacity.blockSignals(False)

        provenance = ws.get_active_segmentation_provenance()
        panel.set_provenance(json.dumps(provenance, ensure_ascii=False, indent=2) if provenance else "")

        label_counts = {}
        if labels is not None:
            values, counts = np.unique(labels, return_counts=True)
            label_counts = {int(value): int(count) for value, count in zip(values, counts) if value != 0}
        known_ids = {int(key) for key in seg.label_names.keys() | seg.label_colors.keys()
                     if key.isdecimal() and int(key) > 0}
        label_ids = sorted(known_ids | label_counts.keys())
        table = panel.table_labels
        with QtCore.QSignalBlocker(table):
            table.clearContents()
            table.setRowCount(len(label_ids))
            table.setCurrentCell(-1, -1)
            for row, label_id in enumerate(label_ids):
                key = str(label_id)
                color = label_color(seg, label_id)
                items = [
                    QtWidgets.QTableWidgetItem(key),
                    QtWidgets.QTableWidgetItem(seg.label_names.get(key, f"Label {label_id}")),
                    QtWidgets.QTableWidgetItem(str(label_counts.get(label_id, 0))),
                    QtWidgets.QTableWidgetItem(color),
                ]
                for col in (0, 2, 3):
                    items[col].setFlags(items[col].flags() & ~QtCore.Qt.ItemIsEditable)
                items[0].setData(QtCore.Qt.UserRole, label_id)
                swatch = QtGui.QPixmap(12, 12)
                display_color = QtGui.QColor(color)
                swatch.fill(display_color if display_color.isValid() else QtCore.Qt.transparent)
                items[3].setIcon(QtGui.QIcon(swatch))
                items[3].setToolTip("Double-click or press Enter to change the label color.")
                for col, item in enumerate(items):
                    table.setItem(row, col, item)
                if label_id == seg.active_label:
                    table.setCurrentCell(row, 0)
        panel.label_status.setText("" if seg.active_source else "No active segmentation")
        panel.label_status.setVisible(not bool(seg.active_source))

    def _sync_segmentation_action_state(self):
        panel = self.segmentation_panel
        ws = self.workspace
        labeler_running = self._labeler_busy()
        self._sync_input_tools()
        can_import = bool(ws.data_loaded) and self._edit_mode is None and not labeler_running
        self.btn_import_segmentation.setEnabled(can_import)
        panel.btn_import.setEnabled(can_import)
        panel.btn_add_label.setEnabled(can_import)
        panel.btn_save.setEnabled(ws.get_active_segmentation() is not None and not labeler_running)
        panel.btn_external_editor.setEnabled(
            ws.get_active_segmentation() is not None
            and ws.mag_raw is not None
            and ws.flow_raw is not None
            and not labeler_running
        )
        panel.check_cleanup_4d.setEnabled(ws.get_active_segmentation() is not None and not labeler_running)
        panel.combo_cleanup_4d_mode.setEnabled(ws.get_active_segmentation() is not None and not labeler_running)
        panel.spin_cleanup_4d_volume.setEnabled(ws.get_active_segmentation() is not None and not labeler_running)
        panel.btn_apply_cleanup_4d.setEnabled(ws.get_active_segmentation() is not None and not labeler_running)
        panel.btn_external_editor.setText(
            "SpatioTemporal Labeler Open" if labeler_running else "Open in SpatioTemporal Labeler"
        )

    def _commit_segmentation_source_change(self, source, log_message=None, *, candidate=None):
        ws = self.workspace
        if candidate is None:
            candidate = ws.copy_for_task()
        if candidate.get_segmentation_source(source) is None:
            self.log(f"Segmentation source unavailable: {source}")
            return False
        scene_seed = self.scene.segmentation_cache()
        prepared_scene = {}
        def prepare(progress, log):
            candidate.activate_segmentation_source(source)
            progress({"stage": "segmentation_update", "message": "Checking segmentation topology…"})
            reuse = self.pipeline.refresh_segmentation_dependents(candidate)
            prepared_scene.update(SceneController.prepare_segmentation_cache(candidate, scene_seed))
            return reuse
        try:
            reuse = self._run_modal_task("Update Segmentation", "Preparing segmentation…", prepare)
        except TaskCancelled:
            self.log("Segmentation update cancelled; the active workspace is retained.")
            return False
        ws.__dict__.update(vars(candidate))
        self._last_quality_report = None
        if reuse == "geometry":
            self.log("Processed 3D topology unchanged; centerlines and planes retained. Rerun metrics and trajectories.")
        elif reuse == "unchanged":
            self.log("Processed segmentation unchanged; existing geometry and metrics retained.")
        self._selected_plane_index = -1
        self.scene.highlight_plane(None)
        self.scene.highlight_path(None)
        self.scene.show_forks_for_path(-1)
        self.ortho_viewer.set_selected_plane(None)
        self._clear_plane_drag_widgets()
        self._ensure_segmentation_label_metadata(ws.get_active_segmentation())
        self._sync_segmentation_scene_object()
        if reuse in {"geometry", "unchanged"}:
            self.scene.invalidate_cache("segmask_raw_surface")
            self.scene.invalidate_cache("segmask_pre_surface")
        else:
            self.scene.invalidate_cache()
        self.scene.adopt_segmentation_cache(prepared_scene)
        self.scene.sync_from_workspace()
        self._refresh_all()
        self.ortho_viewer.refresh()
        if log_message:
            self.log(log_message)
        return True

    def _import_segmentation_path(self, path):
        ws = self.workspace
        if ws.segmentation.dirty:
            self.log("Apply or cancel segmentation edits before importing a new source.")
            return False
        if not ws.data_loaded:
            self.log("Load a case before importing segmentation.")
            return False
        geometry_cache_path = None
        try:
            from pingu.algorithms.geometry import grid_shape, bind_segmentation_geometry
            from pingu.algorithms.segmentation.masks import align_segmentation, segmentation_alignment
            seg, provenance = load_segmentation_file(path, spatial_shape=None, time_count=ws.time_count())
            if seg.shape[3] != ws.time_count():
                raise ValueError(f"Segmentation has {seg.shape[3]} phases. The input has {ws.time_count()}.")
            native = workspace_grid(ws)
            fine = native.with_spacing(grid_shape(native.shape, native.spacing), (1., 1., 1.))
            sidecar = provenance.get("grid") == "shared_1mm"
            if not sidecar and not fine.matches(native):
                if "affine" in provenance or seg.shape[:3] == fine.shape:
                    fine_mode, _ = segmentation_alignment(seg, provenance, fine)
                    sidecar = fine_mode in ("same_grid", "reorient", "assumed_same_grid")
            target = fine if sidecar else native
            mode, source = segmentation_alignment(seg, provenance, target)
            if mode in ("reorient", "resample"):
                message = QtWidgets.QMessageBox(self)
                message.setWindowTitle("Align segmentation")
                message.setText("Reorient label axes to match this case?" if mode == "reorient"
                                else "Resample labels to this case using nearest neighbours?")
                message.setInformativeText(f"Source {source.shape}, origin {source.origin.round(3).tolist()} mm\n"
                                           f"Target {target.shape}, origin {target.origin.round(3).tolist()} mm")
                message.setDetailedText(f"Source index-to-world\n{source.affine}\n\nTarget index-to-world\n{target.affine}")
                message.setStandardButtons(QtWidgets.QMessageBox.Ok | QtWidgets.QMessageBox.Cancel)
                message.setDefaultButton(QtWidgets.QMessageBox.Cancel)
                if message.exec() != QtWidgets.QMessageBox.Ok:
                    return False
            seg = align_segmentation(seg, source, target, mode)
            provenance.update(alignment=mode, input_affine=source.affine.tolist(), affine=target.affine.tolist(),
                              origin=target.origin.tolist(), resolution=target.spacing.tolist())
            candidate = ws.copy_for_task()
            if sidecar:
                bind_segmentation_geometry(candidate, "imported", seg, provenance, self.pipeline._output_dir(candidate))
                geometry_cache_path = candidate.segmentation.imported.provenance.get("geometry_cache_path")
            else:
                candidate.set_segmentation_source("imported", seg, provenance=provenance)
        except Exception as error:
            self._show_blocking_error(f"Import segmentation failed: {type(error).__name__}: {error}")
            return False
        candidate.segmentation.import_path = str(path)
        candidate.segmentation.input_source = "imported"
        try:
            return self._commit_segmentation_source_change("imported", f"Imported segmentation: {path}",
                                                           candidate=candidate)
        finally:
            if geometry_cache_path and ws.segmentation is not candidate.segmentation:
                try:
                    Path(geometry_cache_path).unlink(missing_ok=True)
                except OSError as error:
                    self.log(f"Could not remove unused segmentation cache: {error}")

    def _default_segmentation_sidecar_path(self, source):
        base = os.path.splitext(os.path.basename(self.workspace.paths.flow_path or self.workspace.paths.segmask_path or "segmentation"))[0]
        out_dir = self.workspace.paths.output_dir or os.path.dirname(self.workspace.paths.flow_path or ".") or "."
        os.makedirs(out_dir, exist_ok=True)
        return os.path.join(out_dir, f"{base}_{source}_segmentation.h5")

    def _on_import_segmentation(self):
        if not self.workspace.data_loaded:
            return
        action = "importing segmentation"
        if (self._pipeline_running_guard(action) or self._dicom_conversion_guard(action)
                or self._pathline_running_guard(action) or self._labeler_case_change_blocked()):
            return
        if self._edit_mode is not None:
            self.log("Finish the current geometry edit before importing segmentation.")
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Import Segmentation",
            self.workspace.segmentation.import_path or "",
            "Segmentation (*.h5 *.hdf5 *.npy *.npz *.nii *.nii.gz *.nrrd);;All (*)",
        )
        if not path:
            return
        self._import_segmentation_path(path)

    def _on_save_active_segmentation(self):
        from pingu.ui.editing.labeler import labeler_segmentation_grid

        ws = self.workspace
        seg, spacing, label_grid = labeler_segmentation_grid(ws)
        if seg is None:
            seg = ws.segmentation_display_4d()
            spacing, label_grid = ws.segmentation_spacing, "shared_1mm"
        if seg is None:
            self.log("No active segmentation to save.")
            return
        source_nifti = "NIfTI - active label grid (*.nii *.nii.gz)"
        path, selected_filter = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save Active Segmentation",
            self._default_segmentation_sidecar_path(self.workspace.segmentation.active_source or "active"),
            f"H5 (*.h5 *.hdf5);;{source_nifti};;NIfTI - 1 mm editing grid (*.nii *.nii.gz);;NumPy (*.npy);;NPZ (*.npz)",
        )
        if not path:
            return
        provenance = self.workspace.get_active_segmentation_provenance()
        if self._has_working_segmentation():
            provenance = dict(provenance)
            provenance["saved_from_working_copy"] = True
            provenance["saved_at"] = segmentation_timestamp()
        try:
            if selected_filter != source_nifti and label_grid != "shared_1mm":
                seg = ws.segmentation_display_4d()
                spacing, label_grid = ws.segmentation_spacing, "shared_1mm"
            grid = workspace_grid(ws).with_spacing(seg.shape[:3], spacing)
            save_segmentation_file(path, seg, resolution=grid.spacing, origin=grid.origin,
                                   provenance=dict(provenance, grid=label_grid),
                                   affine=grid.affine if ws.input_state.metadata.get("native_affine_ras") is not None else None)
            self.log(f"Saved segmentation: {path}")
        except Exception as e:
            self._show_blocking_error(f"Save segmentation failed: {type(e).__name__}: {e}")

    def _labeler_exchange_metadata(self, segmentation):
        ws = self.workspace
        source_path = str(
            getattr(self._active_input_case, "input_path", "")
            or ws.paths.flow_path
            or ws.paths.segmask_path
            or ""
        )
        source_id = os.path.abspath(source_path) if source_path else "unsaved_workspace"
        return {
            "schema_version": 3,
            "source_id": source_id,
            "input_signature": str(self._input_signature or ""),
            "mag_shape": [int(v) for v in np.asarray(ws.mag_raw).shape],
            "flow_shape": [int(v) for v in np.asarray(ws.flow_raw).shape],
            "segmentation_shape": [int(v) for v in np.asarray(segmentation).shape],
            "resolution": [float(v) for v in np.asarray(ws.resolution, dtype=float).reshape(3)],
            "origin": [float(v) for v in np.asarray(ws.origin, dtype=float).reshape(3)],
            "features": labeler_features(ws.input_state.metadata.get("labeler_extra_features", [])),
        }

    def _labeler_busy(self):
        process = getattr(self, "_labeler_process", None)
        return getattr(self, "_labeler_export_running", False) or (
            process is not None and process.state() != QtCore.QProcess.ProcessState.NotRunning)

    def _labeler_case_change_blocked(self):
        if self._labeler_busy():
            self.log("Save and close SpatioTemporal Labeler before closing or switching the case.")
            return True
        return False

    def _cleanup_labeler_exchange(self):
        self._labeler_case_generation = getattr(self, "_labeler_case_generation", 0) + 1
        cache = getattr(self, '_labeler_exchange_cache', None)
        if cache is not None:
            try:
                cache.cleanup()
            except OSError as exc:
                self.log(f"Could not clear Labeler exchange cache: {exc}")
                return
            self._labeler_exchange_cache = None
        self._labeler_exchange_key = None

    def _labeler_exchange_directory(self, metadata):
        from pingu.ui.editing.labeler import LabelerExchangeSession
        output_dir = self.workspace.paths.output_dir or os.path.join(os.getcwd(), "pingu_out")
        key = (str(metadata['source_id']), str(metadata['input_signature']), os.path.abspath(output_dir))
        if getattr(self, '_labeler_exchange_key', None) != key:
            self._cleanup_labeler_exchange()
            self._labeler_exchange_cache = LabelerExchangeSession(output_dir, metadata['source_id'])
            self._labeler_exchange_key = key
        return str(self._labeler_exchange_cache.path)

    def _open_external_segmentation_editor(self):
        if self._labeler_export_running:
            self.log("SpatioTemporal Labeler export is already running.")
            return
        ws = self.workspace
        from pingu.ui.editing.labeler import labeler_segmentation_grid
        segmentation, editor_spacing, editor_grid = labeler_segmentation_grid(ws)
        if segmentation is None or ws.mag_raw is None or ws.flow_raw is None:
            self._show_blocking_error("SpatioTemporal Labeler requires magnitude, flow, and an active segmentation.")
            return
        if (
            self._labeler_process is not None
            and self._labeler_process.state() != QtCore.QProcess.ProcessState.NotRunning
        ):
            self.log("SpatioTemporal Labeler is already open for this PINGU session.")
            return
        labeler_spec = importlib.util.find_spec("spatiotemporal_labeler")
        if labeler_spec is None:
            self._show_blocking_error(
                "SpatioTemporal Labeler is not installed in the PINGU Python environment. "
                "Install with pip install .[gui,labeler]."
            )
            return
        self._labeler_export_running = True
        try:
            segmentation = np.asarray(segmentation, dtype=np.int16)
            mag, flow = np.asarray(ws.mag_raw, dtype=np.float32), np.asarray(ws.flow_raw, dtype=np.float32)
            if segmentation.ndim != 4:
                raise ValueError(f"active segmentation must be XYZT, got shape={segmentation.shape}")
            if mag.ndim == 3:
                mag = np.repeat(mag[..., None], segmentation.shape[3], axis=3)
            if mag.shape[3] != segmentation.shape[3] or flow.shape[3] != segmentation.shape[3] or flow.shape[-1] != 3:
                raise ValueError("magnitude, flow and segmentation must have matching XYZT dimensions")
            metadata = self._labeler_exchange_metadata(segmentation)
            grid = workspace_grid(ws).with_spacing(segmentation.shape[:3], editor_spacing)
            metadata.update(resolution=grid.spacing.tolist(), origin=grid.origin.tolist(), affine=grid.affine.tolist())
            exchange_dir = self._labeler_exchange_directory(metadata)
            def export(progress, log):
                from pingu.algorithms.geometry import field_on_geometry_grid
                if editor_grid == "native":
                    mag_fine, flow_fine = mag, flow
                else:
                    mag_fine = field_on_geometry_grid(mag, ws, segmentation.shape[:3])
                    flow_fine = field_on_geometry_grid(flow, ws, segmentation.shape[:3])
                count = 0
                total = len(metadata["features"]) + 1
                progress({"stage": "labeler_digest", "message": "Checking image and segmentation files…"})
                def written(name):
                    nonlocal count
                    count += 1
                    progress({"stage": "labeler_export", "current": count, "total": total,
                              "message": f"Exported {name} ({count}/{total})"})
                result = export_labeler_exchange(exchange_dir,
                    dict(metadata, grid=editor_grid, image_sampling="native" if editor_grid == "native" else "temporary_linear_for_editor"),
                    mag_fine, flow_fine, segmentation, grid.spacing, grid.origin,
                    written, features=metadata["features"])
                progress({"stage": "labeler_export", "current": total, "total": total,
                          "message": "Labeler features ready"})
                return result
            exported = self._run_modal_task("Export Labeler Features", "Preparing SpatioTemporal Labeler…", export)
            feature_paths, label_path = exported["feature_paths"], exported["label_path"]
            reuse_exchange = exported["reused_features"] and exported["reused_labels"]
            if exported["previous_label_path"]:
                self.log(f"Preserved previous Labeler mask: {exported['previous_label_path']}")
        except TaskCancelled:
            self.log("Labeler export cancelled; the editor was not launched.")
            return
        except Exception as exc:
            self._show_blocking_error(f"Could not launch SpatioTemporal Labeler: {type(exc).__name__}: {exc}")
            return
        finally:
            self._labeler_export_running = False

        process = QtCore.QProcess(self)
        process.setWorkingDirectory(exchange_dir)
        process.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.SeparateChannels)
        environment = QtCore.QProcessEnvironment.systemEnvironment()
        isolated_render_variables = (
            "PINGU_SSH_RENDERING",
            "PYVISTA_OFF_SCREEN",
            "VTK_DEFAULT_OPENGL_WINDOW",
        )
        removed_render_variables = [
            name for name in isolated_render_variables if environment.contains(name)
        ]
        for name in isolated_render_variables:
            environment.remove(name)
        labeler_source = (
            Path(__file__).resolve().parents[3]
            / "third_party"
            / "SpatioTemporalLabeler"
            / "src"
        )
        if labeler_source.is_dir():
            existing_pythonpath = environment.value("PYTHONPATH", "")
            environment.insert(
                "PYTHONPATH",
                os.pathsep.join(
                    part
                    for part in (str(labeler_source), existing_pythonpath)
                    if part
                ),
            )
        process.setProcessEnvironment(environment)
        program = sys.executable
        from pingu.ui.editing.labeler import labeler_sidecar_path
        sidecar = labeler_sidecar_path(ws.paths.flow_path, ws.input_state.source_group,
                                      group_count=ws.input_state.metadata.get("h5_group_count"))
        arguments = ["-m", "pingu.ui.editing.labeler"]
        if sidecar is not None:
            arguments.extend(["--save-sidecar", str(sidecar)])
        launch_image_paths = feature_paths
        for image_path in launch_image_paths:
            arguments.extend(["--image", image_path])
        arguments.extend(["--mask", label_path])
        self._labeler_process_output = {"stdout": "", "stderr": ""}
        process.finished.connect(self._on_external_segmentation_editor_finished)
        process.errorOccurred.connect(self._on_external_segmentation_editor_error)
        process.readyReadStandardOutput.connect(self._on_external_segmentation_editor_stdout)
        process.readyReadStandardError.connect(self._on_external_segmentation_editor_stderr)
        self._labeler_process = process
        self._labeler_origin_workspace = self.workspace
        self._labeler_origin_generation = getattr(self, "_labeler_case_generation", 0)
        self._labeler_segmentation_path = label_path
        self._labeler_segmentation_mtime_ns = os.stat(label_path).st_mtime_ns
        if removed_render_variables:
            self.log(
                "Launching SpatioTemporal Labeler with native embedded VTK rendering "
                f"(cleared: {', '.join(removed_render_variables)})."
            )
        if sidecar is not None:
            self.log(f"Labeler Save (Ctrl+S) writes segmentation to: {sidecar}")
        process.start(program, arguments)
        if not process.waitForStarted(5000):
            error_text = process.errorString()
            process.deleteLater()
            self._labeler_process = None
            self._labeler_segmentation_path = ""
            self._labeler_segmentation_mtime_ns = None
            self._refresh_segmentation_ui()
            self._show_blocking_error(f"Could not launch SpatioTemporal Labeler: {error_text}")
            return
        self._refresh_segmentation_ui()
        self.log(
            f"Opened SpatioTemporal Labeler ({'reused' if reuse_exchange else 'exported'} workspace): {exchange_dir}. "
            "Use Save/Ctrl+S before closing to return the edited segmentation to PINGU."
        )

    def _append_labeler_process_output(self, channel, data):
        text = bytes(data).decode("utf-8", errors="replace").strip()
        if not text:
            return
        output = self._labeler_process_output
        existing = str(output.get(channel, ""))
        output[channel] = f"{existing}\n{text}"[-12000:]
        for line in text.splitlines():
            self.log(f"[Labeler {channel}] {line}")

    def _on_external_segmentation_editor_stdout(self):
        process = self._labeler_process
        if process is not None:
            self._append_labeler_process_output("stdout", process.readAllStandardOutput())

    def _on_external_segmentation_editor_stderr(self):
        process = self._labeler_process
        if process is not None:
            self._append_labeler_process_output("stderr", process.readAllStandardError())

    def _on_external_segmentation_editor_error(self, _process_error):
        process = self._labeler_process
        if process is not None:
            self._on_external_segmentation_editor_stdout()
            self._on_external_segmentation_editor_stderr()
            self.log(f"SpatioTemporal Labeler process error: {process.errorString()}")

    def _on_external_segmentation_editor_finished(self, exit_code, exit_status):
        process = self._labeler_process
        label_path = self._labeler_segmentation_path
        initial_mtime_ns = self._labeler_segmentation_mtime_ns
        origin_workspace = getattr(self, "_labeler_origin_workspace", self.workspace)
        self._labeler_origin_workspace = None
        self._on_external_segmentation_editor_stdout()
        self._on_external_segmentation_editor_stderr()
        self._labeler_process = None
        self._labeler_segmentation_path = ""
        self._labeler_segmentation_mtime_ns = None
        if process is not None:
            process.deleteLater()
        self._refresh_segmentation_ui()

        status_name = "normal" if exit_status == QtCore.QProcess.ExitStatus.NormalExit else "crashed"
        self.log(f"SpatioTemporal Labeler closed: exit={int(exit_code)} status={status_name}")
        if status_name == "crashed":
            stderr = str(self._labeler_process_output.get("stderr", "")).strip()
            if stderr:
                self.log(f"Labeler crash diagnostics:\n{stderr}")
            else:
                self.log("Labeler crashed without stderr. Check the PINGU log after retrying; child-process diagnostics are now captured there.")
        self._labeler_process_output = {"stdout": "", "stderr": ""}
        try:
            changed = bool(
                label_path
                and os.path.isfile(label_path)
                and os.stat(label_path).st_mtime_ns != initial_mtime_ns
            )
        except OSError as exc:
            self.log(f"Could not inspect Labeler result: {type(exc).__name__}: {exc}")
            return
        if not changed:
            self.log("Labeler segmentation was not saved; the active PINGU segmentation is unchanged.")
            return
        self._offer_labeler_import(label_path, origin_workspace, getattr(self, "_labeler_origin_generation", None))

    def _offer_labeler_import(self, label_path, origin_workspace, generation=None):
        if self.workspace is not origin_workspace or (generation is not None and generation != getattr(self, "_labeler_case_generation", 0)):
            self.log(f"Labeler result saved for the previous case: {label_path}")
            return
        app = QtWidgets.QApplication.instance()
        if app.activeModalWidget() is not None:
            QtCore.QTimer.singleShot(250, lambda: self._offer_labeler_import(label_path, origin_workspace, generation))
            return
        choice = semantic_question(
            self,
            "Apply Labeler Segmentation",
            "SpatioTemporal Labeler saved a modified segmentation. Apply it as the imported source?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
            QtWidgets.QMessageBox.StandardButton.Yes,
        )
        if choice == QtWidgets.QMessageBox.StandardButton.Yes:
            self._import_segmentation_path(label_path)
        else:
            self.log(f"Labeler result kept without applying: {label_path}")

    def _on_segmentation_source_changed(self, _index):
        source = self.segmentation_panel.combo_source.currentData()
        if not source:
            return
        if self.workspace.segmentation.dirty:
            self.log("Apply or cancel segmentation edits before switching source.")
            self._refresh_segmentation_ui()
            return
        if source == self.workspace.segmentation.active_source:
            return
        self._commit_segmentation_source_change(source, f"Switched segmentation source: {source}")

    def _on_segmentation_visibility_changed(self, checked):
        self.workspace.segmentation.visible = bool(checked)
        self._sync_segmentation_scene_object()
        for obj in self.workspace.scene_objects.values():
            if obj.data_key == "segmask_raw_surface" or obj.data_key.startswith("segmask_group_"):
                if obj.data_key.startswith("segmask_group_"):
                    obj.visible = bool(checked)
                self.scene.apply_object_properties(obj, render=False)
        self.scene.render_all()
        self._refresh_browser()
        self.ortho_viewer.refresh()

    def _on_segmentation_opacity_changed(self, value):
        self.workspace.segmentation.opacity = float(np.clip(value / 100.0, 0.0, 1.0))
        self._sync_segmentation_scene_object()
        for obj in self.workspace.scene_objects.values():
            if obj.data_key == "segmask_raw_surface" or obj.data_key.startswith("segmask_group_"):
                obj.opacity = float(self.workspace.segmentation.opacity)
                self.scene.apply_object_properties(obj, render=False)
        self.scene.render_all()
        self._refresh_browser_opacity_control()
        self.ortho_viewer.refresh()

    def _on_segmentation_label_selected(self):
        row = self.segmentation_panel.table_labels.currentRow()
        if row < 0:
            return
        label_item = self.segmentation_panel.table_labels.item(row, 0)
        if label_item is None:
            return
        label_id = label_item.data(QtCore.Qt.UserRole)
        if label_id is None:
            return
        seg = self.workspace.segmentation
        if seg.active_label != label_id:
            seg.active_label = label_id
            self.ortho_viewer.refresh()

    def _on_segmentation_label_item_changed(self, item):
        if item is None or item.column() != 1:
            return
        table = self.segmentation_panel.table_labels
        label_item = table.item(item.row(), 0)
        if label_item is None:
            return
        label_id = label_item.data(QtCore.Qt.UserRole)
        name = item.text().strip() or f"Label {label_id}"
        self.workspace.segmentation.label_names[str(label_id)] = name
        with QtCore.QSignalBlocker(table):
            item.setText(name)

    def _on_add_segmentation_label(self):
        table = self.segmentation_panel.table_labels
        used = {table.item(row, 0).data(QtCore.Qt.UserRole) for row in range(table.rowCount())}
        suggested = next((value for value in range(1, 1000) if value not in used), None)
        if suggested is None:
            self.statusBar().showMessage("Label IDs 1–999 are already in use.", 5000)
            return
        label_id, accepted = QtWidgets.QInputDialog.getInt(self, "Add label", "Label ID", suggested, 1, 999)
        if not accepted:
            return
        if label_id in used:
            self.statusBar().showMessage(f"Label {label_id} already exists.", 5000)
            return
        seg = self.workspace.segmentation
        seg.active_label = label_id
        seg.label_names[str(label_id)] = f"Label {label_id}"
        seg.label_colors[str(label_id)] = default_label_color(label_id)
        self._refresh_segmentation_ui()
        self.ortho_viewer.refresh()

    def _on_segmentation_color_cell_activated(self, row, column):
        if column != 3:
            return
        table = self.segmentation_panel.table_labels
        label_id = table.item(row, 0).data(QtCore.Qt.UserRole)
        seg = self.workspace.segmentation
        current = label_color(seg, label_id)
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(current), self, "Select Label Color",
                                              QtWidgets.QColorDialog.DontUseNativeDialog)
        if color.isValid():
            seg.label_colors[str(label_id)] = color.name()
            self._refresh_segmentation_ui()
            self.ortho_viewer.refresh()
