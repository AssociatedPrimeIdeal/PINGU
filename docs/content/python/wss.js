handbook.python({
  "topic": "wss",
  "examples": [
    [
      "compute_wss_metrics",
      "计算壁面剪切应力",
      "含 wss_surfaces 和 wss_volume 的字典",
      "Dictionary containing wss_surfaces and wss_volume"
    ],
    [
      "cal_wss_from_surf",
      "从血管表面计算 WSS",
      "壁面计算结果",
      "Wall shear stress data"
    ]
  ],
  "step": null,
  "functions": {
    "compute_wss_metrics": {
      "name": "compute_wss_metrics",
      "module": "pingu.algorithms.metrics.wss",
      "public": false,
      "code": "from pingu.algorithms.metrics.wss import compute_wss_metrics\n\nresult = compute_wss_metrics(\n    ws.segmask_binary, ws.flow_raw, ws.resolution, origin=ws.origin,\n)",
      "signature": "compute_wss_metrics(mask4d, flow, spacing, origin=(0, 0, 0), smoothing_iteration=200, viscosity=4.0, inward_distance=None, parabolic_fitting=True, no_slip_condition=True, max_workers=None, flow_spacing=None)",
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
          "origin",
          "tuple",
          "(0, 0, 0)",
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "smoothing_iteration",
          "int",
          "200",
          "表面平滑的迭代次数",
          "Number of surface smoothing iterations"
        ],
        [
          "viscosity",
          "float",
          "4.0",
          "流体动力黏度（mPa·s）",
          "Dynamic viscosity in mPa·s"
        ],
        [
          "inward_distance",
          "float",
          "None",
          "沿法向向血管腔内的采样距离",
          "Sampling distance into the lumen"
        ],
        [
          "parabolic_fitting",
          "bool",
          "True",
          "用抛物线拟合近壁速度分布",
          "Fit a parabolic velocity profile near the wall"
        ],
        [
          "no_slip_condition",
          "bool",
          "True",
          "使用血管壁速度为零的边界条件",
          "Enforce zero wall velocity"
        ],
        [
          "max_workers",
          "int",
          "None",
          "并行工作进程数上限",
          "Limit on concurrent workers"
        ],
        [
          "flow_spacing",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "cal_wss_from_surf": {
      "name": "cal_wss_from_surf",
      "module": "pingu.algorithms.metrics.wss",
      "public": false,
      "code": "from pingu.algorithms.metrics.wss import cal_wss_from_surf\n\nresult = cal_wss_from_surf(surf, velocity)",
      "signature": "cal_wss_from_surf(surf, velocity, viscosity=4.0, inward_distance=0.6, parabolic_fitting=True, no_slip_condition=True, support_grid=None)",
      "params": [
        [
          "surf",
          "PolyData",
          null,
          "血管壁表面网格",
          "Vessel surface mesh"
        ],
        [
          "velocity",
          "array",
          null,
          "速度数据",
          "Velocity data"
        ],
        [
          "viscosity",
          "float",
          "4.0",
          "流体动力黏度（mPa·s）",
          "Dynamic viscosity in mPa·s"
        ],
        [
          "inward_distance",
          "float",
          "0.6",
          "沿法向向血管腔内的采样距离",
          "Sampling distance into the lumen"
        ],
        [
          "parabolic_fitting",
          "bool",
          "True",
          "用抛物线拟合近壁速度分布",
          "Fit a parabolic velocity profile near the wall"
        ],
        [
          "no_slip_condition",
          "bool",
          "True",
          "使用血管壁速度为零的边界条件",
          "Enforce zero wall velocity"
        ],
        [
          "support_grid",
          "DataSet",
          "None",
          "记录管腔内有效采样范围的网格",
          "Grid identifying valid lumen samples"
        ]
      ],
      "needs": [
        "surf",
        "velocity"
      ]
    }
  }
});
