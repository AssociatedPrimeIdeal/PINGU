handbook.python({
  "topic": "smooth",
  "examples": [
    [
      "prepare_centerline",
      "平滑中心线并检查偏移",
      "原始点、平滑点及报告",
      "Source, smoothed path and report"
    ],
    [
      "smooth_path_savgol",
      "Savitzky–Golay 平滑",
      "平滑后路径",
      "Smoothed path"
    ]
  ],
  "step": null,
  "functions": {
    "prepare_centerline": {
      "name": "prepare_centerline",
      "module": "pingu.algorithms.centerline.paths",
      "public": false,
      "code": "from pingu.algorithms.centerline.paths import prepare_centerline\n\nsource, smoothed, report = prepare_centerline(points)",
      "signature": "prepare_centerline(points, *, context=None, smoothing_window=15, smoothing_polyorder=2, inter_time=10, **options)",
      "params": [
        [
          "points",
          "array",
          null,
          "三维点坐标，形状 (N,3)",
          "3D coordinates with shape (N,3)"
        ],
        [
          "context",
          "PathSmoothingContext",
          "None",
          "平滑所需的管腔和半径信息",
          "Lumen and radius information for smoothing"
        ],
        [
          "smoothing_window",
          "int",
          "15",
          "平滑窗口大小",
          "Smoothing window size"
        ],
        [
          "smoothing_polyorder",
          "int",
          "2",
          "多项式阶数",
          "Polynomial degree"
        ],
        [
          "inter_time",
          "int",
          "10",
          "沿中心线重采样时的插值倍数",
          "Centerline resampling factor"
        ],
        [
          "**options",
          "dict",
          "{}",
          "传给后续计算的可选关键字参数",
          "Keyword options forwarded to the next processing step"
        ]
      ],
      "needs": [
        "points"
      ]
    },
    "smooth_path_savgol": {
      "name": "smooth_path_savgol",
      "module": "pingu.algorithms.centerline.paths",
      "public": false,
      "code": "from pingu.algorithms.centerline.paths import smooth_path_savgol\n\nresult = smooth_path_savgol(points)",
      "signature": "smooth_path_savgol(points, window=15, polyorder=3)",
      "params": [
        [
          "points",
          "array",
          null,
          "三维点坐标，形状 (N,3)",
          "3D coordinates with shape (N,3)"
        ],
        [
          "window",
          "int",
          "15",
          "平滑窗口大小",
          "Smoothing window size"
        ],
        [
          "polyorder",
          "int",
          "3",
          "多项式阶数",
          "Polynomial degree"
        ]
      ],
      "needs": [
        "points"
      ]
    }
  }
});
