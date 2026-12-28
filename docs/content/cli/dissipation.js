handbook.cli({
  "topic": "dissipation",
  "cli": "measure case.h5 --with dissipation --output-dir results/dissipation --no-cache-write",
  "note": [
    "`summary.json` 包含 `viscous_dissipation` 汇总。体素有效域见 `derived_metrics_pixelwise.h5`。",
    "`summary.json` includes `viscous_dissipation`. Voxel support is recorded in `derived_metrics_pixelwise.h5`."
  ]
});
