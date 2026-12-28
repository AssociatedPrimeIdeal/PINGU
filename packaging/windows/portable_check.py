import argparse
from concurrent.futures import ProcessPoolExecutor
import importlib
import json
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback


def _worker(value):
    import numpy as np

    return int(np.sum(np.arange(value)))


def _verify_gui_qc(window, *, timeout_s=30):
    import time
    from PySide6 import QtTest

    window._generate_case_qc(show=False)
    path = Path(window.pipeline._output_dir(window.workspace)) / "analysis_report.html"
    if not path.is_file():
        raise ValueError("Phantom QC report was not generated")
    from pingu.ui.html_view import open_html_document

    pane = open_html_document(window, path, "QC Report", "qc")
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        answer = []
        pane.view.page().runJavaScript(
            "document.body?.dataset.pinguReportReady === 'true' && "
            "['tab-overview','tab-processing','tab-review'].every(id => document.getElementById(id))",
            lambda value, result=answer: result.append(value))
        while not answer and time.monotonic() < deadline:
            QtTest.QTest.qWait(20)
        if answer and answer[0]:
            return
        QtTest.QTest.qWait(100)
    raise ValueError("Bundled QC HTML page did not load")


def main():
    parser = argparse.ArgumentParser(description="Manual distribution diagnostics; no patient data or model training is run.")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--gui", action="store_true", help="Also open and close the GUI and render a VTK frame")
    parser.add_argument("--require-gpu", action="store_true")
    args = parser.parse_args()
    report = {"python": sys.executable, "checks": {}, "errors": {}}

    def check(name, operation):
        try:
            report["checks"][name] = operation()
            print(f"PASS {name}", flush=True)
        except Exception:
            report["errors"][name] = traceback.format_exc()
            print(f"FAIL {name}: {report['errors'][name]}", flush=True)

    def imports():
        modules = ("numpy", "scipy", "pyamg", "skimage", "networkx", "pyvista", "vtk",
                   "h5py", "imageio_ffmpeg", "maxflow", "PySide6", "pyqtgraph", "pyvistaqt",
                   "matplotlib", "nnunetv2", "nibabel", "nrrd", "pydicom", "torch", "cupy", "tensorrt", "onnx",
                   "dicom2h5.converter", "pudipflow", "gustflow", "spatiotemporal_labeler.app",
                   "pingu.api", "pingu.ui.app", "pingu.rendering.jobs")
        return {name: str(importlib.import_module(name).__file__) for name in modules}

    def models():
        import torch
        from nnunetv2.utilities.get_network_from_plans import get_network_from_plans
        from pingu.algorithms.segmentation.joint_model import _LinkedNetwork
        from pingu.runtime.paths import JOINT_MODEL_VERSION, joint_checkpoint_path

        checkpoint = joint_checkpoint_path()
        directory = checkpoint.parent.parent
        plans = json.loads((directory / "plans.json").read_text(encoding="utf-8"))
        dataset = json.loads((directory / "dataset.json").read_text(encoding="utf-8"))
        state = torch.load(checkpoint, map_location="cpu", mmap=True, weights_only=True)
        if state.get("model_version") != JOINT_MODEL_VERSION:
            raise ValueError("Unexpected joint checkpoint version")
        configuration = plans["configurations"][state["init_args"]["configuration"]]
        spec = configuration["architecture"]
        network = _LinkedNetwork(get_network_from_plans(
            spec["network_class_name"], spec["arch_kwargs"], spec["_kw_requires_import"], 37, 30,
            allow_init=False, deep_supervision=False,
        ))
        network.load_state_dict(state["network_weights"], strict=True)
        return {"checkpoint": checkpoint.name, "model_version": JOINT_MODEL_VERSION, "labels": dataset["labels"]}

    def msvc_runtime():
        if os.name != "nt":
            return "not applicable"
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel.GetModuleHandleW.restype = wintypes.HMODULE
        kernel.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
        kernel.GetModuleFileNameW.restype = wintypes.DWORD
        buffer = ctypes.create_unicode_buffer(32768)
        kernel.GetModuleFileNameW(kernel.GetModuleHandleW("msvcp140.dll"), buffer, len(buffer))
        root = Path(os.environ["PINGU_PORTABLE_ROOT"]).resolve()
        if not buffer.value or not Path(buffer.value).resolve().is_relative_to(root):
            raise RuntimeError(f"C++ runtime was not loaded from the portable package: {buffer.value}")
        return buffer.value

    def workers():
        with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
            result = pool.submit(_worker, 10).result(timeout=90)
        if result != 45:
            raise ValueError(f"Invalid spawned worker result: {result}")
        return result

    def commands():
        result = {}
        for module in ("pingu.ui.launcher", "spatiotemporal_labeler"):
            completed = subprocess.run([sys.executable, "-m", module, "--help"], capture_output=True,
                                       text=True, timeout=90, check=True,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            if "usage:" not in completed.stdout.lower():
                raise ValueError(f"No help output from {module}")
            result[module] = completed.returncode
        return result

    def encoder():
        import imageio.v2 as imageio
        import numpy as np

        with tempfile.TemporaryDirectory(prefix="pingu_encoder_") as temp:
            target = Path(temp) / "test.mp4"
            with imageio.get_writer(target, format="ffmpeg", fps=2) as writer:
                for value in (0, 128):
                    writer.append_data(np.full((32, 32, 3), value, dtype=np.uint8))
            with imageio.get_reader(target, format="ffmpeg") as reader:
                if reader.get_data(0).shape != (32, 32, 3):
                    raise ValueError("Video decoder returned an invalid frame")
            return target.stat().st_size

    def gpu():
        import torch

        if not torch.cuda.is_available():
            if args.require_gpu:
                raise RuntimeError("A CUDA GPU is required for this check")
            return {"available": False, "kernel_execution": "not tested on this host"}
        import cupy as cp
        from gustflow.cuda_backend import _kernels
        from gustflow.local_renderer import kernels as local_kernels
        from gustflow import GUSTFlow

        if int(cp.sum(cp.arange(10)).get()) != 45:
            raise ValueError("CuPy CUDA execution failed")
        _kernels()
        local_kernels()
        tensor = torch.arange(10, device="cuda", dtype=torch.float32)
        if float(cp.from_dlpack(tensor).sum().get()) != 45:
            raise ValueError("Torch/CuPy DLPack exchange failed")
        wrapped = torch.zeros((3, 2, 8, 8, 8), device="cuda")
        result = GUSTFlow(num_primitives=8, num_iter=1).fit(
            wrapped, torch.ones_like(wrapped), center_confidence=torch.ones((8, 8, 8), device="cuda")
        )
        if result.recovered.shape != wrapped.shape or not torch.isfinite(result.recovered).all():
            raise ValueError("GUST forward/backward iteration failed")
        return {"available": True, "device": torch.cuda.get_device_name(), "torch_cuda": torch.version.cuda,
                "cupy_runtime": cp.cuda.runtime.runtimeGetVersion(), "gust_kernels_compiled": True,
                "gust_iteration_completed": True}

    def gui():
        from PySide6 import QtWidgets, QtTest
        import pyvista as pv
        from pingu.ui.app import MainWindow, configure_high_dpi, apply_application_theme

        configure_high_dpi()
        application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        apply_application_theme(application)
        window = MainWindow()
        off_screen = bool(window.plotter.render_window.GetOffScreenRendering())
        interactor_available = window.plotter.iren is not None
        render_window = window.plotter.render_window.GetClassName()
        if not off_screen and not interactor_available:
            raise RuntimeError("Interactive GUI has no mouse interactor")
        import numpy as np
        import h5py
        from pingu.core.models import PlaneData
        workspace = window.workspace
        temporary_case = tempfile.TemporaryDirectory(prefix="pingu_gui_case_")
        input_path = Path(temporary_case.name)/"case space 测试.h5"
        with h5py.File(input_path, "w") as handle:
            handle["mag"] = np.ones((16, 16, 16, 2), dtype=np.float32)
            velocity = np.zeros((16, 16, 16, 2, 3), dtype=np.float32)
            velocity[..., 1, 2] = 20.
            handle["flow"] = velocity
            handle["segmask"] = np.ones((16, 16, 16, 2), dtype=np.int16)
            handle["Resolution"] = np.ones(3)
            handle["Origin"] = np.array([10., -20., 30.])
            handle["VENC"] = np.full(3, 150.)
            handle["RR"] = 1000.
        workspace.paths.output_dir = str(Path(temporary_case.name)/"outputs")
        workspace.paths.flow_path = workspace.paths.segmask_path = str(input_path)
        window.pipeline.load_data(workspace, lambda _: None, reuse_existing_corr=False, apply_background_correction=False)
        workspace.planes = [PlaneData(center=np.array([8., 8., 8.]), normal=np.array([0., 0., 1.]), path_index=-1)]
        window._rebuild_plane_objects()
        window._refresh_all()
        window._selected_plane_index = 0
        window.ortho_viewer.set_selected_plane(0)
        window.show()
        application.processEvents()
        window.scene.reset_camera()
        window.scene.flush_render()
        QtTest.QTest.qWait(50)
        case_pixels = window.plotter.screenshot(return_img=True)
        if case_pixels is None or np.ptp(case_pixels[..., :3]) == 0:
            raise ValueError("MainWindow did not render the phantom plane")
        if args.output:
            from PIL import Image
            Image.fromarray(case_pixels).save(str(args.output.with_suffix(".case.png")))
        if args.output:
            window.grab().save(str(args.output.with_suffix(".gui.png")))
        _verify_gui_qc(window)
        window.close()
        temporary_case.cleanup()
        application.processEvents()
        plotter = pv.Plotter(off_screen=True, window_size=(64, 64))
        plotter.add_mesh(pv.Sphere())
        pixels = plotter.screenshot(return_img=True)
        plotter.close()
        if pixels is None or pixels.shape[:2] != (64, 64):
            raise ValueError("No VTK screenshot produced")
        return {"window_created": True, "phantom_case_loaded": True, "qc_tab_loaded": True,
                "plane_count": 1, "render_shape": list(pixels.shape), "off_screen": off_screen,
                "interactor_available": interactor_available, "render_window": render_window}

    for name, operation in (("imports", imports), ("msvc_runtime", msvc_runtime), ("models", models), ("spawn_workers", workers),
                            ("subprocess_entries", commands), ("video_encoder", encoder), ("cuda", gpu)):
        check(name, operation)
    if args.gui:
        check("gui_render", gui)
    report["ok"] = not report["errors"]
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "failed": list(report["errors"])}), flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
