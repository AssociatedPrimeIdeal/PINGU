handbook.gui({
  "topic": [
    "pressure",
    3,
    "相对压力与切面压差",
    "Relative pressure and pressure differences between planes",
    [
      "bgc",
      "segment",
      "placement"
    ],
    [
      "Advanced Metrics：按需选择物理量",
      "Basic Metrics、曲线与压力差",
      "流体常数 · fluid.json",
      "压力与压力梯度 · pressure_gradient.json"
    ],
    "由速度估计 ∇p = −ρ[∂v/∂t + (v·∇)v] + μ∇²v。先把 cm/s、mm、ms 和 mPa·s 换成 SI 单位，再在有完整空间及时间邻域的管腔内求导。输出梯度为 Pa/m，相对压力为 Pa。",
    "Estimate ∇p = −ρ[∂v/∂t + (v·∇)v] + μ∇²v from velocity. PINGU converts cm/s, mm, ms and mPa·s to SI units before evaluating derivatives at lumen voxels with valid spatial and temporal neighbors. The exported gradient is in Pa/m and relative pressure is in Pa.",
    "PPE 根据体素面上的压力梯度重建压力，STE 在交错网格上求解辅助 Stokes 系统。各连通域独立设定参考压力。计算两切面压差前，请核对切面顺序、参考域和单位。两切面没有共同参考压力时，程序不报告压差。",
    "PPE reconstructs pressure from gradients at voxel faces. STE solves an auxiliary Stokes system on a staggered grid. Each connected component has its own reference pressure. Check the plane order, pressure reference and units. PINGU omits the pressure difference if the planes do not share a reference."
  ],
  "settings": {
    "entry": [
      "右击 Advanced metrics → Basic → Calculate → Pressure gradient + relative pressure。压差计算按 A、B 顺序多选切面 → 右击 Calculate Pressure Difference。",
      "Right-click Advanced metrics → Basic → Calculate → Pressure gradient + relative pressure. For a pressure difference, select A, Ctrl-click B and right-click Calculate Pressure Difference."
    ],
    "options": [
      [
        "Relative pressure method",
        "PPE",
        "选择相对压力求解器。支持 PPE、STE 和实验性 WLS。",
        "Choose PPE, STE or experimental WLS to reconstruct relative pressure."
      ],
      [
        "Fluid → Density / Viscosity",
        "1060 kg/m³ / 4 mPa·s",
        "输入血液密度和动力黏度。",
        "Set blood density and dynamic viscosity."
      ],
      [
        "Pressure → Convective acceleration",
        "On",
        "是否在压力梯度计算中计入对流项。",
        "Include convective acceleration in the pressure gradient."
      ],
      [
        "Pressure → Gaussian σ (vox)",
        "0 voxels",
        "求导前对各期速度场分别做掩膜归一化的空间高斯平滑。`0` 关闭平滑。",
        "Applies mask-normalized spatial Gaussian smoothing to velocity before differentiation, independently per phase. `0` disables smoothing."
      ],
      [
        "Pressure → Support erosion (vox)",
        "0 voxels",
        "按指定层数额外收缩有效区域。`0` 表示不额外收缩，边缘仍可能因求导所需的邻点不足而缺测。",
        "Shrink the valid region by the selected number of layers. With `0` there is no extra erosion, but missing derivative neighbors can still exclude boundary voxels."
      ],
      [
        "Spatial gradient → Method",
        "Masked FD",
        "`Masked FD` 在掩膜内差分，`Local WLS` 做局部加权多项式拟合，`Green–Gauss` 从完整网格单元估算梯度，`Adaptive` 在中心差分不足时改用局部二次拟合。",
        "`Masked FD` uses in-mask differences, `Local WLS` fits weighted local polynomials, and `Green–Gauss` uses complete grid cells. `Adaptive` switches from centered differences to local quadratic fits when needed."
      ],
      [
        "Interior difference order / Boundary difference order",
        "Second / Second",
        "仅 `Masked FD`。内部中心差分选二阶或四阶，边界单侧差分选一阶或二阶。",
        "For `Masked FD`, choose second- or fourth-order centered differences inside and first- or second-order one-sided differences at the boundary."
      ],
      [
        "Neighborhood radius (voxels) / Polynomial degree / Distance weight exponent",
        "1 voxel / Linear / 2",
        "仅 `Local WLS`。半径选 1 或 2 个体素。`Linear` 估计一阶梯度，`Quadratic` 同时估计曲率。指数越大，近邻权重越高。",
        "For `Local WLS`, use a radius of 1 or 2 voxels. `Linear` estimates gradients and `Quadratic` also estimates curvature. A larger exponent favors closer samples."
      ],
      [
        "Minimum complete cells",
        "1",
        "仅 `Green–Gauss`。每个采样点至少需要 1–8 个完整相邻网格单元，低于设定值时排除该点。",
        "For `Green–Gauss`, require 1–8 complete adjacent cells. Points below the selected minimum are excluded."
      ],
      [
        "Reconstructed field (PPE)",
        "—",
        "括号内为当前求解方法。每个时相用先选切面的平均相对压力减去后选切面的平均相对压力。两切面的测量均须为最新结果，且须位于同一连通参考域内。",
        "The solver appears in parentheses. At each phase, PINGU subtracts the mean relative pressure on the second plane from that on the first. Both planes require up-to-date measurements and a shared pressure reference within a single connected component."
      ],
      [
        "Advective pressure difference",
        "—",
        "用两面动能通量差除以平均流量。两面流向相反、任一面零流量，或平均流量绝对值不超过周期峰值的 2% 时，该期留空。",
        "Divide the change in kinetic energy flux by the mean flow. Opposing directions, zero flow at either cut or a mean flow magnitude at or below 2% of its cycle peak invalidate the phase."
      ],
      [
        "Modified Bernoulli",
        "—",
        "用上游 A 和射流最窄处 B 的峰值法向速度绝对值估算 `½ρ(vB² − vA²)`，速度单位 m/s。",
        "Uses absolute peak normal velocities in m/s at upstream plane A and jet throat B to estimate `½ρ(vB² − vA²)`."
      ],
      [
        "Local virtual work (experimental)",
        "—",
        "在两切面之间构造虚拟流场，积分局部动量项。两种虚功法均要求分割与速度原始网格一致，且两面间存在连通的有效管腔。",
        "Integrates local momentum terms against a virtual flow between cuts. Both virtual-work methods require segmentation on the native velocity grid and a connected supported lumen."
      ],
      [
        "Weak-form vWERP (experimental)",
        "—",
        "仅使用一阶空间导数计算弱形式虚功。近壁剪切未能分辨时可能低估压降。",
        "Uses only first spatial derivatives in the weak formulation. Unresolved wall shear can lead to an underestimated drop."
      ],
      [
        "Plane pair",
        "—",
        "在 Measurements → Display → Plane Pressure Difference 选择已计算的切面对。`Δp = pA − pB`，正值表示先选的 A 压力较高。周期均值要求所有时相均有效。",
        "Select a saved comparison under Measurements → Display → Plane Pressure Difference. `Δp = pA − pB` is positive when A, selected first, has higher pressure. Cycle means require all phases to be valid."
      ]
    ],
    "result": [
      "Content 的梯度分量和模长用 kPa/m，批量导出用 Pa/m。Relative Pressure 和 Centerline Pressure 用 Pa。压差曲线用 mmHg，`pressure_comparisons.json` 保存 Pa 与 mmHg。除 Reconstructed field 外的四种压差方法可直接使用速度数据。",
      "Content shows gradient components and magnitude in kPa/m. Batch fields use Pa/m. Relative Pressure and Centerline Pressure use Pa. The difference plot uses mmHg and `pressure_comparisons.json` stores Pa and mmHg. Only Reconstructed field requires a pressure map."
    ],
    "groups": {
      "0": [
        "压力场",
        "Pressure field"
      ],
      "5": [
        "空间梯度",
        "Spatial gradient"
      ],
      "9": [
        "切面压差",
        "Plane pressure difference"
      ]
    },
    "configs": [
      "pressure_gradient",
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
        1,
        2
      ],
      "title": [
        "重建相对压力场",
        "Reconstruct relative pressure"
      ],
      "usage": [
        "勾选 Pressure gradient + relative pressure，保留默认 PPE 或选择其他求解方法，运行后在 Content 中选择 Relative Pressure (Pa)。",
        "Enable Pressure gradient + relative pressure, keep PPE or select another solver, then run and choose Relative Pressure (Pa) in Content."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "设置平滑与有效区域",
        "Set smoothing and support"
      ],
      "usage": [
        "调整速度场的平滑尺度和边界收缩范围。",
        "Set the smoothing scale and the extent of boundary erosion."
      ],
      "path": "Advanced metrics → Pressure"
    },
    {
      "options": [
        5,
        6,
        7,
        8
      ],
      "title": [
        "选择空间求导方法",
        "Choose spatial derivatives"
      ],
      "usage": [
        "根据所选方法设置差分阶数或局部拟合邻域。",
        "Set the difference order or the fitting neighborhood for the selected method."
      ],
      "path": "Advanced metrics → Spatial gradient"
    },
    {
      "options": [
        9,
        14
      ],
      "title": [
        "从压力场读取切面压差",
        "Read a pressure drop from the field"
      ],
      "usage": [
        "先选 A，再按 Ctrl 选 B，右击选择 Calculate Pressure Difference → Reconstructed field，曲线按 A 减 B 显示，正值表示 A 的平均压力较高。",
        "Select A, Ctrl-click B, then right-click and choose Calculate Pressure Difference → Reconstructed field to plot A minus B, with positive values indicating higher mean pressure at A."
      ],
      "path": "Browser → Calculate Pressure Difference → Reconstructed field"
    },
    {
      "options": [
        10,
        11,
        12,
        13
      ],
      "title": [
        "直接用速度估算压差",
        "Estimate pressure differences from velocity"
      ],
      "usage": [
        "可以在 Calculate Pressure Difference 中选择对流压差、修正伯努利法或两种实验性虚功法，使用修正伯努利法时应将 A 放在上游、B 放在射流最窄处。",
        "Choose a velocity-based method in Calculate Pressure Difference, placing A upstream and B at the narrowest part of the jet for Modified Bernoulli."
      ],
      "path": "Browser → Calculate Pressure Difference"
    }
  ],
  "figures": {
    "pressure/0": [
      [
        "gui/adv0",
        630,
        429,
        [
          [
            183,
            100,
            364,
            27,
            "勾选压力计算",
            "Select pressure calculation"
          ],
          [
            8,
            310,
            614,
            33,
            "选择压力重建算法",
            "Select reconstruction method"
          ]
        ]
      ],
      [
        "gui/adv4",
        750,
        531,
        [
          [
            8,
            86,
            734,
            22,
            "设置对流加速度项",
            "Set convective acceleration"
          ]
        ]
      ]
    ],
    "pressure/3": [
      [
        "gui/adv4",
        750,
        531,
        [
          [
            8,
            112,
            734,
            39,
            "设置平滑尺度",
            "Set smoothing scale"
          ],
          [
            8,
            153,
            734,
            39,
            "设置支持域腐蚀层数",
            "Set support erosion"
          ]
        ]
      ]
    ],
    "pressure/5": [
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
            "选择空间梯度算法",
            "Choose spatial gradient"
          ],
          [
            8,
            123,
            734,
            33,
            "设置内部阶数",
            "Set interior order"
          ],
          [
            8,
            158,
            734,
            33,
            "设置边界阶数",
            "Set boundary order"
          ]
        ]
      ]
    ],
    "pressure/9": [
      [
        "gui/pmenu",
        304,
        316,
        [
          [
            4,
            34,
            296,
            34,
            "选两个切面后右击，打开压差菜单",
            "Right-click two selected planes to open the pressure menu"
          ]
        ]
      ],
      [
        "gui/pressmenu",
        255,
        162,
        [
          [
            4,
            4,
            247,
            34,
            "使用已重建的压力场",
            "Use the reconstructed field"
          ]
        ]
      ]
    ],
    "pressure/10": [
      [
        "gui/pressmenu",
        255,
        162,
        [
          [
            4,
            34,
            247,
            34,
            "对流压差法",
            "Advective pressure difference"
          ],
          [
            4,
            64,
            247,
            34,
            "修正伯努利法",
            "Modified Bernoulli"
          ],
          [
            8,
            94,
            239,
            64,
            "虚功法选项",
            "Virtual work methods"
          ]
        ]
      ]
    ]
  },
  "fields": [
    [
      "相对压力求解方法",
      "pressure_gradient.method",
      "--pressure-method",
      "比较求解方法时，固定速度导数设置，并在同一对切面上比较压差，避免受压力零点影响。",
      "Keep velocity derivative settings fixed and compare pressure differences at the same two planes so the reference offset cancels."
    ],
    [
      "密度与动力黏度",
      "fluid.rho | fluid.viscosity",
      "",
      "若使用 SI 单位的动力黏度，先换算为 mPa·s，例如 0.004 Pa·s 应输入 4。",
      "Convert dynamic viscosity to mPa·s before entry. For example, enter 4 for 0.004 Pa·s."
    ],
    [
      "对流加速度",
      "pressure_gradient.use_convective_acceleration",
      "",
      "若要观察射流加速对压差的贡献，可在其余参数不变时分别开启和关闭该项并重建压力场。",
      "To examine the contribution of jet acceleration, reconstruct the pressure field with convection on and off while holding the other settings fixed."
    ],
    [
      "速度场平滑",
      "pressure_gradient.smoothing_sigma",
      "",
      "增大平滑尺度可减弱速度噪声，也可能削弱狭窄处的局部梯度峰值。",
      "A larger smoothing scale can suppress velocity noise but may also attenuate local gradient peaks at a narrowing."
    ],
    [
      "有效区域收缩",
      "pressure_gradient.support_erosion_iters",
      "",
      "细小分支出现压差缺测时，检查收缩后两切面是否仍在同一连通区域内。",
      "If a narrow branch has missing pressure differences, check whether both planes still share a connected region after erosion."
    ],
    [
      "空间求导方法",
      "derived.spatial_gradient.method",
      "",
      "该设置也用于涡旋、黏性耗散及基于速度梯度的 WSS，跨指标对照时需同步核对。",
      "This setting also affects vortex metrics, viscous dissipation and gradient-based WSS, so check it when comparing these results."
    ],
    [
      "差分阶数",
      "derived.spatial_gradient.center_order | derived.spatial_gradient.boundary_order",
      "",
      "内部四阶差分需要轴向两侧各有两个有效邻点，仅有一对时仍使用二阶中心差分。",
      "Fourth-order differentiation needs two valid neighbors on each side along the axis. With only one pair, the centered estimate remains second order."
    ],
    [
      "局部加权拟合",
      "derived.spatial_gradient.wls_radius | derived.spatial_gradient.wls_degree | derived.spatial_gradient.wls_weight_power",
      "",
      "局部二次拟合因有效邻点不足而缺测时，可扩大邻域并复核细小分支的有效范围。",
      "If a quadratic fit lacks enough valid neighbors, enlarge the neighborhood and recheck the valid region in narrow branches."
    ],
    [
      "完整网格单元数",
      "derived.spatial_gradient.gauss_min_cells",
      "",
      "提高下限会排除更多靠近掩膜边界的体素，需核对各时相仍可参与计算的区域。",
      "Raising the minimum can exclude more voxels near the mask boundary. Check the remaining coverage at each phase."
    ],
    [
      "重建场压差",
      "",
      "",
      "修改压力参数后先重建压力场并更新切面测量，再读取同一时相的两面均压差。",
      "After a pressure setting changes, reconstruct the field and update plane measurements before comparing their mean pressures at the same phase."
    ],
    [
      "对流压差",
      "",
      "",
      "若舒张期曲线出现空缺，先核对两面的流向和平均流量，缺测应与零压差分开记录。",
      "If the curve has gaps during diastole, check the flow directions and mean flow across the two planes. Keep missing phases distinct from zero pressure difference."
    ],
    [
      "修正伯努利压差",
      "",
      "",
      "计算使用峰值法向速度，切面偏离射流方向时需复核速度投影及切面位置。",
      "The estimate uses peak normal velocity. If the plane normal differs from the jet direction, check both the velocity projection and the plane position."
    ],
    [
      "局部虚功法（实验性）",
      "",
      "",
      "若某一时相无法计算，先检查该期分割在两个切面之间是否连续。",
      "For a missing phase, first check that the segmentation connects the two planes throughout the intervening vessel segment."
    ],
    [
      "弱形式 vWERP（实验性）",
      "",
      "",
      "比较不同分辨率的压差时，需核对近壁速度变化能否被采样网格分辨。",
      "When comparing pressure differences across resolutions, check whether each sampling grid resolves the near-wall velocity change."
    ],
    [
      "选择切面对",
      "",
      "",
      "复核曲线时先核对 A、B 的选择顺序，再检查各时相是否有效，避免把方向变化误解为压差变化。",
      "Check the order of planes A and B and the validity of each phase before interpreting a change in the sign of the pressure difference."
    ]
  ],
  "details": {
    "name": "Pressure gradient + relative pressure",
    "summary": [
      "重建相对压力场，或计算两张切面的压差。",
      "Reconstruct relative pressure or calculate a pressure difference between two ordered planes."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Advanced Metrics → Basic → Calculate → Pressure gradient + relative pressure",
    "output": [
      "相对压力以 Pa 显示。两切面压差曲线使用 mmHg，`pressure_comparisons.json` 同时保存 Pa 和 mmHg。",
      "Relative pressure is shown in Pa. Plane differences are plotted in mmHg and saved in both units in `pressure_comparisons.json`."
    ],
    "params": [
      [
        "相对压力求解器",
        "enum",
        "pressure_method"
      ],
      [
        "流体密度与动力黏度",
        "float / float",
        ""
      ],
      [
        "计入对流加速度",
        "bool",
        ""
      ],
      [
        "速度场平滑尺度",
        "float",
        ""
      ],
      [
        "有效区域收缩层数",
        "int",
        ""
      ],
      [
        "空间求导方法",
        "enum",
        "spatial_gradient"
      ],
      [
        "内部与边界差分阶数",
        "int / int",
        "spatial_gradient"
      ],
      [
        "邻域半径、拟合阶数与距离权重指数",
        "int / int / float",
        "spatial_gradient"
      ],
      [
        "最少完整网格单元数",
        "int",
        "spatial_gradient"
      ],
      [
        "重建场压差",
        "action",
        ""
      ],
      [
        "对流压差",
        "action",
        ""
      ],
      [
        "修正伯努利压差",
        "action",
        ""
      ],
      [
        "局部虚功法（实验性）",
        "action",
        ""
      ],
      [
        "弱形式 vWERP（实验性）",
        "action",
        ""
      ],
      [
        "切面对",
        "enum",
        ""
      ]
    ],
    "returns": [
      "此调用生成压力场。两切面的选择与比较在图形界面完成。",
      "This call computes the pressure field. Select and compare planes in the GUI."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"pg\"],\n    pressure_method=\"ppe\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)",
    "call": "PINGUConfig.from_config_dir(requested_metrics=[\"pg\"], pressure_method=\"ppe\")"
  },
  "methods": [
    {
      "title": [
        "动量方程与压力梯度",
        "Momentum balance and pressure gradient"
      ],
      "body": [
        "计算采用不可压缩牛顿流体的动量方程。第一项来自同一位置随时间的速度变化，第二项来自血流沿空间变化的速度场运动，第三项表示黏性扩散。PINGU 默认 ρ = 1060 kg/m³，μ = 4 mPa·s，启用对流项。速度从 cm/s 换算为 m/s，间距从 mm 换算为 m。导出梯度的三个分量与模均用 Pa/m，GUI 图例用 kPa/m。",
        "PINGU uses momentum balance for an incompressible Newtonian fluid. Local acceleration measures velocity change at a fixed location. Convective acceleration measures change along the direction of motion. The Laplacian accounts for viscous diffusion. Defaults are ρ = 1060 kg/m³ and μ = 4 mPa·s, with convection enabled. Convert cm/s to m/s and mm to m. The exported vector and magnitude use Pa/m. The GUI rescales PG to kPa/m."
      ],
      "formula": "g = ∇p = −ρ [∂v/∂t + (v · ∇)v] + μ ∇²v"
    },
    {
      "title": [
        "时空差分与支持域",
        "Difference stencils and support"
      ],
      "body": [
        "N 个均匀心动期的间隔 Δt = RR/(1000 N) 秒，RR 以 ms 输入。时间导数用前后两期的中心差分，首末期循环相接；单期按稳态处理。每个空间方向用该轴实际间距做中心差分和二阶差分。中心、六个空间邻点及中心位置前后两期的速度必须有限且有分割支持。额外腐蚀与平滑默认均为零。缺失区域应结合支持掩膜阅读。",
        "For N equally spaced phases, Δt = RR/(1000 N) seconds when RR is supplied in ms. Central time differences wrap across the cardiac-cycle boundary. A single frame is treated as steady. Spatial first and second differences use the physical spacing of each axis. The center, its six spatial neighbors and its two temporal neighbors must carry finite velocity inside the segmentation. Additional erosion and smoothing default to zero. Inspect the support mask alongside the map."
      ],
      "formula": "∂v/∂t ≈ (vₜ₊₁ − vₜ₋₁)/(2Δt)"
    },
    {
      "title": [
        "相对压力重建",
        "Relative pressure reconstruction"
      ],
      "body": [
        "默认 PPE 在每对共享体素面的有效体素 i、j 之间取对应轴向梯度的均值。选择各点压力，使相邻压力差除以间距与面梯度的平方误差总和最小。每个六连通区域分别固定一个压力零点。Ebbers 与 Farnebäck 研究了在血管区域内求解压力泊松方程，下面是 PINGU 的笛卡尔体素离散。",
        "The default pressure Poisson equation (PPE) solver averages the gradient component normal to each face shared by valid voxels i and j. It solves for pressures whose face differences per unit distance best fit those averages, anchoring one pressure to zero per six-connected component. Ebbers and Farnebäck studied pressure Poisson reconstruction on the vessel domain. The face objective below describes PINGU’s Cartesian implementation."
      ],
      "formula": "minₚ Σfaces [(pⱼ−pᵢ)/h − (gᵢ,axis+gⱼ,axis)/2]²"
    },
    {
      "title": [
        "STE 辅助速度场",
        "Auxiliary velocity in STE"
      ],
      "body": [
        "另一选项 STE 在交错网格上联合求解相对压力和无散辅助速度。压力位于体素中心，辅助速度分量位于体素面，在支持域边界设零。辅助速度是重建时使用的未知量，与输入的 MRI 血流速度分开。Švihlová 等给出 Stokes 估计的理论依据，Nolte 等评估了主动脉中的相对压力估计及其对测量条件的敏感性。",
        "The Stokes estimator (STE) solves jointly for relative pressure and a divergence-free auxiliary velocity on a staggered grid. Pressure is cell-centered. Auxiliary velocity components are defined on voxel faces and vanish on the support boundary. This auxiliary field is a reconstruction unknown separate from the measured blood velocity. Švihlová et al. derived the Stokes formulation. Nolte et al. evaluated relative pressure estimators in aortic flow and examined their sensitivity to measurement conditions."
      ]
    },
    {
      "title": [
        "切面压差的符号与单位",
        "Sign and units of plane pressure differences"
      ],
      "body": [
        "每一期在有效切面样本上按面积加权求平均压力，再用先选切面的均值减去后选切面的均值。示例：同一参考域内，A、B 面均压分别为 350 和 150 Pa，先选 A 得 +200 Pa，约 +1.50 mmHg。交换选择顺序会翻转符号。若两面有效样本跨越不同参考域，该期显示缺失。梯度模丢失了方向，不能直接乘中心线长度得到上述压差。",
        "At each phase, average pressure over valid samples on each plane using area weights. Subtract the last-selected plane’s mean from the first. For example, means of 350 and 150 Pa in one connected component give +200 Pa, about +1.50 mmHg, when A is selected first. Reversing the selection reverses the sign. A phase with mixed or disconnected pressure references is unavailable. Multiplying the gradient magnitude by centerline length cannot recover this pressure difference because the magnitude discards direction."
      ],
      "formula": "ΔpAB = ⟨p⟩A − ⟨p⟩B     ·     1 mmHg ≈ 133.322 Pa"
    }
  ]
});
