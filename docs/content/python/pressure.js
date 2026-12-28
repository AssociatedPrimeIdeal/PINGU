handbook.python({
  "topic": "pressure",
  "examples": [
    [
      "compute_pressure_gradient_metrics",
      "计算压力梯度与相对压力",
      "包含压力梯度和相对压力场的字典",
      "Dictionary containing pressure gradients and relative pressure fields"
    ],
    [
      "compute_plane_pressure_difference",
      "计算两个切面的压差",
      "字典中的 pressure_difference_Pa_t 保存各时相的压差（Pa）",
      "Dictionary with per-phase pressure differences in Pa under pressure_difference_Pa_t"
    ]
  ],
  "step": null,
  "functions": {
    "compute_pressure_gradient_metrics": {
      "name": "compute_pressure_gradient_metrics",
      "module": "pingu.algorithms.metrics.pressure",
      "public": false,
      "code": "from pingu.algorithms.metrics.pressure import compute_pressure_gradient_metrics\n\nresult = compute_pressure_gradient_metrics(\n    ws.segmask_binary, ws.flow_raw, ws.resolution, ws.rr,\n    origin=ws.origin, pressure_method=\"ppe\",\n)",
      "signature": "compute_pressure_gradient_metrics(mask4d, flow, spacing, rr, rho=1060.0, viscosity=4.0, smoothing_sigma=0.0, support_erosion_iters=0, use_convective_acceleration=True, pressure_method='ppe', centerline_paths=None, origin=(0, 0, 0), *, spatial_gradient=None, spatial_terms=None)",
      "params": [
        [
          "mask4d",
          "array",
          null,
          "逐时相二值掩膜 (X,Y,Z,T)",
          "Time-resolved binary mask (X,Y,Z,T)"
        ],
        [
          "flow",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "spacing",
          "tuple / array",
          null,
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "rr",
          "float",
          null,
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "rho",
          "float",
          "1060.0",
          "流体密度（kg/m³）",
          "Density in kg/m³"
        ],
        [
          "viscosity",
          "float",
          "4.0",
          "流体动力黏度（mPa·s）",
          "Dynamic viscosity in mPa·s"
        ],
        [
          "smoothing_sigma",
          "float",
          "0.0",
          "空间高斯平滑尺度",
          "Spatial Gaussian smoothing scale"
        ],
        [
          "support_erosion_iters",
          "int",
          "0",
          "从边界向内腐蚀的次数",
          "Number of boundary erosion steps"
        ],
        [
          "use_convective_acceleration",
          "bool",
          "True",
          "计入对流加速度项",
          "Include convective acceleration"
        ],
        [
          "pressure_method",
          "str",
          "'ppe'",
          "选择相对压力场求解方法。",
          "Select ppe, ste or experimental wls. The least_squares alias resolves to ppe."
        ],
        [
          "centerline_paths",
          "sequence",
          "None",
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "origin",
          "tuple",
          "(0, 0, 0)",
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "spatial_gradient",
          "array",
          "None",
          "速度的空间梯度",
          "Spatial velocity gradient"
        ],
        [
          "spatial_terms",
          "dict",
          "None",
          "预先计算的空间项",
          "Precomputed spatial terms"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "compute_plane_pressure_difference": {
      "name": "compute_plane_pressure_difference",
      "module": "pingu.algorithms.metrics.pressure_comparison",
      "public": false,
      "code": "from pingu.algorithms.metrics.pressure_comparison import compute_plane_pressure_difference\n\nresult = compute_plane_pressure_difference(planes, metrics, mask, spacing, origin, pressure, support)",
      "signature": "compute_plane_pressure_difference(planes, metrics, mask, spacing, origin, pressure, support, *, branch_labels=None, labels3=None, labels4=None, field_spacing=None)",
      "params": [
        [
          "planes",
          "sequence",
          null,
          "切面对象列表",
          "Sequence of plane objects"
        ],
        [
          "metrics",
          "dict / list",
          null,
          "按切面组织的测量结果",
          "Measurement results by plane"
        ],
        [
          "mask",
          "array",
          null,
          "有效区域掩膜",
          "Mask of the valid domain"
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
          "tuple / array",
          null,
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "pressure",
          "array",
          null,
          "相对压力场",
          "Relative pressure field"
        ],
        [
          "support",
          "array",
          null,
          "有效计算区域的掩膜",
          "Valid calculation domain"
        ],
        [
          "branch_labels",
          "array",
          "None",
          "每个体素的分支编号",
          "Branch identifiers per voxel"
        ],
        [
          "labels3",
          "array",
          "None",
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "labels4",
          "array",
          "None",
          "逐时相血管标签图",
          "Time-resolved vessel label map"
        ],
        [
          "field_spacing",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ]
      ],
      "needs": [
        "planes",
        "metrics",
        "mask",
        "spacing",
        "origin",
        "pressure",
        "support"
      ]
    }
  }
});
