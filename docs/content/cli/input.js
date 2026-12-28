handbook.cli({
  "topic": "input",
  "cli": "inspect demo_data.h5",
  "note": [
    "可选。`inspect` 按组预览 H5 文件头，显示图像尺寸、时相数、体素间距、VENC、RR 和分割信息。它不修改文件，也不运行分析。要分析数据，直接用 `pingu-run run`。",
    "Optional. `inspect` previews each H5 group’s dimensions, phases, spacing, VENC, RR and segmentation status. It leaves the file unchanged and skips analysis. To analyze the scan, use `pingu-run run` directly."
  ]
});
