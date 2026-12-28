from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import contextmanager
import copy
import html
import traceback

from PySide6 import QtCore, QtGui, QtWidgets
import numpy as np

from pingu.core.plane_state import selected_metric, workspace_signature
from pingu.quality.completeness import valid_samples
from pingu.quality import build_quality_report, save_quality_report
from pingu.runtime.tasks import TaskCancelled
from pingu.ui.panels.browser import _BROWSER_PATH_INDEX_ROLE
from pingu.ui.theme import SemanticButtonBox, interface_accent, interface_icon, theme_colors


def _quality_state_key(ws):
    rows = []
    for index, plane in enumerate(ws.planes):
        metric = selected_metric(ws, index, current_only=False) or {}
        rows.append((plane.display_name, tuple(valid_samples(metric, ws.time_count())),
                     metric.get("net_netflow_signed_mL_beat", metric.get("netflow_mL_beat"))))
    return (workspace_signature(ws), repr(ws.pipeline.errors), tuple(ws.pipeline.completed.items()),
            tuple(ws.pipeline.skipped.items()), repr(rows), repr(ws.pwv_params.to_dict()),
            tuple(ws.derived_params.selected_families), repr(ws.input_state.metadata.get("stale_metric_families")))



def _case_report_key(ws):
    from pingu.reports.media import review_signature
    return (*_quality_state_key(ws), review_signature(ws))


_EXPORT_LABELS = {
    "analysis_report.html": "Analysis report",
    "quality_report.json": "QC JSON",
    "plane_positions.json": "Plane coordinates",
    "plane_metrics.json": "Plane measurements",
    "current_view": "Current view video",
    "qc_report": "View QC Report",
    "qc_videos": "QC Videos",
    "metric_videos": "Metric Videos",
}


def _export_error(kind, error):
    if isinstance(error, dict):
        error = ", ".join(f"{key}: {value}" for key, value in error.items())
    return {"label": _EXPORT_LABELS[kind], "message": str(error) or type(error).__name__}


