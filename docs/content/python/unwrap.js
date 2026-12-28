handbook.python({
  "topic": "unwrap",
  "examples": [
    [
      "unwrap_phase",
      "展开相位",
      "包含 flow_unwrapped 的结果字典",
      "Dictionary with flow_unwrapped"
    ],
    [
      "PipelineEngine.run_step",
      "按工作区设置解缠",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "run_case",
      "通过配置选择解缠与双 VENC 重建",
      "病例结果字典。报告生成后可从 analysis_report_file 读取报告路径。",
      "Case summary dictionary. After report generation, analysis_report_file gives the path to the report."
    ]
  ],
  "step": [
    "UNWRAP_PHASE",
    "Apply the workspace unwrapping settings"
  ],
  "functions": {
    "unwrap_phase": {
      "name": "unwrap_phase",
      "module": "pingu.algorithms.phase.unwrapping",
      "public": false,
      "code": "from pingu.algorithms.phase.unwrapping import unwrap_phase\n\nresult = unwrap_phase(phase_wrapped, mask, venc, method=\"lap4D\")",
      "signature": "unwrap_phase(phase_wrapped, mask, venc, method, *, params=None, device='auto', progress_callback=None, backend_weightmask=None, backend_center_confidence=None)",
      "params": [
        [
          "phase_wrapped",
          "np.ndarray",
          null,
          "待解缠的相位 (X,Y,Z,T,3)，单位 rad",
          "Wrapped phase (X,Y,Z,T,3) in radians"
        ],
        [
          "mask",
          "Optional[np.ndarray]",
          null,
          "有效区域掩膜",
          "Mask of the valid domain"
        ],
        [
          "venc",
          "float / array",
          null,
          "速度编码上限（cm/s）",
          "Velocity encoding limit in cm/s"
        ],
        [
          "method",
          "str",
          null,
          "解缠算法，例如 lap4D",
          "Unwrapping method, for example lap4D"
        ],
        [
          "params",
          "Optional[Dict[str, Any]]",
          "None",
          "算法的可选参数",
          "Algorithm-specific settings"
        ],
        [
          "device",
          "str",
          "'auto'",
          "运行推理或计算的设备",
          "Compute device"
        ],
        [
          "progress_callback",
          "Optional[Callable[[Dict[str, Any]], None]]",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "backend_weightmask",
          "Optional[np.ndarray]",
          "None",
          "解缠后端使用的权重掩膜",
          "Weight mask for the unwrapping backend"
        ],
        [
          "backend_center_confidence",
          "Optional[np.ndarray]",
          "None",
          "传给解缠后端的中心置信度图",
          "Central confidence map for the unwrapping backend"
        ]
      ],
      "needs": [
        "phase_wrapped",
        "mask",
        "venc"
      ]
    }
  }
});
