handbook.gui({
  "topic": [
    "stream",
    4,
    "瞬时流线",
    "Streamlines",
    [
      "input",
      "noise"
    ],
    [
      "Generate Streamlines 与 Pathlines：播种、积分、播放",
      "瞬时流线 · streamlines.json"
    ],
    "固定心动期后，在选定区域用规则网格或随机起点沿局部速度方向积分。相邻种子间距决定起点密度，积分步长决定每条轨迹的采样密度。速度低于积分门限或超出有效域时停止。",
    "Hold the cardiac phase fixed and integrate from uniform or random seeds along the local velocity field. Seed spacing controls the density of starting locations. Integration step controls sampling along each trajectory. Tracing stops below the termination speed or outside eligible support.",
    "终止速度是 m/s，显示速度下限是 cm/s。后者只裁剪显示。管径、颜色及线宽也属于显示设置。二维面内流线使用切向分量，三维投影则显示穿过切片厚层的已生成轨迹。",
    "Termination speed is in m/s. Minimum display speed is in cm/s and clips only the visible result. Diameter, color and line width also affect appearance. Planar streamlines follow the tangential component, whereas slab projection shows pieces of computed 3D tracks crossing the slice."
  ],
  "settings": {
    "entry": [
      "Planes & Measurements → Actions → Step parameters → Generate Streamlines",
      "Planes & Measurements → Actions → Step parameters → Generate Streamlines"
    ],
    "options": [
      [
        "Seed region",
        "Inside segmented vessels",
        "`Inside segmented vessels` 将布点和积分限制在血管分割区域内。`Full FOV` 使用全视野内速度有限的体素，`Noise removed region` 使用 PC-MRA 去噪掩膜保留的区域。",
        "`Inside segmented vessels` restricts seeding and integration to the vessel mask. `Full FOV` uses all voxels with finite velocities. `Noise removed region` uses the region retained by the PC-MRA noise mask."
      ],
      [
        "Seed distribution",
        "Uniform grid",
        "`Uniform grid` 按物理间距布点。`Random` 在有效体素中随机抽取，点数由 `Random seed amount` 控制。",
        "`Uniform grid` sets seeds at physical intervals. `Random` samples eligible voxels according to `Random seed amount`."
      ],
      [
        "Seed spacing (× voxel)",
        "0 (3× per axis)",
        "输入 `0` 时各轴分别取该轴体素间距的 3 倍。正值乘以最小体素尺寸，作为三轴相同的毫米间距。",
        "At `0`, seed spacing along each axis is 3 times the native voxel spacing on that axis. A positive value multiplies the smallest voxel spacing to give the same interval in mm along all axes."
      ],
      [
        "Random seed amount / Seed count",
        "Ratio / 1000",
        "`Fixed count` 请求指定数量。`Ratio` 按 `Seed ratio`（0.1）抽样，`Minimum seeds`（50）指定下限。两者都不超过有效体素总数。",
        "`Fixed count` requests a specific count. `Ratio` uses `Seed ratio` (0.1) with a `Minimum seeds` floor of 50. Both are capped by the eligible voxel count."
      ],
      [
        "Random seed / Actual seeds (last run)",
        "0 / Not generated",
        "随机数种子控制抽样位置。`Actual seeds (last run)` 显示上次运行的实际起点数，部分起点可能未产生可见流线。",
        "The random seed determines sampled locations. `Actual seeds (last run)` reports starting points. Some may produce no visible streamline."
      ],
      [
        "Integration device",
        "GPU preferred",
        "优先 GPU，失败时改用 CPU。`CPU (VTK)` 强制 CPU，`GPU (CUDA)` 强制 GPU，失败时报告错误。",
        "Prefer GPU with CPU fallback. `CPU (VTK)` forces CPU tracing. `GPU (CUDA)` requires CUDA and reports failures."
      ],
      [
        "Integration step (mm) / Maximum steps",
        "Auto / 200",
        "自动采用积分器默认步长，或输入正毫米值。步长控制沿线采样，最大步数限制单条轨迹的积分长度。",
        "Use the tracer’s default step or enter a positive step in mm. The step controls sampling along a trajectory. The step limit caps its integration."
      ],
      [
        "Integration terminal speed (m/s) / Minimum display speed (cm/s)",
        "0.01 m/s / 0 cm/s",
        "速度低于前者时停止积分。后者只隐藏低速线段，`0` 表示全部显示。两项单位不同。",
        "The first threshold stops integration below the specified speed. The second only hides slow segments. `0` disables display filtering."
      ],
      [
        "Display style",
        "Voxel-scaled tubes",
        "`Voxel-scaled tubes` 管径默认是最小体素尺寸的 0.18 倍。`Screen lines` 用像素线宽（1 px），`Fixed-mm tubes` 保留物理半径（0.05 mm）。",
        "`Voxel-scaled tubes` default to a diameter of 0.18 times the smallest voxel spacing. `Screen lines` use pixel width (1 px). `Fixed-mm tubes` retain a physical radius (0.05 mm)."
      ],
      [
        "Preset",
        "—",
        "同时切换均匀布点间距和管径。`4×` 对应 `0.20×` 管径，`3×` 对应 `0.18×`，`2×` 对应 `0.10×` 管径。`3×` 恢复逐轴自动间距。",
        "Set uniform spacing and tube diameter together. `4×` uses a `0.20×` diameter. `3×` uses `0.18×` and `2×` uses `0.10×`. `3×` restores automatic per-axis spacing."
      ],
      [
        "Display → Flow → 2D streamlines / 3D projection",
        "Off / Off",
        "前者按切片内速度重新积分。后者将已生成的三维流线在切片附近的薄层内投影，`Full slab thickness` 默认 3 mm。",
        "The first integrates in-plane velocity. The second projects generated 3D streamline segments within a slab centered on the slice. `Full slab thickness` defaults to 3 mm."
      ]
    ],
    "result": [
      "三维流线按时相独立计算，随时间轴切换。改变布点或积分设置需重新生成，调整显示速度阈值和线宽可复用轨迹。",
      "3D streamlines are computed independently for each phase and follow the timeline. Regenerate after changing seeds or integration. Display speed and width changes reuse the trajectories."
    ],
    "groups": {
      "0": [
        "播种",
        "Seeding"
      ],
      "5": [
        "积分",
        "Integration"
      ],
      "8": [
        "显示",
        "Display"
      ]
    },
    "configs": [
      "streamlines"
    ],
    "image": "aorta-streamlines",
    "links": [
      "particles",
      "videos"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1,
        2
      ],
      "title": [
        "选择播种区域与间距",
        "Choose seed region and spacing"
      ],
      "usage": [
        "先选播种区域，再选均匀或随机布点。",
        "Choose a region, then choose uniform or random seeding."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "设置随机布点",
        "Set random seeds"
      ],
      "usage": [
        "随机布点时，可限制起点数量并固定随机种子。",
        "For random seeding, set the point budget and fix the random seed."
      ],
      "path": ""
    },
    {
      "options": [
        5,
        6,
        7
      ],
      "title": [
        "控制积分与显示阈值",
        "Set integration and display thresholds"
      ],
      "usage": [
        "提高 `Minimum display speed`（cm/s）只隐藏低速线段，可保留已计算的轨迹。`Integration terminal speed`（m/s）决定积分何时停止。",
        "Increase `Minimum display speed` (cm/s) to hide slow segments while retaining the computed tracks. `Integration terminal speed` (m/s) sets the stopping threshold."
      ],
      "path": ""
    },
    {
      "options": [
        8,
        9
      ],
      "title": [
        "调整流线粗细",
        "Adjust streamline thickness"
      ],
      "usage": [
        "将 Display style 设为 Screen lines，按屏幕像素指定线宽。",
        "Set Display style to Screen lines and specify the width in screen pixels."
      ],
      "path": ""
    },
    {
      "options": [
        10
      ],
      "title": [
        "比较面内流线与三维投影",
        "Compare in-plane flow and 3D projections"
      ],
      "usage": [
        "Display → Flow 中的 2D streamlines 按面内速度重新积分，3D projection 将切片附近的三维流线投影到该切片。",
        "In Display → Flow, choose 2D streamlines to integrate in-plane velocity or 3D projection to project nearby 3D segments onto the slice."
      ],
      "path": "Display → Flow"
    }
  ],
  "figures": {
    "stream/0": [
      [
        "gui/stream0",
        630,
        325,
        [
          [
            8,
            88,
            614,
            33,
            "选择布点区域",
            "Choose seed region"
          ],
          [
            8,
            123,
            614,
            39,
            "设置网格间距",
            "Set grid spacing"
          ]
        ]
      ]
    ],
    "stream/3": [
      [
        "gui/rand1",
        630,
        514,
        [
          [
            8,
            53,
            614,
            33,
            "切换为随机布点",
            "Choose random seeding"
          ],
          [
            8,
            88,
            614,
            33,
            "设置随机布点数量模式",
            "Choose seed mode"
          ],
          [
            8,
            163,
            614,
            39,
            "指定随机种子",
            "Set random seed"
          ]
        ]
      ]
    ],
    "stream/5": [
      [
        "gui/stream1",
        630,
        403,
        [
          [
            8,
            123,
            614,
            33,
            "选择积分设备",
            "Choose device"
          ],
          [
            8,
            158,
            614,
            80,
            "限定步数和终止速度",
            "Set steps and terminal speed"
          ],
          [
            8,
            275,
            614,
            39,
            "仅过滤显示速度",
            "Set display speed cutoff"
          ]
        ]
      ]
    ],
    "stream/8": [
      [
        "gui/stream0",
        630,
        325,
        [
          [
            8,
            164,
            614,
            39,
            "调整管径与体素边长之比",
            "Set diameter in voxels"
          ]
        ]
      ],
      [
        "gui/stream1",
        630,
        403,
        [
          [
            8,
            240,
            614,
            33,
            "选择管线或屏幕线",
            "Select tube or screen line"
          ]
        ]
      ]
    ],
    "stream/10": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            540,
            162,
            142,
            34,
            "面内积分",
            "In-plane streamlines"
          ],
          [
            678,
            162,
            132,
            34,
            "三维流线投影",
            "3D projection"
          ]
        ]
      ],
      [
        "gui/disp2",
        500,
        685,
        [
          [
            8,
            89,
            484,
            33,
            "切换流线类型",
            "Choose the streamline family"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Generate Streamlines",
    "summary": [
      "按心动时相生成三维血流流线。",
      "Generate 3D streamlines for each cardiac phase."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Generate Streamlines",
    "output": [
      "流线显示在三维视图中，拖动时间轴切换时相。",
      "The 3D view shows the streamlines for the phase selected on the timeline."
    ],
    "params": [
      [
        "播种区域",
        "enum",
        ""
      ],
      [
        "布点方式",
        "enum",
        ""
      ],
      [
        "起点间距",
        "float",
        ""
      ],
      [
        "随机抽样方式与点数",
        "enum / int",
        "seed_ratio, min_seeds"
      ],
      [
        "随机种子与实际点数",
        "int / display",
        "rng_seed"
      ],
      [
        "积分设备",
        "enum",
        ""
      ],
      [
        "积分步长与最大步数",
        "float / int",
        "max_steps"
      ],
      [
        "积分终止速度与显示速度下限",
        "float / float",
        "terminal_speed"
      ],
      [
        "流线样式",
        "enum",
        ""
      ],
      [
        "间距与管径预设",
        "enum",
        ""
      ],
      [
        "面内流线与三维投影",
        "bool / bool",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_videos=[\"streamlines\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "单时相空间积分",
        "Single-phase spatial integration"
      ],
      "body": [
        "在选定的心动期和种子区域内，沿局部速度方向积分。加密种子会增加轨迹数，减小积分步长会提高单条轨迹的采样密度。二维切片流线使用平面内速度，三维投影则把切片附近的三维轨迹投影到平面，两种叠加可能呈现不同的方向。",
        "At a fixed cardiac phase, the tracer follows the local velocity from seeds in the selected domain. Denser seeding increases trajectory count. A smaller integration step samples each trajectory more closely. The 2D slice tracer uses in-plane velocity. The 3D projection overlay instead projects nearby segments of spatial tracks, so the two overlays can show different patterns."
      ]
    }
  ]
});
