handbook.cli({
  "topic": "smooth",
  "cli": "measure case.h5 --path-smoothing radius_adaptive --output-dir results/smooth --no-cache-write",
  "note": [
    "设为 `none` 禁用平滑。对照计算使用独立输出目录。",
    "Use `none` to disable smoothing and a separate output folder for comparison."
  ]
});
