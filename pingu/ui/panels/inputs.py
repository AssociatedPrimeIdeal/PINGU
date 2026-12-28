from pathlib import Path
import copy
import html
import json
import os
import time
import traceback

from PySide6 import QtCore, QtGui, QtWidgets

from pingu.algorithms import resolve_input_case
from pingu.algorithms.data import discover_h5_input_cases, inspect_h5_input_case
from pingu.algorithms.data.dicom import preview_dicom_input, reuse_dicom_conversion
from pingu.algorithms.data.h5_index import summarize_h5_preview
from pingu.algorithms.data.normalization import normalize_input_parameters
from pingu.config import apply_config_bundle_to_workspace
from pingu.core.models import Workspace
from pingu.runtime.tasks import TaskCancelled
from pingu.ui.theme import SemanticButtonBox
from pingu.ui.viewer import SceneController
from pingu.ui.workers import _DicomConversionWorker


class H5CaseSelectDialog(QtWidgets.QDialog):
    def __init__(self, cases, parent=None):
        super().__init__(parent)
        self._cases = list(cases or [])
        self._selected_case = None
        self.setWindowTitle("Select H5 Case")
        self.resize(860, 360)
        self._build_ui()
        self._populate_cases()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        layout.addWidget(splitter, 1)

        case_group = QtWidgets.QGroupBox("Cases")
        case_layout = QtWidgets.QVBoxLayout(case_group)
        self.list_cases = QtWidgets.QTreeWidget()
        self.list_cases.setRootIsDecorated(False)
        self.list_cases.setHeaderLabels(["H5 group", "VENC (cm/s)", "Phases", "Segmentation"])
        self.list_cases.header().setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        self.list_cases.currentItemChanged.connect(
            lambda item, _previous: self._on_case_changed(self.list_cases.indexOfTopLevelItem(item)))
        case_layout.addWidget(self.list_cases)
        splitter.addWidget(case_group)

        info_group = QtWidgets.QGroupBox("Selected Case")
        form = QtWidgets.QFormLayout(info_group)
        self.label_case_info = QtWidgets.QLabel("-")
        self.label_case_info.setWordWrap(True)
        self.label_case_info.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        self.label_case_info.setTextFormat(QtCore.Qt.PlainText)
        self.label_case_group = QtWidgets.QLabel("-")
        self.label_case_output = QtWidgets.QLabel("-")
        form.addRow("Case", self.label_case_info)
        form.addRow("Data Group", self.label_case_group)
        form.addRow("Output Name", self.label_case_output)
        splitter.addWidget(info_group)
        splitter.setSizes([540, 320])

        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _populate_cases(self):
        self.list_cases.clear()
        def format_venc(values):
            return " / ".join(f"{v:g}" for v in values) or "—"
        for case in self._cases:
            preview = case.metadata.get("preview", {})
            dual = case.metadata.get("dual_venc", {})
            venc = format_venc(preview.get("venc", []))
            if dual.get("lv_venc") and dual.get("hv_venc"):
                venc = f"LV {format_venc(dual['lv_venc'])} · HV {format_venc(dual['hv_venc'])}"
            self.list_cases.addTopLevelItem(QtWidgets.QTreeWidgetItem([
                str(case.source_group or "/"), venc, str(preview.get("frames") or "—"),
                "Embedded" if case.metadata.get("has_embedded_segmentation") else "None",
            ]))
        if self._cases:
            self.list_cases.setCurrentItem(self.list_cases.topLevelItem(0))

    def _on_case_changed(self, row):
        if row < 0 or row >= len(self._cases):
            self._selected_case = None
            self.label_case_info.setText("-")
            self.label_case_group.setText("-")
            self.label_case_output.setText("-")
            return
        case = self._cases[row]
        self._selected_case = case
        self.label_case_info.setText(summarize_h5_preview(case.metadata))
        self.label_case_group.setText(str(case.source_group or "<root>"))
        self.label_case_output.setText(case.output_name or case.input_path)

    def selected_case(self):
        return self._selected_case

    def accept(self):
        if self._selected_case is None:
            QtWidgets.QMessageBox.warning(self, "No Case Selected", "Select an H5 case before continuing.")
            return
        errors = self._selected_case.metadata.get("preview", {}).get("errors", [])
        if errors:
            QtWidgets.QMessageBox.warning(self, "Invalid input", "\n".join(errors))
            return
        super().accept()


