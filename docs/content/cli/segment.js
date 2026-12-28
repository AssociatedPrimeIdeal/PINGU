handbook.cli({
  "topic": "segment",
  "cli": "segment demo_data.h5 --joint-inference-engine pytorch --no-cache-write --output-dir results",
  "note": [
    "只处理分割与背景校正，跳过中心线、布面和测量。CPU 推理追加 `--autoseg-device cpu`。",
    "Stop after segmentation and background correction. Add `--autoseg-device cpu` for CPU inference."
  ]
});
