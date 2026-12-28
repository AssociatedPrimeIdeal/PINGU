import argparse
import sys
import json
import traceback
from contextlib import redirect_stdout
from pathlib import Path

from .api import PINGUConfig, run_batch
from .batch.status import completion_status, counts_text
from pingu.algorithms.phase import backend_available, resolve_mask_source


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the PINGU batch pipeline without the Qt GUI.")
    parser.add_argument("inputs", nargs="*", help="H5/HDF5 files, H5 batch directories, or DICOM acquisition directories to convert.")
    parser.add_argument(
        "--config-dir",
        default=None,
        help="Directory containing per-module JSON configs. Defaults to the configs supplied with PINGU.",
    )
    parser.add_argument("--output-dir", default=None, help="Root output directory. Overrides configs/batch.json.")
    parser.add_argument("--dual-venc-mode", choices=("lv", "hv", "dv"), default=None,
                        help="Select the LV, HV or DV acquisition for dual-VENC H5 cases (default: DV).")
    parser.add_argument("--dual-venc-method", choices=("sdv", "odv"), default=None,
                        help="Reconstruct DV using standard (sdv, default) or optimal (odv) dual-VENC.")
    parser.add_argument("--dual-venc-temporal-difference", action=argparse.BooleanOptionalAction, default=None,
                        help="Apply two passes of temporal difference correction after DV reconstruction (default: off).")
    parser.add_argument(
        "--import-planes",
        "--reuse-planes",
        dest="reuse_planes",
        default=None,
        help="Use one JSON to transfer positions and normals, or a directory for case-matched reuse. Ambiguous directory matches are rejected. Saved contours and measurements are ignored.",
    )
    parser.add_argument("--add-plane", dest="manual_planes", action="append", nargs=3, type=float,
                        metavar=("LR", "AP", "FH"), help="Place a free plane at this center in mm, normal to LR. Repeat for multiple planes.")
    parser.add_argument("--add-plane-with-normal", dest="manual_planes", action="append", nargs=6, type=float,
                        metavar=("LR", "AP", "FH", "N_LR", "N_AP", "N_FH"), help="Place a free plane with an explicit normal. Repeat or combine with --add-plane.")
    parser.add_argument("--plane-coordinates", choices=("local", "world"), default="local",
                        help="Coordinate system for explicit plane centers in mm (default: local).")
    parser.add_argument(
        "--plane-import-mode",
        choices=["world", "local", "path_relative"],
        default=None,
        help="Map imported planes by canonical world-mm coordinates, local physical coordinates, or relative centerline position.",
    )
    parser.add_argument(
        "--export-planes",
        default=None,
        help="Export plane positions and normals only (no contours or measurements). For a multi-case run, provide a directory.",
    )

    parser.add_argument("--skip-derived", action="store_true", help="Skip all WSS/TKE/relative-pressure derived metrics.")
    parser.add_argument("--skip-wss", action="store_true", help="Skip WSS computation, export, and derived summaries.")
    parser.add_argument("--skip-tke", action="store_true", help="Skip TKE computation, export, and derived summaries.")
    parser.add_argument("--skip-pressure-gradient", action="store_true", help="Skip relative-pressure reconstruction, centerline pressure-drop outputs, and pressure-gradient-derived summaries.")
    parser.add_argument("--skip-plane-metrics", action="store_true", help="Skip plane metric export.")
    parser.add_argument("--single-thread", dest="use_multithread", action="store_false", help="Disable parallel plane metric calculation.")
    parser.add_argument("--plane-metric-worker-limit", type=int, default=None,
                        help="Cap automatic plane measurement processes. Use 0 for automatic selection by workload, CPU and memory.")
    parser.add_argument("--correction", action="store_true", help="Prepare correction, unwrap, DV reconstruction when applicable, noise screening and PC-MRA. Complex H5 runs the joint model first. The unwrap default for this group is lap4D.")
    parser.add_argument("--generate-pcmra", action="store_true", default=None, help="Generate PC-MRA from current working velocity after requested correction steps.")
    parser.add_argument("--noise-removal", action=argparse.BooleanOptionalAction, default=None, help="Filter only PC-MRA display; enabled by default. Preserve magnitude, velocity and measurement ROI.")
    parser.add_argument("--noise-removal-method", choices=["magnitude_temporal", "magnitude_local_velocity"], default=None)
    parser.add_argument("--noise-magnitude-fraction", type=float, default=None, help="Display mask: fraction of the maximum temporal-mean magnitude (default 0.025). Zero keeps positive values at this stage.")
    parser.add_argument("--noise-velocity-std-max", type=float, default=None, help="Fraction of maximum temporal speed SD; default 0.80. 0 disables temporal screening; not VENC-normalized.")
    parser.add_argument("--noise-local-magnitude-ratio", type=float, default=None, help="Local magnitude ratio; default 0.75.")
    parser.add_argument("--noise-local-sigma-mm", type=float, default=None, help="Physical Gaussian standard deviation in mm; default 2.")
    parser.add_argument("--noise-velocity-gate", dest="noise_velocity_gate_enabled", action=argparse.BooleanOptionalAction,
                        default=None, help="Require sufficient VENC-normalized speed for additional local rejection; default on.")
    parser.add_argument("--noise-velocity-percentile", type=float, default=None, help="Temporal normalized-speed percentile; default 90.")
    parser.add_argument("--noise-velocity-threshold", type=float, default=None, help="Normalized-speed gate; default 0.1. Applies only to local rejection.")
    parser.add_argument("--bgc", dest="background_phase_correction", action="store_true", help="Enable traditional background correction for normalized inputs. Complex H5 automatically uses Segment & BGC.")
    parser.add_argument(
        "--bgc-method",
        choices=["msac", "wrls_arto"],
        default=None,
        help="Traditional correction method for normalized inputs. Complex H5 uses the v1 joint checkpoint.",
    )
    parser.add_argument(
        "--bgc-fit-order",
        "--background-phase-fit-order",
        dest="background_phase_fit_order",
        type=int,
        default=None,
        help="Final polynomial order for WRLS + ARTO or MSAC when --bgc is enabled.",
    )
    parser.add_argument(
        "--bgc-threshold",
        "--background-phase-threshold",
        dest="background_phase_threshold",
        type=float,
        default=None,
        help="MSAC threshold in venc units for background phase correction when --bgc is enabled.",
    )
    parser.add_argument("--bgc-wrls-lambda", type=float, default=None, help="WRLS+ARTO L1 regularization strength.")
    parser.add_argument("--bgc-wrls-magnitude-threshold", type=float, default=None, help="WRLS+ARTO per-slice reference-magnitude mask fraction (default 0.10).")
    parser.add_argument("--bgc-wrls-mid-fov-fraction", type=float, default=None, help="WRLS+ARTO middle-FOV initialization fraction.")
    parser.add_argument("--bgc-wrls-mid-slice-fraction", type=float, default=None, help="WRLS+ARTO through-plane initialization fraction.")
    parser.add_argument("--bgc-wrls-arto-iterations", type=int, default=None, help="WRLS+ARTO exclusion/refit iteration count.")
    parser.add_argument("--bgc-wrls-tau", type=float, default=None, help="WRLS+ARTO central-Gaussian exclusion width in standard deviations.")
    parser.add_argument("--bgc-wrls-delta", type=float, default=None, help="WRLS+ARTO minimum side-Gaussian separation.")
    parser.add_argument("--bgc-wrls-central-probability", type=float, default=None, help="WRLS+ARTO minimum central-Gaussian prior.")
    parser.add_argument("--bgc-wrls-fista-iterations", type=int, default=None, help="WRLS+ARTO FISTA iteration count per fit.")
    parser.add_argument("--bgc-wrls-gmm-iterations", type=int, default=None, help="WRLS+ARTO maximum GMM EM iterations per ARTO pass.")
    parser.add_argument("--dual-venc-ratio1", type=float, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--dual-venc-ratio2", type=float, default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--force-recompute-corr",
        action="store_true",
        help="Ignore reusable H5 background phase correction caches and recompute them before optionally overwriting the cache.",
    )
    parser.add_argument(
        "--no-cache-write",
        dest="background_phase_write_cache",
        action="store_false",
        help="Do not write newly computed correction or automatic-segmentation caches back to the input H5 (useful for read-only benchmarks).",
    )
    parser.add_argument("--dicom-backend", choices=("dicom2h5",), default=None, help="Compatibility flag: DICOM directories always convert through Dicom2H5 before H5 loading.")
    parser.add_argument("--dicom-h5-dir", default=None, help="Directory for new Dicom2H5 outputs; defaults to OUTPUT_DIR/_dicom_h5. Existing H5 files are never replaced.")
    parser.set_defaults(use_multithread=None)
    parser.set_defaults(background_phase_correction=None)
    parser.set_defaults(background_phase_write_cache=None)

    parser.add_argument("--path-smoothing", dest="path_smoothing_method", choices=["radius_adaptive", "savgol", "none"], default=None, help="Centerline smoothing; default radius_adaptive uses a 2r window, 0.15r movement cap and lumen containment.")
    parser.add_argument("--path-smoothing-radius-factor", type=float, default=None, help="Half-window in local lumen radii; default 2.")
    parser.add_argument("--path-smoothing-max-displacement-ratio", type=float, default=None, help="Maximum centerline displacement / local radius; default 0.15.")
    parser.add_argument("--path-smoothing-step-mm", dest="path_smoothing_sample_step_mm", type=float, default=None, help="Physical centerline sample spacing; default 0.5 mm.")
    parser.add_argument("--path-smoothing-radius-sigma-mm", type=float, default=None, help="Arc-length smoothing scale for lumen radius; default 3 mm.")
    parser.add_argument("--path-smoothing-backend", choices=["auto", "cpu", "gpu"], default=None, help="Local fit backend. Auto uses vectorized CPU for small host-resident paths; GPU is optional with CPU fallback.")
    parser.add_argument("--plane-mode", choices=["by_label", "uniform", "fixed_step", "count", "distance", "anchored_offset"], default=None, help="Plane placement mode. Default by_label uses one selected label-contained segment per label.")
    parser.add_argument("--plane-config", default=None, help="Standalone per-label plane JSON shared with the GUI. Missing labels are disabled.")
    parser.add_argument("--plane-count", type=int, default=None, help="Global plane modes only: plane count; -1 places every position that fits. By-label counts come from planes.label_rules.")
    parser.add_argument("--plane-anchor", choices=["start", "center", "end", "junction"], default=None, help="Anchor for fixed_step placement.")
    parser.add_argument("--plane-direction", choices=["toward_start", "toward_end", "both"], default=None, help="Direction from the anchor.")
    parser.add_argument("--plane-spacing-mode", choices=["distance", "fraction"], default=None, help="Interpret fixed-step spacing as millimetres or a fraction of path length.")
    parser.add_argument("--plane-spacing-ratio", type=float, default=None, help="Fixed-step spacing as a fraction of path length (for fraction mode).")
    parser.add_argument("--segmentation-filter", dest="segmentation_filter", action="store_true", help="Restrict each path and its planes/metrics to its topology-aware segmentation label (default).")
    parser.add_argument("--no-segmentation-filter", dest="segmentation_filter", action="store_false", help="Disable topology-aware segmentation path filtering.")
    parser.set_defaults(segmentation_filter=None)
    parser.add_argument("--fov-boundary-max-fraction", type=float, default=None, help="Record FOV contact evidence when contact length / outer ROI perimeter reaches this fraction (default: 0.25).")
    parser.add_argument("--no-fov-boundary-filter", dest="fov_boundary_filter", action="store_false", default=None, help="Disable FOV contact evidence for generated planes.")
    parser.add_argument("--plane-offset-mm", type=float, default=None, help="First distance in mm from a graph junction in anchored_offset mode.")
    parser.add_argument("--plane-by-distance", dest="use_center_plane", action="store_false", help="Deprecated compatibility flag. Equivalent to --plane-mode distance.")
    parser.add_argument("--cross-section-dist", type=float, default=None, help="Plane spacing in mm when using distance spacing mode.")
    parser.add_argument("--start-dist", type=float, default=None, help="Distance from path start before the first plane.")
    parser.add_argument("--end-dist", type=float, default=None, help="Distance from path end to stop placing planes.")
    parser.set_defaults(use_center_plane=None)

    parser.add_argument("--remove-small-cc", action="store_true", help="Remove small connected components before skeletonization.")
    parser.add_argument("--min-cc-volume", type=float, default=None, help="Minimum component volume in mm^3 when removal is enabled.")
    parser.add_argument("--cc-filter-mode", choices=["absolute", "relative", "hybrid", "largest"], default=None, help="Connected-component filtering mode used during skeleton preprocessing.")
    parser.add_argument("--cc-rel-min-ratio", type=float, default=None, help="Relative component threshold ratio against the largest connected component when using relative or hybrid filtering.")
    parser.add_argument("--graph-connectivity", type=int, choices=[6, 26], default=None,
                        help="Skeleton graph neighbors: 26 including edges/corners (default), or 6 face neighbors.")
    junction_group = parser.add_mutually_exclusive_group()
    junction_group.add_argument("--junction-cluster-cleanup", dest="junction_cluster_enabled", action="store_true",
        help="Simplify compact junction clusters after triangle contraction and before Flow filtering (default).")
    junction_group.add_argument("--no-junction-cluster-cleanup", dest="junction_cluster_enabled", action="store_false",
        help="Disable compact junction-cluster routing.")
    parser.set_defaults(junction_cluster_enabled=None)
    parser.add_argument("--junction-cluster-max-extent-voxels", type=float, default=None,
        help="Optional maximum junction-cluster extent per voxel axis; 0 means unlimited (default: 0).")
    parser.add_argument("--junction-cluster-min-cycle-rank", type=int, default=None,
        help="Minimum independent-cycle count for a junction-cluster candidate (default: 2).")
    parser.add_argument("--cycle-flow-threshold", type=float, default=None,
                        help="Delete positive-label paths, including cross-label paths, with per-phase Flow C strictly below this value in [0, 1] (default: 0.25); zero disables deletions.")
    cycle_guard = parser.add_mutually_exclusive_group()
    cycle_guard.add_argument("--cycle-preserve-connectivity", dest="cycle_preserve_connectivity", action="store_true",
                             help="Keep each surviving component connected and retain positive-label coverage. Terminals and whole components may be removed (default).")
    cycle_guard.add_argument("--no-cycle-preserve-connectivity", dest="cycle_preserve_connectivity", action="store_false",
                             help="Allow Flow filtering to split or erase components and eliminate labels; unknown-label edges remain outside filtering.")
    parser.set_defaults(cycle_preserve_connectivity=None)
    parser.add_argument(
        "--min-edge-points",
        "--min-edge-count",
        dest="min_edge_points",
        type=int,
        default=None,
        help="Minimum retained graph-edge count in a terminal branch (default: 10, removes up to 9 edges); 0 or 1 disables pruning.",
    )

    parser.add_argument("--seed-ratio", type=float, default=None, help="Seed ratio for streamline rendering.")
    parser.add_argument("--tube-radius", type=float, default=None, help="Tube radius used in streamline rendering.")
    parser.add_argument(
        "--pressure-method",
        choices=["ppe", "ste", "wls", "least_squares"],
        default=None,
        help="Pressure reconstruction method: ppe (the merged LS/PPE solver), ste (Stokes estimator), wls (experimental uncertainty weighting), or legacy least_squares alias.",
    )

    parser.add_argument("--autoseg", action="store_true", help="Request automatic segmentation for complex H5 using the v1 model.")
    parser.add_argument("--joint-inference-engine", choices=("tensorrt-fp16", "tensorrt-fp32", "pytorch"), default=None,
                        help="Execution engine for the v1 checkpoint.")
    parser.add_argument("--joint-input-buffer", choices=("double", "single"), default=None,
                        help="Dual-VENC GPU inputs: double for speed (default), single for lower VRAM.")
    parser.add_argument("--autoseg-device", default=None, help="Auto, CPU, or detected GPU IDs, for example cuda:0 or cuda:0,2.")
    parser.add_argument("--precompile-joint-model", action="store_true",
                        help="Build or verify the joint model's cached TensorRT engine without a case input.")
    parser.add_argument(
        "--force-recompute-seg",
        action="store_true",
        help="Ignore H5 auto-segmentation caches tagged as PINGU-generated and rerun auto segmentation. Original or imported segmentations are not bypassed.",
    )
    parser.add_argument(
        "--ignore-embedded-segmentation",
        action="store_true",
        help="Ignore any segmentation embedded in the input (including original labels) without modifying the source file.",
    )
    parser.add_argument(
        "--segmentation-only",
        action="store_true",
        help="Stop after loading or generating segmentation; skip skeleton, planes, metrics, and videos.",
    )
    phase_unwrap_methods = ["none", "gc3D", "lap4D", "nprs"]
    phase_unwrap_methods.extend(method for method in ("pudip", "gust") if backend_available(method))
    parser.add_argument(
        "--phase-unwrap-method",
        choices=phase_unwrap_methods,
        default=None,
        help="Optional phase-unwrapping method (pudip and gust require their git-submodule backends).",
    )
    parser.add_argument(
        "--phase-unwrap-mask",
        choices=["auto", "none", "segmask", "pcmra_std", "pcmra_mean"],
        default=None,
        help="Method-specific mask: traditional methods support none/segmask; learned methods also support pcmra_std/pcmra_mean. Auto defaults to none or pcmra_std.",
    )
    parser.add_argument("--phase-unwrap-device", choices=["auto", "cpu", "cuda"], default=None, help="Device for phase unwrapping; lap4D uses CUDA when available.")

    parser.add_argument(
        "--with",
        dest="requested_metrics",
        default=None,
        help="Comma-separated optional computations to enable. Supported: pwv,wss,tke,pg,vortex,dissipation. Default computes only plane metrics.",
    )
    parser.add_argument(
        "--video",
        dest="requested_videos",
        default=None,
        help="Comma-separated videos to export. Supported: plane,wss,tke,pg,streamlines.",
    )
    parser.add_argument("--fps", type=int, default=None, help="Output video FPS.")
    parser.add_argument("--plane-rotation-frames", type=int, default=None, help="Frame count for plane rotation video.")

    parser.add_argument("--camera-view", default=None, help="Camera preset used for rendered videos.")
    parser.add_argument("--camera-distance-scale", type=float, default=None, help="Camera distance scale for rendered videos.")
    parser.add_argument("--rotate-dynamic-video", dest="rotate_dynamic_video", action="store_true", help="Rotate dynamic videos while sweeping time.")
    parser.add_argument("--no-rotate-dynamic-video", dest="rotate_dynamic_video", action="store_false", help="Disable dynamic video rotation.")
    parser.add_argument("--dynamic-rotation-frames", type=int, default=None, help="Rotation frame count for dynamic videos.")
    parser.add_argument("--dynamic-time-repeat", type=int, default=None, help="Repeat each time frame this many times in dynamic videos.")
    parser.add_argument("--dynamic-rotation-elevation-deg", type=float, default=None, help="Optional elevation override for dynamic rotation.")

    parser.add_argument("--add-plane-idx", action="store_true", help="Annotate plane indices in the plane video.")
    parser.add_argument("--add-path-idx", dest="add_path_idx", action="store_true", help="Annotate path indices in the plane video.")
    parser.add_argument("--no-path-idx", dest="add_path_idx", action="store_false", help="Disable path index annotations in the plane video.")
    parser.set_defaults(add_path_idx=None, rotate_dynamic_video=None)
    return parser


