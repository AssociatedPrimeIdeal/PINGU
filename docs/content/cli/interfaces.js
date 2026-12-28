handbook.cli({
  "topic": "interfaces",
  "cli": "run ./cases --output-dir results/batch --no-cache-write",
  "note": [
    "`./cases` 仅包含待分析的 H5。每个受支持的采集组独立计入批次。",
    "This example processes H5 files in `./cases`. Each supported acquisition group counts as a separate case."
  ]
});
