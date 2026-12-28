handbook.cli({
  "topic": "unwrap",
  "cli": "run case.h5 --phase-unwrap-method lap4D --output-dir results --no-cache-write",
  "more": [
    {
      "title": [
        "合并双 VENC",
        "Combine dual VENC"
      ],
      "cli": "run dual.h5 --dual-venc-mode dv --dual-venc-method sdv --no-cache-write --output-dir results/dv",
      "note": [
        "使用两套编码的原始复数 H5。需要同时解缠时追加 --phase-unwrap-method lap4D。",
        "Supply dual-encoding complex H5. Add --phase-unwrap-method lap4D if unwrapping is also needed."
      ]
    }
  ],
  "note": [
    "单编码解缠采用示例中的 `lap4D`。双编码合并方式另由 `--dual-venc-method` 控制。",
    "This example unwraps with `lap4D`. The separate `--dual-venc-method` flag controls dual-encoding synthesis."
  ]
});