_TASKS = {
    "inspect": "Preview H5 groups and calibration without running analysis.",
    "run": "Process one case or a batch with automatic planes and basic measurements.",
    "segment": "Generate or reuse segmentation and stop before geometry.",
    "measure": "Measure automatic or imported planes and optional derived metrics.",
    "video": "Run analysis and export selected video families.",
    "engine": "Prepare the joint model TensorRT engine.",
}


def _task_help(command=None):
    if command is None:
        print("usage: pingu-run <task> [options]\n       pingu-run INPUT... [options]\n")
        for name, summary in _TASKS.items():
            print(f"  {name:9} {summary}")
        print("\nFirst scan: pingu-run inspect demo_data.h5\nOpen analysis_report.html for case details. The batch processing.log contains stage timings and diagnostics.\nUse pingu-run <task> --help for examples or pingu-run --help-all for every option.")
        return
    examples = {
        "inspect": "scan.h5",
        "run": "scan.h5 --output-dir results",
        "measure": "target.h5 --import-planes source/plane_positions.json --plane-import-mode world",
        "segment": "scan.h5 --joint-inference-engine pytorch --no-cache-write",
        "engine": "--joint-inference-engine tensorrt-fp16 --autoseg-device cuda:0",
        "video": "scan.h5 --video plane --fps 10",
    }
    print(_TASKS[command])
    print(f"\n  pingu-run {command} {examples[command]}")
    if command == "inspect":
        print("Check the group, phases, calibration and segmentation before running analysis.")
    elif command != "engine":
        print("For CPU validation of the joint model, add --joint-inference-engine pytorch --autoseg-device cpu.")
        print("Use --no-cache-write to leave the input H5 unchanged.")
    if command != "inspect":
        flags = {
            "run": ("--output-dir", "--no-cache-write", "--joint-inference-engine", "--dual-venc-mode"),
            "measure": ("--import-planes", "--plane-import-mode", "--with", "--output-dir"),
            "segment": ("--joint-inference-engine", "--autoseg-device", "--no-cache-write", "--output-dir"),
            "video": ("--video", "--fps", "--plane-rotation-frames", "--output-dir"),
            "engine": ("--joint-inference-engine", "--autoseg-device"),
        }
        parser = build_parser()
        print()
        for flag in flags[command]:
            action = next(a for a in parser._actions if flag in a.option_strings)
            print(f"  {flag:26} {action.help}")
        print("\nUse --config-dir DIR to choose module settings. See --help-all for advanced options.")


