handbook.python({
  "topic": "stream",
  "examples": [
    [
      "generate_streamlines_at_t",
      "生成指定时相的流线",
      "流线网格，按需附带布点数",
      "Streamline mesh and optional seed count"
    ],
    [
      "PipelineEngine.run_step",
      "按工作区设置生成流线",
      "StepResult，检查 success、message 和 outputs。结果同时写入工作区。",
      "StepResult with success, message and outputs. The workspace is updated."
    ],
    [
      "generate_seed_points",
      "生成三维种子点",
      "空间坐标数组",
      "Seed coordinates"
    ],
    [
      "automatic_streamline_clim",
      "确定流速色标",
      "显示范围",
      "Speed limits"
    ]
  ],
  "step": [
    "GENERATE_STREAMLINES",
    "Generate streamlines from workspace settings"
  ],
  "functions": {
    "generate_streamlines_at_t": {
      "name": "generate_streamlines_at_t",
      "module": "pingu.algorithms.flow.streamlines",
      "public": false,
      "code": "from pingu.algorithms.flow.streamlines import generate_streamlines_at_t\n\nlines = generate_streamlines_at_t(\n    ws.flow_raw, 0, None, ws.resolution, ws.origin,\n    mask_3d=ws.segmask_binary[..., 0], seed_distribution=\"uniform\",\n)",
      "signature": "generate_streamlines_at_t(flow_xyzt3, t, seeds, spacing, origin, mask_3d=None, max_steps=200, terminal_speed=0.01, seed_ratio=0.1, min_seeds=50, rng_seed=0, *, seed_region=None, noise_keep=None, seed_distribution='random', grid_spacing_mm=0.0, seed_mode='ratio', seed_count=1000, integration_step_mm=None, return_seed_count=False, integration_backend='auto')",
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
          "seeds",
          "array",
          null,
          "种子点物理坐标",
          "Seed positions in physical coordinates"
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
          "0.01",
          "终止积分的速度阈值（m/s）",
          "Speed cutoff in m/s"
        ],
        [
          "seed_ratio",
          "float",
          "0.1",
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
          "seed_region",
          "str",
          "None",
          "布点范围，可选 segmentation、noise_free、fov",
          "Seed region, segmentation, noise_free or fov"
        ],
        [
          "noise_keep",
          "array",
          "None",
          "噪声筛选后保留的体素",
          "Voxels retained by noise screening"
        ],
        [
          "seed_distribution",
          "str",
          "'random'",
          "均匀网格 uniform 或随机布点 random",
          "Uniform grid or random seeding"
        ],
        [
          "grid_spacing_mm",
          "float",
          "0.0",
          "均匀布点的间距（mm），0 使用默认间距",
          "Uniform seed spacing in mm, 0 for automatic spacing"
        ],
        [
          "seed_mode",
          "str",
          "'ratio'",
          "按比例或固定数量选择起点",
          "Seed selection mode"
        ],
        [
          "seed_count",
          "int",
          "1000",
          "固定数量模式下的目标起点数",
          "Requested seeds in fixed-count mode"
        ],
        [
          "integration_step_mm",
          "float",
          "None",
          "积分步长（mm）",
          "Integration step in mm"
        ],
        [
          "return_seed_count",
          "bool",
          "False",
          "同时返回实际使用的种子点数",
          "Also return the actual seed count"
        ],
        [
          "integration_backend",
          "str",
          "'auto'",
          "流线积分的计算后端",
          "Backend for streamline integration"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "generate_seed_points": {
      "name": "generate_seed_points",
      "module": "pingu.algorithms.flow.streamlines",
      "public": false,
      "code": "from pingu.algorithms.flow.streamlines import generate_seed_points\n\nseeds = generate_seed_points(\n    ws.segmask_binary[..., 0], ws.resolution, ws.origin,\n    distribution=\"uniform\", grid_spacing_mm=0.0,\n)",
      "signature": "generate_seed_points(mask_3d, spacing, origin, ratio=0.02, rng_seed=0, min_seeds=50, *, distribution='random', grid_spacing_mm=0.0, seed_mode='ratio', seed_count=1000)",
      "params": [
        [
          "mask_3d",
          "array",
          null,
          "三维二值掩膜",
          "3D binary mask"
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
          "ratio",
          "float",
          "0.02",
          "随机采样时使用的体素比例",
          "Fraction of voxels sampled at random"
        ],
        [
          "rng_seed",
          "int",
          "0",
          "随机采样种子；相同值便于复现相同的起点。",
          "Random seed for reproducible seed subsampling."
        ],
        [
          "min_seeds",
          "int",
          "50",
          "按比例播种时的最低请求数，受可用区域限制。",
          "Minimum desired seed count per valid plane, limited by available support."
        ],
        [
          "distribution",
          "str",
          "'random'",
          "均匀网格 uniform 或随机布点 random",
          "Uniform grid or random seeding"
        ],
        [
          "grid_spacing_mm",
          "float",
          "0.0",
          "均匀布点的间距（mm），0 使用默认间距",
          "Uniform seed spacing in mm, 0 for automatic spacing"
        ],
        [
          "seed_mode",
          "str",
          "'ratio'",
          "按比例或固定数量选择起点",
          "Seed selection mode"
        ],
        [
          "seed_count",
          "int",
          "1000",
          "固定数量模式下的目标起点数",
          "Requested seeds in fixed-count mode"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "automatic_streamline_clim": {
      "name": "automatic_streamline_clim",
      "module": "pingu.algorithms.flow.streamlines",
      "public": false,
      "code": "from pingu.algorithms.flow.streamlines import automatic_streamline_clim\n\nlimits = automatic_streamline_clim(ws.flow_raw, ws.segmask_binary)",
      "signature": "automatic_streamline_clim(flow_xyzt3, mask=None)",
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
          "None",
          "有效区域掩膜",
          "Mask of the valid domain"
        ]
      ],
      "needs": [
        "ws"
      ]
    }
  }
});