class DualVencSelectDialog(QtWidgets.QDialog):

    def __init__(self, lv_venc=None, hv_venc=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Dual-VENC Source")
        self.resize(520, 280)
        self._buttons = {}

        layout = QtWidgets.QVBoxLayout(self)
        intro = QtWidgets.QLabel(
            "This H5 contains low- and high-VENC channels. Choose the velocity source for this load."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        group = QtWidgets.QGroupBox("Flow source")
        group_layout = QtWidgets.QVBoxLayout(group)
        options = (
            ("lv", "LV (low VENC)", "Use the low-VENC velocity and VENC values."),
            ("hv", "HV (high VENC)", "Use the high-VENC velocity and VENC values."),
            ("dv", "DV (dual-VENC reconstruction)", "Combine LV and HV with the dual-VENC alias reconstruction."),
        )
        for mode, title, description in options:
            button = QtWidgets.QRadioButton(title)
            button.setToolTip(description)
            self._buttons[mode] = button
            group_layout.addWidget(button)
            detail = QtWidgets.QLabel(description)
            detail.setIndent(24)
            detail.setStyleSheet("color: palette(mid);")
            group_layout.addWidget(detail)
        self._buttons["dv"].setChecked(True)
        layout.addWidget(group)

        venc_text = []
        if lv_venc is not None:
            venc_text.append("LV VENC: " + ", ".join(f"{float(x):.6g}" for x in list(lv_venc)[:3]))
        if hv_venc is not None:
            venc_text.append("HV VENC: " + ", ".join(f"{float(x):.6g}" for x in list(hv_venc)[:3]))
        if venc_text:
            label = QtWidgets.QLabel(" | ".join(venc_text))
            label.setWordWrap(True)
            layout.addWidget(label)

        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected_mode(self):
        for mode, button in self._buttons.items():
            if button.isChecked():
                return mode
        return "dv"


class InputActionsMixin:
    def _load_selected_input_case(self, case, parameter_overrides=None):
        if self._file_action_blocked("loading another case"):
            return
        try:
            resolved = resolve_input_case(case)
            features = resolved.metadata
            if resolved.input_kind == "h5" and "preview" not in features:
                features.update(inspect_h5_input_case(resolved))
            preview = summarize_h5_preview(features)
            errors = features.get("preview", {}).get("errors", [])
            if errors:
                self._show_blocking_error(errors[0], title="Invalid input", details=preview)
                return False
            self.log(preview)
            previous = self.workspace
            pending = Workspace()
            pending._defer_preprocess_qc = True
            apply_config_bundle_to_workspace(pending, self._config_bundle)
            configured_pwv = pending.pwv_params
            self._sync_params_to_ws()
            for name in ("loader_params", "phase_unwrap_params", "noise_removal_params", "measurement_noise_params", "skeleton_params",
                         "plane_gen_params", "pwv_params", "streamline_params", "derived_params", "render_settings"):
                setattr(pending, name, copy.deepcopy(getattr(previous, name)))
            from pingu.ui.display.measurement_view import initialize_review, style_generated_objects
            initialize_review(pending)
            for name in ("auto_device", "joint_inference_engine", "joint_input_buffer", "force_recompute_auto_cache", "write_auto_cache",
                         "transient_island_mode", "transient_island_max_volume_mm3",
                         "cleanup_4d_components", "cleanup_4d_mode", "cleanup_4d_min_volume_mm3"):
                setattr(pending.segmentation, name, copy.deepcopy(getattr(previous.segmentation, name)))
            pending.paths.segmask_path = resolved.input_path
            pending.paths.flow_path = resolved.input_path
            from pingu.io.case_output import case_directory_name, case_output_directory, case_output_id
            name = case_directory_name(resolved)
            identity = case_output_id(resolved, "gui")
            if previous.data_loaded and previous.paths.output_case_id != identity:
                pending.pwv_params.rr_override_ms = configured_pwv.rr_override_ms
                pending.pwv_params.path_index = configured_pwv.path_index
                if pending.pwv_params.path_mode == "selected":
                    pending.pwv_params.path_mode = configured_pwv.path_mode
            if previous.paths.output_case_id != identity and previous.plane_gen_params.positions_file:
                pending.plane_gen_params.positions_file = ""
                pending.plane_gen_params.import_mode = "world"
            root = self._results_root()
            if previous.paths.output_case_id == identity and previous.paths.output_dir:
                root = Path(previous.paths.output_dir).parent
            try:
                pending.paths.output_dir = case_output_directory(root, name, identity)
            except OSError:
                pending.paths.output_dir = str(root / name)
            pending.paths.output_case_id = identity
            pending.paths.output_case_name = name

            prepared_scene = {}
            def load(progress, log):
                self.pipeline.load_data(pending, log, input_source=resolved, progress_callback=progress,
                                        reuse_existing_corr=True, parameter_overrides=parameter_overrides)
                if not parameter_overrides:
                    self.pipeline.restore_case_plane_recovery(pending, log, progress_callback=progress)
                style_generated_objects(pending, (), generated_planes=bool(pending.planes))
                prepared_scene.update(SceneController.prepare_segmentation_cache(pending))
                return pending

            load_started = time.perf_counter()
            self._run_modal_task("Load Input", f"Loading {resolved.display_name or resolved.input_path}…", load)
            self.log(f"Load time: {time.perf_counter() - load_started:.2f} s")
            self._install_loaded_workspace(pending, resolved, prepared_scene)
            self.log(f"Loaded input: {resolved.display_name or resolved.input_path}. Saved corr applied when available.")
            self._input_signature = self._current_input_signature()
            return True
        except TaskCancelled:
            self.log("Input loading cancelled; the previous workspace is retained.")
        except Exception as e:
            self._show_blocking_error(f"LOAD ERROR: {type(e).__name__}: {e}", details=traceback.format_exc())
        return False

    def _install_loaded_workspace(self, pending, resolved, prepared_scene):
        first_workspace = bool(pending.paths.workspace_path and not self.workspace.data_loaded)
        if self._edit_mode is not None:
            self._exit_interactive_edit(False)
        self._clear_plane_drag_widgets()
        self._cleanup_labeler_exchange()
        self._selected_plane_index = -1
        self._qc_report_cache = (None, None)
        self.workspace = pending
        self._plane_undo_stack.clear()
        self._active_input_case = resolved
        self._last_quality_report = None
        self.scene.workspace = pending
        self.ortho_viewer.workspace = pending
        self.ortho_viewer.reset_state()
        self.ortho_viewer.update_slider_ranges()
        self.scene.reset_display_reference()
        self.stage_qc_button.hide()
        self.scene.reset_scene()
        self.scene.adopt_segmentation_cache(prepared_scene)
        initial_view = tuple(self.plotter.camera_position) if first_workspace else None
        self._select_workflow_page("hemodynamics" if pending.planes else "correction")
        self._refresh_all()
        if (first_workspace and self.scene._saved_camera is None
                and tuple(self.plotter.camera_position) == initial_view
                and self.scene._visible_scene_bounds() is not None):
            self.scene.reset_camera()

    def _current_input_signature(self):
        ws = self.workspace
        return json.dumps({
            "path": str(getattr(self._active_input_case, "input_path", "") or ws.paths.flow_path),
            "kind": str(getattr(self._active_input_case, "input_kind", "")),
            "group": getattr(self._active_input_case, "source_group", None),
            "parameters": self._input_parameters_from_ui(),
            "dual_venc_mode": dict(getattr(self._active_input_case, "metadata", {}) or {}).get("dual_venc_mode", "dv"),
        }, sort_keys=True, default=str)

    def _prompt_dual_venc_choice(self, case):
        resolved = resolve_input_case(case)
        if resolved.input_kind != "h5":
            return resolved
        features = dict(resolved.metadata or {})
        if "is_dual_venc" not in features:
            try:
                inspected = inspect_h5_input_case(resolved)
            except Exception:
                inspected = {}
            features.update(inspected)
            resolved.metadata.update(inspected)
        dual_info = features.get("dual_venc", {})
        if not bool(features.get("is_dual_venc", False) or (isinstance(dual_info, dict) and dual_info.get("enabled", False))):
            return resolved
        dialog = DualVencSelectDialog(
            lv_venc=dual_info.get("lv_venc") if isinstance(dual_info, dict) else None,
            hv_venc=dual_info.get("hv_venc") if isinstance(dual_info, dict) else None,
            parent=self,
        )
        if dialog.exec() != QtWidgets.QDialog.Accepted:
            self.log(f"Load cancelled: dual-VENC source selection for {resolved.display_name or resolved.input_path}")
            return None
        mode = dialog.selected_mode()
        resolved.metadata = dict(resolved.metadata or {})
        resolved.metadata["dual_venc_mode"] = mode
        selected_dual_info = dict(dual_info) if isinstance(dual_info, dict) else {}
        selected_dual_info.update(selected_mode=mode, mode=mode, enabled=True)
        resolved.metadata["dual_venc"] = selected_dual_info
        self.log(f"Dual-VENC source: {mode.upper()}")
        return resolved

    def _reload_input_case(self):
        if self._active_input_case is None:
            self.log("No input case is loaded.")
            return
        if self._file_action_blocked("reloading input"):
            return
        try:
            parameters = self._input_parameters_from_ui()
            signature = self._current_input_signature()
        except ValueError as exc:
            self._show_blocking_error(f"INPUT PARAMETER ERROR: {exc}")
            self.statusBar().showMessage(str(exc), 10000)
            return
        if signature == self._input_signature:
            self.log("Input parameters unchanged; reload skipped.")
            self.statusBar().showMessage("Input unchanged", 4000)
            return
        self.log("Input parameters changed; reloading input and invalidating downstream results.")
        self._load_selected_input_case(self._active_input_case, parameter_overrides=parameters)

    @staticmethod
    def _input_drop_path(mime):
        if not mime.hasUrls():
            return None
        urls = mime.urls()
        if len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = urls[0].toLocalFile()
        if os.path.isdir(path) or (
            path.lower().endswith((".h5", ".hdf5")) and os.path.isfile(path)
        ):
            return path
        return None

    def dragEnterEvent(self, event):
        if self._input_drop_path(event.mimeData()) is None:
            event.ignore()
            if event.mimeData().hasUrls():
                self.statusBar().showMessage(
                    "Drop one H5/HDF5 file or one DICOM directory accessible on this computer.", 8000
                )
            return
        event.setDropAction(QtCore.Qt.DropAction.CopyAction)
        event.accept()

    def dragMoveEvent(self, event):
        if self._input_drop_path(event.mimeData()) is None:
            event.ignore()
            return
        event.setDropAction(QtCore.Qt.DropAction.CopyAction)
        event.accept()

    def dropEvent(self, event):
        path = self._input_drop_path(event.mimeData())
        if path is None:
            event.ignore()
            return
        if self._file_action_blocked("loading another case"):
            event.ignore()
            self.statusBar().showMessage("Cannot switch cases yet. Finish or cancel the active task or edit; see Log.", 8000)
            return
        event.setDropAction(QtCore.Qt.DropAction.CopyAction)
        event.accept()
        loader = self._load_dicom_directory if os.path.isdir(path) else self._load_h5_path
        QtCore.QTimer.singleShot(0, lambda: loader(path))

    def _on_load_h5(self):
        if self._file_action_blocked("loading another case"):
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Load H5", "", "H5 (*.h5 *.hdf5);;All (*)")
        if not path:
            return
        self._load_h5_path(path)

    def _load_h5_path(self, path):
        if self._file_action_blocked("loading another case"):
            return
        try:
            cases = discover_h5_input_cases(path)
        except Exception as exc:
            self._show_blocking_error(f"LOAD ERROR: {type(exc).__name__}: {exc}")
            self.statusBar().showMessage("H5 could not be opened; see Log.", 10000)
            return
        if not cases:
            self._show_blocking_error(f"LOAD ERROR: ValueError: no supported H5 cases found: {path}")
            return
        resolved = cases[0]
        if len(cases) > 1:
            dialog = H5CaseSelectDialog(cases, self)
            if dialog.exec() != QtWidgets.QDialog.Accepted:
                return
            selected = dialog.selected_case()
            if selected is None:
                return
            resolved = selected
        resolved = self._prompt_dual_venc_choice(resolved)
        if resolved is None:
            return
        self._load_selected_input_case(resolved)

    def _on_load_dicom(self):
        if getattr(self, "_dicom_conversion_thread", None) is not None:
            self.statusBar().showMessage("DICOM conversion is already running.", 8000)
            return
        if self._file_action_blocked("loading another case"):
            return
        options = QtWidgets.QFileDialog.Option.DontUseNativeDialog
        root = QtWidgets.QFileDialog.getExistingDirectory(self, "Load DICOM", "", options=options)
        if not root:
            self.statusBar().showMessage("DICOM import cancelled: no directory selected.", 8000)
            return
        self._load_dicom_directory(root)

    def _load_dicom_directory(self, root):
        if self._file_action_blocked("loading another case"):
            return
        options = QtWidgets.QFileDialog.Option.DontUseNativeDialog
        self.statusBar().showMessage("DICOM directory selected. Choose the converted H5 destination.")
        self.log(f"DICOM directory selected: {root}. Waiting for H5 destination.")
        conversion_root = self._results_root() / "_dicom_h5"
        try:
            conversion_root.mkdir(parents=True, exist_ok=True)
        except OSError:
            conversion_root = self._results_root()
        target, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save Converted H5", str(conversion_root / f"{Path(root).name}_converted.h5"),
            "H5 (*.h5 *.hdf5)",
            options=options | QtWidgets.QFileDialog.Option.DontConfirmOverwrite,
        )
        if not target:
            self.statusBar().showMessage("DICOM import cancelled: no H5 destination selected.", 8000)
            self.log("DICOM import cancelled before conversion: no H5 destination selected.")
            return
        if not target.lower().endswith((".h5", ".hdf5")):
            target += ".h5"
        if os.path.exists(target):
            try:
                cases = self._run_modal_task(
                    "Load DICOM", "Checking the saved conversion and its patient geometry...",
                    lambda progress, _log: reuse_dicom_conversion(root, target, progress_callback=progress),
                )
            except TaskCancelled:
                self.statusBar().showMessage("DICOM import cancelled.", 8000)
                return
            except Exception as exc:
                message = f"Destination exists: {target}. {exc}"
                self.log(message)
                self.statusBar().showMessage("DICOM import stopped: destination already exists.", 10000)
                QtWidgets.QMessageBox.warning(self, "DICOM import", message)
                return
            if cases[0].metadata.get("previous_dicom_conversion"):
                self.log(f"Previous DICOM conversion, labels and caches preserved: {target}")
            self.log(f"Opening converted H5: {cases[0].input_path}")
            self._apply_dicom_conversion_cases(cases)
            return
        try:
            rows = self._run_modal_task("Scan DICOM", "Reading DICOM headers…",
                                        lambda progress, _log: preview_dicom_input(root, progress_callback=progress))
        except TaskCancelled:
            self.statusBar().showMessage("DICOM scan cancelled.", 8000)
            return
        except Exception as exc:
            self._show_blocking_error(str(exc), title="Cannot preview DICOM", details=traceback.format_exc())
            return
        description = []
        for row in rows:
            venc = ", ".join(f"{value:g}" for value in row["venc"]) or "unavailable in header preview"
            orientation = row["direction"] or "unavailable"
            description.append(f"{row['description']} · {row['vendor']} · {row['objects']} unique objects\n"
                               f"VENC {venc} · phases {row['phases'] or 'unavailable'}\n"
                               f"Patient orientation {orientation}")
        preview = QtWidgets.QMessageBox(self)
        preview.setWindowTitle("DICOM Preview")
        preview.setText(f"Convert {len(rows)} scanned series to H5?")
        preview.setInformativeText(target)
        preview.setDetailedText("\n\n".join(description))
        preview.setStandardButtons(QtWidgets.QMessageBox.Ok | QtWidgets.QMessageBox.Cancel)
        preview.setDefaultButton(QtWidgets.QMessageBox.Ok)
        if preview.exec() != QtWidgets.QMessageBox.Ok:
            return
        self._dicom_conversion_progress = self._create_progress_dialog(
            "Load DICOM", "Converting DICOM and validating H5..."
        )
        self._dicom_conversion_progress.setRange(0, 0)
        self._dicom_conversion_thread = QtCore.QThread(self)
        self._dicom_conversion_worker = _DicomConversionWorker(root, target)
        self._bind_task_progress(self._dicom_conversion_progress, self._dicom_conversion_worker)
        self._dicom_conversion_worker.progress.connect(self._dicom_conversion_progress.update_progress)
        self._dicom_conversion_worker.moveToThread(self._dicom_conversion_thread)
        self._dicom_conversion_thread.started.connect(self._dicom_conversion_worker.run)
        self._dicom_conversion_worker.finished.connect(self._on_dicom_conversion_finished)
        self._dicom_conversion_worker.failed.connect(self._on_dicom_conversion_failed)
        self._dicom_conversion_worker.finished.connect(self._dicom_conversion_thread.quit)
        self._dicom_conversion_worker.failed.connect(self._dicom_conversion_thread.quit)
        self._dicom_conversion_thread.finished.connect(self._dicom_conversion_worker.deleteLater)
        self._dicom_conversion_thread.finished.connect(self._cleanup_dicom_conversion)
        self.log(f"Dicom2H5: {root} -> {target}")
        self.statusBar().showMessage("Converting DICOM to H5...")
        self._dicom_conversion_thread.start()

    def _on_dicom_conversion_finished(self, cases):
        if not self._dicom_conversion_progress.cancel_token.cancelled:
            self._dicom_completed_cases = cases
            self.statusBar().showMessage("DICOM converted. Loading H5...")

    def _apply_dicom_conversion_cases(self, cases):
        self.log(f"Dicom2H5 saved {len(cases)} case(s): {cases[0].input_path}")
        seconds = cases[0].metadata.get("dicom_conversion_seconds")
        if seconds is not None:
            self.log(f"Conversion time: {seconds:.2f} s")
        selected = cases[0]
        if len(cases) > 1:
            dialog = H5CaseSelectDialog(cases, self)
            if dialog.exec() != QtWidgets.QDialog.Accepted:
                self.statusBar().showMessage("Converted H5 saved; case selection cancelled.", 10000)
                return
            selected = dialog.selected_case()
            if selected is None:
                return
        if selected is not None:
            if self._load_selected_input_case(selected):
                frames = self.workspace.mag_raw.shape[3] if self.workspace.mag_raw.ndim == 4 else 1
                self.statusBar().showMessage(f"DICOM loaded: {frames} phases.", 10000)
            else:
                self.statusBar().showMessage("H5 conversion completed, but input was not loaded; see Log.", 10000)

    def _on_dicom_conversion_failed(self, details):
        self.log("DICOM conversion cancelled." if str(details) == "Cancelled" else f"DICOM CONVERSION ERROR: {details}")
        self.statusBar().showMessage("DICOM conversion cancelled." if str(details) == "Cancelled" else "DICOM conversion failed; see Log.", 10000)
        self._dicom_conversion_error = None if str(details) == "Cancelled" else str(details)

    @QtCore.Slot()
    def _cleanup_dicom_conversion(self):
        self._close_progress_dialog(self._dicom_conversion_progress)
        self._dicom_conversion_thread.wait()
        self._dicom_conversion_thread.deleteLater()
        self._dicom_conversion_worker = None
        self._dicom_conversion_thread = None
        cases = getattr(self, "_dicom_completed_cases", None)
        self._dicom_completed_cases = None
        if cases is not None:
            QtCore.QTimer.singleShot(0, lambda: self._apply_dicom_conversion_cases(cases))
        self._dicom_conversion_progress = None
        details = getattr(self, "_dicom_conversion_error", None)
        self._dicom_conversion_error = None
        if details:
            message = details.strip().splitlines()[-1] + "\nSee Log for details."
            QtCore.QTimer.singleShot(0, lambda: QtWidgets.QMessageBox.warning(self, "DICOM conversion failed", message))


_PHYSICAL_AXES = ("LR", "AP", "FH")
_AXIS_NAMES = ("LR · left / right", "AP · front / back", "FH · feet / head")
_CANONICAL = {"LR": "LR", "RL": "LR", "AP": "AP", "PA": "AP", "FH": "FH", "HF": "FH"}
_DIRECTIONS = (("LR", "LR"), ("RL · reverse LR", "RL"), ("AP", "AP"),
               ("PA · reverse AP", "PA"), ("FH", "FH"), ("HF · reverse FH", "HF"))


class InputTripletEditor(QtWidgets.QWidget):

    changed = QtCore.Signal()

    def __init__(self, key, parent=None):
        super().__init__(parent)
        self.key = key
        self.direction_order = key in {"spatial_order", "venc_order"}
        self.entries = []
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QtWidgets.QGridLayout()
        for index in range(3):
            if key == "spatial_order":
                caption = f"Array axis {index} · dimension {index+1}"
            elif key == "venc_order":
                caption = f"Velocity channel {index}"
            else:
                caption = _AXIS_NAMES[index]
            label = QtWidgets.QLabel(caption)
            if self.direction_order:
                entry = QtWidgets.QComboBox()
                for text, value in _DIRECTIONS:
                    entry.addItem(text, value)
                entry.currentIndexChanged.connect(self.changed)
            else:
                entry = QtWidgets.QLineEdit()
                validator = QtGui.QDoubleValidator(0., 1e12, 15, entry)
                validator.setLocale(QtCore.QLocale.c())
                entry.setValidator(validator)
                entry.textChanged.connect(self.changed)
                entry.setPlaceholderText("mm" if key == "resolution" else "cm/s")
            entry.setObjectName(f"input.{key}.{index}")
            entry.setAccessibleName(f"{key}: {caption}")
            label.setBuddy(entry)
            row.addWidget(label, 0, index)
            row.addWidget(entry, 1, index)
            row.setColumnStretch(index, 1)
            self.entries.append(entry)
        layout.addLayout(row)
        hints = {
            "resolution": "Voxel spacing in millimetres. The fields always mean LR, AP, FH, even when the stored spatial axes use another order.",
            "venc": "Velocity encoding limit in cm/s, entered by physical direction: LR, AP, FH. These three numbers are not entered in channel order.",
            "spatial_order": "Source array dimensions 0/1/2 before reorientation; independent from the order of the slice windows.",
            "venc_order": "Stored velocity channels before reorientation. VENC values stay in physical LR/AP/FH order.",
        }
        hint = QtWidgets.QLabel(hints[key])
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #52636b")
        layout.addWidget(hint)
        self.setToolTip(hints[key])

    def set_values(self, values):
        if isinstance(values, str):
            values = [x.strip() for x in values.replace(';', ',').split(',')]
        elif not isinstance(values, (list, tuple)):
            values = [values]
        if len(values) == 1 and not self.direction_order:
            values = values*3
        if len(values) != 3:
            raise ValueError(f'{self.key} requires three entries')
        blocker = QtCore.QSignalBlocker(self)
        for entry, value in zip(self.entries, values):
            if self.direction_order:
                index = entry.findData(str(value).strip().upper())
                if index < 0:
                    raise ValueError(f'Unknown direction: {value}')
                entry.setCurrentIndex(index)
            else:
                entry.setText(str(value))
        del blocker
        self.changed.emit()

    def setText(self, text):
        self.set_values(text)

    def text(self):
        return ', '.join(entry.currentData() if self.direction_order else entry.text().strip()
                         for entry in self.entries)


def input_mapping_html(values):
    values = normalize_input_parameters(values)
    rows = []
    for index, direction in enumerate(values['spatial_order']):
        axis = _CANONICAL[direction]
        position = _PHYSICAL_AXES.index(axis)
        operation = 'reversed' if direction != axis else 'same direction'
        rows.append((f'Array axis {index}', direction, f'Output axis {position} · {axis}',
                     f"{values['resolution'][position]:g} mm · {operation}"))
    for index, direction in enumerate(values['venc_order']):
        axis = _CANONICAL[direction]
        position = _PHYSICAL_AXES.index(axis)
        sign = '−' if direction != axis else '+'
        rows.append((f'Velocity channel {index}', direction, f'Flow {axis} · sign {sign}',
                     f"VENC {axis} = {values['venc'][position]:g} cm/s"))
    body = ''.join('<tr>'+''.join('<td style="padding:3px 9px; border-bottom:1px solid #dce3e6">'+html.escape(cell)+'</td>' for cell in row)+'</tr>'
                   for row in rows)
    return ('<b>Mapping after reload · preview</b><table cellspacing="0" width="100%">'
            '<tr><th align="left">Stored position (zero-based)</th><th align="left">Direction</th>'
            '<th align="left">Normalized destination</th><th align="left">Calibration</th></tr>'+body+'</table>')


def source_channel_help(workspace):
    metadata = workspace.input_state.metadata
    layout = str(metadata.get('h5_layout', ''))
    dual = metadata.get('dual_venc', {})
    if layout == 'complex_img':
        if isinstance(dual, dict) and dual.get('enabled'):
            return ('For this dual-VENC complex input: channel 0/1/2 are the three velocity channels within each encoding triplet '
                    '(stored image slots 1/2/3 and 4/5/6). Image slot 0 is the reference; both triplets share VENCOrder.')
        return 'Complex input: velocity channel 0/1/2 = image slots 1/2/3; reference slot 0 is excluded.'
    if layout == 'combined_img_real':
        return ('For this combined image input: velocity channel 0/1/2 corresponds to stored image slots 1/2/3. '
                'Image slot 0 is magnitude and is not included in VENCOrder.')
    return ('For a mag + flow input: velocity channel 0/1/2 is flow[..., 0/1/2] in the source file. '
            'For a complex reference + 3-channel input, the reference is excluded and velocity channels use image slots 1/2/3.')