def _inspect_inputs(files):
    from pingu.algorithms.data import discover_h5_input_cases, inspect_h5_input_case
    from pingu.algorithms.data.h5_index import summarize_h5_preview
    parser = argparse.ArgumentParser(prog="pingu-run inspect")
    parser.add_argument("inputs", nargs="+")
    failed = False
    for path in parser.parse_args(files).inputs:
        try:
            cases = discover_h5_input_cases(path)
            if not cases:
                raise ValueError("No supported H5 group")
            for case in cases:
                information = case.metadata
                if not information.get("preview"):
                    information = inspect_h5_input_case(case)
                group = "/" + str(case.source_group or "").strip("/")
                print(path, f"H5 group: {group}", summarize_h5_preview(information), sep="\n")
                if information["preview"].get("errors"):
                    failed = True
                    print("Fix the input errors above before processing this group.")
                elif information.get("has_embedded_segmentation"):
                    print("Review the embedded segmentation before measurement.")
                elif information.get("has_complex_encodings"):
                    print("The v1 model can generate a missing segmentation. See pingu-run run --help.")
                else:
                    print("For automatic planes, supply a mask in the H5 or use File > Import Segmentation in the GUI.")
        except (OSError, ValueError, KeyError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed = True
    return int(failed)


def _print_run_summary(results):
    for row in results:
        summary = row.get("summary") or {}
        report = summary.get("quality_report") or {}
        result = summary.get("completeness") or report.get("completeness") or {}
        source = Path(row.get("file") or summary.get("input") or "")
        name = row.get("case") or source.name or "Case"
        if name == source.stem:
            name = source.name
        state = completion_status(row)
        fields = [f"{state.capitalize():<10} {name}", *counts_text(summary)]
        if row.get("error"):
            detail = row.get("error_message") or str(row["error"]).strip().splitlines()[-1]
            fields.append(" ".join(detail.split()))
        print("    ".join(fields))
        if state == "complete":
            continue
        issues = [issue for issue in result.get("issues", []) if issue.get("status") in {"failed", "missing"}]
        for issue in issues:
            text = "    ".join(str(issue.get(k)) for k in ("title", "summary", "action") if issue.get(k))
            print(f"  {issue['status'].capitalize()}    {text}")
        if not issues and not row.get("error"):
            for key, value in summary.get("outputs", {}).items():
                if value in {"missing", "failed", "unsupported", "not_assessable"}:
                    print(f"  {key}    {value.replace('_', ' ')}")


def _run_analysis(config):
    root = Path(config.output_dir)
    try:
        root.mkdir(parents=True, exist_ok=True)
        with (root / "processing.log").open("w", encoding="utf-8", buffering=1) as log:
            try:
                with redirect_stdout(log):
                    results, _ = run_batch(config)
            except Exception:
                traceback.print_exc(file=log)
                raise
    except Exception as exc:
        print(f"Failed     {type(exc).__name__}    {exc}", file=sys.stderr)
        return 1
    if not results:
        print("Missing    No supported H5 or DICOM inputs found.", file=sys.stderr)
        return 1
    _print_run_summary(results)
    try:
        progress = json.loads((root / "batch_progress.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"Failed     Batch progress    {exc}", file=sys.stderr)
        return 1
    if progress.get("batch_html_status") == "failed":
        print(f"Failed     Batch report    {progress.get('batch_html_error')}", file=sys.stderr)
        return 1
    return 0 if all(row.get("status") == "ok" and completion_status(row) == "complete"
                    for row in results) else 1


def main() -> int:
    argv = sys.argv[1:]
    command = None
    if argv and argv[0] in _TASKS:
        command, argv = argv[0], argv[1:]
    if argv in (["--help"], ["-h"]):
        _task_help(command)
        return 0
    if command == "inspect" and "--help-all" not in argv:
        return _inspect_inputs(argv)
    parser = build_parser()
    if "--help-all" in argv:
        parser.print_help()
        return 0
    args = parser.parse_args(argv)
    if command == "segment":
        args.segmentation_only = True
    elif command == "engine":
        args.precompile_joint_model = True
    elif command == "video" and not args.requested_videos:
        args.requested_videos = "plane"
    if command and command != "engine" and args.precompile_joint_model:
        parser.error("Use pingu-run engine to precompile the model.")
    if command in ("measure", "video") and args.segmentation_only:
        parser.error("Measurement and video tasks require processing beyond segmentation.")
    if command == "measure" and args.skip_plane_metrics:
        parser.error("The measure task requires plane metrics.")
    if command == "segment" and (args.requested_metrics or args.requested_videos or args.reuse_planes):
        parser.error("Use pingu-run measure or video for planes, metrics and videos.")
    if args.precompile_joint_model:
        if args.inputs:
            parser.error("--precompile-joint-model takes no case inputs.")
        config = PINGUConfig.from_config_dir(args.config_dir)
        engine = args.joint_inference_engine or config.joint_inference_engine
        device = args.autoseg_device or config.autoseg_device
        if engine not in ("tensorrt-fp16", "tensorrt-fp32"):
            parser.error("--precompile-joint-model requires a TensorRT inference engine.")
        try:
            from pingu.algorithms.segmentation.joint_model import precompile_joint_model

            paths = precompile_joint_model(device=device, engine=engine,
                                           progress=lambda event: print(event["message"], flush=True))
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            print(f"Joint model precompilation failed: {exc}", file=sys.stderr)
            return 1
        for path in paths:
            print(f"TensorRT engine ready: {path}")
        return 0
    if not args.inputs:
        parser.error("the following arguments are required: inputs")
    if args.manual_planes and args.reuse_planes:
        parser.error("--add-plane and --add-plane-with-normal cannot be combined with --import-planes.")
    if args.manual_planes and args.segmentation_only:
        parser.error("Explicit plane placement requires running beyond segmentation.")
    if args.plane_metric_worker_limit is not None and args.plane_metric_worker_limit < 0:
        parser.error("--plane-metric-worker-limit must be nonnegative.")
    config = PINGUConfig.from_config_dir(args.config_dir, inputs=args.inputs)

    overrides = {
        "output_dir": args.output_dir,
        "dual_venc_mode": args.dual_venc_mode,
        "dual_venc_method": args.dual_venc_method,
        "dual_venc_temporal_difference": args.dual_venc_temporal_difference,
        "reuse_planes": args.reuse_planes,
        "plane_import_mode": args.plane_import_mode,
        "manual_planes": args.manual_planes,
        "manual_plane_coordinates": args.plane_coordinates,
        "export_planes": args.export_planes,
        "use_multithread": args.use_multithread,
        "plane_metric_worker_limit": args.plane_metric_worker_limit,
        "background_phase_correction": args.background_phase_correction,
        "correction_all": True if args.correction else None,
        "generate_pcmra": args.generate_pcmra,
        "noise_removal": args.noise_removal,
        "noise_removal_method": args.noise_removal_method,
        "noise_magnitude_fraction": args.noise_magnitude_fraction,
        "noise_velocity_std_max": args.noise_velocity_std_max,
        "noise_local_magnitude_ratio": args.noise_local_magnitude_ratio,
        "noise_local_sigma_mm": args.noise_local_sigma_mm,
        "noise_velocity_gate_enabled": args.noise_velocity_gate_enabled,
        "noise_velocity_percentile": args.noise_velocity_percentile,
        "noise_velocity_threshold": args.noise_velocity_threshold,
        "background_phase_method": args.bgc_method,
        "background_phase_corr_fit_order": args.background_phase_fit_order,
        "background_phase_threshold": args.background_phase_threshold,
        "background_phase_wrls_lambda": args.bgc_wrls_lambda,
        "background_phase_wrls_magnitude_threshold": args.bgc_wrls_magnitude_threshold,
        "background_phase_wrls_mid_fov_fraction": args.bgc_wrls_mid_fov_fraction,
        "background_phase_wrls_mid_slice_fraction": args.bgc_wrls_mid_slice_fraction,
        "background_phase_wrls_arto_iterations": args.bgc_wrls_arto_iterations,
        "background_phase_wrls_tau": args.bgc_wrls_tau,
        "background_phase_wrls_delta": args.bgc_wrls_delta,
        "background_phase_wrls_central_probability": args.bgc_wrls_central_probability,
        "background_phase_wrls_fista_iterations": args.bgc_wrls_fista_iterations,
        "background_phase_wrls_gmm_iterations": args.bgc_wrls_gmm_iterations,
        "dual_venc_ratio1": args.dual_venc_ratio1,
        "dual_venc_ratio2": args.dual_venc_ratio2,
        "force_recompute_corr": args.force_recompute_corr,
        "background_phase_write_cache": args.background_phase_write_cache,
        "write_segmentation_cache": (
            False if args.background_phase_write_cache is False else None
        ),
        "dicom_backend": args.dicom_backend,
        "dicom_h5_dir": args.dicom_h5_dir,
        "path_smoothing_method": args.path_smoothing_method,
        "path_smoothing_radius_factor": args.path_smoothing_radius_factor,
        "path_smoothing_max_displacement_ratio": args.path_smoothing_max_displacement_ratio,
        "path_smoothing_sample_step_mm": args.path_smoothing_sample_step_mm,
        "path_smoothing_radius_sigma_mm": args.path_smoothing_radius_sigma_mm,
        "path_smoothing_backend": args.path_smoothing_backend,
        "plane_mode": args.plane_mode,
        "plane_config": args.plane_config,
        "plane_count": args.plane_count,
        "use_center_plane": args.use_center_plane,
        "cross_section_dist": args.cross_section_dist,
        "start_dist": args.start_dist,
        "end_dist": args.end_dist,
        "plane_anchor": args.plane_anchor,
        "plane_offset_mm": args.plane_offset_mm,
        "plane_direction": args.plane_direction,
        "plane_spacing_mode": args.plane_spacing_mode,
        "plane_spacing_ratio": args.plane_spacing_ratio,
        "segmentation_filter": args.segmentation_filter,
        "fov_boundary_filter": args.fov_boundary_filter,
        "fov_boundary_max_fraction": args.fov_boundary_max_fraction,
        "min_cc_volume": args.min_cc_volume,
        "cc_filter_mode": args.cc_filter_mode,
        "cc_rel_min_ratio": args.cc_rel_min_ratio,
        "min_edge_points": args.min_edge_points,
        "graph_connectivity": args.graph_connectivity,
        "cycle_flow_threshold": args.cycle_flow_threshold,
        "cycle_preserve_connectivity": args.cycle_preserve_connectivity,
        "junction_cluster_enabled": args.junction_cluster_enabled,
        "junction_cluster_max_extent_voxels": args.junction_cluster_max_extent_voxels,
        "junction_cluster_min_cycle_rank": args.junction_cluster_min_cycle_rank,
        "seed_ratio": args.seed_ratio,
        "tube_radius": args.tube_radius,
        "pressure_method": args.pressure_method,
        "autoseg_device": args.autoseg_device,
        "joint_inference_engine": args.joint_inference_engine,
        "joint_input_buffer": args.joint_input_buffer,
        "force_recompute_seg": args.force_recompute_seg,
        "ignore_embedded_segmentation": args.ignore_embedded_segmentation,
        "segmentation_only": args.segmentation_only,
        "phase_unwrap_enabled": (None if args.phase_unwrap_method is None else args.phase_unwrap_method != "none"),
        "phase_unwrap_method": args.phase_unwrap_method,
        "phase_unwrap_mask": args.phase_unwrap_mask,
        "phase_unwrap_device": args.phase_unwrap_device,
        "requested_metrics": [] if args.requested_metrics is None else [args.requested_metrics],
        "requested_videos": [] if args.requested_videos is None else [args.requested_videos],
        "fps": args.fps,
        "plane_rotation_frames": args.plane_rotation_frames,
        "camera_view": args.camera_view,
        "camera_distance_scale": args.camera_distance_scale,
        "rotate_dynamic_video": args.rotate_dynamic_video,
        "dynamic_rotation_frames": args.dynamic_rotation_frames,
        "dynamic_time_repeat": args.dynamic_time_repeat,
        "dynamic_rotation_elevation_deg": args.dynamic_rotation_elevation_deg,
        "add_path_idx": args.add_path_idx,
    }
    for key, value in overrides.items():
        if value is not None:
            setattr(config, key, value)

    if args.plane_config is not None:
        config.plane_label_rules = None

    if args.skip_derived:
        config.skip_derived = True
    if args.skip_wss:
        config.skip_wss = True
    if args.skip_tke:
        config.skip_tke = True
    if args.skip_pressure_gradient:
        config.skip_pressure_gradient = True
    if args.skip_plane_metrics:
        config.skip_plane_metrics = True
    if args.remove_small_cc:
        config.remove_small_cc = True
    if args.add_plane_idx:
        config.add_plane_idx = True
    if args.autoseg:
        config.autoseg = True

    selected_method = str(config.phase_unwrap_method or "").strip().lower()
    if selected_method in {"pudip", "pudip-flow", "pudipflow", "gust", "gust-flow", "gustflow"}:
        if not backend_available(config.phase_unwrap_method):
            parser.error(
                f"phase unwrapping method {config.phase_unwrap_method!r} requires the optional backends; "
                "install them with pip install .[pu]"
            )

    method = config.phase_unwrap_method
    if config.correction_all and str(method).lower() in {"", "none", "disabled"}:
        method = "lap4D"
    if str(method).lower() not in {"", "none", "disabled"}:
        try:
            resolve_mask_source(method, config.phase_unwrap_mask)
        except ValueError as exc:
            parser.error(str(exc))
    from .case_types import NoiseRemovalConfig
    try:
        NoiseRemovalConfig(method=config.noise_removal_method, magnitude_fraction=config.noise_magnitude_fraction,
                           velocity_std_max=config.noise_velocity_std_max,
                           local_magnitude_ratio=config.noise_local_magnitude_ratio,
                           local_sigma_mm=config.noise_local_sigma_mm,
                           velocity_gate_enabled=config.noise_velocity_gate_enabled,
                           velocity_percentile=config.noise_velocity_percentile,
                           velocity_threshold=config.noise_velocity_threshold)
    except ValueError as exc:
        parser.error(str(exc))
    return _run_analysis(config)


if __name__ == "__main__":
    raise SystemExit(main())
