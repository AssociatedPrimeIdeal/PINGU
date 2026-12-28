handbook.gui({
  "topic": [
    "dissipation",
    3,
    "黏性耗散",
    "Viscous dissipation",
    [
      "segment",
      "flow"
    ],
    [
      "Advanced Metrics：按需选择物理量",
      "流体常数 · fluid.json"
    ],
    "在速度场中，邻近流体间的变形让一部分机械能转化为热。PINGU 按时相输出耗散功率，按完整周期计算能量。",
    "Viscous deformation converts mechanical energy to heat. PINGU reports power at each phase and energy over a whole beat.",
    "缺少可用梯度的位置要结合覆盖图判断。任一时相没有有效体素时，不报告整搏能量。",
    "Check gradient support alongside the map. A phase with no supported voxels prevents whole-beat energy estimation."
  ],
  "settings": {
    "entry": [
      "右击 Advanced metrics → Basic → Calculate → Viscous dissipation · 详细设置见 Advanced → Viscous dissipation",
      "Right-click Advanced metrics → Basic → Calculate → Viscous dissipation · Settings under Advanced → Viscous dissipation"
    ],
    "options": [
      [
        "Fluid → Viscosity (mPa·s)",
        "4 mPa·s",
        "相同应变率下，耗散功率密度与动力黏度成正比。",
        "At a fixed strain rate, dissipated power density scales linearly with dynamic viscosity."
      ],
      [
        "Spatial gradient → Method",
        "Masked FD",
        "`Masked FD` 用掩膜内差分，`Local WLS` 用局部加权拟合，`Green–Gauss` 用完整网格单元，`Adaptive` 在中心差分不足时改用二次拟合。耗散使用速度梯度的对称部分。",
        "`Masked FD` uses in-mask differences, `Local WLS` weighted local fits, `Green–Gauss` complete cells, and `Adaptive` centered differences with quadratic fallback. Dissipation uses the symmetric part of this gradient."
      ],
      [
        "Integration region",
        "All supported",
        "`All supported` 保留全部可直接求导的样本，`Interior` 先将管腔向内侵蚀一层再选直接样本。后续能否补入边界由 `Boundary` 决定。",
        "`All supported` keeps all direct gradient samples. `Interior` selects direct samples after one layer of erosion. `Boundary` determines whether missing edge values can be filled."
      ],
      [
        "Boundary",
        "Exclude",
        "`Exclude` 跳过缺少有效应变率的体素。`Nearest` 使用最近有效张量，`Local extrapolation` 用邻近张量做局部线性外推。",
        "`Exclude` omits voxels with missing strain rates. `Nearest` uses the closest valid tensor. `Local extrapolation` fits neighboring tensors and extrapolates linearly."
      ],
      [
        "Neighbors",
        "24",
        "仅 `Local extrapolation`。使用 4–128 个邻点拟合，邻点不足、距离过远或拟合不稳定时保留缺测。",
        "For `Local extrapolation`, fit 4–128 neighbors. Values stay missing when support is insufficient, neighbors are too distant or the fit is unstable."
      ],
      [
        "Volume weighting",
        "Binary",
        "`Binary` 按整个腔内体素体积积分。`Partial volume` 以每个边界体素内 4 × 4 × 4 个子采样点估算管腔占比并加权。",
        "`Binary` integrates whole lumen voxels. `Partial volume` weights boundary voxels by the estimated lumen fraction from 4 × 4 × 4 subsamples."
      ]
    ],
    "result": [
      "Content → Viscous Dissipation (W/m³) 显示局部功率密度。`summary.json` 的 `viscous_dissipation` 保存逐期功率（mW）、覆盖率和周期能量（mJ）。任一期无有效样本时不报告周期能量。",
      "Content → Viscous Dissipation (W/m³) shows local power density. `viscous_dissipation` in `summary.json` records phase power (mW), coverage and cycle energy (mJ). Cycle energy is unavailable if any phase has no usable samples."
    ],
    "configs": [
      "derived",
      "fluid"
    ],
    "image": "aorta-advanced",
    "links": [
      "quality",
      "reports"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "计算局部耗散功率密度",
        "Compute local dissipation density"
      ],
      "usage": [
        "核对 Fluid → Viscosity 和 Spatial gradient → Method，运行 Viscous dissipation 后在 Content 中选择 Viscous Dissipation (W/m³)。",
        "Check Fluid → Viscosity and Spatial gradient → Method, run Viscous dissipation, then select Viscous Dissipation (W/m³) in Content."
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
        "限定积分范围",
        "Define the integration region"
      ],
      "usage": [
        "将 Integration region 设为 Interior、Boundary 设为 Exclude，向内收缩一层后仅保留能直接计算应变率的体素。",
        "Set Integration region to Interior and Boundary to Exclude to remove one outer layer and retain only voxels with a directly computed strain rate."
      ],
      "path": ""
    },
    {
      "options": [
        5
      ],
      "title": [
        "按管腔占比加权",
        "Weight by lumen fraction"
      ],
      "usage": [
        "在 Volume weighting 中选 Partial volume，按各边界体素内的管腔占比计算积分体积。",
        "Choose Partial volume under Volume weighting to scale each boundary voxel’s contribution by its estimated lumen fraction."
      ],
      "path": ""
    }
  ],
  "figures": {
    "dissipation/0": [
      [
        "gui/adv1",
        750,
        261,
        [
          [
            8,
            88,
            734,
            39,
            "核对动力黏度",
            "Check dynamic viscosity"
          ]
        ]
      ],
      [
        "gui/adv5",
        750,
        531,
        [
          [
            8,
            88,
            734,
            33,
            "选择速度梯度算法",
            "Choose the velocity gradient"
          ]
        ]
      ]
    ],
    "dissipation/2": [
      [
        "gui/local6",
        750,
        328,
        [
          [
            8,
            88,
            734,
            33,
            "选择积分区域",
            "Select integration region"
          ],
          [
            8,
            123,
            734,
            33,
            "设置边界处理",
            "Set boundary handling"
          ],
          [
            8,
            193,
            734,
            39,
            "指定外推邻居数",
            "Set neighbors"
          ]
        ]
      ]
    ],
    "dissipation/5": [
      [
        "gui/local6",
        750,
        328,
        [
          [
            8,
            158,
            734,
            33,
            "切换到部分容积加权",
            "Select partial volume weighting"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Viscous dissipation",
    "summary": [
      "计算局部黏性耗散功率密度、逐期功率和每搏耗散能量。",
      "Calculate local viscous power density, power at each phase and dissipated energy per beat."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Advanced Metrics → Basic → Calculate → Viscous dissipation",
    "output": [
      "Content 显示功率密度（W/m³）。`summary.json` 保存逐期功率（mW）、覆盖率和周期能量（mJ）。",
      "Content displays power density (W/m³). `summary.json` records power by phase (mW), coverage and energy per cycle (mJ)."
    ],
    "params": [
      [
        "动力黏度",
        "float",
        ""
      ],
      [
        "空间求导方法",
        "enum",
        "spatial_gradient"
      ],
      [
        "积分区域",
        "enum",
        ""
      ],
      [
        "边界处理",
        "enum",
        ""
      ],
      [
        "外推邻点数",
        "int",
        ""
      ],
      [
        "体积加权方式",
        "enum",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"dissipation\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "耗散功率与每搏能量",
        "Dissipation power and energy per beat"
      ],
      "body": [
        "用速度的空间梯度得到形变速率张量 S。以动力黏度 μ 计算每单位体积的功率，再按有效体素体积求和得到各时相的功率。按周期时长和时相数积分得到每搏能量。",
        "The symmetric velocity gradient S gives the strain rate. Use dynamic viscosity μ to calculate power density. Sum over supported voxel volumes to obtain phase power, then integrate using cycle duration and phase count."
      ],
      "formula": "S = (∇v + ∇vᵀ)/2\nΦ = 2μ Σᵢⱼ Sᵢⱼ²"
    }
  ]
});
