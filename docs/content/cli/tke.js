handbook.cli({
  "topic": "tke",
  "cli": "measure case.h5 --with tke --output-dir results/tke --no-cache-write",
  "note": [
    "需要已有的 TKE 场、三向速度离散度或可估计离散度的复数编码信号。逐体素结果见 `derived_metrics_pixelwise.h5`。",
    "Supply a TKE field, velocity dispersion in three directions or compatible complex data from which to estimate the dispersion. Voxel values are stored in `derived_metrics_pixelwise.h5`."
  ]
});
