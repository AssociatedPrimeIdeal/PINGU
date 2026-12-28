handbook.python({
  "topic": "flow",
  "examples": [
    [
      "compute_plane_metrics",
      "计算切面流量与面积",
      "每个切面的测量结果。设置 return_qc=True 时同时返回质控结果。",
      "Per-plane measurements. Set return_qc=True to also return QC results."
    ],
    [
      "PipelineEngine.run_step",
      "计算工作区中各切面的指标",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "compute_plane_metrics_multithread",
      "并行计算切面指标",
      "每个切面的测量结果。设置 return_qc=True 时同时返回质控结果。",
      "Per-plane measurements. Set return_qc=True to also return QC results."
    ],
    [
      "measurement_segmentation",
      "取得定量测量的分割网格",
      "MeasurementSegmentation 对象，含掩膜、标签、分支和间距",
      "MeasurementSegmentation with masks, labels, branches and spacing"
    ],
    [
      "load_metrics_as_table",
      "读取切面测量表",
      "表格行、指标和质控",
      "Rows, metrics and QC"
    ]
  ],
  "step": [
    "COMPUTE_PLANE_METRICS",
    "Measure planes in a workspace"
  ],
  "functions": {
    "compute_plane_metrics": {
      "name": "compute_plane_metrics",
      "module": "pingu.algorithms.metrics.planes",
      "public": false,
      "code": "from pingu.algorithms.metrics.planes import compute_plane_metrics\n\nmetrics = compute_plane_metrics(\n    ws.flow_raw, ws.segmask_binary, ws.resolution, ws.origin,\n    ws.planes, RR=ws.rr,\n)",
      "signature": "compute_plane_metrics(flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR=1000.0, branch_labels_3d=None, path_info=None, forks=None, paths=None, return_qc=False, segmentation_labels_3d=None, segmentation_labels_4d=None, skip_support_mesh=False, progress_callback=None, sampling_context=None, flow_spacing=None, noise_keep_mask=None)",
      "params": [
        [
          "flow_xyzt3",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "segmask_binary_4d",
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
          "tuple / array",
          null,
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "planes",
          "sequence",
          null,
          "切面对象列表",
          "Sequence of plane objects"
        ],
        [
          "RR",
          "float",
          "1000.0",
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "branch_labels_3d",
          "array",
          "None",
          "每个体素的分支编号",
          "Branch identifiers per voxel"
        ],
        [
          "path_info",
          "sequence",
          "None",
          "各条路径的分支和层级信息",
          "Branch and hierarchy metadata for each path"
        ],
        [
          "forks",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ],
        [
          "paths",
          "sequence",
          "None",
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "return_qc",
          "bool",
          "False",
          "同时返回质量检查结果",
          "Also return quality checks"
        ],
        [
          "segmentation_labels_3d",
          "array",
          "None",
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "segmentation_labels_4d",
          "array",
          "None",
          "逐时相血管标签图",
          "Time-resolved vessel label map"
        ],
        [
          "skip_support_mesh",
          "bool",
          "False",
          "跳过支撑网格的生成",
          "Skip support mesh generation"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "sampling_context",
          "PlaneSamplingContext",
          "None",
          "可复用的切面采样信息",
          "Reusable plane sampling context"
        ],
        [
          "flow_spacing",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "noise_keep_mask",
          "array",
          "None",
          "噪声筛选后保留的体素",
          "Voxels retained by noise screening"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "compute_plane_metrics_multithread": {
      "name": "compute_plane_metrics_multithread",
      "module": "pingu.algorithms.metrics.planes",
      "public": false,
      "code": "from pingu.algorithms.metrics.planes import compute_plane_metrics_multithread\n\nmetrics = compute_plane_metrics_multithread(\n    ws.flow_raw, ws.segmask_binary, ws.resolution, ws.origin,\n    ws.planes, RR=ws.rr, max_workers=2,\n)",
      "signature": "compute_plane_metrics_multithread(flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR=1000.0, branch_labels_3d=None, path_info=None, forks=None, paths=None, return_qc=False, max_workers=None, segmentation_labels_3d=None, segmentation_labels_4d=None, progress_callback=None, flow_spacing=None, noise_keep_mask=None, *, worker_limit=0)",
      "params": [
        [
          "flow_xyzt3",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "segmask_binary_4d",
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
          "tuple / array",
          null,
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "planes",
          "sequence",
          null,
          "切面对象列表",
          "Sequence of plane objects"
        ],
        [
          "RR",
          "float",
          "1000.0",
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "branch_labels_3d",
          "array",
          "None",
          "每个体素的分支编号",
          "Branch identifiers per voxel"
        ],
        [
          "path_info",
          "sequence",
          "None",
          "各条路径的分支和层级信息",
          "Branch and hierarchy metadata for each path"
        ],
        [
          "forks",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ],
        [
          "paths",
          "sequence",
          "None",
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "return_qc",
          "bool",
          "False",
          "同时返回质量检查结果",
          "Also return quality checks"
        ],
        [
          "max_workers",
          "int",
          "None",
          "并行工作进程数上限",
          "Limit on concurrent workers"
        ],
        [
          "segmentation_labels_3d",
          "array",
          "None",
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "segmentation_labels_4d",
          "array",
          "None",
          "逐时相血管标签图",
          "Time-resolved vessel label map"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "flow_spacing",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "noise_keep_mask",
          "array",
          "None",
          "噪声筛选后保留的体素",
          "Voxels retained by noise screening"
        ],
        [
          "worker_limit",
          "int",
          "0",
          "并行工作进程数上限",
          "Limit on concurrent workers"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "measurement_segmentation": {
      "name": "measurement_segmentation",
      "module": "pingu.algorithms.geometry",
      "public": false,
      "code": "from pingu.algorithms.geometry import measurement_segmentation\n\nresult = measurement_segmentation(ws)",
      "signature": "measurement_segmentation(ws, *, manual_planes=None)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "manual_planes",
          "sequence",
          "None",
          "手动放置的切面",
          "Manually placed planes"
        ]
      ],
      "needs": [
        "ws"
      ]
    }
  }
});