class ReviewMixin:
    def _record_export_result(self, kind, error=None):
        if not self.workspace.data_loaded or isinstance(error, TaskCancelled):
            return
        if kind.startswith("current_view_"):
            kind = "current_view"
        errors = self.workspace.pipeline.errors
        key = "export." + kind
        if error is None or error == {}:
            errors.pop(key, None)
        else:
            errors[key] = _export_error(kind, error)
        self._schedule_result_check()

    @contextmanager
    def _report_attempt(self, kind):
        ws = self.workspace
        key = "export." + kind
        previous = ws.pipeline.errors.pop(key, None)
        try:
            yield
        except TaskCancelled:
            if previous is not None:
                ws.pipeline.errors[key] = previous
            raise
        except Exception as exc:
            ws.pipeline.errors[key] = _export_error(kind, exc)
            raise
        finally:
            if self.workspace is ws:
                self._schedule_result_check()

    def _capture_report_images(self):
        images = []
        ws = self.workspace
        signature = workspace_signature(ws)
        camera = copy.deepcopy(self.plotter.camera_position)
        preview = self.scene._interaction_preview_active
        def encoded(qimage):
            buffer = QtCore.QBuffer()
            buffer.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
            qimage.save(buffer, "PNG")
            return bytes(buffer.data().toBase64()).decode("ascii")
        try:
            self.scene.set_interaction_preview(False, render=False)
            self.plotter.view_isometric(render=False)
            self.scene.request_render()
            self.scene.flush_render()
            image = self.plotter.screenshot(return_img=True)
            image = np.ascontiguousarray(image[:, :, :3])
            qimage = QtGui.QImage(image.data, image.shape[1], image.shape[0], image.strides[0], QtGui.QImage.Format.Format_RGB888).copy()
            images.append({"mime": "image/png", "data_base64": encoded(qimage), "plane_id": None,
                "phase": ws.current_t, "camera": str(self.plotter.camera_position),
                "caption": "3D view at the displayed phase",
                "dependency_signature": signature})
            index = self.ortho_viewer._selected_plane_idx
            if index is not None and 0 <= index < len(ws.planes):
                images.append({"mime": "image/png", "data_base64": encoded(self.ortho_viewer.slice_views["axial"].grab().toImage()),
                    "plane_id": ws.planes[index].plane_id, "phase": ws.current_t,
                    "caption": f"Selected plane {index} cross section and displayed contour", "dependency_signature": signature})
        finally:
            self.plotter.camera_position = camera
            self.scene.set_interaction_preview(preview, render=False)
            self.scene.request_render()
            self.scene.flush_render()
        return images

    def _on_export_analysis_report(self):
        from pingu.reports.snapshot import build_report_snapshot, save_report_html
        if self._pipeline_running_guard("exporting an analysis report") or not self.workspace.data_loaded:
            return
        path = self._select_case_export_path("Export Analysis Report", "analysis_report.html", "HTML (*.html)")
        if not path:
            return
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("Report sections")
        layout = QtWidgets.QVBoxLayout(dialog)
        layout.addWidget(QtWidgets.QLabel("The report always includes result counts and data sources."))
        options = {}
        for key, label in (("metrics", "Metrics"), ("curves", "Flow curves"), ("images", "3D view and selected-plane image"),
                           ("qc", "Processing details and plane placement rules"), ("methods", "Parameters and methods"),
                           ("videos", "Rotation and playback videos")):
            box = QtWidgets.QCheckBox(label)
            box.setChecked(True)
            layout.addWidget(box)
            options[key] = box
        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        self._on_pause()
        workspace = self.workspace
        try:
            with self._report_attempt("analysis_report.html"):
                quality_key = _quality_state_key(workspace)
                quality_report = self._refresh_quality_panel(for_export=True)
                sections = [key for key, box in options.items() if box.isChecked()]
                images = self._capture_report_images() if "images" in sections else []
                prepared_pathlines = self.scene.prepared_report_pathlines() if self.scene is not None and "images" in sections else {}

                def export(progress, _log):
                    progress({"stage": "report", "message": "Preparing the analysis report…"})
                    snapshot = build_report_snapshot(workspace, images=images, include_spatial="images" in sections,
                                                     quality_report=quality_report, _prepared_pathlines=prepared_pathlines)
                    if quality_key != _quality_state_key(workspace):
                        raise RuntimeError("Results changed while creating the report. Export again.")
                    return save_report_html(snapshot, path, sections=sections)

                self._run_modal_task("Export analysis report", "Writing a self-contained HTML report…", export)
            self.log("Analysis report exported: "+path)
            self._open_report_file(path)
        except TaskCancelled:
            self.log("Report export cancelled.")
        except Exception as exc:
            self.log(f"REPORT EXPORT ERROR: {type(exc).__name__}: {exc}")

    def _build_review_params(self):
        self._build_review_menu()
        panel = QtWidgets.QFrame()
        panel.setObjectName("resultCompleteness")
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(9)
        layout.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Quick QC")
        title.setObjectName("completenessTitle")
        header.addWidget(title)
        header.addStretch()
        self.flow_toggle = QtWidgets.QToolButton()
        self.flow_toggle.setObjectName("flowDetails")
        self.flow_toggle.setText("Flow details")
        self.flow_toggle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.flow_toggle.setCheckable(True)
        self.flow_toggle.setArrowType(QtCore.Qt.RightArrow)
        self.flow_toggle.toggled.connect(self._toggle_flow_details)
        self.flow_toggle.hide()
        header.addWidget(self.flow_toggle)
        layout.addLayout(header)
        rule = QtWidgets.QFrame()
        rule.setObjectName("completenessRule")
        rule.setFixedHeight(1)
        layout.addWidget(rule)
        self.result_rows = QtWidgets.QVBoxLayout()
        layout.addLayout(self.result_rows)
        self.flow_report_summary_label = QtWidgets.QLabel()
        self.flow_report_summary_label.setWordWrap(True)
        self.flow_report_summary_label.hide()
        layout.addWidget(self.flow_report_summary_label)
        self.flow_report_tree = QtWidgets.QTreeWidget()
        self.flow_report_tree.setHeaderLabels(["Vessel / Path", "Level", "Flow & Velocity (mean ± SD)", "Consistency"])
        self.flow_report_tree.setAlternatingRowColors(True)
        self.flow_report_tree.header().setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        self.flow_report_tree.setMinimumHeight(210)
        self.flow_report_tree.hide()
        layout.addWidget(self.flow_report_tree)
        layout.addStretch()
        self.btn_view_qc_report = QtWidgets.QPushButton("View QC Report")
        self.btn_view_qc_report.setObjectName("completenessReport")
        self.btn_view_qc_report.setIcon(interface_icon("document", interface_accent("geometry", self)))
        self.btn_view_qc_report.clicked.connect(self.review_actions["report"].trigger)
        layout.addWidget(self.btn_view_qc_report)
        self.review_panel.setWidget(panel)

    def _toggle_flow_details(self, expanded):
        self.flow_toggle.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.flow_report_summary_label.setVisible(expanded)
        self.flow_report_tree.setVisible(expanded)
        self._fit_completeness_panel()

    def _fit_completeness_panel(self):
        if self.review_panel.isHidden():
            return
        panel = self.review_panel.widget()
        panel.layout().activate()
        height = self.mid_splitter.height() - self.mid_splitter.handleWidth()
        preferred = max(panel.sizeHint().height(), panel.heightForWidth(self.mid_splitter.width()))
        desired = min(preferred + 6, int(height * .62))
        self.mid_splitter.setSizes([height - desired, desired])

    def _set_completeness_visible(self, visible):
        self.review_actions["checks"].setChecked(visible)
        self.mid_splitter.widget(1).setVisible(visible)
        self.review_panel.setVisible(visible)
        if visible:
            self._fit_completeness_panel()
        else:
            self.flow_toggle.setChecked(False)

    def _toggle_stage_qc_panel(self):
        if not self.review_panel.isHidden():
            self._set_completeness_visible(False)
            return
        if not self.workspace.data_loaded:
            self._set_completeness_visible(False)
            return
        if self._qc_busy():
            self._show_completeness_message("Finish the current task or edit to check results.")
        elif self._last_quality_report is None or self._stage_qc_key != _quality_state_key(self.workspace):
            self._refresh_quality_panel()
        self._set_completeness_visible(True)

    def _qc_busy(self):
        return bool(self._pipeline_thread or self._pathline_thread or self._edit_mode or self._plane_edit_session
                    or self._plane_jobs.is_running or self.ortho_viewer._roi_transaction is not None)

    def _schedule_result_check(self):
        if not self.workspace.data_loaded or self._qc_busy():
            self.stage_qc_button.hide()
            if not self.workspace.data_loaded:
                self._set_completeness_visible(False)
            elif not self.review_panel.isHidden() and self._last_quality_report is not None:
                self._show_completeness_message("Finish the current task or edit to check results.")
        if not self._stage_qc_timer.isActive() and self.workspace.data_loaded:
            self._stage_qc_timer.start(200)

    def _refresh_stage_qc(self):
        from concurrent.futures import ThreadPoolExecutor

        ws = self.workspace
        if not ws.data_loaded or self._qc_busy():
            self.stage_qc_button.hide()
            return
        key = _quality_state_key(ws)
        future = self._stage_qc_future
        if future is not None:
            if not future.done():
                self._stage_qc_timer.start(200)
                return
            self._stage_qc_future = None
            if self._stage_qc_future_key == key:
                try:
                    self._display_quality_report(future.result(), key)
                except Exception:
                    self._quality_error()
                return
        if self._stage_qc_key == key and self._last_quality_report is not None:
            self._update_completeness_button(self._last_quality_report["completeness"])
            return
        self.stage_qc_button.hide()
        if not self.review_panel.isHidden():
            self._show_completeness_message("Checking results…")
        if self._stage_qc_executor is None:
            self._stage_qc_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="PINGU-QC")
        self._stage_qc_future_key = key
        self._stage_qc_future = self._stage_qc_executor.submit(
            build_quality_report, ws.copy_for_task(), dependency_signature=key[0])
        self._stage_qc_timer.start(200)

    def _update_completeness_button(self, state):
        button = self.stage_qc_button
        status = state["status"]
        if status not in {"missing", "failed"} or not self.workspace.data_loaded or self._qc_busy():
            button.hide()
            return
        issues = state["issues"]
        failed = status == "failed"
        count = sum(row["status"] == status for row in issues)
        label = f"{count} {status}" if count else status.capitalize()
        button.setText(f"Quick QC · {label}")
        color = theme_colors(self)["danger"] if failed else interface_accent("review", self)
        button.setStyleSheet(f"color: {color};")
        button.setIcon(interface_icon("incomplete", color))
        button.setToolTip("Quick QC" + "".join(
            f"\n{item['title']} — {item['summary']}" for item in issues[:8]))
        button.show()

    def _clear_result_rows(self):
        while self.result_rows.count():
            widget = self.result_rows.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()

    def _show_completeness_message(self, message):
        self._last_quality_report = None
        self._clear_result_rows()
        self.flow_toggle.setChecked(False)
        self.flow_toggle.hide()
        label = QtWidgets.QLabel(message)
        label.setWordWrap(True)
        self.result_rows.addWidget(label)

    def _completeness_count(self, title, value, total):
        row = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QtWidgets.QLabel(title))
        layout.addStretch()
        count = QtWidgets.QLabel(f"{value} / {total}")
        count.setObjectName("completenessCount")
        if value < total:
            count.setStyleSheet("color: " + interface_accent("review", self))
        layout.addWidget(count)
        self.result_rows.addWidget(row)

    def _completeness_issue(self, issue):
        index = issue.get("plane_index")
        phases = issue.get("phases") or []
        title = html.escape(issue["title"])
        details = "\n".join(s for s in (issue["summary"], issue["action"]) if s)
        linked = index is not None and 0 <= index < len(self.workspace.planes)
        if linked:
            name = html.escape(issue.get("plane") or self.workspace.planes[index].display_name or f"Plane {index + 1}")
            if phases:
                phase_links = ", ".join(f'<a href="{phase}">{phase}</a>' for phase in phases)
                if len(phases) == 1:
                    title = f'<a href="{phases[0]}">{name} · Phase {phases[0]}/{self.workspace.time_count()}</a> — Missing sample'
                else:
                    title = f"{name} · Missing phases {phase_links}"
            else:
                title = f'<a href="0">{title}</a>'
        color = theme_colors()["danger"] if issue["status"] == "failed" else interface_accent("review", self)
        label = QtWidgets.QLabel()
        label.setTextFormat(QtCore.Qt.RichText)
        label.setText(f'<style>a {{ color:{color}; }}</style><span style="color:{color};font-weight:600">{title}</span>')
        label.setWordWrap(True)
        label.setToolTip(details)
        label.setAccessibleDescription(details)
        if linked:
            label.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
            label.linkActivated.connect(lambda phase: self._locate_missing_result(index, int(phase)))
        self.result_rows.addWidget(label)
        if not phases and details:
            reason = QtWidgets.QLabel(details)
            reason.setTextFormat(QtCore.Qt.PlainText)
            reason.setWordWrap(True)
            self.result_rows.addWidget(reason)

    def _locate_missing_result(self, index, phase):
        if self._qc_busy() or self._last_quality_report is None or self._stage_qc_key != _quality_state_key(self.workspace):
            self._schedule_result_check()
            self.statusBar().showMessage("Results changed. Select the updated entry.", 5000)
            return
        self._on_pause()
        if self._workflow_stage_key() != "hemodynamics":
            self._select_workflow_page("hemodynamics")
            self._set_completeness_visible(True)
        uid = self._find_uid_by_indexed_data_key("plane", index)
        if uid is None:
            self.statusBar().showMessage("This plane is no longer in the Browser.", 5000)
            return
        self._select_browser_item_by_uid(uid)
        self._on_browser_select()
        self._show_measurements("plane_curve")
        if phase:
            self.slider_t.setValue(phase - 1)
            self._finish_timeline_scrub()
        self.details_scroll.verticalScrollBar().setValue(0)

    def _quality_error(self):
        self.stage_qc_button.hide()
        self._show_completeness_message("Unable to check results. See Log.")
        self.log(f"QC ERROR: {traceback.format_exc()}")

    def _refresh_quality_panel(self, *, for_export=False):
        ws = self.workspace
        if not ws.data_loaded:
            return
        try:
            key = _quality_state_key(ws)
            source = str(ws.paths.flow_path or ws.paths.segmask_path or "")
            if for_export and ws._preprocess_qc_inputs is not None:
                candidate = ws.copy_for_task()

                def generate(progress, log):
                    self.pipeline.generate_segmentation_preprocess_qc(candidate)
                    return build_quality_report(candidate, source_path=source, dependency_signature=key[0])

                report = self._run_modal_task("Quick QC", "Preparing segmentation details…", generate)
                if _quality_state_key(self.workspace) != key:
                    raise RuntimeError("Results changed while preparing the export.")
            else:
                report = build_quality_report(ws, source_path=source)
            self._display_quality_report(report, key)
            return report
        except TaskCancelled:
            if for_export:
                raise
            self.log("Export cancelled.")
        except Exception:
            if for_export:
                raise
            self._quality_error()

    def _display_quality_report(self, report, key):
        state = report["completeness"]
        self._stage_qc_key = key
        self._last_quality_report = report
        self._clear_result_rows()
        self._update_completeness_button(state)
        total = max(state["planes_requested"], state["planes_placed"])
        samples = state["expected_samples"]
        if total:
            if samples:
                label = "Planes" if state["complete_planes"] == total else "Complete planes"
                self._completeness_count(label, state["complete_planes"], total)
            else:
                self._completeness_count("Planes placed", state["planes_placed"], total)
        elif not state["issues"]:
            self.result_rows.addWidget(QtWidgets.QLabel("No planes requested."))
        if samples:
            self._completeness_count("Valid samples", state["valid_samples"], samples)
        for issue in state["issues"]:
            self._completeness_issue(issue)
        hierarchy = report.get("flow_hierarchy") or {}
        self._populate_quality_flow_tree(hierarchy)
        self.flow_toggle.setVisible(bool(hierarchy.get("roots")))
        if not hierarchy.get("roots"):
            self.flow_toggle.setChecked(False)
        self._fit_completeness_panel()

    @staticmethod
    def _quality_mean_sd(summary, digits=2):
        payload = dict(summary or {})
        mean = payload.get("mean")
        std = payload.get("std")
        if mean is None or std is None:
            return "n/a"
        return f"{float(mean):.{int(digits)}f} ± {float(std):.{int(digits)}f}"

    def _quality_flow_statistics_text(self, statistics):
        stats = dict(statistics or {})
        return (
            f"Qnet {self._quality_mean_sd(stats.get('net_flow_mL_beat'))} mL/beat  ·  "
            f"Qpeak {self._quality_mean_sd(stats.get('peak_flow_mL_s'))} mL/s  ·  "
            f"Vmean {self._quality_mean_sd(stats.get('mean_velocity_cm_s'))} cm/s  ·  "
            f"Vpeak {self._quality_mean_sd(stats.get('peak_velocity_cm_s'))} cm/s  ·  "
            f"n={int(stats.get('plane_count', 0) or 0)}"
        )

    @staticmethod
    def _quality_consistency_text(node):
        value = node.get("internal_consistency")
        internal = "undefined" if value is None else f"{float(value):.3f}"
        relations = []
        for junction in list(node.get("junctions", []) or []):
            junction_value = junction.get("internal_consistency")
            junction_text = "undefined" if junction_value is None else f"{float(junction_value):.3f}"
            relations.append(f"{junction.get('equation', '? = ?')}: {junction_text}")
        text = f"Path IC {internal}"
        if relations:
            text += "  ·  " + "  ·  ".join(relations)
        return text

    def _add_quality_flow_path_item(self, parent, node):
        item = QtWidgets.QTreeWidgetItem([
            str(node.get("name", "Path")),
            str(node.get("branch_level")) if node.get("branch_level") is not None else "?",
            self._quality_flow_statistics_text(node.get("statistics", {})),
            self._quality_consistency_text(node),
        ])
        path_index = int(node.get("path_index", -1))
        item.setToolTip(
            0,
            f"Label: {node.get('label_name', 'Unlabeled')}\nPath index: {path_index}\n"
            "Child branches are ordered by descending mean absolute net flow.",
        )
        item.setToolTip(2, self._quality_flow_statistics_text(node.get("statistics", {})))
        item.setToolTip(3, self._quality_consistency_text(node))
        item.setData(0, _BROWSER_PATH_INDEX_ROLE, path_index)
        if node.get("parent_path_index") is None:
            for column in range(4):
                font = item.font(column)
                font.setBold(True)
                item.setFont(column, font)
        if parent is None:
            self.flow_report_tree.addTopLevelItem(item)
        else:
            parent.addChild(item)

        for child in list(node.get("children", []) or []):
            self._add_quality_flow_path_item(item, child)

        planes = list(node.get("planes", []) or [])
        if planes:
            plane_group = QtWidgets.QTreeWidgetItem([f"Planes ({len(planes)})", "Details", "", ""])
            item.addChild(plane_group)
            for plane in planes:
                def number(key, digits=2):
                    value = plane.get(key)
                    return "n/a" if value is None else f"{float(value):.{int(digits)}f}"

                sequence = int(plane.get("sequence", 0) or 0)
                plane_index = int(plane.get("plane_index", -1))
                distance = number("distance_mm", 1)
                detail = (
                    f"Qnet {number('net_flow_mL_beat')} mL/beat  ·  "
                    f"Qpeak {number('peak_flow_mL_s')} mL/s  ·  "
                    f"Vmean {number('mean_velocity_cm_s')} cm/s  ·  "
                    f"Vpeak {number('peak_velocity_cm_s')} cm/s"
                )
                plane_item = QtWidgets.QTreeWidgetItem([
                    f"Plane {sequence}",
                    f"{distance} mm",
                    detail,
                    "",
                ])
                plane_item.setToolTip(0, f"Global plane index: {plane_index}\nPath index: {path_index}")
                plane_group.addChild(plane_item)
        item.setExpanded(False)
        return item

    def _populate_quality_flow_tree(self, hierarchy):
        if not hasattr(self, "flow_report_tree"):
            return
        self.flow_report_tree.clear()
        payload = dict(hierarchy or {})
        roots = list(payload.get("roots", []) or [])
        status = str(payload.get("status", "not_run"))
        if not roots:
            self.flow_report_tree.setEnabled(False)
            self.flow_report_summary_label.setText(
                "Vessel flow details are unavailable."
            )
            return
        self.flow_report_summary_label.setText(
            payload.get("summary", ""))
        groups, subgroups = {}, {}
        metadata = {item["subgroup_id"]: item for item in payload.get("subgroups", [])}
        for root in roots:
            parent = None
            subgroup_id = root.get("subgroup_id")
            if subgroup_id in metadata:
                subgroup = metadata[subgroup_id]
                group_name = subgroup["group_name"]
                if group_name not in groups:
                    groups[group_name] = QtWidgets.QTreeWidgetItem([group_name, "Group", "", ""])
                    self.flow_report_tree.addTopLevelItem(groups[group_name])
                if subgroup_id not in subgroups:
                    subgroups[subgroup_id] = QtWidgets.QTreeWidgetItem([
                        f"Subgroup {subgroup['subgroup_index'] + 1}", "Component",
                        f"{len(subgroup['path_indices'])} paths", ""])
                    subgroups[subgroup_id].setToolTip(0, subgroup_id)
                    groups[group_name].addChild(subgroups[subgroup_id])
                parent = subgroups[subgroup_id]
            self._add_quality_flow_path_item(parent, root)
        self.flow_report_tree.collapseAll()
        for item in [*groups.values(), *subgroups.values()]:
            item.setExpanded(True)
        self.flow_report_tree.setEnabled(status in {"available", "topology_only"})

    def _on_export_quality_report(self):
        if self._pipeline_running_guard("exporting QC"):
            return
        if not self.workspace.data_loaded:
            self.log("Load a case before exporting a QC report.")
            return
        out_path = self._select_case_export_path("Export QC Results", "quality_report.json", "JSON (*.json)")
        if not out_path:
            return
        try:
            with self._report_attempt("quality_report.json"):
                quality_report = self._refresh_quality_panel(for_export=True)
                save_quality_report(
                    self.workspace,
                    out_path,
                    source_path=str(self.workspace.paths.flow_path or self.workspace.paths.segmask_path or ""),
                    report=quality_report,
                )
            self.log(f"QC report exported: {out_path}")
            self.statusBar().showMessage(f"QC report exported: {out_path}", 8000)
        except TaskCancelled:
            self.log("Report export cancelled.")
        except Exception as exc:
            self._show_blocking_error(f"QC EXPORT ERROR: {type(exc).__name__}: {exc}")

    def _open_report_file(self, path, *, title="QC Report", key="qc"):
        url = QtCore.QUrl.fromLocalFile(str(Path(path).resolve()))
        if not QtGui.QDesktopServices.openUrl(url):
            from pingu.ui.html_view import open_html_document
            open_html_document(self, path, title, key)

    def _report_preview_dir(self):
        if not hasattr(self, "_qc_preview_directory"):
            self._qc_preview_directory = TemporaryDirectory(prefix="pingu-qc-")
        return Path(self._qc_preview_directory.name)

    def _open_qc_placeholder(self, filename, heading, message):
        path = self._report_preview_dir() / filename
        path.write_text(
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<title>PINGU · QC Report</title><main><h1>' + heading +
            '</h1><p>' + message + '</p></main></html>', encoding="utf8")
        self._open_report_file(path)

    def _generate_case_qc(self, checked=False, *, show=True):
        workspace = self.workspace
        if not workspace.data_loaded:
            if show:
                self._open_qc_placeholder("no-case.html", "No case loaded",
                                          "Open a case in PINGU to review its results.")
            return None
        if getattr(self, "_qc_report_building", False):
            return None
        busy = self._edit_mode is not None or self._pipeline_running_guard("building the QC report")
        if busy:
            path = self._case_results_path(workspace) / "analysis_report.html"
            if show and path.is_file():
                self.statusBar().showMessage("Opening the last saved QC report while the task or edit is active.", 7000)
                self._open_report_file(path)
            elif show:
                self._open_qc_placeholder("busy.html", "Analysis in progress",
                                          "Open the report again after the current task or edit finishes.")
            return None

        self._qc_report_building = True
        try:
            with self._report_attempt("qc_report"):
                signature = _case_report_key(workspace)
                path, temporary = self._write_case_qc(workspace, signature)
                if temporary:
                    self._record_export_result("qc_report", temporary)
        except TaskCancelled:
            self.log("QC generation cancelled; previous evidence retained.")
            return None
        except Exception as exc:
            self.log(f"QC generation failed: {type(exc).__name__}: {exc}")
            self.statusBar().showMessage("Unable to generate QC report. See Log.", 8000)
            return None
        finally:
            self._qc_report_building = False
        if temporary:
            self.statusBar().showMessage("Opened a temporary preview. The case report was not saved.", 8000)
        elif workspace is self.workspace and signature == _case_report_key(workspace):
            self._qc_report_cache = (path, signature)
        self.log(f"QC HTML saved: {path}")
        if show:
            self._open_report_file(path)
        return path

    def _write_case_qc(self, workspace, signature):
        from pingu.reports.snapshot import build_report_snapshot, save_report_html

        candidate = workspace.copy_for_task()
        prepared_pathlines = self.scene.prepared_report_pathlines() if self.scene is not None else {}

        def generate(progress, log):
            pending = getattr(candidate, "_preprocess_qc_inputs", None)
            if pending is not None:
                self.pipeline.generate_segmentation_preprocess_qc(candidate)
            progress({'stage': 'report', 'message': 'Writing QC report…'})
            candidate._report_source_id = id(workspace)
            try:
                snapshot = build_report_snapshot(candidate, _prepared_pathlines=prepared_pathlines)
            finally:
                del candidate._report_source_id
            if snapshot["dependency_signature"] != signature[0] or _case_report_key(workspace) != signature:
                raise RuntimeError("Results changed while preparing QC. Generate the report again.")
            try:
                target = Path(self.pipeline._output_dir(candidate)) / "analysis_report.html"
                return Path(save_report_html(snapshot, target)), False
            except OSError as exc:
                log(f"Case output unavailable; using a temporary QC preview: {exc}")
                target = self._report_preview_dir() / "analysis_report.html"
                candidate.pipeline.errors["export.qc_report"] = _export_error("qc_report", exc)
                snapshot["quality"] = build_quality_report(candidate, dependency_signature=signature[0])
                return Path(save_report_html(snapshot, target)), str(exc) or type(exc).__name__

        return self._run_modal_task("View QC Report", "Preparing current results…", generate)

    def _on_open_case_qc(self):
        if self.workspace.data_loaded:
            path, signature = getattr(self, "_qc_report_cache", (None, None))
            if path is not None and path.is_file() and signature == _case_report_key(self.workspace):
                self._open_report_file(path)
                return path
        return self._generate_case_qc()

    def _on_generate_qc_videos(self):
        if self._pipeline_running_guard('generating QC videos') or not self.workspace.data_loaded:
            return
        from pingu.reports.media import available_video_jobs, report_video_records, video_config_signature, register_report_videos
        from pingu.rendering.jobs import export_videos_in_process
        self._on_pause()
        self._sync_params_to_ws()
        config = self._rendering_kwargs()
        config['rotate_dynamic_video'] = True
        available = available_video_jobs(self.workspace)
        from pingu.ui.display.video import PathlineVideoSampling, timed_pathlines
        if 'pathlines' in available and timed_pathlines(self.workspace, visible_only=False):
            dialog = QtWidgets.QDialog(self)
            dialog.setWindowTitle("QC Videos (MP4)")
            layout = QtWidgets.QVBoxLayout(dialog)
            sampling = PathlineVideoSampling()
            layout.addWidget(sampling)
            summary = QtWidgets.QLabel()
            def update_summary():
                summary.setText(f"Pathlines only · {config['fps'] * sampling.value():g} fps")
            sampling.interpolate.toggled.connect(update_summary)
            sampling.factor.valueChanged.connect(update_summary)
            update_summary()
            layout.addWidget(summary)
            buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            try:
                if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
                    return
                if sampling.value() > 1:
                    config['pathline_interpolation'] = sampling.value()
            finally:
                dialog.deleteLater()
        records = {r['family']: r for r in report_video_records(self.workspace)}
        needed = [key for key in available if records.get(key, {}).get('validity') != 'current'
                  or records[key].get('config_signature') != video_config_signature(config, family=key)
                  or records[key].get('browser_error')]
        if needed:
            config['qc_families'] = needed
            workspace = self.workspace.copy_for_task()
            try:
                out_dir = Path(self.pipeline._output_dir(self.workspace)) / 'qc_videos'
                result = self._run_modal_task('Generate QC Videos', 'Rendering available computed metric families…',
                    lambda progress, log: export_videos_in_process(workspace, out_dir, config, {'qc_all': True}, progress))
                stamp_config = dict(config);stamp_config.pop('qc_families', None)
                register_report_videos(self.workspace, result['outputs'], stamp_config)
                for name, error in result.get('errors', {}).items():
                    self.log(f'QC VIDEO ERROR ({name}): {error}')
                    record = self.workspace.input_state.metadata.get('report_videos', {}).get(name)
                    if record is not None:
                        record['browser_error'] = error
                self._record_export_result("qc_videos", result.get("errors"))
                self.log('QC videos: ' + ', '.join(f'{key}: {value or "unavailable"}' for key, value in result['outputs'].items()))
            except TaskCancelled:
                self.log('QC video generation cancelled.')
                return
            except Exception as exc:
                self._record_export_result("qc_videos", exc)
                self.log(f'QC VIDEO ERROR: {type(exc).__name__}: {exc}')
                return
        self._schedule_result_check()
        self._on_open_case_qc()

    def _on_export_current_view_video(self, checked=False, *, rotate=False):
        if self._pipeline_running_guard('exporting the current 3D view') or not self.workspace.data_loaded:
            return
        filename = "current_view_rotation.mp4" if rotate else "current_view_cycle.mp4"
        path = self._select_case_export_path("Export Current 3D View Video", filename, "MP4 (*.mp4)")
        if not path:
            return
        from pingu.ui.display.video import CurrentViewVideoDialog
        dialog = CurrentViewVideoDialog(self, self.spin_fps.value(), rotate=rotate)
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        progress = QtWidgets.QProgressDialog('Capturing the current 3D view…', 'Cancel', 0, 1, self)
        progress.setWindowModality(QtCore.Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        self._view_export_progress = progress
        try:
            from pingu.ui.display.video import export_current_view
            from pingu.reports.media import ensure_browser_video, register_report_videos
            def update(current, total):
                progress.setMaximum(total);progress.setValue(current)
            result = export_current_view(self, path, fps=dialog.fps.value(), cycles=dialog.cycles.value(),
                                         resolution=dialog.output_resolution(), **dialog.motion_options(),
                                         cancelled=progress.wasCanceled, progress=update)
            progress.close()
            self._run_modal_task('Encode browser video', 'Preparing in-app playback…',
                lambda emit, log: ensure_browser_video(path))
            register_report_videos(self.workspace, {'current_view': path}, result,
                                   camera_behavior='rotating_current_view' if result['rotate'] else 'fixed_current_view', phase_behavior='cardiac_cycle')
            self._record_export_result("current_view")
            self.log(f'Current 3D view video saved: {path} ({result["frames"]} frames, {result["resolution"][0]} x {result["resolution"][1]} px)')
        except TaskCancelled:
            self.log('Current 3D view video export cancelled.')
        except Exception as exc:
            self._record_export_result("current_view", exc)
            self.log(f'CURRENT VIEW VIDEO ERROR: {type(exc).__name__}: {exc}')
        finally:
            progress.close();progress.deleteLater();self._view_export_progress = None
