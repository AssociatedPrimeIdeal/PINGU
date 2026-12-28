handbook.gui({
  "topic": [
    "particles",
    4,
    "粒子路径线",
    "Pathlines",
    [
      "placement",
      "input"
    ],
    [
      "Generate Streamlines 与 Pathlines：播种、积分、播放",
      "粒子路径线 · pathlines.json"
    ],
    "求解 dx/dt = v(x,t)，空间用三线性插值，时间按心动周期线性插值，以四阶 Runge–Kutta 推进粒子。Every phase 每期释放一批种子，Single batch 只从指定期释放。",
    "Solve dx/dt = v(x,t) by fourth-order Runge–Kutta, with trilinear spatial interpolation and periodic linear interpolation in time. Every phase releases new particles each phase. Single batch releases particles at the chosen launch phase.",
    "先选切面及播种范围，再检查实际种子数。减小网格间距需要重新积分；改变显示比例、粒子头或拖尾长度可复用轨迹。拖尾时间用心动时间 ms 表示。",
    "Select the plane and seed domain, then inspect the actual seed count. Smaller grid spacing requires reintegration. Visible fraction, particle head and trail appearance can reuse existing tracks. Trail duration is in milliseconds of cardiac time."
  ],
  "settings": {
    "entry": [
      "Actions → Step parameters → Pathlines · 右击所选切面 → Generate Pathlines for This Plane / Selected Planes",
      "Actions → Step parameters → Pathlines · Right-click the selection → Generate Pathlines for This Plane / Selected Planes"
    ],
    "options": [
      [
        "Seed region",
        "Inside segmentation",
        "`Inside segmentation` 在切面的分割区域内布点，受血管掩膜约束。`Inside current contour` 从当前切面轮廓内布点，可包含手工修改。",
        "`Inside segmentation` seeds the segmented cross-section and constrains tracing to the vessel mask. `Inside current contour` seeds the current plane contour, including manual edits."
      ],
      [
        "Advanced → Integration → Particle release",
        "Every phase",
        "`Every phase` 每个时相释放一批，每批最多追踪一个周期。`Single batch` 仅释放一次，分割模式从第 0 帧开始，轮廓模式从当前帧开始。",
        "`Every phase` launches a batch each phase and tracks each for up to one cycle. `Single batch` launches once at frame 0 for segmentation or at the current frame for contour seeding."
      ],
      [
        "Seed distribution / Grid spacing (mm)",
        "Uniform grid / 0.8 mm",
        "`Uniform grid` 按切面内的物理间距布点，不受随机点数上限约束。`Random` 从有效截面单元中心抽样。",
        "`Uniform grid` uses physical spacing on the plane without the random count limit. `Random` samples eligible cross-section cell centers."
      ],
      [
        "Seed mode · Seed count / limit",
        "Fixed count / 250",
        "随机布点时，`Fixed count` 指定数量。`Ratio` 按 `Seed ratio`（0.2）抽样，`Minimum seeds`（50）为下限，`Seed count / limit`（250）为上限。实际数量受可用位置限制。",
        "For random seeding, `Fixed count` requests a count. `Ratio` uses `Seed ratio` (0.2), `Minimum seeds` (50) and `Seed count / limit` (250), limited by available sites."
      ],
      [
        "Random seed / Actual seeds (last run)",
        "0 / Not generated",
        "改变随机数种子会改变抽样位置。上次运行的起点数按切面列出，不随重复释放的批次数增加。",
        "Change the random seed to resample sites. The last run lists launch sites per plane, without multiplying by the number of release batches."
      ],
      [
        "Integration step (mm) / Maximum steps",
        "Auto / 200",
        "自动按采集时相保存位置。设置较小步长可加密采样。`Sample every ½ voxel` 设为最小体素尺寸的一半，并将步数上限调至至少 4096。",
        "Auto saves positions at acquired phase intervals. Smaller steps increase sampling density. `Sample every ½ voxel` sets half the smallest voxel spacing and raises the limit to at least 4096 steps."
      ],
      [
        "Integration terminal speed (m/s) / Temporal cache (MiB)",
        "0 m/s / 512 MiB",
        "`0` 允许粒子经过零速后继续追踪反流。正阈值可提前终止。缓存预算用于在 CPU 内存中复用多个时相的速度场。",
        "`0` lets particles continue through zero speed into flow reversal. A positive threshold can stop them early. The cache budget holds phase velocity fields in CPU memory for reuse."
      ],
      [
        "Advanced → Display → Display style",
        "Particles + short trails",
        "`Particles` 仅显示粒子的当前位置，`Particles + short trails` 添加短尾迹，`Full history` 显示完整轨迹。完整轨迹的 `Tube radius (mm)` 默认为 0.25 mm。",
        "`Particles` shows current particle positions. `Particles + short trails` adds a short trail to each particle. `Full history` shows complete trajectories, with a default `Tube radius (mm)` of 0.25 mm."
      ],
      [
        "Particle head / Arrow length (mm)",
        "Sphere / 3 mm",
        "`Sphere` 显示半径 0.59 mm 的球形粒子，短尾迹向后渐细。`Dot` 显示圆点，`Arrow` 沿当前速度方向绘制定长箭头，静止粒子仍为圆点。",
        "`Sphere` draws a 0.59 mm radius head and tapers short trails toward older positions. `Dot` marks position. `Arrow` uses a fixed length along the current velocity direction. Stationary particles remain dots."
      ],
      [
        "Trail duration (ms) / Maximum trail length (mm)",
        "100 ms / 0 mm",
        "短尾迹保留最近一段心动时间。长度上限按弧长裁剪，`0` 不限制长度。",
        "Keep the most recent interval of cardiac time for short trails. The length cap clips by arc length. `0` removes the length cap."
      ],
      [
        "Visible seed fraction / Minimum display speed (cm/s)",
        "0.10 / 0 cm/s",
        "默认固定显示 10% 的起点及其全部释放批次。速度阈值隐藏低速部分。两项均保留完整计算结果。",
        "Show a fixed 10% of launch sites and all their release batches by default. The speed threshold hides slow portions. Both preserve the full computed tracks."
      ],
      [
        "Color mode / Uniform color",
        "Fixed color / deepskyblue",
        "可用固定色、按切面随机配色、按切面或血管组顺序配色，也可映射速度大小、粒子年龄、总追踪时长或方向。方向色依次用红、绿、蓝表示 LR、AP、FH。",
        "Use a fixed color, random colors per plane, an ordered plane or group palette, speed, particle age, total tracked lifetime or direction. Direction maps LR, AP and FH to red, green and blue."
      ],
      [
        "Preset",
        "—",
        "`Spheres with tapered trails` 恢复默认球形粒子和渐细尾迹，`Short dots` 用短尾圆点，`Sparse arrows` 仅显示 2.5% 的起点，`Long comets` 将尾迹上限设为 32 mm，`Dense arrows` 显示 15% 的起点。",
        "`Spheres with tapered trails` restores the default appearance. `Short dots` uses brief dot trails. `Sparse arrows` shows 2.5% of sites. `Long comets` caps trails at 32 mm. `Dense arrows` shows 15% of sites."
      ]
    ],
    "result": [
      "用 Play 播放，Traces 切换全部路径线。若 Log 提示未覆盖完整周期，提高 Maximum steps 或增大 Integration step (mm) 后重新生成。",
      "Use Play for playback and Traces to toggle all pathlines. If Log reports a truncated cycle, increase Maximum steps or Integration step (mm) and regenerate."
    ],
    "groups": {
      "0": [
        "播种与释放",
        "Seeding and release"
      ],
      "5": [
        "积分",
        "Integration"
      ],
      "7": [
        "显示",
        "Display"
      ]
    },
    "configs": [
      "pathlines"
    ],
    "image": "aorta-pathlines",
    "links": [
      "videos"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "选择释放区域与时相",
        "Choose the release region and phase"
      ],
      "usage": [
        "选择 Inside current contour 并将 Particle release 设为 Single batch，粒子从当前时相的切面轮廓内出发。",
        "Select Inside current contour and set Particle release to Single batch to launch particles from the edited contour at the current phase."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        3,
        4
      ],
      "title": [
        "调整切面布点密度",
        "Adjust seed density on the plane"
      ],
      "usage": [
        "均匀布点时减小 Grid spacing (mm)，随机布点时提高抽样数量或比例，重新生成后查看 Actual seeds (last run)。",
        "Reduce Grid spacing (mm) for a uniform grid or increase the random count or ratio, then regenerate and check Actual seeds (last run)."
      ],
      "path": ""
    },
    {
      "options": [
        5,
        6
      ],
      "title": [
        "跟踪流向反转",
        "Track flow reversal"
      ],
      "usage": [
        "将 Integration terminal speed 保持为 0 m/s，若 Log 提示未覆盖完整周期，可提高 Maximum steps 后重新生成。",
        "Keep Integration terminal speed at 0 m/s and, if Log reports incomplete cycle coverage, increase Maximum steps and regenerate."
      ],
      "path": ""
    },
    {
      "options": [
        7,
        8,
        9
      ],
      "title": [
        "显示运动方向与尾迹",
        "Show direction and trails"
      ],
      "usage": [
        "选择 Particles + short trails，保留 Sphere 显示球形粒子与渐细尾迹。要用箭头指示速度方向，可改选 Arrow。",
        "Select Particles + short trails and keep Sphere for spherical heads and tapered trails. Choose Arrow to show velocity direction."
      ],
      "path": ""
    },
    {
      "options": [
        10,
        11,
        12
      ],
      "title": [
        "调整粒子可见比例与配色",
        "Adjust particle visibility and color"
      ],
      "usage": [
        "默认只显示 10% 的起点，提高 Visible seed fraction 即可显示更多已计算的轨迹。",
        "Increase Visible seed fraction above its default of 10% to reveal more of the computed tracks."
      ],
      "path": ""
    }
  ],
  "figures": {
    "particles/0": [
      [
        "gui/particle0",
        630,
        253,
        [
          [
            8,
            53,
            614,
            33,
            "指定释放区域",
            "Choose seed region"
          ],
          [
            8,
            88,
            614,
            39,
            "设置布点间距",
            "Set seed spacing"
          ]
        ]
      ],
      [
        "gui/particle1",
        750,
        447,
        [
          [
            8,
            131,
            734,
            33,
            "选择释放时相",
            "Choose particle release"
          ]
        ]
      ]
    ],
    "particles/2": [
      [
        "gui/prand1",
        750,
        520,
        [
          [
            8,
            166,
            734,
            33,
            "指定分布方式",
            "Set distribution"
          ],
          [
            8,
            201,
            734,
            33,
            "设置种子数量模式",
            "Set seed mode"
          ],
          [
            8,
            353,
            734,
            39,
            "设定随机种子",
            "Set random seed"
          ]
        ]
      ],
      [
        "gui/particle0",
        630,
        253,
        [
          [
            8,
            88,
            614,
            39,
            "调整均匀网格间距",
            "Set uniform grid spacing"
          ]
        ]
      ]
    ],
    "particles/5": [
      [
        "gui/particle1",
        750,
        447,
        [
          [
            8,
            201,
            734,
            74,
            "设置积分步长和步数",
            "Set integration step and count"
          ],
          [
            8,
            277,
            734,
            39,
            "设定终止速度",
            "Set terminal speed"
          ],
          [
            8,
            318,
            734,
            39,
            "设置时序缓存",
            "Set temporal cache"
          ]
        ]
      ]
    ],
    "particles/7": [
      [
        "gui/particle2",
        750,
        512,
        [
          [
            8,
            123,
            734,
            33,
            "选择短尾迹显示",
            "Choose short trails"
          ],
          [
            8,
            158,
            734,
            33,
            "选择粒子头形状",
            "Choose head shape"
          ],
          [
            8,
            234,
            734,
            80,
            "限制尾迹的时间与长度",
            "Limit duration and length"
          ]
        ]
      ]
    ],
    "particles/10": [
      [
        "gui/particle2",
        750,
        512,
        [
          [
            8,
            193,
            734,
            39,
            "按流速筛选",
            "Filter by speed"
          ],
          [
            8,
            316,
            734,
            39,
            "调整起点显示比例",
            "Set visible seed fraction"
          ],
          [
            8,
            357,
            734,
            68,
            "选择着色方式和颜色",
            "Select color mode and color"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Pathlines",
    "summary": [
      "从选中切面释放粒子，追踪其在心动周期内的运动。",
      "Release particles from selected planes and track them through the cardiac cycle."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Pathlines",
    "output": [
      "按切面生成粒子路径线，点 Play 播放，点 Traces 切换显示。",
      "Creates pathlines for each selected plane. Use Play for playback and Traces to toggle visibility."
    ],
    "params": [
      [
        "播种区域",
        "enum",
        ""
      ],
      [
        "释放时相",
        "enum",
        ""
      ],
      [
        "布点方式与网格间距",
        "enum / float",
        ""
      ],
      [
        "随机抽样方式与点数上限",
        "enum / int",
        "pathline_seed_mode, pathline_max_seeds, pathline_seed_ratio, pathline_min_seeds"
      ],
      [
        "随机种子与实际点数",
        "int / display",
        "pathline_rng_seed"
      ],
      [
        "积分步长与最大步数",
        "float / int",
        "pathline_max_steps"
      ],
      [
        "积分终止速度与时相缓存",
        "float / float",
        "pathline_terminal_speed, pathline_temporal_cache_mb"
      ],
      [
        "粒子显示样式",
        "enum",
        ""
      ],
      [
        "粒子头部与箭头长度",
        "enum / float",
        ""
      ],
      [
        "尾迹时长与长度上限",
        "float / float",
        ""
      ],
      [
        "可见起点比例与显示速度下限",
        "float / float",
        ""
      ],
      [
        "配色方式与固定颜色",
        "enum / str",
        "pathline_color_mode, pathline_color"
      ],
      [
        "轨迹样式预设",
        "enum",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "跨时相积分",
        "Time-resolved integration"
      ],
      "body": [
        "同一粒子在 t 与 t+Δt 之间会经过不同位置，也会遇到不同时刻的速度。RK4 在每个时间步内多次插值得到速度并更新位置。时间插值按周期跨越最后一帧到第一帧。连续播种与单批播种对应不同释放时刻，改变拖尾长度只改变显示的轨迹区段。",
        "A particle experiences changing position and changing velocity over a time step. RK4 samples the interpolated vector field several times per step before updating position. Time interpolation wraps from the last acquired frame to the first. Continuous and single-batch seeding define different release times. Trail duration sets the portion of each trajectory drawn on screen."
      ]
    }
  ]
});
