handbook.python({
  "topic": "tke",
  "examples": [
    [
      "compute_tke_metrics",
      "计算湍流动能",
      "含 tke_array、tke_peak 和 tke_volume 的字典，分别为各时相的能量密度、逐体素时间峰值和用于显示的体数据",
      "Dictionary containing tke_array (density by phase), tke_peak (temporal maximum per voxel) and tke_volume (volume for display)"
    ],
    [
      "compute_tke_array_from_sigma",
      "由速度离散度计算 TKE",
      "湍流动能密度数组（J/m³）",
      "Turbulent kinetic energy density array in J/m³"
    ]
  ],
  "step": null,
  "functions": {
    "compute_tke_metrics": {
      "name": "compute_tke_metrics",
      "module": "pingu.algorithms.metrics.volume",
      "public": false,
      "code": "from pingu.algorithms.metrics.volume import compute_tke_metrics\n\nresult = compute_tke_metrics(mask4d, spacing, sigma=sigma)",
      "signature": "compute_tke_metrics(mask4d, spacing, origin=(0, 0, 0), tke_array=None, sigma=None, rho=1060.0)",
      "params": [
        [
          "mask4d",
          "array",
          null,
          "逐时相二值掩膜 (X,Y,Z,T)",
          "Time-resolved binary mask (X,Y,Z,T)"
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
          "tke_array",
          "array",
          "None",
          "已有的湍流动能密度（J/m³），可为单个三维体数据或逐时相数据",
          "Supplied TKE density in J/m³ as a single volume or a time series"
        ],
        [
          "sigma",
          "array",
          "None",
          "三个方向的体素内速度标准差（cm/s），形状为 (X, Y, Z, 3) 或 (X, Y, Z, T, 3)",
          "Intravoxel velocity standard deviation in cm/s along three axes, with shape (X, Y, Z, 3) or (X, Y, Z, T, 3)"
        ],
        [
          "rho",
          "float",
          "1060.0",
          "流体密度（kg/m³）",
          "Density in kg/m³"
        ]
      ],
      "needs": [
        "mask4d",
        "spacing",
        "sigma"
      ]
    },
    "compute_tke_array_from_sigma": {
      "name": "compute_tke_array_from_sigma",
      "module": "pingu.algorithms.metrics.volume",
      "public": false,
      "code": "from pingu.algorithms.metrics.volume import compute_tke_array_from_sigma\n\nresult = compute_tke_array_from_sigma(sigma)",
      "signature": "compute_tke_array_from_sigma(sigma, rho=1060.0)",
      "params": [
        [
          "sigma",
          "array",
          null,
          "三个方向的体素内速度标准差（cm/s），形状为 (X, Y, Z, 3) 或 (X, Y, Z, T, 3)",
          "Intravoxel velocity standard deviation in cm/s along three axes, with shape (X, Y, Z, 3) or (X, Y, Z, T, 3)"
        ],
        [
          "rho",
          "float",
          "1060.0",
          "流体密度（kg/m³）",
          "Density in kg/m³"
        ]
      ],
      "needs": [
        "sigma"
      ]
    }
  }
});
