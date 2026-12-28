handbook.python({
  "topic": "noise",
  "examples": [
    [
      "pcmra_render_mask",
      "生成 PC-MRA 去噪掩膜",
      "三维保留掩膜与统计报告",
      "3D keep mask and statistics"
    ],
    [
      "ensure_measurement_noise_mask",
      "复用或重算测量掩膜",
      "三维保留掩膜或 None",
      "3D keep mask or None"
    ],
    [
      "build_measurement_noise_mask",
      "构建测量去噪掩膜",
      "保留掩膜和筛选报告。关闭筛选时，掩膜为 None。",
      "Keep mask and screening report. The mask is None when screening is disabled."
    ],
    [
      "PipelineEngine.run_step",
      "按工作区设置去噪",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "pcmra_display_frame",
      "提取 PC-MRA 显示帧",
      "当前三维标量场",
      "3D display field"
    ]
  ],
  "step": [
    "REMOVE_NOISE",
    "Apply the workspace noise settings"
  ],
  "functions": {
    "build_measurement_noise_mask": {
      "name": "build_measurement_noise_mask",
      "module": "pingu.algorithms.data.noise",
      "public": false,
      "code": "from pingu.algorithms.data.noise import build_measurement_noise_mask\n\nkeep, report = build_measurement_noise_mask(\n    ws.mag_raw, ws.flow_raw, ws.venc, ws.measurement_noise_params,\n    spacing=ws.resolution,\n)",
      "signature": "build_measurement_noise_mask(magnitude, velocity, venc, config, *, spacing=None)",
      "params": [
        [
          "magnitude",
          "array",
          null,
          "幅度图像",
          "Magnitude data"
        ],
        [
          "velocity",
          "array",
          null,
          "速度数据",
          "Velocity data"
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
          "MeasurementNoiseConfig",
          null,
          "MeasurementNoiseConfig 实例",
          "MeasurementNoiseConfig settings"
        ],
        [
          "spacing",
          "tuple / array",
          "None",
          "原始网格体素间距（mm），使用局部幅度法时需要。",
          "Acquisition voxel spacing in mm, required for local magnitude filtering."
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "pcmra_display_frame": {
      "name": "pcmra_display_frame",
      "module": "pingu.algorithms.data.noise",
      "public": false,
      "code": "from pingu.algorithms.data.noise import pcmra_display_frame\n\nresult = pcmra_display_frame(pcmra)",
      "signature": "pcmra_display_frame(pcmra, phase=0, *, mask=None, weight=None)",
      "params": [
        [
          "pcmra",
          "array",
          null,
          "相位对比磁共振血管成像数据",
          "Phase-contrast angiogram"
        ],
        [
          "phase",
          "int",
          "0",
          "显示的时相索引，从 0 开始",
          "Zero-based phase to display"
        ],
        [
          "mask",
          "array",
          "None",
          "有效区域掩膜",
          "Mask of the valid domain"
        ],
        [
          "weight",
          "array",
          "None",
          "逐体素显示权重",
          "Display weights per voxel"
        ]
      ],
      "needs": [
        "pcmra"
      ]
    },
    "ensure_measurement_noise_mask": {
      "name": "ensure_measurement_noise_mask",
      "module": "pingu.algorithms.data.noise",
      "public": false,
      "code": "from pingu.algorithms.data.noise import ensure_measurement_noise_mask\n\nkeep = ensure_measurement_noise_mask(ws)\nif keep is not None:\n    print(keep.shape, keep.mean())",
      "signature": "ensure_measurement_noise_mask(workspace, *, force=False)",
      "params": [
        [
          "workspace",
          "Workspace",
          null,
          "已载入幅度和速度数据的工作区。",
          "Workspace with magnitude and velocity data."
        ],
        [
          "force",
          "bool",
          "False",
          "设为 True 时跳过缓存检查，按当前配置重算。",
          "Bypass the cache and apply the current settings."
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "pcmra_render_mask": {
      "name": "pcmra_render_mask",
      "module": "pingu.algorithms.data.noise",
      "public": false,
      "code": "from pingu.algorithms.data.noise import pcmra_render_mask, noise_mask_arguments\n\nkeep, report = pcmra_render_mask(\n    ws.mag_raw, ws.flow_raw, ws.venc,\n    spacing=ws.resolution,\n    **noise_mask_arguments(ws.noise_removal_params),\n)\nnoise_mask = ~keep\nprint(report[\"retained_fraction\"])",
      "signature": "pcmra_render_mask(mag, flow, venc, *, method=\"magnitude_temporal\", magnitude_fraction=0.05, velocity_std_max=0.8, local_magnitude_ratio=0.75, local_sigma_mm=2.0, velocity_gate_enabled=True, velocity_percentile=90.0, velocity_threshold=0.1, spacing=None)",
      "params": [
        [
          "mag",
          "array",
          null,
          "三维或多时相幅度图。",
          "3D or time-resolved magnitude."
        ],
        [
          "flow",
          "array",
          null,
          "形状为 X × Y × Z × T × 3 的速度场。",
          "Velocity with shape X × Y × Z × T × 3."
        ],
        [
          "venc",
          "float / array",
          null,
          "与速度单位一致的单个或三方向编码上限。",
          "One or three encoding limits in velocity units."
        ],
        [
          "method",
          "str",
          "\"magnitude_temporal\"",
          "选择时间波动法 magnitude_temporal 或局部幅度与速度法 magnitude_local_velocity。",
          "Choose magnitude_temporal or magnitude_local_velocity."
        ],
        [
          "magnitude_fraction",
          "float",
          "0.05",
          "以时间平均幅度的最大值为基准筛除弱信号。",
          "Global threshold relative to the peak time-averaged magnitude."
        ],
        [
          "velocity_std_max",
          "float",
          "0.80",
          "时间波动法的速度标准差相对上限。",
          "Relative upper limit for temporal speed variation."
        ],
        [
          "local_magnitude_ratio",
          "float",
          "0.75",
          "局部方法中幅度与平滑后邻域幅度的比较阈值。",
          "Threshold relative to locally smoothed magnitude."
        ],
        [
          "local_sigma_mm",
          "float",
          "2.0",
          "高斯平滑尺度，单位为 mm。",
          "Gaussian smoothing scale in mm."
        ],
        [
          "velocity_gate_enabled",
          "bool",
          "True",
          "低局部幅度区域是否还需满足速度条件才会被剔除。",
          "Require a speed criterion for additional local exclusions."
        ],
        [
          "velocity_percentile",
          "float",
          "90.0",
          "各时相归一化流速的百分位数。",
          "Temporal percentile of normalized speed."
        ],
        [
          "velocity_threshold",
          "float",
          "0.1",
          "速度门限使用的归一化阈值。",
          "Normalized speed threshold for the gate."
        ],
        [
          "spacing",
          "array",
          "None",
          "三轴体素间距（mm），局部方法必需。",
          "Voxel spacing in mm, required for the local method."
        ]
      ],
      "needs": [
        "ws"
      ]
    }
  }
});
