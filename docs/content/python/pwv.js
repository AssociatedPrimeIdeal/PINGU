handbook.python({
  "topic": "pwv",
  "examples": [
    [
      "compute_pwv_groups",
      "按路径组计算脉搏波速度",
      "结果与显示切面",
      "PWV results and scene planes"
    ],
    [
      "PipelineEngine.run_step",
      "计算工作区中的脉搏波速度",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "detect_waveform_foot_time_ms",
      "检测波形起始时间",
      "波足到达时间（ms）和拟合信息",
      "Wave foot arrival time in ms and fit details"
    ],
    [
      "save_pwv_results",
      "保存 PWV 结果",
      "输出路径",
      "Output path"
    ]
  ],
  "step": [
    "COMPUTE_PWV",
    "Compute pulse wave velocity in a workspace"
  ],
  "functions": {
    "compute_pwv_groups": {
      "name": "compute_pwv_groups",
      "module": "pingu.algorithms.metrics.pwv",
      "public": false,
      "code": "from pingu.algorithms.metrics.pwv import compute_pwv_groups\n\nresult = compute_pwv_groups(flow_xyzt3, segmask_raw, spacing, origin, rr_ms, skeleton_params, pwv_params)",
      "signature": "compute_pwv_groups(flow_xyzt3, segmask_raw, spacing, origin, rr_ms, skeleton_params, pwv_params, *, out_dir='', centerline_paths=None, path_index=None, rr_known=True, path_indices=None, centerline_node_paths=None)",
      "params": [
        [
          "flow_xyzt3",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "segmask_raw",
          "array",
          null,
          "输入的分割标签数组",
          "Input segmentation labels"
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
          "rr_ms",
          "float",
          null,
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "skeleton_params",
          "SkeletonParams",
          null,
          "骨架提取参数",
          "Skeleton extraction settings"
        ],
        [
          "pwv_params",
          "PwvParams",
          null,
          "脉搏波速度计算的参数",
          "Pulse wave velocity settings"
        ],
        [
          "out_dir",
          "str",
          "''",
          "导出目录",
          "Output directory"
        ],
        [
          "centerline_paths",
          "sequence",
          "None",
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "path_index",
          "int",
          "None",
          "目标路径的索引",
          "Index of the target path"
        ],
        [
          "rr_known",
          "bool",
          "True",
          "是否有可靠的心动周期时长",
          "Whether the RR interval is known"
        ],
        [
          "path_indices",
          "sequence",
          "None",
          "选中的路径索引",
          "Selected path indices"
        ],
        [
          "centerline_node_paths",
          "sequence",
          "None",
          "按顺序记录每条路径经过的节点编号",
          "Ordered node indices for each path"
        ]
      ],
      "needs": [
        "flow_xyzt3",
        "segmask_raw",
        "spacing",
        "origin",
        "rr_ms",
        "skeleton_params",
        "pwv_params"
      ]
    },
    "detect_waveform_foot_time_ms": {
      "name": "detect_waveform_foot_time_ms",
      "module": "pingu.algorithms.metrics.pwv",
      "public": false,
      "code": "from pingu.algorithms.metrics.pwv import detect_waveform_foot_time_ms\n\nresult = detect_waveform_foot_time_ms(waveform, rr_ms)",
      "signature": "detect_waveform_foot_time_ms(waveform, rr_ms, window=5, polyorder=2, *, method='tangent', threshold_percent=10.0, allow_cycle_wrap=True)",
      "params": [
        [
          "waveform",
          "array",
          null,
          "按时相排列的流量波形",
          "Flow waveform across cardiac phases"
        ],
        [
          "rr_ms",
          "float",
          null,
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "window",
          "int",
          "5",
          "平滑窗口大小",
          "Smoothing window size"
        ],
        [
          "polyorder",
          "int",
          "2",
          "多项式阶数",
          "Polynomial degree"
        ],
        [
          "method",
          "str",
          "'tangent'",
          "波足检测算法",
          "Foot detection algorithm"
        ],
        [
          "threshold_percent",
          "float",
          "10.0",
          "波足检测使用的相对阈值（%）",
          "Relative threshold for foot detection in percent"
        ],
        [
          "allow_cycle_wrap",
          "bool",
          "True",
          "允许跨心动周期边界搜索波足",
          "Allow foot detection across the cycle boundary"
        ]
      ],
      "needs": [
        "waveform",
        "rr_ms"
      ]
    },
    "save_pwv_results": {
      "name": "save_pwv_results",
      "module": "pingu.algorithms.metrics.pwv",
      "public": false,
      "code": "from pingu.algorithms.metrics.pwv import save_pwv_results\n\nresult = save_pwv_results(results, out_path)",
      "signature": "save_pwv_results(results, out_path)",
      "params": [
        [
          "results",
          "sequence",
          null,
          "各组脉搏波速度计算结果",
          "Pulse wave velocity results by group"
        ],
        [
          "out_path",
          "str",
          null,
          "文件路径",
          "File path"
        ]
      ],
      "needs": [
        "results",
        "out_path"
      ]
    }
  }
});
