from pathlib import Path


def completion_status(row):
    if row.get("status") in {"error", "timeout", "failed"}:
        return "failed"
    summary = row.get("summary") or {}
    report = summary.get("quality_report") or {}
    result = summary.get("completeness") or report.get("completeness") or {}
    status = row.get("completeness_status") or result.get("status")
    if status in {"complete", "missing", "failed"}:
        return status
    if summary.get("analysis_report_status") == "failed" or summary.get("video_errors"):
        return "failed"
    if row.get("status") == "partial" or summary.get("output_status") in {"incomplete", "partial"}:
        return "missing"
    if summary.get("output_status") in {"complete", "needs_review"} or row.get("status") == "ok":
        return "complete"
    return "missing"


def counts_text(summary):
    report = summary.get("quality_report") or {}
    result = summary.get("completeness") or report.get("completeness") or {}
    context = report.get("run_context") or {}
    if summary.get("segmentation_only") or context.get("segmentation_only"):
        return ["segmentation"]
    parts = []
    if result:
        measure = context.get("request_measurements", not summary.get("skip_plane_metrics"))
        if context.get("request_planes", True):
            count = result.get("complete_planes" if measure else "planes_placed", 0)
            requested = result.get("planes_requested", 0)
            parts.append(f"{count}/{requested} planes" if requested else f"{count} planes")
        if measure and result.get("expected_samples", 0):
            parts.append(f"{result.get('valid_samples', 0)}/{result['expected_samples']} valid samples")
    elif summary.get("n_planes") is not None:
        parts.append(f"{summary['n_planes']} planes")
    return parts


def output_exists(value):
    if not value:
        return False
    try:
        path = Path(value)
        return path.is_file() and path.stat().st_size > 0
    except (OSError, ValueError, TypeError):
        return False
