handbook.cli({
  "topic": "placement",
  "cli": "measure case.h5 --plane-mode by_label --output-dir results --no-cache-write",
  "more": [
    {
      "title": [
        "复用已配准的坐标",
        "Reuse registered coordinates"
      ],
      "cli": "measure target.h5 --import-planes plane_positions.json --plane-import-mode world --output-dir results/reuse --no-cache-write",
      "note": [
        "替换为目标 H5 和源坐标文件。目标病例会重新测量。",
        "Supply the target H5 and source coordinates. Measurements are recomputed on the target."
      ]
    }
  ],
  "note": [
    "按标签布面。`plane_positions.json` 保存几何，`plane_qc.json` 记录定位和跳过原因。",
    "Place planes by label. `plane_positions.json` stores geometry and `plane_qc.json` records placement decisions."
  ]
});
