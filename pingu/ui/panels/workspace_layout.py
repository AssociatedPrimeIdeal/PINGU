from contextlib import nullcontext
from pathlib import Path
import time

from PySide6 import QtCore, QtGui, QtWidgets

from pingu.core.models import ObjectKind
from pingu.ui.panels.browser import BrowserStateMixin
from pingu.ui.panels.measurements import PINNED_METRICS, pinned_metric_keys
from pingu.ui.panels.plots import move_phase_cursor
from pingu.ui.panels.settings import bind_help
from pingu.ui.theme import interface_accent, interface_icon, standard_icon


class FrameNavigationFilter(QtCore.QObject):
    def __init__(self, window, step, finish):
        super().__init__(window)
        self.window = window
        self.step = step
        self.finish = finish
        self.held = set()
        app = QtWidgets.QApplication.instance()
        window.installEventFilter(self)
        if app is not None:
            app.focusChanged.connect(self._focus_changed)
            self._focus_changed(None, app.focusWidget())

    def _focus_changed(self, previous, current):
        if self.held:
            self.held.clear()
            self.finish()
        if current is not None and current.window() is self.window:
            current.installEventFilter(self)

    def _eligible(self, watched):
        if not isinstance(watched, QtWidgets.QWidget):
            return False
        if watched.window() is not self.window:
            return False
        focus = QtWidgets.QApplication.focusWidget() or watched
        if focus.window() is not self.window:
            focus = watched
        blocked = (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit,
                   QtWidgets.QAbstractSpinBox, QtWidgets.QComboBox, QtWidgets.QAbstractItemView)
        widget = focus
        while widget is not None and widget is not self.window:
            if widget.property('pinguHtmlDocument'):
                return False
            if isinstance(widget, blocked):
                return False
            if isinstance(widget, QtWidgets.QSlider) and widget is not getattr(self.window, "slider_t", None):
                return False
            widget = widget.parentWidget()
        return True

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind in (QtCore.QEvent.Type.WindowDeactivate, QtCore.QEvent.Type.FocusOut):
            if watched is self.window and getattr(self.window, "scene", None) is not None:
                self.window.scene.set_interaction_preview(False)
            if isinstance(watched, QtWidgets.QWidget) and watched.window() is self.window and self.held:
                self.held.clear()
                self.finish()
            return False
        if kind not in (QtCore.QEvent.Type.ShortcutOverride, QtCore.QEvent.Type.KeyPress,
                        QtCore.QEvent.Type.KeyRelease):
            return False
        key = event.key()
        if key not in (QtCore.Qt.Key.Key_Left, QtCore.Qt.Key.Key_Right):
            return False
        if event.modifiers() != QtCore.Qt.KeyboardModifier.NoModifier or not self._eligible(watched):
            return False
        if kind == QtCore.QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        if kind == QtCore.QEvent.Type.KeyPress:
            self.held.add(key)
            self.step(-1 if key == QtCore.Qt.Key.Key_Left else 1)
        elif not event.isAutoRepeat():
            self.held.discard(key)
            if not self.held:
                self.finish()
        event.accept()
        return True


class StageShortcuts(QtWidgets.QWidget):

    def __init__(self, buttons, overflow):
        super().__init__()
        self._overflow = overflow
        self.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
        self._buttons = tuple(buttons)
        self._candidates = ()
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for button in self._buttons:
            row.addWidget(button)
            button.hide()
        row.addWidget(overflow)
        row.addStretch(1)

    def set_buttons(self, buttons):
        self._candidates = tuple(buttons)
        self._fit_buttons()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_buttons()

    def _fit_buttons(self):
        spacing = self.layout().spacing()
        remaining = self.width() - self._overflow.sizeHint().width() - spacing
        visible = set()
        for button in self._candidates:
            width = button.sizeHint().width()
            if width > remaining:
                break
            visible.add(button)
            remaining -= width + spacing
        for button in self._buttons:
            button.setVisible(button in visible)


