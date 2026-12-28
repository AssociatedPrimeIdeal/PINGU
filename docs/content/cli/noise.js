handbook.cli({
  "topic": "noise",
  "cli": "run case.h5 --noise-removal --generate-pcmra --output-dir results/noise --no-cache-write",
  "more": [
    {
      "title": [
        "只关显示筛选",
        "Disable display screening only"
      ],
      "cli": "run case.h5 --no-noise-removal --generate-pcmra --output-dir results/display-off --no-cache-write",
      "note": [
        "此开关不影响 Measurements。",
        "This option leaves measurement screening unchanged."
      ]
    },
    {
      "title": [
        "只关测量筛选",
        "Disable measurement screening only"
      ],
      "cli": "run case.h5 --config-dir ./compare --output-dir results/measure-off --no-cache-write",
      "note": [
        "复制整套 configs 到 compare。只把副本的 measurement_noise.json 中 enabled 改成 false。以相同切面比较两份 plane_metrics.json 中的 effective_area_mm2 和流量。",
        "Copy the configs directory to compare. In that copy set enabled to false in measurement_noise.json. Compare effective_area_mm2 and flow for matching planes in the two plane_metrics.json files."
      ]
    }
  ],
  "note": [
    "`pcmra_noise_mask.h5` 的 `mask` 为保留区域。`pcmra.h5` 存储未遮挡数值。",
    "`mask` in `pcmra_noise_mask.h5` identifies retained voxels. `pcmra.h5` stores unmasked values."
  ]
});
