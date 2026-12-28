handbook.python({
  "topic": "edit",
  "examples": [
    [
      "make_manual_plane",
      "按中心和法向定义切面",
      "PlaneData",
      "PlaneData"
    ],
    [
      "resolve_roi_frame",
      "查找当前时相的轮廓",
      "当前轮廓与来源信息",
      "ROI and source information"
    ],
    [
      "extract_plane_cross_section",
      "提取切面横截面",
      "截面采样结果",
      "Cross-section data"
    ]
  ],
  "step": null,
  "functions": {
    "make_manual_plane": {
      "name": "make_manual_plane",
      "module": "pingu.io.planes",
      "public": false,
      "code": "from pingu.io.planes import make_manual_plane\n\nplane = make_manual_plane(ws, [12, 36, 80], normal=(0, 0, 1), coordinate_system=\"local\")",
      "signature": "make_manual_plane(ws, center, *, coordinate_system='local', normal=(1.0, 0.0, 0.0))",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "center",
          "sequence",
          null,
          "切面中心坐标（mm）",
          "Plane center in mm"
        ],
        [
          "coordinate_system",
          "str",
          "'local'",
          "local 局部坐标或 world 世界坐标",
          "Local or world coordinates"
        ],
        [
          "normal",
          "tuple",
          "(1.0, 0.0, 0.0)",
          "切面法向向量",
          "Plane normal vector"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "resolve_roi_frame": {
      "name": "resolve_roi_frame",
      "module": "pingu.algorithms.planes.contour",
      "public": false,
      "code": "from pingu.algorithms.planes.contour import resolve_roi_frame\n\nresult = resolve_roi_frame(cache, plane, frame, count, build, interpolate)",
      "signature": "resolve_roi_frame(cache, plane, frame, count, build, interpolate)",
      "params": [
        [
          "cache",
          "dict",
          null,
          "按时相保存的轮廓缓存",
          "Cached contours by phase"
        ],
        [
          "plane",
          "PlaneData",
          null,
          "目标切面",
          "Measurement plane"
        ],
        [
          "frame",
          "int",
          null,
          "从 0 开始的时相索引",
          "Zero-based cardiac phase"
        ],
        [
          "count",
          "int",
          null,
          "心动时相数",
          "Number of cardiac phases"
        ],
        [
          "build",
          "Callable",
          null,
          "指定时相的轮廓生成函数",
          "Build a contour for a phase"
        ],
        [
          "interpolate",
          "Callable",
          null,
          "在相邻轮廓间插值的函数",
          "Function for interpolating contours"
        ]
      ],
      "needs": [
        "cache",
        "plane",
        "frame",
        "count",
        "build",
        "interpolate"
      ]
    },
    "extract_plane_cross_section": {
      "name": "extract_plane_cross_section",
      "module": "pingu.algorithms.geometry",
      "public": false,
      "code": "from pingu.algorithms.geometry import extract_plane_cross_section\n\nresult = extract_plane_cross_section(mask_xyz, plane, spacing, origin)",
      "signature": "extract_plane_cross_section(mask_xyz, plane, spacing, origin, branch_grid=None, target_label=None)",
      "params": [
        [
          "mask_xyz",
          "array",
          null,
          "三维二值掩膜",
          "3D binary mask"
        ],
        [
          "plane",
          "PlaneData",
          null,
          "目标切面",
          "Measurement plane"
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
          "branch_grid",
          "array",
          "None",
          "分支编号网格",
          "Grid of branch identifiers"
        ],
        [
          "target_label",
          "int",
          "None",
          "要处理的血管标签值",
          "Vessel label value of interest"
        ]
      ],
      "needs": [
        "mask_xyz",
        "plane",
        "spacing",
        "origin"
      ]
    }
  }
});
