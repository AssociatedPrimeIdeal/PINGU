handbook.python({
  "topic": "display",
  "examples": [
    [
      "build_multilabel_surface_t",
      "构造指定期的多标签表面",
      "三维表面",
      "Surface mesh"
    ],
    [
      "build_surface_from_mask3d",
      "从二值掩膜构造表面",
      "三维表面",
      "Surface mesh"
    ],
    [
      "launch_gui",
      "打开三维交互窗口",
      "启动 Qt 应用，关闭主窗口后退出。",
      "Launch the Qt application and exit when the main window closes."
    ]
  ],
  "step": null,
  "functions": {
    "build_multilabel_surface_t": {
      "name": "build_multilabel_surface_t",
      "module": "pingu.algorithms.geometry",
      "public": false,
      "code": "from pingu.algorithms.geometry import build_multilabel_surface_t\n\nresult = build_multilabel_surface_t(labels_4d, t, spacing)",
      "signature": "build_multilabel_surface_t(labels_4d, t, spacing, origin=(0, 0, 0))",
      "params": [
        [
          "labels_4d",
          "array",
          null,
          "逐时相血管标签图",
          "Time-resolved vessel label map"
        ],
        [
          "t",
          "int",
          null,
          "从 0 开始的时相索引",
          "Zero-based cardiac phase"
        ],
        [
          "spacing",
          "tuple / array",
          null,
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "origin",
          "tuple",
          "(0, 0, 0)",
          "三维原点（mm）",
          "Spatial origin in mm"
        ]
      ],
      "needs": [
        "labels_4d",
        "t",
        "spacing"
      ]
    },
    "build_surface_from_mask3d": {
      "name": "build_surface_from_mask3d",
      "module": "pingu.algorithms.geometry",
      "public": false,
      "code": "from pingu.algorithms.geometry import build_surface_from_mask3d\n\nresult = build_surface_from_mask3d(mask_xyz, spacing)",
      "signature": "build_surface_from_mask3d(mask_xyz, spacing, origin=(0, 0, 0), smooth_iter=1000)",
      "params": [
        [
          "mask_xyz",
          "array",
          null,
          "三维二值掩膜",
          "3D binary mask"
        ],
        [
          "spacing",
          "tuple / array",
          null,
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "origin",
          "tuple",
          "(0, 0, 0)",
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "smooth_iter",
          "int",
          "1000",
          "表面平滑的迭代次数",
          "Number of surface smoothing iterations"
        ]
      ],
      "needs": [
        "mask_xyz",
        "spacing"
      ]
    }
  }
});
