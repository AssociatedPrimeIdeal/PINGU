handbook.python({
  "topic": "particles",
  "examples": [
    [
      "generate_pathlines_from_plane_at_t",
      "从切面释放并跟踪粒子",
      "含 PathlinePhase 和 ParticleId 的轨迹网格，无有效起点时为 None",
      "Particle mesh with PathlinePhase and ParticleId, or None without eligible seeds"
    ],
    [
      "create_pathline_temporal_source",
      "准备时序速度场",
      "可复用的速度采样对象",
      "Temporal velocity source"
    ],
    [
      "pathline_display",
      "按显示时间裁剪轨迹",
      "当前时刻的显示数据",
      "Clipped display mesh"
    ]
  ],
  "step": null,
  "functions": {
    "generate_pathlines_from_plane_at_t": {
      "name": "generate_pathlines_from_plane_at_t",
      "module": "pingu.algorithms.flow.streamlines",
      "public": false,
      "code": "from pingu.algorithms.flow.streamlines import generate_pathlines_from_plane_at_t\n\ntracks = generate_pathlines_from_plane_at_t(\n    ws.flow_raw, 0, ws.planes[0], ws.resolution, ws.origin,\n    mask_4d=ws.segmask_binary, rr=ws.rr, release_mode=\"continuous\",\n)",
      "signature": "generate_pathlines_from_plane_at_t(flow_xyzt3, t, plane, spacing, origin, mask_4d=None, mask_3d=None, max_steps=200, terminal_speed=0.0, seed_ratio=0.2, min_seeds=50, rng_seed=0, rr=1000.0, branch_labels_3d=None, max_seeds=250, seeds=None, progress_callback=None, seed_mode='ratio', temporal_source=None, temporal_cache_mb=0.0, integration_step_mm=None, release_mode='single')",
      "params": [
        [
          "flow_xyzt3",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "t",
          "int",
          null,
          "从 0 开始的时相索引",
          "Zero-based cardiac phase"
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
          "mask_4d",
          "array",
          "None",
          "逐时相二值掩膜 (X,Y,Z,T)",
          "Time-resolved binary mask (X,Y,Z,T)"
        ],
        [
          "mask_3d",
          "array",
          "None",
          "三维二值掩膜",
          "3D binary mask"
        ],
        [
          "max_steps",
          "int",
          "200",
          "每条轨迹允许的最大步数",
          "Integration step limit"
        ],
        [
          "terminal_speed",
          "float",
          "0.0",
          "终止积分的速度阈值（m/s）",
          "Speed cutoff in m/s"
        ],
        [
          "seed_ratio",
          "float",
          "0.2",
          "随机比例播种时申请的种子占有效体素的比例。",
          "Random streamline seeding fraction in ratio mode. The shipped uniform distribution uses grid spacing instead."
        ],
        [
          "min_seeds",
          "int",
          "50",
          "按比例播种时的最低请求数，受可用区域限制。",
          "Minimum desired seed count per valid plane, limited by available support."
        ],
        [
          "rng_seed",
          "int",
          "0",
          "随机采样种子；相同值便于复现相同的起点。",
          "Random seed for reproducible seed subsampling."
        ],
        [
          "rr",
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
          "max_seeds",
          "int",
          "250",
          "每批允许的最大起点数",
          "Maximum seed count per release"
        ],
        [
          "seeds",
          "array",
          "None",
          "种子点物理坐标",
          "Seed positions in physical coordinates"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "seed_mode",
          "str",
          "'ratio'",
          "按比例或固定数量选择起点",
          "Seed selection mode"
        ],
        [
          "temporal_source",
          "_TemporalVelocitySource",
          "None",
          "可复用的时序速度采样对象",
          "Reusable temporal velocity sampler"
        ],
        [
          "temporal_cache_mb",
          "float",
          "0.0",
          "时序速度采样缓存上限（MiB）",
          "Temporal velocity cache budget in MiB"
        ],
        [
          "integration_step_mm",
          "float",
          "None",
          "积分步长（mm）",
          "Integration step in mm"
        ],
        [
          "release_mode",
          "str",
          "'single'",
          "single 释放一批，continuous 每个时相释放一批",
          "One release (single) or one cohort per phase (continuous)"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "create_pathline_temporal_source": {
      "name": "create_pathline_temporal_source",
      "module": "pingu.algorithms.flow.streamlines",
      "public": false,
      "code": "from pingu.algorithms.flow.streamlines import create_pathline_temporal_source\n\nsource = create_pathline_temporal_source(\n    ws.flow_raw, ws.segmask_binary, ws.resolution, ws.origin,\n    start_phase=0, rr=ws.rr,\n)",
      "signature": "create_pathline_temporal_source(flow_xyzt3, mask, spacing, origin, start_phase, rr, temporal_cache_mb=0.0, *, cycles=1)",
      "params": [
        [
          "flow_xyzt3",
          "array",
          null,
          "速度场，形状 (X,Y,Z,T,3)，单位 cm/s",
          "Velocity field in cm/s with shape (X,Y,Z,T,3)"
        ],
        [
          "mask",
          "array",
          null,
          "有效区域掩膜",
          "Mask of the valid domain"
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
          "start_phase",
          "int",
          null,
          "从 0 开始的时相索引",
          "Zero-based cardiac phase"
        ],
        [
          "rr",
          "float",
          null,
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "temporal_cache_mb",
          "float",
          "0.0",
          "时序速度采样缓存上限（MiB）",
          "Temporal velocity cache budget in MiB"
        ],
        [
          "cycles",
          "int",
          "1",
          "跨越的心动周期数",
          "Number of cardiac cycles"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "pathline_display": {
      "name": "pathline_display",
      "module": "pingu.algorithms.flow.display",
      "public": false,
      "code": "from pingu.algorithms.flow.display import pathline_display\n\nframe = pathline_display(mesh, phase=0.5, style=\"trails\",\n    head_style=\"sphere\", rr_ms=1000.0, trail_duration_ms=100.0, color=\"deepskyblue\")",
      "signature": "pathline_display(mesh, phase, *, style='history', trail_duration_ms=100.0, rr_ms=1000.0, minimum_cm_s=0.0, color=None, seed_fraction=1.0, trail_length_mm=0.0, head_style='dot', arrow_length_mm=3.0, direction_color=False, lifetime_color=False)",
      "params": [
        [
          "mesh",
          "PolyData",
          null,
          "包含逐点时间信息的轨迹网格",
          "Trajectory mesh with pointwise time data"
        ],
        [
          "phase",
          "float",
          null,
          "归一化轨迹时间，范围 0–1",
          "Normalized phase from 0 to 1"
        ],
        [
          "style",
          "str",
          "'history'",
          "路径线显示方式，如 history 或 trails",
          "Pathline display style such as history or trails"
        ],
        [
          "trail_duration_ms",
          "float",
          "100.0",
          "粒子尾迹保留的心动时间（ms）",
          "Cardiac time retained in a trail in ms"
        ],
        [
          "rr_ms",
          "float",
          "1000.0",
          "心动周期时长（ms）",
          "RR interval in ms"
        ],
        [
          "minimum_cm_s",
          "float",
          "0.0",
          "隐藏低于该流速的粒子（cm/s）",
          "Hide particles below this speed in cm/s"
        ],
        [
          "color",
          "str / tuple",
          "None",
          "固定颜色的名称或 RGB 值",
          "Fixed color name or RGB tuple"
        ],
        [
          "seed_fraction",
          "float",
          "1.0",
          "显示参与跟踪的起点比例，取值 0–1",
          "Fraction of tracked seed sites to display, 0 to 1"
        ],
        [
          "trail_length_mm",
          "float",
          "0.0",
          "尾迹长度上限（mm），0 表示仅按时间截断",
          "Maximum trail length in mm, 0 for time limit only"
        ],
        [
          "head_style",
          "str",
          "'dot'",
          "粒子头形状，可选 sphere、dot、arrow",
          "Particle head shape, sphere, dot or arrow"
        ],
        [
          "arrow_length_mm",
          "float",
          "3.0",
          "箭头长度（mm）",
          "Arrow length in mm"
        ],
        [
          "direction_color",
          "bool",
          "False",
          "用粒子运动方向着色",
          "Color particles by direction"
        ],
        [
          "lifetime_color",
          "bool",
          "False",
          "按粒子释放后的时间着色",
          "Color by elapsed time since release"
        ]
      ],
      "needs": [
        "mesh"
      ]
    }
  }
});
