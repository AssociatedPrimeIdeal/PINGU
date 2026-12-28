handbook.python({
  "topic": "vortex",
  "examples": [
    [
      "compute_vortex_metrics",
      "计算涡量和旋涡指标",
      "各空间运动学指标的结果",
      "Kinematic fields"
    ]
  ],
  "step": null,
  "functions": {
    "compute_vortex_metrics": {
      "name": "compute_vortex_metrics",
      "module": "pingu.algorithms.metrics.volume",
      "public": false,
      "code": "from pingu.algorithms.metrics.volume import compute_vortex_metrics\n\nresult = compute_vortex_metrics(mask4d, flow, spacing)",
      "signature": "compute_vortex_metrics(mask4d, flow, spacing, *, smoothing_sigma=0.0, support_erosion_iters=0, spatial_gradient=None)",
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
          "spatial_gradient",
          "array",
          "None",
          "速度的空间梯度",
          "Spatial velocity gradient"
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
