handbook.python({
  "topic": "segment",
  "examples": [
    [
      "PipelineEngine.run_step",
      "运行联合分割与背景校正",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "load_segmentation_file",
      "读取外部分割及来源",
      "分割数组和来源信息",
      "Labels and provenance"
    ],
    [
      "save_segmentation_file",
      "保存分割标签",
      "输出路径",
      "Output path"
    ],
    [
      "normalize_segmentation_volume",
      "校验分割尺寸",
      "统一后的分割数组",
      "Normalized labels"
    ],
    [
      "broadcast_segmentation_to_time",
      "将静态标签扩展到多个时相",
      "四维标签数组",
      "Time-resolved labels"
    ],
    [
      "precompile_joint_model",
      "检查或预编译联合推理引擎",
      "生成的引擎路径",
      "Engine paths"
    ]
  ],
  "step": [
    "SEGMENT_AND_BGC",
    "Run segmentation and background correction"
  ],
  "functions": {
    "PipelineEngine.run_step": {
      "name": "PipelineEngine.run_step",
      "module": "pingu.core.pipeline",
      "public": false,
      "signature": "PipelineEngine.run_step(ws, step, log, progress_callback=None, force_recompute_corr=False, bgc_method=None, exclude_vessels=False, pwv_path_index=None, *, manual_planes=None, manual_plane_coordinates='local', update_planes=True, refresh_scene_objects=True, save_pixelwise=False, include_derived=None, generate_missing_planes=True)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已加载病例且完成前置步骤的工作区",
          "Loaded workspace with prerequisites completed"
        ],
        [
          "step",
          "StepId",
          null,
          "要执行的步骤，示例中的枚举值对应当前功能",
          "Step to run using the indicated StepId"
        ],
        [
          "log",
          "Callable",
          null,
          "接收日志的函数，例如 print",
          "Log callback such as print"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "进度回调函数",
          "Progress callback"
        ],
        [
          "force_recompute_corr",
          "bool",
          "False",
          "强制重新拟合背景场",
          "Force a new background fit"
        ],
        [
          "bgc_method",
          "str",
          "None",
          "指定背景相位校正方法",
          "Background phase correction method"
        ],
        [
          "exclude_vessels",
          "bool",
          "False",
          "拟合时排除血管体素",
          "Exclude vessel voxels from fitting"
        ],
        [
          "pwv_path_index",
          "int",
          "None",
          "要计算 PWV 的路径索引",
          "Path index for PWV"
        ],
        [
          "manual_planes",
          "sequence",
          "None",
          "手动切面定义，省略时按工作区规则布面",
          "Manual plane definitions instead of the configured plan"
        ],
        [
          "manual_plane_coordinates",
          "str",
          "'local'",
          "手动切面坐标系，local 或 world",
          "Manual plane coordinates, local or world"
        ],
        [
          "update_planes",
          "bool",
          "True",
          "衍生测量时同步更新切面",
          "Update planes during derived measurements"
        ],
        [
          "refresh_scene_objects",
          "bool",
          "True",
          "刷新场景对象",
          "Refresh scene objects"
        ],
        [
          "save_pixelwise",
          "bool",
          "False",
          "另存逐像素数据",
          "Save pixelwise data"
        ],
        [
          "include_derived",
          "bool",
          "None",
          "计算切面指标时是否包含衍生指标",
          "Include derived metrics in plane measurements"
        ],
        [
          "generate_missing_planes",
          "bool",
          "True",
          "缺少切面时允许自动生成",
          "Allow automatic placement if planes are missing"
        ]
      ],
      "code": "from pingu.core.models import StepId\nfrom pingu.core.pipeline import PipelineEngine\n\nresult = PipelineEngine().run_step(ws, StepId.GENERATE_PLANES, log=print)\nprint(result.success, result.message)",
      "needs": [
        "ws"
      ]
    },
    "load_segmentation_file": {
      "name": "load_segmentation_file",
      "module": "pingu.algorithms.segmentation.masks",
      "public": false,
      "code": "from pingu.algorithms.segmentation.masks import load_segmentation_file\n\nlabels, source = load_segmentation_file(\"labels.nii.gz\", time_count=30)",
      "signature": "load_segmentation_file(path, spatial_shape=None, time_count=1)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "spatial_shape",
          "tuple",
          "None",
          "期望的三维网格尺寸 (X,Y,Z)",
          "Expected spatial dimensions (X,Y,Z)"
        ],
        [
          "time_count",
          "int",
          "1",
          "心动时相数",
          "Number of cardiac phases"
        ]
      ],
      "needs": []
    },
    "save_segmentation_file": {
      "name": "save_segmentation_file",
      "module": "pingu.algorithms.segmentation.masks",
      "public": false,
      "code": "from pingu.algorithms.segmentation.masks import save_segmentation_file\n\nsave_segmentation_file(\"labels.nii.gz\", ws.segmask_raw, resolution=ws.resolution, origin=ws.origin)",
      "signature": "save_segmentation_file(path, segmentation, resolution=None, origin=None, provenance=None, *, affine=None)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "segmentation",
          "array",
          null,
          "输入的分割标签数组",
          "Input segmentation labels"
        ],
        [
          "resolution",
          "tuple / array",
          "None",
          "对应网格的三轴体素间距（mm）",
          "Grid spacing along the three axes in mm"
        ],
        [
          "origin",
          "tuple / array",
          "None",
          "三维原点（mm）",
          "Spatial origin in mm"
        ],
        [
          "provenance",
          "dict",
          "None",
          "记录分割数据的来源",
          "Segmentation source metadata"
        ],
        [
          "affine",
          "4×4 array",
          "None",
          "从体素索引到物理坐标的仿射矩阵",
          "Voxel-to-world affine transform"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "normalize_segmentation_volume": {
      "name": "normalize_segmentation_volume",
      "module": "pingu.algorithms.segmentation.masks",
      "public": false,
      "code": "from pingu.algorithms.segmentation.masks import normalize_segmentation_volume\n\nresult = normalize_segmentation_volume(segmentation)",
      "signature": "normalize_segmentation_volume(segmentation, spatial_shape=None, time_count=1)",
      "params": [
        [
          "segmentation",
          "array",
          null,
          "输入的分割标签数组",
          "Input segmentation labels"
        ],
        [
          "spatial_shape",
          "tuple",
          "None",
          "期望的三维网格尺寸 (X,Y,Z)",
          "Expected spatial dimensions (X,Y,Z)"
        ],
        [
          "time_count",
          "int",
          "1",
          "心动时相数",
          "Number of cardiac phases"
        ]
      ],
      "needs": [
        "segmentation"
      ]
    },
    "broadcast_segmentation_to_time": {
      "name": "broadcast_segmentation_to_time",
      "module": "pingu.algorithms.segmentation.masks",
      "public": false,
      "code": "from pingu.algorithms.segmentation.masks import broadcast_segmentation_to_time\n\nresult = broadcast_segmentation_to_time(labels_3d, time_count)",
      "signature": "broadcast_segmentation_to_time(labels_3d, time_count)",
      "params": [
        [
          "labels_3d",
          "array",
          null,
          "三维血管标签图",
          "3D vessel label map"
        ],
        [
          "time_count",
          "int",
          null,
          "心动时相数",
          "Number of cardiac phases"
        ]
      ],
      "needs": [
        "labels_3d",
        "time_count"
      ]
    },
    "precompile_joint_model": {
      "name": "precompile_joint_model",
      "module": "pingu.algorithms.segmentation.joint_model",
      "public": false,
      "code": "from pingu.algorithms.segmentation.joint_model import precompile_joint_model\n\npaths = precompile_joint_model(device=\"cuda:0\", engine=\"tensorrt-fp16\", check_only=True)",
      "signature": "precompile_joint_model(*, device='auto', engine='tensorrt-fp16', progress=None, check_only=False)",
      "params": [
        [
          "device",
          "str",
          "'auto'",
          "运行推理或计算的设备",
          "Compute device"
        ],
        [
          "engine",
          "str",
          "'tensorrt-fp16'",
          "联合模型推理引擎",
          "Inference engine for the joint model"
        ],
        [
          "progress",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "check_only",
          "bool",
          "False",
          "仅检查推理引擎是否可用",
          "Only check engine availability"
        ]
      ],
      "needs": []
    }
  }
});
