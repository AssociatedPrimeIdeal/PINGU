from collections import Counter
from pathlib import Path
import os
import traceback

import numpy as np

from pingu.batch.status import completion_status
from pingu.batch.processing import case_status, checkpoint_batch, record_batch_result
from pingu.io.case_output import atomic_json_write, case_directory_name, case_output_directory, case_output_id
from pingu.io.planes import resolve_reuse_plane_file
from pingu.reports.geometry import add_plane_path_comparison, read_plane_paths
from pingu.runtime.tasks import TaskCancelled, check_cancelled


def _write_time_summary(results, output_dir):
    times = [row["summary"]["total_time_sec"] for row in results
             if row["status"] in {"ok", "partial"} and row["summary"].get("total_time_sec") is not None]
    if not times:
        return
    mean = float(np.mean(times))
    std = float(np.std(times, ddof=1)) if len(times) > 1 else 0.0
    formatted = f"{mean:.2f} ± {std:.2f} s"
    print(f"\nCase time: {formatted}")
    atomic_json_write(Path(output_dir) / "time_summary.json", {
        "n": len(times), "mean_sec": mean, "std_sec": std, "formatted": formatted,
    })


def run_batch_cases(cases, output_dir, process, *, reuse_planes="", export_planes="", select_case=None):
    total = len(cases)
    if not total:
        print("No supported H5 or DICOM inputs found.")
        return [], ""
    print(f"Found {total} file(s) to process.")
    single_export = str(export_planes).lower().endswith(".json")
    if single_export and total > 1:
        raise ValueError("PINGUConfig.export_planes must be a directory when processing multiple cases.")
    results = []
    checkpoint_batch(results, output_dir, total)
    last_case_out = ""
    names = Counter(case_directory_name(item).casefold() for item in cases) if reuse_planes else {}
    for case in cases:
        check_cancelled()
        try:
            duplicated = bool(reuse_planes and names[case_directory_name(case).casefold()] > 1)
            if select_case:
                case = select_case(case)
            name = case_directory_name(case)
            identity = case_output_id(case, "cli")
            reuse_file = resolve_reuse_plane_file(
                reuse_planes, name, case=case, ambiguous=duplicated, multiple=total > 1,
            )
            if reuse_planes and not os.path.isfile(reuse_file):
                raise FileNotFoundError(f"reuse plane file not found: {reuse_planes}")
            case_out = case_output_directory(output_dir, name, identity, reserve=True)
            export_file = ""
            if export_planes:
                if single_export:
                    export_file = str(export_planes)
                else:
                    directory = case_output_directory(export_planes, name, identity, reserve=True)
                    export_file = os.path.join(directory, "plane_positions.json")
            before = read_plane_paths(os.path.join(case_out, "analysis_report.html"))
            summary = process(case, case_out, reuse_file, export_file)
            result = {"file": case.input_path, "case": case.display_name,
                      "status": case_status(summary), "summary": summary}
            add_plane_path_comparison(result, before)
            last_case_out = case_out
        except TaskCancelled:
            raise
        except Exception as exc:
            detail = traceback.format_exc()
            print(f"\n[ERROR] Failed: {case.display_name or case.input_path}\n{detail}")
            result = {"file": case.input_path, "case": case.display_name, "status": "error",
                      "error": detail, "error_message": f"{type(exc).__name__}: {exc}"}
        result["execution_status"] = ("failed" if result["status"] == "error" else
                                      result["summary"].get("execution_status", "completed"))
        result["completeness_status"] = completion_status(result)
        record_batch_result(results, result, output_dir, total)

    _write_time_summary(results, output_dir)
    n_ok = sum(row["status"] == "ok" for row in results)
    print(f"\nDone: {n_ok}/{total} succeeded. Report: {Path(output_dir) / 'batch_report.json'}")
    return results, last_case_out
