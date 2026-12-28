handbook.python({
  "topic": "placement",
  "examples": [
    [
      "PipelineEngine.run_step",
      "按工作区规则自动布面",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "generate_label_planes",
      "按血管标签布置切面",
      "切面、平滑路径、路径质控和标签质控",
      "Planes, smoothed paths, path QC and label QC"
    ],
    [
      "build_label_plane_candidates",
      "建立按标签布面的候选分支",
      "平滑路径和候选分支",
      "Smoothed paths and candidates"
    ],
    [
      "generate_planes_from_paths",
      "按中心线路径布面",
      "切面和平滑路径。设置 return_qc=True 时同时返回质控结果。",
      "Planes and smoothed paths. Set return_qc=True to also return QC results."
    ],
    [
      "load_plane_rules_file",
      "读取布面规则",
      "按标签组织的规则",
      "Label placement rules"
    ],
    [
      "load_plane_positions",
      "导入切面坐标",
      "切面位置记录",
      "Position records"
    ],
    [
      "save_plane_positions",
      "导出切面坐标",
      "输出路径",
      "Output path"
    ]
  ],
  "step": [
    "GENERATE_PLANES",
    "Place planes using the workspace rules"
  ],
  "functions": {
    "generate_label_planes": {
      "name": "generate_label_planes",
      "module": "pingu.algorithms.planes.labels",
      "public": false,
      "code": "from pingu.algorithms.planes.labels import generate_label_planes\n\nplanes, smoothed, path_qc, label_qc = generate_label_planes(\n    ws.centerline_paths, ws.segmask_labels_3d,\n    ws.skeleton_params.label_map, ws.plane_gen_params.label_rules,\n    spacing=ws.resolution, origin=ws.origin, path_info=ws.path_info,\n    flow_xyzt3=ws.flow_raw, segmask_binary_4d=ws.segmask_binary,\n)",
      "signature": "generate_label_planes(paths, segmentation_labels, label_map, rules, *, flow_xyzt3=None, segmask_binary_4d=None, fork_points=None, branch_labels_3d=None, filter_defaults=None, flow_spacing=None, source_segmentation=None, labels_by_path_group=None, fov_probe=None, **kwargs)",
      "params": [
        [
          "paths",
          "sequence",
          null,
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "segmentation_labels",
          "array",
          null,
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "label_map",
          "dict",
          null,
          "血管名称到整数标签的映射",
          "Map from vessel names to label values"
        ],
        [
          "rules",
          "dict",
          null,
          "每个标签的布面规则",
          "Plane placement rules by label"
        ],
        [
          "flow_xyzt3",
          "array",
          "None",
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "segmask_binary_4d",
          "array",
          "None",
          "逐时相二值掩膜 (X,Y,Z,T)",
          "Time-resolved binary mask (X,Y,Z,T)"
        ],
        [
          "fork_points",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ],
        [
          "branch_labels_3d",
          "array",
          "None",
          "每个体素的分支编号",
          "Branch identifiers per voxel"
        ],
        [
          "filter_defaults",
          "dict",
          "None",
          "切面过滤的默认设置",
          "Default plane filters"
        ],
        [
          "flow_spacing",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "source_segmentation",
          "array",
          "None",
          "源分割数据",
          "Source segmentation"
        ],
        [
          "labels_by_path_group",
          "dict",
          "None",
          "按路径组设置的标签值集合",
          "Set of label values for each path group"
        ],
        [
          "fov_probe",
          "NativeFOVProbe",
          "None",
          "用于评估视野边界的对象",
          "Field-of-view boundary probe"
        ],
        [
          "**kwargs",
          "dict",
          "{}",
          "常用项为 spacing（三轴间距，mm）、origin（三维原点，mm）和 path_info（各路径的分支信息）。",
          "Common options are spacing and origin in mm and path_info for branch metadata."
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "build_label_plane_candidates": {
      "name": "build_label_plane_candidates",
      "module": "pingu.algorithms.planes.labels",
      "public": false,
      "code": "from pingu.algorithms.planes.labels import build_label_plane_candidates\n\nsmoothed, candidates = build_label_plane_candidates(\n    ws.centerline_paths, ws.segmask_labels_3d,\n    ws.skeleton_params.label_map, spacing=ws.resolution,\n    origin=ws.origin, path_info=ws.path_info,\n)",
      "signature": "build_label_plane_candidates(paths, segmentation_labels, label_map, *, spacing=(1, 1, 1), origin=(0, 0, 0), path_info=None, smoothing_window=None, smoothing_polyorder=2, inter_time=10, smoothing_contexts=None, labels_by_path_group=None, group_excluded_candidates=None, **smoothing_kwargs)",
      "params": [
        [
          "paths",
          "sequence",
          null,
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "segmentation_labels",
          "array",
          null,
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "label_map",
          "dict",
          null,
          "血管名称到整数标签的映射",
          "Map from vessel names to label values"
        ],
        [
          "spacing",
          "tuple",
          "(1, 1, 1)",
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
          "path_info",
          "sequence",
          "None",
          "各条路径的分支和层级信息",
          "Branch and hierarchy metadata for each path"
        ],
        [
          "smoothing_window",
          "int",
          "None",
          "平滑窗口大小",
          "Smoothing window size"
        ],
        [
          "smoothing_polyorder",
          "int",
          "2",
          "多项式阶数",
          "Polynomial degree"
        ],
        [
          "inter_time",
          "int",
          "10",
          "沿中心线重采样时的插值倍数",
          "Centerline resampling factor"
        ],
        [
          "smoothing_contexts",
          "sequence",
          "None",
          "依路径顺序提供的平滑上下文",
          "Smoothing contexts ordered by path"
        ],
        [
          "labels_by_path_group",
          "dict",
          "None",
          "按路径组设置的标签值集合",
          "Set of label values for each path group"
        ],
        [
          "group_excluded_candidates",
          "dict",
          "None",
          "各组排除的候选分支",
          "Excluded candidate branches by group"
        ],
        [
          "**smoothing_kwargs",
          "dict",
          "{}",
          "传给后续计算的可选关键字参数",
          "Keyword options forwarded to the next processing step"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "generate_planes_from_paths": {
      "name": "generate_planes_from_paths",
      "module": "pingu.algorithms.planes",
      "public": false,
      "code": "from pingu.algorithms.planes import generate_planes_from_paths\n\nplanes, smoothed = generate_planes_from_paths(\n    ws.centerline_paths, plane_mode=\"count\", plane_count=3,\n    start_distance=5.0, end_distance=5.0, segmentation_filter=False,\n)",
      "signature": "generate_planes_from_paths(paths, cross_section_distance=5.0, start_distance=0.0, end_distance=0.0, smoothing_window=None, smoothing_polyorder=3, inter_time=9, use_center_plane=None, plane_mode='fixed_step', plane_count=3, anchor='center', anchor_offset_mm=5.0, direction='both', spacing_mode='fraction', spacing_ratio=0.25, segmentation_labels=None, segmentation_filter=True, path_info=None, segmentation_spacing=(1, 1, 1), segmentation_origin=(0, 0, 0), return_qc=False, fork_points=None, forks=None, smoothing_method=None, smoothing_context=None, smoothing_radius_factor=2.0, smoothing_max_displacement_ratio=0.15, smoothing_sample_step_mm=0.5, smoothing_radius_sigma_mm=3.0, smoothing_backend='auto')",
      "params": [
        [
          "paths",
          "sequence",
          null,
          "三维中心线路径集合",
          "Centerline coordinate sequences"
        ],
        [
          "cross_section_distance",
          "float",
          "5.0",
          "相邻切面距离（mm）",
          "Distance between consecutive planes in mm"
        ],
        [
          "start_distance",
          "float",
          "0.0",
          "在路径相应端预留的距离（mm）",
          "Distance reserved at the corresponding path end in mm"
        ],
        [
          "end_distance",
          "float",
          "0.0",
          "在路径相应端预留的距离（mm）",
          "Distance reserved at the corresponding path end in mm"
        ],
        [
          "smoothing_window",
          "int",
          "None",
          "平滑窗口大小",
          "Smoothing window size"
        ],
        [
          "smoothing_polyorder",
          "int",
          "3",
          "多项式阶数",
          "Polynomial degree"
        ],
        [
          "inter_time",
          "int",
          "9",
          "沿中心线重采样时的插值倍数",
          "Centerline resampling factor"
        ],
        [
          "use_center_plane",
          "bool",
          "None",
          "旧接口的中心切面选项",
          "Legacy center plane option"
        ],
        [
          "plane_mode",
          "str",
          "'fixed_step'",
          "按标签方案布面或沿路径按指定数目、间距与锚点生成。",
          "The default `by_label` uses per-label rules. Global modes are `uniform`, `fixed_step`, `count`, `distance` and `anchored_offset`."
        ],
        [
          "plane_count",
          "int",
          "3",
          "目标切面数",
          "Requested plane count"
        ],
        [
          "anchor",
          "str",
          "'center'",
          "沿路径布置切面的参考位置",
          "Anchor position along a path"
        ],
        [
          "anchor_offset_mm",
          "float",
          "5.0",
          "相对锚点的偏移（mm）",
          "Offset from the anchor in mm"
        ],
        [
          "direction",
          "str",
          "'both'",
          "从锚点开始布面的方向",
          "Placement direction from the anchor"
        ],
        [
          "spacing_mode",
          "str",
          "'fraction'",
          "布面间距的定义方式",
          "How plane spacing is defined"
        ],
        [
          "spacing_ratio",
          "float",
          "0.25",
          "用相对距离表示的切面间距",
          "Relative plane spacing"
        ],
        [
          "segmentation_labels",
          "array",
          "None",
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "segmentation_filter",
          "bool",
          "True",
          "要求布面位置具有相容的分割支持。",
          "Discard candidate planes whose centerline location lacks compatible segmentation support."
        ],
        [
          "path_info",
          "sequence",
          "None",
          "各条路径的分支和层级信息",
          "Branch and hierarchy metadata for each path"
        ],
        [
          "segmentation_spacing",
          "tuple",
          "(1, 1, 1)",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "segmentation_origin",
          "tuple",
          "(0, 0, 0)",
          "分割网格的空间原点（mm）",
          "Origin of the label grid in mm"
        ],
        [
          "return_qc",
          "bool",
          "False",
          "同时返回质量检查结果",
          "Also return quality checks"
        ],
        [
          "fork_points",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ],
        [
          "forks",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ],
        [
          "smoothing_method",
          "str",
          "None",
          "中心线平滑算法",
          "Centerline smoothing method"
        ],
        [
          "smoothing_context",
          "PathSmoothingContext",
          "None",
          "平滑所需的管腔和半径信息",
          "Lumen and radius information for smoothing"
        ],
        [
          "smoothing_radius_factor",
          "float",
          "2.0",
          "根据局部管径调整平滑尺度的系数",
          "Factor relating smoothing scale to local radius"
        ],
        [
          "smoothing_max_displacement_ratio",
          "float",
          "0.15",
          "限制平滑引起的相对位移",
          "Limit relative displacement during smoothing"
        ],
        [
          "smoothing_sample_step_mm",
          "float",
          "0.5",
          "沿路径重采样的间距（mm）",
          "Resampling step along the path in mm"
        ],
        [
          "smoothing_radius_sigma_mm",
          "float",
          "3.0",
          "沿中心线平滑半径估计值的尺度（mm）",
          "Scale in mm for smoothing the radius estimate"
        ],
        [
          "smoothing_backend",
          "str",
          "'auto'",
          "中心线平滑计算后端",
          "Centerline smoothing backend"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "load_plane_rules_file": {
      "name": "load_plane_rules_file",
      "module": "pingu.core.plane_rules",
      "public": false,
      "code": "from pingu.core.plane_rules import load_plane_rules_file\n\nrules = load_plane_rules_file(\"configs/plane_plans/default.json\")",
      "signature": "load_plane_rules_file(path)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ]
      ],
      "needs": []
    },
    "load_plane_positions": {
      "name": "load_plane_positions",
      "module": "pingu.io.planes",
      "public": false,
      "code": "from pingu.io.planes import load_plane_positions\n\npositions = load_plane_positions(\"plane_positions.json\")",
      "signature": "load_plane_positions(path)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ]
      ],
      "needs": []
    },
    "save_plane_positions": {
      "name": "save_plane_positions",
      "module": "pingu.io.planes",
      "public": false,
      "code": "from pingu.io.planes import save_plane_positions\n\nsave_plane_positions(ws, \"plane_positions.json\", plane_indices=[0])",
      "signature": "save_plane_positions(ws, out_path, source_path='', plane_indices=None, *, source_case=None)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "out_path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "source_path",
          "str",
          "''",
          "原始输入文件路径",
          "Original input path"
        ],
        [
          "plane_indices",
          "sequence",
          "None",
          "从 0 开始的切面编号列表",
          "Zero-based plane indices"
        ],
        [
          "source_case",
          "InputCase",
          "None",
          "原始病例或采集信息",
          "Source acquisition"
        ]
      ],
      "needs": [
        "ws"
      ]
    }
  }
});
