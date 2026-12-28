handbook.python({
  "topic": "skeleton",
  "examples": [
    [
      "generate_skeleton_from_mask3d",
      "从掩膜提取骨架",
      "骨架点坐标和骨架掩膜",
      "Skeleton coordinates and binary mask"
    ],
    [
      "PipelineEngine.run_step",
      "用当前分割生成中心线骨架",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "build_graph_from_points",
      "将骨架点连成图",
      "血管图",
      "Graph"
    ],
    [
      "graph_to_networkx",
      "转换为 NetworkX 图",
      "图对象",
      "NetworkX graph"
    ],
    [
      "find_path_forks",
      "定位分叉",
      "分叉信息",
      "Fork data"
    ],
    [
      "build_path_info",
      "构建路径信息",
      "路径元数据",
      "Path metadata"
    ]
  ],
  "step": [
    "GENERATE_SKELETON",
    "Build a skeleton from the current segmentation"
  ],
  "functions": {
    "generate_skeleton_from_mask3d": {
      "name": "generate_skeleton_from_mask3d",
      "module": "pingu.algorithms.centerline.skeleton",
      "public": false,
      "code": "from pingu.algorithms.centerline.skeleton import generate_skeleton_from_mask3d\n\npoints, skeleton = generate_skeleton_from_mask3d(mask3d, resolution)",
      "signature": "generate_skeleton_from_mask3d(mask3d, resolution)",
      "params": [
        [
          "mask3d",
          "array",
          null,
          "三维二值掩膜",
          "3D binary mask"
        ],
        [
          "resolution",
          "tuple / array",
          null,
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ]
      ],
      "needs": [
        "mask3d",
        "resolution"
      ]
    },
    "build_graph_from_points": {
      "name": "build_graph_from_points",
      "module": "pingu.algorithms.centerline.graph",
      "public": false,
      "code": "from pingu.algorithms.centerline.graph import build_graph_from_points\n\nresult = build_graph_from_points(points, spacing)",
      "signature": "build_graph_from_points(points, spacing, connectivity=26, *, segmentation_labels=None, origin=(0, 0, 0), separated_label_values=(), blocked_label_pairs=(), face_only_label_pairs=(), triangle_records=None, review_stages=None)",
      "params": [
        [
          "points",
          "array",
          null,
          "三维点坐标，形状 (N,3)",
          "3D coordinates with shape (N,3)"
        ],
        [
          "spacing",
          "tuple / array",
          null,
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "connectivity",
          "int",
          "26",
          "骨架体素邻域的连接方式",
          "Voxel neighborhood connectivity"
        ],
        [
          "segmentation_labels",
          "array",
          "None",
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "origin",
          "tuple",
          "(0, 0, 0)",
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "separated_label_values",
          "tuple",
          "()",
          "需单独处理的标签值",
          "Labels processed separately"
        ],
        [
          "blocked_label_pairs",
          "tuple",
          "()",
          "不允许直接连接的血管标签对",
          "Pairs of labels that cannot connect directly"
        ],
        [
          "face_only_label_pairs",
          "tuple",
          "()",
          "仅当体素面相邻时允许连接的标签对",
          "Label pairs requiring face adjacency"
        ],
        [
          "triangle_records",
          "list",
          "None",
          "记录三角面片及其对应信息",
          "Triangle records and associated data"
        ],
        [
          "review_stages",
          "sequence",
          "None",
          "报告中需要复核的处理阶段",
          "Processing stages included for review"
        ]
      ],
      "needs": [
        "points",
        "spacing"
      ]
    },
    "graph_to_networkx": {
      "name": "graph_to_networkx",
      "module": "pingu.algorithms.centerline.graph",
      "public": false,
      "code": "from pingu.algorithms.centerline.graph import graph_to_networkx\n\nresult = graph_to_networkx(graph)",
      "signature": "graph_to_networkx(graph)",
      "params": [
        [
          "graph",
          "Graph",
          null,
          "由骨架点构建的图",
          "Vessel graph built from skeleton points"
        ]
      ],
      "needs": [
        "graph"
      ]
    },
    "find_path_forks": {
      "name": "find_path_forks",
      "module": "pingu.algorithms.centerline.branches",
      "public": false,
      "code": "from pingu.algorithms.centerline.branches import find_path_forks\n\nresult = find_path_forks(node_paths, node_points)",
      "signature": "find_path_forks(node_paths, node_points, graph=None)",
      "params": [
        [
          "node_paths",
          "sequence",
          null,
          "按顺序记录每条路径经过的节点编号",
          "Ordered node indices for each path"
        ],
        [
          "node_points",
          "array",
          null,
          "与图节点编号对应的三维坐标",
          "3D coordinates indexed by graph node"
        ],
        [
          "graph",
          "Graph",
          "None",
          "由骨架点构建的图",
          "Vessel graph built from skeleton points"
        ]
      ],
      "needs": [
        "node_paths",
        "node_points"
      ]
    },
    "build_path_info": {
      "name": "build_path_info",
      "module": "pingu.algorithms.centerline.branches",
      "public": false,
      "code": "from pingu.algorithms.centerline.branches import build_path_info\n\nresult = build_path_info(node_paths, graph_points)",
      "signature": "build_path_info(node_paths, graph_points, forks=None)",
      "params": [
        [
          "node_paths",
          "sequence",
          null,
          "按顺序记录每条路径经过的节点编号",
          "Ordered node indices for each path"
        ],
        [
          "graph_points",
          "array",
          null,
          "与图节点编号对应的三维坐标",
          "3D coordinates indexed by graph node"
        ],
        [
          "forks",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ]
      ],
      "needs": [
        "node_paths",
        "graph_points"
      ]
    }
  }
});
