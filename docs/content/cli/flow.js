handbook.cli({
  "topic": "flow",
  "cli": "measure demo_data.h5 --joint-inference-engine pytorch --output-dir results --no-cache-write",
  "note": [
    "`plane_metrics.json` 中以 `sample_valid_t` 标记逐期有效性，`flowrate_signed_mL_s` 对应 GUI 的 Flowrate。",
    "In `plane_metrics.json`, `sample_valid_t` indicates phase validity and `flowrate_signed_mL_s` matches Flowrate in the GUI."
  ]
});
