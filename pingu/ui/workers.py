from functools import wraps
import copy
import time
import traceback

from PySide6 import QtCore
import numpy as np

from ..algorithms import generate_pathlines_from_plane_at_t
from ..core.models import StepId
from ..core.workflow import run_steps
from .viewer import SceneController
from pingu.algorithms.data.dicom import convert_dicom_input
from pingu.algorithms.flow.streamlines import (
    create_pathline_temporal_source,
    pathline_sample_times,
    phase_mask,
    plane_seed_points,
)
from pingu.runtime.tasks import CancellationToken, TaskCancelled, check_cancelled, task_scope


def _cancellable_worker(method):
    @wraps(method)
    def run(self):
        try:
            with task_scope(self.cancel_token):
                return method(self)
        except TaskCancelled:
            self.failed.emit("Cancelled")
    return run


class _TaskWorker(QtCore.QObject):
    def __init__(self):
        super().__init__()
        self.cancel_token = CancellationToken()


class _FunctionTaskWorker(_TaskWorker):
    finished = QtCore.Signal(object)
    failed = QtCore.Signal(str)
    progress = QtCore.Signal(object)
    log_message = QtCore.Signal(str)

    def __init__(self, function):
        super().__init__()
        self.function = function

    @_cancellable_worker
    def run(self):
        try:
            with task_scope(self.cancel_token, self.progress.emit):
                result = self.function(self.progress.emit, self.log_message.emit)
                check_cancelled()
            self.finished.emit(result)
        except TaskCancelled:
            raise
        except Exception:
            self.failed.emit(traceback.format_exc())


class _DicomConversionWorker(_TaskWorker):
    progress = QtCore.Signal(dict)
    finished = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, root, output_h5):
        super().__init__()
        self.root = root
        self.output_h5 = output_h5

    @QtCore.Slot()
    @_cancellable_worker
    def run(self):
        try:
            result = convert_dicom_input(self.root, self.output_h5, progress_callback=self.progress.emit)
            check_cancelled()
            self.finished.emit(result)
        except TaskCancelled:
            raise
        except Exception:
            self.failed.emit(traceback.format_exc())


class _PipelineTaskWorker(_TaskWorker):
    progress = QtCore.Signal(dict)
    finished = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, engine, workspace, steps, segmentation_cache=None, step_options=None):
        super().__init__()
        self._engine = engine
        self._workspace = workspace
        self._steps = list(steps)
        self._step_options = dict(step_options or {})
        self._segmentation_cache = segmentation_cache
        self.completed_steps = []

    @QtCore.Slot()
    @_cancellable_worker
    def run(self):
        started = time.perf_counter()
        try:
            results = run_steps(self._engine, self._workspace, self._steps, options=self._step_options,
                                progress=self.progress.emit, isolate=True, completed=self.completed_steps)
            report_result = {}
            report_steps = {
                StepId.GENERATE_SKELETON, StepId.GENERATE_GRAPH, StepId.GENERATE_PLANES,
                StepId.COMPUTE_PLANE_METRICS, StepId.COMPUTE_DERIVED_METRICS, StepId.COMPUTE_PWV,
            }
            if report_steps.intersection(self.completed_steps) and self._workspace._defer_preprocess_qc:
                report_result = {"status": "deferred", "reason": "Review & Export → View QC Report"}
            elif report_steps.intersection(self.completed_steps):
                self.progress.emit({"stage": "report", "current": len(self._steps),
                                    "total": len(self._steps), "message": "Writing single-case analysis HTML..."})
                report_started = time.perf_counter()
                try:
                    from pingu.reports.case_export import write_case_report
                    report_result = write_case_report(self._workspace, self._engine._output_dir(self._workspace))
                except TaskCancelled:
                    raise
                except Exception as exc:
                    report_result = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}
                report_result["elapsed_sec"] = time.perf_counter() - report_started
            prepared_scene = SceneController.prepare_segmentation_cache(
                self._workspace, self._segmentation_cache)
            self.finished.emit({
                "results": results,
                "elapsed_sec": float(time.perf_counter() - started),
                "analysis_report": report_result,
                "segmentation_cache": prepared_scene,
            })
        except TaskCancelled:
            raise
        except Exception:
            self.failed.emit(traceback.format_exc())


