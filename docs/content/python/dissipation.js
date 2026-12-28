handbook.python({
  "topic": "dissipation",
  "examples": [
    [
      "compute_viscous_dissipation",
      "计算黏性耗散",
      "包含耗散功率密度（W/m³）、有效区域、逐期功率（mW）和每搏耗散能量（mJ）的字典",
      "Dictionary with power density (W/m³), valid support, power by phase (mW) and energy dissipated per beat (mJ)"
    ]
  ],
  "step": null,
  "functions": {
    "compute_viscous_dissipation": {
      "name": "compute_viscous_dissipation",
      "module": "pingu.algorithms.metrics.dissipation",
      "public": false,
      "code": "from pingu.algorithms.metrics.dissipation import compute_viscous_dissipation\n\nresult = compute_viscous_dissipation(mask4d, flow, spacing)",
      "signature": "compute_viscous_dissipation(mask4d, flow, spacing, *, viscosity=4.0, rr=1000.0, spatial_gradient=None, dissipation_options=None)",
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
          "viscosity",
          "float",
          "4.0",
          "流体动力黏度（mPa·s）",
          "Dynamic viscosity in mPa·s"
        ],
        [
          "rr",
          "float",
          "1000.0",
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "spatial_gradient",
          "array",
          "None",
          "速度的空间梯度",
          "Spatial velocity gradient"
        ],
        [
          "dissipation_options",
          "dict",
          "None",
          "黏性耗散计算设置",
          "Viscous dissipation options"
        ]
      ],
      "needs": [
        "mask4d",
        "flow",
        "spacing"
      ]
    }
  }
});