class WorkspaceLayoutMixin(BrowserStateMixin):
    def _build_layer_appearance(self, layout):
        self.appearance_panel = QtWidgets.QGroupBox()
        self.appearance_panel.setFlat(True)
        self.appearance_layout = QtWidgets.QVBoxLayout(self.appearance_panel)
        self.appearance_layout.setContentsMargins(6, 6, 6, 6)
        self.appearance_layout.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
        self.appearance_layout.setAlignment(QtCore.Qt.AlignTop)
        self.appearance_form = QtWidgets.QFormLayout()
        self.appearance_form.setRowWrapPolicy(QtWidgets.QFormLayout.WrapLongRows)
        self.layer_cmap = QtWidgets.QComboBox()
        self.layer_cmap.addItems(['jet', 'turbo', 'viridis', 'plasma', 'magma', 'gray', 'inferno', 'RdBu_r', 'tab10'])
        self.layer_cmap.currentTextChanged.connect(self._set_layer_cmap)
        self.appearance_form.addRow('Colormap', self.layer_cmap)
        bind_help(self.appearance_form, self.layer_cmap, 'Colormap for the selected scalar layer(s). Source data and numerical results are unchanged.')
        self.layer_color = QtWidgets.QPushButton('Choose color…')
        self.layer_color.clicked.connect(self._choose_layer_color)
        self.appearance_form.addRow('Color', self.layer_color)
        bind_help(self.appearance_form, self.layer_color, 'Uniform color for the selected layer(s) without scalar coloring. Segmentation label colors remain in the segmentation workspace.')
        self.layer_scalar_bar = QtWidgets.QCheckBox('Show colorbar')
        self.layer_scalar_bar.toggled.connect(self._set_layer_scalar_bar)
        self.layer_colorbar_row = QtWidgets.QWidget()
        bar_row = QtWidgets.QHBoxLayout(self.layer_colorbar_row)
        bar_row.setContentsMargins(0, 0, 0, 0)
        bar_row.addWidget(self.layer_scalar_bar)
        self.layer_colorbar_layout = QtWidgets.QPushButton('Layout…')
        self.layer_colorbar_layout.setObjectName('colorbarLayoutButton')
        self.layer_colorbar_layout.clicked.connect(lambda: self._open_action_settings('render'))
        bar_row.addWidget(self.layer_colorbar_layout)
        self.appearance_form.addRow(self.layer_colorbar_row)
        self.appearance_layout.addLayout(self.appearance_form)
        self.appearance_panel.hide()
        layout.addWidget(self.appearance_panel)

    def _finish_compact_workspace(self, log_widget):
        self._build_selection_details()
        self.log_dock = QtWidgets.QDockWidget('Log', self)
        self.log_dock.setObjectName('LogDock')
        self.log_dock.setWidget(log_widget)
        self.addDockWidget(QtCore.Qt.BottomDockWidgetArea, self.log_dock)
        self.log_dock.hide()
        self.pwv_dock.hide()
        self._document_dock_state = None
        self.workspace_pages.currentChanged.connect(self._sync_workspace_docks)
        view_menu = self.view_menu
        view_menu.addSeparator()
        view_menu.addAction(self.pwv_dock.toggleViewAction())
        view_menu.addAction(self.segmentation_dock.toggleViewAction())
        view_menu.addAction(self.log_dock.toggleViewAction())
        self.log_toggle = QtWidgets.QToolButton()
        self.log_toggle.setDefaultAction(self.log_dock.toggleViewAction())
        self.statusBar().addPermanentWidget(self.log_toggle)
        self._measurement_plane = None
        self._sync_context_panels()

    def _build_selection_details(self):
        self.details_scroll = QtWidgets.QScrollArea(self.details_panel)
        self.details_scroll.setWidgetResizable(True)
        self.details_scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.details_layout.addWidget(self.details_scroll)
        self.selection_details = QtWidgets.QFrame(self.details_scroll)
        self.selection_details.setObjectName("selectionDetails")
        details = QtWidgets.QVBoxLayout(self.selection_details)
        details.setContentsMargins(10, 6, 10, 6)
        details.setSpacing(8)
        self.selection_tabs.add_to(details)
        self.details_placeholder = QtWidgets.QLabel("Select a path, plane, or layer.")
        self.details_placeholder.setWordWrap(True)
        details.addWidget(self.details_placeholder)
        self._build_pwv_dock()
        details.addWidget(self.pwv_dock)
        self.appearance_toggle = QtWidgets.QToolButton()
        self.appearance_toggle.setObjectName("browserAppearanceToggle")
        self.appearance_toggle.setText("Appearance")
        self.appearance_toggle.setCheckable(True)
        self.appearance_toggle.setArrowType(QtCore.Qt.RightArrow)
        self.appearance_toggle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.appearance_toggle.toggled.connect(self._toggle_selection_appearance)
        details.addWidget(self.appearance_toggle)
        details.addWidget(self.appearance_panel)
        details.addStretch(1)
        self.details_scroll.setWidget(self.selection_details)
        self._selection_details_timer = QtCore.QTimer(self)
        self._selection_details_timer.setSingleShot(True)
        self._selection_details_timer.timeout.connect(self._refresh_detail_controls)
        self._selection_details_key = None

    def _toggle_selection_appearance(self, checked):
        direction = QtCore.Qt.DownArrow if checked else QtCore.Qt.RightArrow
        self.appearance_toggle.setArrowType(direction)
        self.appearance_panel.setVisible(checked and bool(self._browser_selected_objects()))

    def _queue_detail_refresh(self):
        timer = getattr(self, "_selection_details_timer", None)
        if timer is not None and not timer.isActive():
            timer.start(0)

    def _refresh_detail_controls(self):
        show = (self._plane_edit_enabled or not self.btn_undo_plane.isHidden()
                or not self.btn_redo_plane.isHidden() or self._plane_jobs.is_running)
        self.plane_controls.setVisible(show)
        has_rows = not self.text_plane_info.title.isHidden() and bool(self.text_plane_info._row_labels)
        has_curve = not self.pwv_dock.isHidden() and self._analysis_mode() == "plane_curve"
        self.btn_plane_details.setVisible(has_rows and has_curve)
        expanded = self.btn_plane_details.isChecked()
        self.btn_plane_details.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.text_plane_info.rows.setVisible(has_rows and (not has_curve or expanded))
        duplicates = set()
        if has_rows and not self.pwv_dock.isHidden() and not self.label_pwv_status.pinned.isHidden():
            pinned = set(pinned_metric_keys(self.workspace))
            duplicates = {name for key, name, _, _ in PINNED_METRICS
                          if key in ('net_flow', 'peak_velocity') and key in pinned}
        self.text_plane_info.hide_duplicate_rows(duplicates)

    def _setup_layout_controls(self):
        grid = self.ortho_viewer.view_grid
        settings = QtCore.QSettings("PINGU", "PINGU")
        self.layout_lock = self.view_menu.addAction("Lock layout")
        self.layout_lock.setCheckable(True)
        self.layout_lock.setChecked(settings.value("layout/locked", False, type=bool))
        splitters = (self.workspace_splitter, self.image_splitter, grid.vertical, grid.lower)
        def lock(locked):
            for splitter in splitters:
                for index in range(1, splitter.count()):
                    splitter.handle(index).setEnabled(not locked)
            grid.locked = locked
            self.ortho_viewer._sync_display_panel()
            if not locked:
                self.ortho_viewer._sync_plane_view_order(force=True)
            settings.setValue("layout/locked", locked)
        self.layout_lock.toggled.connect(lock)
        lock(self.layout_lock.isChecked())
        self.view_menu.addAction("Reset layout", self._reset_layout)
        for name, splitter in (("workspace", self.workspace_splitter), ("image", self.image_splitter), ("slices", grid.vertical), ("lower", grid.lower)):
            state = settings.value("layout/" + name)
            if isinstance(state, QtCore.QByteArray):
                splitter.restoreState(state)
            splitter.splitterMoved.connect(
                lambda *_, widget=splitter, key=name: settings.setValue("layout/"+key, widget.saveState()))

    def _reset_layout(self):
        if self.layout_lock.isChecked():
            self.statusBar().showMessage("Unlock layout in View to reset the splitters.", 4000)
            return
        grid = self.ortho_viewer.view_grid
        if self.ortho_viewer._maximized_view is not None:
            self.ortho_viewer._toggle_maximized_view(self.ortho_viewer._maximized_view)
        default_order = ["axial", "coronal", "sagittal"]
        grid.set_order(default_order, emit=False)
        self.ortho_viewer._save_slice_order(default_order)
        self.workspace_splitter.setSizes([252, 1010, 422])
        self.image_splitter.setSizes([590,490])
        grid.vertical.setSizes([520,340])
        grid.lower.setSizes([360,360])
        settings = QtCore.QSettings("PINGU", "PINGU")
        for key in ("workspace", "image", "slices", "lower"):
            settings.remove("layout/" + key)

    def _select_workflow_page(self, key):
        if key == "input":
            key = "correction"
        for index in range(self.workflow_tabs.count()):
            if self._workflow_stage_key(index) == key:
                blocker = QtCore.QSignalBlocker(self.workflow_tabs)
                self.workflow_tabs.setCurrentIndex(index)
                del blocker
                self._on_workflow_stage_changed(index)
                return

    def _sync_workspace_docks(self, index):
        docks = {'segmentation': self.segmentation_dock, 'measurements': self.pwv_dock}
        if self.workspace_pages.currentWidget() is not self.workspace_page:
            if self._document_dock_state is None:
                self._document_dock_state = {key: dock.isVisible() for key, dock in docks.items()}
            for dock in docks.values():
                dock.hide()
        elif self._document_dock_state is not None:
            stage = self._workflow_stage_key()
            for key, dock in docks.items():
                allowed = stage == "correction" if key == "segmentation" else True
                dock.setVisible(self._document_dock_state.get(key, False) and allowed)
            self._document_dock_state = None

    def _build_review_menu(self):
        menu = self.review_menu = self.menuBar().addMenu("Review && Export")
        self.review_actions = {}
        def add(key, label, slot):
            action = menu.addAction(label)
            action.setObjectName(key)
            action.triggered.connect(slot)
            self.review_actions[key] = action
            return action
        add("report", "View QC Report", self._on_open_case_qc)
        add("checks", "Result completeness", self._toggle_stage_qc_panel).setCheckable(True)
        add("open", "Open results folder", self._on_open_results_folder)
        menu.addSeparator()
        add("html", "Analysis Report (HTML)…", self._on_export_analysis_report)
        add("qc", "QC Results (JSON)…", self._on_export_quality_report)
        add("positions", "Plane Coordinates (JSON)…", self._on_export_plane_coordinates)
        add("metrics", "Plane Measurements (JSON)…", self._on_export_plane_measurements)
        menu.addSeparator()
        add("exportVideos", "Metric Videos (MP4)…", self._on_export_videos)
        add("exportCurrentViewVideo", "Current 3D View (MP4)…", self._on_export_current_view_video)
        add("exportRotatingViewVideo", "Rotating 3D View (MP4)…",
            lambda: self._on_export_current_view_video(rotate=True))
        add("generateQCVideos", "QC Videos (MP4)…", self._on_generate_qc_videos)
        menu.aboutToShow.connect(self._refresh_review_menu)

    def _results_root(self):
        settings = QtCore.QSettings("PINGU", "PINGU")
        selected = settings.value("paths/results_root", "", type=str)
        if selected:
            return Path(selected).expanduser()
        documents = QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.DocumentsLocation)
        return Path(documents or Path.home() / "Documents") / "PINGU" / "Results"

    def _case_results_path(self, workspace=None):
        workspace = self.workspace if workspace is None else workspace
        if workspace.data_loaded and workspace.paths.output_dir:
            try:
                return Path(self.pipeline._output_dir(workspace, reserve=False))
            except OSError:
                return Path(workspace.paths.output_dir)
        return self._results_root()

    def _on_open_results_folder(self):
        target = self._case_results_path().resolve()
        if target.is_dir():
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(target)))

    def _select_case_export_path(self, title, filename, file_filter):
        from pingu.io.case_output import timestamped_export_path

        directory = self._case_results_path()
        default = timestamped_export_path(directory, filename)
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, title, default, file_filter)
        if not path:
            return ""
        path = Path(path)
        suffix = Path(filename).suffix
        if path.suffix.lower() != suffix:
            path = path.with_name(path.name + suffix)
        if path.parent.resolve() == directory.resolve():
            try:
                parent = Path(self.pipeline._output_dir(self.workspace))
            except OSError as exc:
                self._record_export_result(filename, exc)
                self._show_blocking_error(f"Unable to write to the results folder: {exc}", title=title)
                return ""
            path = parent / path.name
            self._refresh_review_menu()
        return str(path)

    def _on_choose_results_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Choose Default Results Folder",
                                                            str(self._results_root()))
        if folder:
            QtCore.QSettings("PINGU", "PINGU").setValue("paths/results_root", folder)
            self._refresh_review_menu()
            self.statusBar().showMessage("Results folder set for newly opened cases.", 6000)

    def _refresh_review_menu(self):
        from pingu.core.plane_state import selected_metric
        if not hasattr(self, "review_actions"):
            return
        ws = self.workspace
        for action in self.review_actions.values():
            action.setEnabled(ws.data_loaded)
        self.review_actions["positions"].setEnabled(ws.data_loaded and bool(ws.planes))
        total = len(ws.planes)
        current = sum(bool(selected_metric(ws, i)) for i in range(total))
        metrics = self.review_actions["metrics"]
        metrics.setEnabled(bool(current))
        incomplete = current < total
        metrics.setText(f"Plane Measurements (JSON)…  {current}/{total} current" if incomplete
                        else "Plane Measurements (JSON)…")
        metrics.setStatusTip("Only current measurements are exported. Run Basic metrics to update the rest."
                             if incomplete else "Export all current plane measurements.")

        folder = self._case_results_path()
        self.review_actions["open"].setStatusTip(str(folder))
        self.review_actions["open"].setEnabled(ws.data_loaded and folder.is_dir())
        return current

    def _build_browser_tools(self, layout):
        row = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel('Browser')
        title.setObjectName('browserTitle')
        row.addWidget(title, 1)
        self.btn_browser_add_plane = QtWidgets.QToolButton()
        self.btn_browser_add_plane.setText('+ Add plane')
        self.btn_browser_add_plane.setPopupMode(QtWidgets.QToolButton.MenuButtonPopup)
        self.btn_browser_add_plane.clicked.connect(lambda: self._add_plane_from_browser(2))
        menu = QtWidgets.QMenu(self.btn_browser_add_plane)
        for label, index in [('After previous plane', 2), ('At cursor', 0), ('On selected path', 1)]:
            action = menu.addAction(label)
            action.triggered.connect(lambda checked=False, source=index: self._add_plane_from_browser(source))
        coordinates = menu.addAction('At coordinates…')
        coordinates.triggered.connect(self._add_plane_at_coordinates)
        offset_widget = QtWidgets.QWidget(menu)
        offset_layout = QtWidgets.QHBoxLayout(offset_widget)
        offset_layout.addWidget(QtWidgets.QLabel('Normal offset'))
        self.spin_next_plane_offset = QtWidgets.QDoubleSpinBox()
        self.spin_next_plane_offset.setRange(.1, 1000.)
        self.spin_next_plane_offset.setDecimals(1)
        self.spin_next_plane_offset.setSuffix(' mm')
        self.spin_next_plane_offset.setValue(self._next_plane_offset())
        self.spin_next_plane_offset.valueChanged.connect(lambda value:
            self.workspace.render_settings.setdefault('plane_editing', {}).update(normal_offset_mm=float(value)))
        offset_layout.addWidget(self.spin_next_plane_offset)
        offset_action = QtWidgets.QWidgetAction(menu)
        offset_action.setDefaultWidget(offset_widget)
        menu.addSeparator()
        menu.addAction(offset_action)
        button = self.btn_browser_add_plane
        button.setMenu(menu)
        button.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        button.customContextMenuRequested.connect(lambda point: menu.exec(button.mapToGlobal(point)))
        row.addWidget(self.btn_browser_add_plane)
        self.browser_options_button = QtWidgets.QToolButton()
        self.browser_options_button.setText('…')
        self.browser_options_button.setToolTip('Browser options')
        self.browser_options_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        row.addWidget(self.browser_options_button)
        self.btn_measurements = QtWidgets.QPushButton('Measurements', self._browser_parking)
        self.btn_measurements.clicked.connect(lambda: self._show_measurements())
        layout.addLayout(row)
        bar = QtWidgets.QHBoxLayout()
        bar.setSpacing(4)
        self.layer_buttons = {}
        for key, text in (("planes", "Planes"), ("paths", "Paths"), ("pathlines", "Traces")):
            button = QtWidgets.QToolButton()
            button.setText(text)
            button.setAccessibleName("Toggle all " + key)
            button.setCheckable(True)
            button.setEnabled(False)
            button.clicked.connect(lambda checked, group=key: self._set_render_category_visibility(group, checked))
            button.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
            self.layer_buttons[key] = button
            bar.addWidget(button)
        layout.addLayout(bar)

    def _add_plane_from_browser(self, source):
        self.combo_plane_add_source.setCurrentIndex(source)
        self._add_manual_plane()
        self._sync_context_panels()

    def _show_measurements(self, mode=None):
        if mode is not None:
            index = self.combo_analysis_mode.findData(mode)
            if index >= 0:
                self.combo_analysis_mode.setCurrentIndex(index)
        if self.workspace_pages.currentWidget() is self.workspace_page:
            self.pwv_dock.show()
        elif self._document_dock_state is not None:
            self._document_dock_state['measurements'] = True
        self._refresh_analysis_panel()

    def _on_browser_select(self):
        self._apply_browser_selection()
        self._sync_context_panels()

    def _sync_context_panels(self):
        if not hasattr(self, 'selection_details'):
            return
        self.btn_browser_add_plane.setEnabled(bool(self.workspace.data_loaded) and not self._plane_edit_enabled and self._edit_mode is None)
        items = self.tree_objects.selectedItems()
        self.btn_delete_obj.setEnabled(bool(items) and not self._plane_edit_enabled and self._edit_mode is None)
        current = self.tree_objects.currentItem()
        item = current if current in items else (items[0] if items else None)
        if item is None:
            self._selection_details_key = None
            self._measurement_plane = None
            self.selection_tabs.hide()
            self.appearance_toggle.hide()
            self.appearance_panel.hide()
            self.details_placeholder.show()
            if self._analysis_mode() == "plane_curve":
                self.pwv_dock.hide()
            return
        self.details_placeholder.hide()
        plane = int(self._selected_plane_index)
        node = item.data(0, int(QtCore.Qt.UserRole)+1)
        single = len(items) == 1
        has_plane = (0 <= plane < len(self.workspace.planes) and bool(items)
                     and all((self.workspace.scene_objects.get(row.data(0, QtCore.Qt.UserRole)) is not None
                              and self.workspace.scene_objects[row.data(0, QtCore.Qt.UserRole)].kind == ObjectKind.PLANE)
                             for row in items))
        has_path = single and (self.workspace.selected_path_index >= 0 or node in {'path', 'path_reference'})
        if has_plane:
            self.selection_tabs.setCurrentIndex(0)
            information = self.text_plane_info
        elif has_path:
            self.selection_tabs.setCurrentIndex(1)
            information = self.text_path_info
        else:
            self.selection_tabs.setCurrentIndex(2)
            information = self.text_layer_info
            objects = self._browser_selected_objects()
            title = item.text(0) if single else f'{len(objects)} layers selected'
            if not single:
                subtitle = ''
            elif item.data(0, QtCore.Qt.UserRole) is None:
                subtitle = f'{len(objects)} layers'
            elif objects and objects[0].kind == ObjectKind.SEGMENTATION:
                subtitle = 'Segmentation'
            elif objects and objects[0].kind == ObjectKind.METRIC:
                subtitle = 'Metric layer'
            else:
                subtitle = ''
            information.set_summary(title, subtitle, [], '', plain_text=title)
        information.header_layout.addWidget(self.btn_measurements)
        self.selection_tabs.show()
        key = tuple(self._browser_view_key(selected) for selected in items)
        changed = key != self._selection_details_key
        if changed:
            self._selection_details_key = key
            self.appearance_toggle.setChecked(not (has_plane or has_path))
        self.appearance_toggle.setVisible(bool(self._browser_selected_objects()))
        self._refresh_layer_appearance(self._browser_selected_objects())
        self._toggle_selection_appearance(self.appearance_toggle.isChecked())
        identity = (id(self.workspace.planes[plane]), plane) if has_plane else None
        if identity is not None and identity != getattr(self, '_measurement_plane', None):
            self._show_measurements('plane_curve')
        elif identity is None and self._measurement_plane is not None and self._analysis_mode() == "plane_curve":
            self.pwv_dock.hide()
        self.btn_measurements.setVisible((has_plane or has_path) and self.pwv_dock.isHidden())
        self._measurement_plane = identity
        self._queue_detail_refresh()

    def _refresh_layer_appearance(self, objects):
        if not hasattr(self, 'appearance_panel'):
            return
        self.appearance_toggle.setVisible(bool(objects))
        self.appearance_panel.setVisible(bool(objects) and self.appearance_toggle.isChecked())
        if not objects:
            return
        obj = objects[0]
        scalar = all(bool(item.scalars) or item.data_key == 'pcmra_volume' or self.scene.is_content_render(item) for item in objects)
        categorical = any(item.kind == ObjectKind.SEGMENTATION for item in objects)
        solid = all(not item.scalars and item.data_key != 'pcmra_volume' and not self.scene.is_content_render(item) for item in objects)
        for control, visible in ((self.layer_cmap, scalar and not categorical),
                                 (self.layer_color, solid), (self.layer_colorbar_row, scalar)):
            control.setVisible(visible)
            label = self.appearance_form.labelForField(control)
            if label is not None:
                label.setVisible(visible)
        blocker = QtCore.QSignalBlocker(self.layer_cmap)
        if self.layer_cmap.findText(str(obj.cmap)) < 0:
            self.layer_cmap.addItem(str(obj.cmap))
        self.layer_cmap.setCurrentText(str(obj.cmap))
        del blocker
        blocker = QtCore.QSignalBlocker(self.layer_scalar_bar)
        self.layer_scalar_bar.setChecked(all(item.show_scalar_bar for item in objects))
        del blocker
        color = QtGui.QColor(str(obj.color or '#ffffff'))
        swatch = QtGui.QPixmap(12, 12)
        swatch.fill(color if color.isValid() else QtCore.Qt.transparent)
        self.layer_color.setIcon(QtGui.QIcon(swatch))
        planes_selected = any(item.kind == ObjectKind.PLANE for item in objects)
        self.plane_display_controls.setVisible(planes_selected)
        if planes_selected:
            self._sync_plane_display_controls()
        self._queue_detail_refresh()

    def _set_layer_cmap(self, value):
        if not self.scene:
            return
        for obj in self._browser_selected_objects():
            if self.scene.is_content_render(obj):
                self.scene.update_content_render(obj.uid, cmap=value)
            elif obj.scalars or obj.data_key == 'pcmra_volume':
                obj.cmap = value
                if obj.data_key == "streamlines_live":
                    from copy import deepcopy
                    from pingu.rendering.style import render_style_settings
                    styles = deepcopy(render_style_settings(self.workspace))
                    styles["metrics"].setdefault("streamlines", {})["cmap"] = value
                    self.workspace.render_settings["render_style_cfg"] = styles
                if obj.data_key.startswith("pathline_"):
                    index = int(obj.data_key.rsplit("_", 1)[-1])
                    self.workspace.render_settings.setdefault("pathline_cmaps", {})[self.workspace.planes[index].plane_id] = value
                self.scene.readd_object(obj, refresh_scalar_bar=False)
        self.scene.render_all()
        self._refresh_content_render_controls()

    def _set_layer_scalar_bar(self, checked):
        if not self.scene:
            return
        for obj in self._browser_selected_objects():
            obj.show_scalar_bar = bool(checked)
            self.scene.apply_object_properties(obj, render=False)
        self.scene.render_all()

    def _choose_layer_color(self):
        objects = [obj for obj in self._browser_selected_objects() if not obj.scalars]
        if not objects:
            return
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(str(objects[0].color)), self, 'Layer color')
        if not color.isValid():
            return
        for obj in objects:
            if obj.data_key.startswith('pathline_') and obj.data_key.rsplit('_', 1)[-1].isdigit():
                self._set_pathline_color(int(obj.data_key.rsplit('_', 1)[-1]), color.name())
            else:
                obj.color = color.name()
                self.scene.apply_object_properties(obj, render=False)
        self.scene.render_all()
        self._refresh_layer_appearance(objects)

    def _build_timeline(self, parent):
        grp = QtWidgets.QFrame()
        grp.setObjectName("cardiacTimeline")
        tl = QtWidgets.QHBoxLayout(grp)
        tl.setContentsMargins(6, 3, 6, 3)
        self.btn_prev = QtWidgets.QPushButton()
        self.btn_prev.setIcon(standard_icon(self, "SP_MediaSkipBackward"))
        self.btn_prev.setToolTip("Previous frame")
        self.btn_prev.clicked.connect(self._on_prev_frame)
        self.btn_play = QtWidgets.QPushButton()
        self.btn_play.setIcon(standard_icon(self, "SP_MediaPlay"))
        self.btn_play.setToolTip("Play")
        self.btn_play.clicked.connect(self._toggle_playback)
        self.btn_next = QtWidgets.QPushButton()
        self.btn_next.setIcon(standard_icon(self, "SP_MediaSkipForward"))
        self.btn_next.setToolTip("Next frame")
        self.btn_next.clicked.connect(self._on_next_frame)
        self.slider_t = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider_t.setRange(0, 0)
        self.slider_t.setTracking(True)
        self.slider_t.valueChanged.connect(self._on_t_changed)
        self.slider_t.sliderReleased.connect(self._finish_timeline_scrub)
        self.lab_t = QtWidgets.QLabel("Phase 0 · 0 phases")
        self.lab_t.setAlignment(QtCore.Qt.AlignCenter)
        self.lab_t.setMinimumWidth(32)
        self.spin_fps = QtWidgets.QDoubleSpinBox()
        self.spin_fps.setRange(0.5, 100.0)
        self.spin_fps.setDecimals(1)
        self.spin_fps.setSingleStep(1.0)
        self.spin_fps.setValue(10.0)
        self.spin_fps.setSuffix(" fps")
        self.spin_fps.setAlignment(QtCore.Qt.AlignCenter)
        self.spin_fps.setMinimumWidth(114)
        self.spin_fps.setAccessibleName("Playback FPS")
        self.spin_fps.setToolTip("Target playback FPS. Actual FPS depends on the visible scene; one acquired phase is shown per frame.")
        self.lab_playback_performance = QtWidgets.QLabel("Render: --")
        self.lab_playback_performance.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        self.lab_playback_performance.setMinimumWidth(180)
        self.lab_playback_performance.setToolTip("Rolling time spent updating the timeline scene and slice views, plus effective playback FPS.")
        for w in (self.btn_prev, self.btn_play, self.btn_next):
            w.setProperty("role", "icon")
            w.setAccessibleName(w.toolTip())
            tl.addWidget(w)
        tl.addWidget(self.slider_t, 1)
        tl.addWidget(self.lab_t)
        playback = QtWidgets.QToolButton()
        playback.setText("Playback")
        playback.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        menu = QtWidgets.QMenu(playback)
        settings = QtWidgets.QWidget(menu)
        options = QtWidgets.QVBoxLayout(settings)
        options.addWidget(QtWidgets.QLabel("Target playback rate"))
        options.addWidget(self.spin_fps)
        options.addWidget(self.lab_playback_performance)
        choice = QtWidgets.QWidgetAction(menu)
        choice.setDefaultWidget(settings)
        menu.addAction(choice)
        playback.setMenu(menu)
        tl.addWidget(playback)
        parent.addWidget(grp)

    def _refresh_timeline(self):
        T = max(1, self.workspace.time_count())
        self.slider_t.blockSignals(True)
        self.slider_t.setMaximum(T - 1)
        self.slider_t.setValue(self.workspace.current_t)
        self.slider_t.blockSignals(False)
        self._show_timeline_phase(self.workspace.current_t)

    def _show_timeline_phase(self, phase):
        self.lab_t.setText(f"Phase {int(phase) + 1}/{self.workspace.time_count()}")

    def _on_t_changed(self, v):
        self._show_timeline_phase(v)
        self._pending_timeline_value = int(v)
        if not self._timeline_scrub_timer.isActive():
            self._timeline_scrub_timer.start()

    def _apply_pending_timeline_value(self, final=False):
        if self._pending_timeline_value is None:
            if final:
                self._refresh_phase_details()
            return
        value = int(self._pending_timeline_value)
        self._pending_timeline_value = None
        self.workspace.current_t = value
        self._refresh_timeline()
        self._refresh_time_views()
        if final or (not self.slider_t.isSliderDown() and not self._keyboard_navigation_active):
            self._refresh_phase_details()

    def _queue_keyboard_time_step(self, delta):
        count = int(self.workspace.time_count())
        if count <= 1 or self._pipeline_thread is not None:
            return
        if self._play_timer.isActive():
            self._on_pause(stepping=True)
        self._keyboard_navigation_active = True
        base = self.workspace.current_t if self._pending_timeline_value is None else self._pending_timeline_value
        self._pending_timeline_value = (int(base) + int(delta)) % count
        self._show_timeline_phase(self._pending_timeline_value)
        if not self._timeline_scrub_timer.isActive():
            self._timeline_scrub_timer.start()

    def _finish_keyboard_time_step(self):
        if not self._keyboard_navigation_active:
            return
        self._keyboard_navigation_active = False
        self._finish_timeline_scrub()

    def _finish_timeline_scrub(self):
        self._timeline_scrub_timer.stop()
        self._apply_pending_timeline_value(final=True)

    def _on_ortho_time_step(self, delta):
        if int(delta) < 0:
            self._on_prev_frame()
        elif int(delta) > 0:
            self._on_next_frame()

    def _on_prev_frame(self):
        self._step_frame(-1)

    def _on_next_frame(self):
        self._step_frame(1)

    def _step_frame(self, delta):
        self.workspace.current_t = (self.workspace.current_t + delta) % max(1, self.workspace.time_count())
        self._refresh_timeline()
        self._refresh_time_views()
        self._refresh_phase_details()

    def _refresh_phase_details(self):
        self._refresh_segmentation_ui()
        self._refresh_selection_details()

    def _refresh_time_views(self):
        with getattr(self.scene, "render_batch", nullcontext)():
            self.scene.update_time(self.workspace.current_t)
            self.ortho_viewer.refresh(update_plane=False)
            self._refresh_render_range_control()
        move_phase_cursor(self)

    def _toggle_playback(self):
        if self.ortho_viewer._playback_active:
            self._on_pause()
        else:
            self._on_play()

    def _show_playback_action(self, playing):
        self.btn_play.setIcon(standard_icon(self, "SP_MediaPause" if playing else "SP_MediaPlay"))
        self.btn_play.setToolTip("Pause" if playing else "Play")
        self.btn_play.setAccessibleName(self.btn_play.toolTip())

    def _on_play(self):
        if self.workspace.time_count() <= 1:
            return
        pending = self.scene.unprepared_visible_layers()
        if pending:
            self.log(f"Playback needs complete frames for {', '.join(pending)}. Regenerate the affected layer.")
            self.statusBar().showMessage("Regenerate unfinished 3D layers before playback.", 8000)
            return
        self._playback_frame_times_ms.clear()
        self._playback_render_times_ms.clear()
        self._playback_last_tick_started_at = None
        self.lab_playback_performance.setText("Render: --")
        self.scene.set_playback_active(True)
        self.ortho_viewer.set_playback_active(True)
        self._show_playback_action(True)
        self._play_timer.start(0)

    def _on_pause(self, *, stepping=False):
        self._play_timer.stop()
        self._playback_last_tick_started_at = None
        self.scene.set_playback_active(False)
        self.ortho_viewer.set_playback_active(False)
        self._show_playback_action(False)
        self.ortho_viewer.refresh()
        if not stepping:
            self._refresh_segmentation_ui()
            self._refresh_selection_info()

    def _on_play_tick(self):
        T = self.workspace.time_count()
        if T <= 1:
            return
        tick_started_at = time.perf_counter()
        if self._playback_last_tick_started_at is not None:
            self._playback_frame_times_ms.append(
                (tick_started_at - self._playback_last_tick_started_at) * 1000.0
            )
        self._playback_last_tick_started_at = tick_started_at
        self.workspace.current_t = (self.workspace.current_t + 1) % T
        self._refresh_timeline()
        with getattr(self.scene, "render_batch", nullcontext)():
            self.scene.update_time(self.workspace.current_t)
            self.ortho_viewer.refresh(update_plane=False)
            self._refresh_render_range_control()
        move_phase_cursor(self)
        render_elapsed_ms = (time.perf_counter() - tick_started_at) * 1000.0
        self._playback_render_times_ms.append(render_elapsed_ms)
        average_render_ms = sum(self._playback_render_times_ms) / len(self._playback_render_times_ms)
        if self._playback_frame_times_ms:
            average_frame_ms = sum(self._playback_frame_times_ms) / len(self._playback_frame_times_ms)
            fps = 1000.0 / max(average_frame_ms, 1e-6)
            self.lab_playback_performance.setText(f"Render: {average_render_ms:.0f} ms | {fps:.1f} fps")
        else:
            self.lab_playback_performance.setText(f"Render: {average_render_ms:.0f} ms")

        frame_interval_ms = 1000.0 / self.spin_fps.value()
        delay_ms = max(0, int(round(frame_interval_ms - render_elapsed_ms)))
        if self.scene is not None and self._play_timer.isSingleShot():
            self._play_timer.start(delay_ms)
