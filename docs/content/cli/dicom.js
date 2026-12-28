handbook.cli({
  "topic": "dicom",
  "cli": "run ./dicom --dicom-h5-dir ./converted --output-dir results --no-cache-write",
  "note": [
    "转换后的 H5 保存至 `converted/`。后续布面需要有效分割。",
    "Converted H5 files are stored in `converted/`. Plane placement requires a valid mask."
  ]
});
