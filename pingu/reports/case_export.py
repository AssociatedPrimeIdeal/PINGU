from pathlib import Path


def write_case_report(workspace, output_dir, *, quality_report=None, videos=None):
    from .snapshot import build_report_snapshot, save_report_html

    if videos:
        from .media import register_report_videos
        register_report_videos(workspace, videos, {"fps": workspace.render_settings.get("fps", 12)},
                               ensure_browser=True)
    snapshot = build_report_snapshot(workspace, quality_report=quality_report)
    path = save_report_html(snapshot, str(Path(output_dir) / "analysis_report.html"))
    return {"status": "complete", "file": path, "snapshot_id": snapshot["snapshot_id"],
            "spatial_status": snapshot.get("spatial_context", {}).get("availability", "unavailable")}
