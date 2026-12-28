handbook.cli({
  "topic": "reports",
  "cli": "measure case.h5 --export-planes plane_positions.json --output-dir results --no-cache-write",
  "note": [
    "`--export-planes` 按指定路径另存坐标。报告和逐期测量值保存在病例目录。",
    "`--export-planes` writes an additional coordinates file at the given path. Reports and measurements remain in the case directory."
  ]
});
