handbook.python({
  "topic": "bgc",
  "examples": [
    [
      "apply_background_phase_correction_to_mag_flow",
      "根据幅度图拟合背景场并校正速度",
      "校正后的数据、静止组织掩膜和拟合报告",
      "Corrected data, stationary tissue mask and fit report"
    ],
    [
      "PipelineEngine.run_step",
      "按工作区设置执行背景校正",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "apply_background_phase_correction_to_complex",
      "校正复数编码",
      "校正后的数据、静止组织掩膜和拟合报告",
      "Corrected data, stationary tissue mask and fit report"
    ]
  ],
  "step": [
    "BACKGROUND_CORRECTION",
    "Apply the workspace background correction"
  ],
  "functions": {
    "apply_background_phase_correction_to_mag_flow": {
      "name": "apply_background_phase_correction_to_mag_flow",
      "module": "pingu.algorithms.phase.background",
      "public": false,
      "code": "from pingu.algorithms.phase.background import apply_background_phase_correction_to_mag_flow\n\nresult = apply_background_phase_correction_to_mag_flow(mag, flow, venc)",
      "signature": "apply_background_phase_correction_to_mag_flow(mag, flow, venc, config=None, progress_callback=None, cached_corr=None, excluded_voxels=None, *, wrapped_input=False)",
      "params": [
        [
          "mag",
          "array",
          null,
          "幅度图像",
          "Magnitude data"
        ],
        [
          "flow",
          "array",
          null,
          "速度场 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity array (X,Y,Z,T,3) in cm/s"
        ],
        [
          "venc",
          "float / array",
          null,
          "速度编码上限（cm/s）",
          "Velocity encoding limit in cm/s"
        ],
        [
          "config",
          "BackgroundPhaseCorrectionConfig",
          "None",
          "BackgroundPhaseCorrectionConfig 实例",
          "BackgroundPhaseCorrectionConfig settings"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "cached_corr",
          "array",
          "None",
          "已有的背景相位校正场",
          "Cached background correction field"
        ],
        [
          "excluded_voxels",
          "array",
          "None",
          "拟合背景场时要排除的体素",
          "Voxels excluded from the background fit"
        ],
        [
          "wrapped_input",
          "bool",
          "False",
          "输入包含相位折叠",
          "Input is wrapped"
        ]
      ],
      "needs": [
        "mag",
        "flow",
        "venc"
      ]
    },
    "apply_background_phase_correction_to_complex": {
      "name": "apply_background_phase_correction_to_complex",
      "module": "pingu.algorithms.phase.background",
      "public": false,
      "code": "from pingu.algorithms.phase.background import apply_background_phase_correction_to_complex\n\nresult = apply_background_phase_correction_to_complex(img_complex)",
      "signature": "apply_background_phase_correction_to_complex(img_complex, config=None, progress_callback=None, source_mode='complex_source', cached_corr=None, excluded_voxels=None)",
      "params": [
        [
          "img_complex",
          "array",
          null,
          "复数速度编码图像",
          "Complex velocity-encoded images"
        ],
        [
          "config",
          "BackgroundPhaseCorrectionConfig",
          "None",
          "BackgroundPhaseCorrectionConfig 实例",
          "BackgroundPhaseCorrectionConfig settings"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "source_mode",
          "str",
          "'complex_source'",
          "指定数据来源的方式",
          "Source selection mode"
        ],
        [
          "cached_corr",
          "array",
          "None",
          "已有的背景相位校正场",
          "Cached background correction field"
        ],
        [
          "excluded_voxels",
          "array",
          "None",
          "拟合背景场时要排除的体素",
          "Voxels excluded from the background fit"
        ]
      ],
      "needs": [
        "img_complex"
      ]
    }
  }
});