class _PathlineTaskWorker(_TaskWorker):
    progress = QtCore.Signal(dict)
    finished = QtCore.Signal(object)
    failed = QtCore.Signal(str)

    def __init__(self, flow, mask_4d, branch_labels, planes, plane_indices, *,
                 time_index, spacing, origin, rr, params, seed_segmentation=None, segmentation_labels=None):
        super().__init__()
        self._flow, self._mask_4d, self._branch_labels = flow, mask_4d, branch_labels
        self._planes = [copy.deepcopy(plane) for plane in planes]
        self._plane_indices = [int(index) for index in plane_indices]
        self._time_index = int(time_index)
        self._spacing, self._origin = np.asarray(spacing, float).copy(), np.asarray(origin, float).copy()
        self._rr, self._params = float(rr), dict(params or {})
        self._seed_segmentation = seed_segmentation if seed_segmentation is not None else (
            mask_4d if self._params.get("pathline_seed_region", "segmentation") == "segmentation" else None)
        self._segmentation_labels = segmentation_labels

    @QtCore.Slot()
    @_cancellable_worker
    def run(self):
        started = time.perf_counter()
        try:
            results, seed_results, roi_sources = {}, {}, {}
            total = len(self._plane_indices)
            mask_t = phase_mask(self._mask_4d, self._flow.shape[:3], self._time_index)
            continuous = self._params.get('pathline_release_mode', 'single') == 'continuous'
            temporal_cache_mb = self._params["pathline_temporal_cache_mb"] if total > 1 or continuous else 0.0
            temporal_source = create_pathline_temporal_source(self._flow, self._mask_4d,
                self._spacing, self._origin, self._time_index, self._rr, temporal_cache_mb=temporal_cache_mb)
            frame_steps = len(pathline_sample_times(temporal_source, self._flow,
                self._params.get("pathline_integration_step_mm"), self._params["pathline_max_steps"]))
            if continuous:
                frame_steps *= self._flow.shape[3]
            for current, index in enumerate(self._plane_indices, start=1):
                check_cancelled()
                seeds, roi_source = plane_seed_points(self._flow, self._planes[index], self._spacing, self._origin,
                    phase=self._time_index, region=self._params.get("pathline_seed_region", "segmentation"),
                    segmentation=self._seed_segmentation, segmentation_labels=self._segmentation_labels,
                    branch_labels=self._branch_labels,
                    distribution=self._params.get("pathline_seed_distribution", "random"),
                    grid_spacing_mm=self._params.get("pathline_grid_spacing_mm", .8),
                    mode=self._params["pathline_seed_mode"], count=self._params["pathline_max_seeds"],
                    ratio=self._params["pathline_seed_ratio"], min_seeds=self._params["pathline_min_seeds"],
                    rng_seed=self._params["pathline_rng_seed"])
                seed_results[index], roi_sources[index] = seeds, roi_source
                def progress(step, step_total, *, _index=index, _current=current):
                    check_cancelled()
                    self.progress.emit({"current": (_current-1)*frame_steps+step,
                        "total": total*frame_steps, "message": f"Integrating plane {_index}: {len(seeds):,} seeds",
                        "elapsed_sec": time.perf_counter()-started})
                mesh = generate_pathlines_from_plane_at_t(self._flow, self._time_index, self._planes[index],
                    self._spacing, self._origin, mask_4d=self._mask_4d, mask_3d=mask_t,
                    max_steps=self._params["pathline_max_steps"], terminal_speed=self._params["pathline_terminal_speed"],
                    rng_seed=self._params["pathline_rng_seed"], rr=self._rr, seeds=seeds,
                    max_seeds=None if self._params.get("pathline_seed_distribution") == "uniform" else self._params["pathline_max_seeds"],
                    progress_callback=progress, temporal_source=temporal_source,
                    integration_step_mm=self._params.get("pathline_integration_step_mm"),
                    release_mode=self._params.get('pathline_release_mode', 'single'))
                if mesh is not None:
                    mesh.field_data["ROISourcePhase"] = np.asarray([-1 if roi_source is None else roi_source], np.int64)
                results[index] = {self._time_index: mesh}
            check_cancelled()
            self.finished.emit({"plane_indices": self._plane_indices, "meshes": results, "seeds": seed_results,
                "roi_source_frames": roi_sources, "launch_phase": self._time_index,
                "input_signature": self._params.get("input_signature"),
                "plane_signatures": self._params.get("plane_signatures"),
                "temporal_cache_all_phases": bool(temporal_source.cache_all_phases),
                "elapsed_sec": time.perf_counter()-started})
        except TaskCancelled:
            raise
        except Exception:
            self.failed.emit(traceback.format_exc())
