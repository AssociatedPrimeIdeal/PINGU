handbook.cli({
  "topic": "bgc",
  "cli": "run demo_data.h5 --joint-inference-engine pytorch --no-cache-write --output-dir results",
  "more": [
    {
      "title": [
        "幅度与速度 H5 或转换后的 DICOM",
        "Magnitude/velocity H5 or converted DICOM"
      ],
      "cli": "run normalized.h5 --bgc --bgc-method wrls_arto --no-cache-write --output-dir results/bgc",
      "note": [
        "仅对未经校正的输入启用传统拟合。",
        "Enable conventional fitting only on uncorrected input."
      ]
    },
    {
      "title": [
        "强制重新拟合",
        "Force a new fit"
      ],
      "note": [
        "确认是未校正的原始输入后，加 --force-recompute-corr。复数 H5 的命令无需 --bgc。",
        "For uncorrected source data, add --force-recompute-corr. Omit --bgc on complex H5."
      ],
      "cli": "run normalized.h5 --bgc --force-recompute-corr --no-cache-write --output-dir results/refit"
    }
  ],
  "note": [
    "复数输入自动补齐缺失校正。联合模型输出 `*_bgc.h5`。",
    "Complex inputs use the joint model for missing correction fields. Output goes to `*_bgc.h5`."
  ]
});
