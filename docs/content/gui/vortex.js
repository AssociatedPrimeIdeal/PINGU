handbook.gui({
  "topic": [
    "vortex",
    3,
    "涡量与旋涡指标",
    "Vorticity and vortex metrics",
    [
      "bgc",
      "segment"
    ],
    [
      "Advanced Metrics：按需选择物理量",
      "涡旋 · vortex.json"
    ],
    "令 A 为速度梯度，分解为对称应变率 S 与反对称旋转部分 Ω。涡量为 ∇×v；Q = ½(‖Ω‖² − ‖S‖²)；旋涡强度 λci 是 A 的复特征值虚部幅度。涡量与 λci 单位为 s⁻¹，Q 为 s⁻²。",
    "Decompose the velocity-gradient tensor A into symmetric strain S and antisymmetric rotation Ω. Vorticity is ∇×v. Q = ½(‖Ω‖² − ‖S‖²). Swirling strength λci is the magnitude of the imaginary part of a complex eigenvalue of A. Vorticity and λci are in s⁻¹ and Q is in s⁻².",
    "三个场各自有色图和范围。支持域可向内侵蚀以减少边界导数误差；切换前先核对色条物理量和单位。",
    "Each field has its own color scale. Support erosion can reduce unreliable boundary derivatives. Verify the quantity and units on the active legend."
  ],
  "settings": {
    "entry": [
      "右击 Advanced metrics → Basic → Calculate → Vortex · 详细设置见 Advanced → Vortex",
      "Right-click Advanced metrics → Basic → Calculate → Vortex · Settings under Advanced → Vortex"
    ],
    "options": [
      [
        "Spatial gradient → Method",
        "Masked FD",
        "`Masked FD` 在掩膜内差分，`Local WLS` 做局部加权拟合，`Green–Gauss` 用完整网格单元，`Adaptive` 在中心差分不足时改用二次拟合。三种旋涡指标共用该梯度。",
        "`Masked FD` uses in-mask differences, `Local WLS` fits weighted local polynomials, `Green–Gauss` uses complete cells, and `Adaptive` supplements centered differences with quadratic fits. All three maps share this gradient."
      ],
      [
        "Gaussian σ (vox)",
        "0 voxels",
        "逐期对掩膜内速度做空间高斯平滑后再求导。`0` 关闭。该设置仅影响旋涡指标。",
        "Spatially smooths in-mask velocity at each phase before differentiation. `0` disables smoothing. This setting applies only to vortex metrics."
      ],
      [
        "Support erosion (vox)",
        "0 voxels",
        "从管腔边缘向内排除指定层数，限制输出区域。`0` 不额外侵蚀。",
        "Excludes the specified number of voxel layers from the lumen boundary. `0` applies no extra erosion."
      ],
      [
        "Vorticity Magnitude (s⁻¹)",
        "—",
        "显示速度旋度的模长。近壁剪切也可产生高涡量。",
        "Displays the magnitude of velocity curl. Near-wall shear can also yield high values."
      ],
      [
        "Q-Criterion (s⁻²)",
        "—",
        "显示旋转与应变贡献之差。正值表示旋转占优，负值表示应变占优。",
        "Displays the balance between rotation and strain. Positive values indicate dominant rotation and negative values dominant strain."
      ],
      [
        "Swirling Strength λci (s⁻¹)",
        "—",
        "取速度梯度张量特征值虚部绝对值的最大值。全部特征值为实数时为 `0`。",
        "Shows the largest absolute imaginary part of the velocity gradient eigenvalues. It is `0` when all eigenvalues are real."
      ]
    ],
    "result": [
      "在 Content 切换三种标量图。批量导出的 `derived_metrics_pixelwise.h5` 保存逐期涡量向量、三种标量及其时间峰值，`vortex_support_mask` 标记有效体素。",
      "Switch the three scalar maps in Content. Batch export writes phase-resolved vorticity vectors, scalar maps and their temporal maxima to `derived_metrics_pixelwise.h5`. `vortex_support_mask` marks valid voxels."
    ],
    "configs": [
      "vortex",
      "derived"
    ],
    "image": "aorta-advanced",
    "links": [
      "stream",
      "quality"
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
        "设置速度梯度计算",
        "Set up the velocity gradient"
      ],
      "usage": [
        "在 Advanced → Vortex 中将 Gaussian σ 设为正值，程序会逐期平滑掩膜内的速度，再计算三个指标共用的速度梯度。",
        "Set Gaussian σ above zero under Advanced → Vortex to smooth velocity within the mask at each phase before computing the gradient shared by all three metrics."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4,
        5
      ],
      "title": [
        "对照三种旋涡指标",
        "Compare vortex maps"
      ],
      "usage": [
        "近壁剪切也会产生高涡量，可在 Content 中对照同一位置、同一时相的 Q-Criterion 和 Swirling Strength，检查旋转是否占优。",
        "Wall shear can also produce high vorticity, so compare Q-Criterion and Swirling Strength in Content at the same location and phase to assess local rotation."
      ],
      "path": ""
    }
  ],
  "figures": {
    "vortex/0": [
      [
        "gui/adv7",
        750,
        531,
        [
          [
            8,
            88,
            734,
            39,
            "设定高斯平滑",
            "Set Gaussian smoothing"
          ],
          [
            8,
            129,
            734,
            39,
            "排除边界层",
            "Erode support"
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
            "选择空间求导方法",
            "Select the gradient method"
          ]
        ]
      ]
    ],
    "vortex/3": [
      [
        "gui/adv0",
        630,
        429,
        [
          [
            184,
            124,
            224,
            27,
            "勾选旋涡指标组",
            "Select the Vortex family"
          ],
          [
            365,
            379,
            111,
            41,
            "计算后对照三项指标",
            "Compute the three fields"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Vortex",
    "summary": [
      "计算涡量、Q 准则和旋涡强度。",
      "Compute vorticity, Q-criterion and swirling strength."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Advanced Metrics → Basic → Calculate → Vortex",
    "output": [
      "在 Content 中切换指标。`derived_metrics_pixelwise.h5` 保存逐期结果和有效区域。",
      "Switch metrics in Content. `derived_metrics_pixelwise.h5` stores the phase-resolved fields and valid region."
    ],
    "params": [
      [
        "空间求导方法",
        "enum",
        "spatial_gradient"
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
        "涡量模长",
        "display",
        ""
      ],
      [
        "Q 准则",
        "display",
        ""
      ],
      [
        "旋涡强度",
        "display",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"vortex\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "速度梯度与旋涡判据",
        "Velocity gradient and vortex criteria"
      ],
      "body": [
        "旋度衡量局部转动，剪切流也可有非零旋度。Q 为正表示旋转张量的范数大于应变张量。λci 取速度梯度复特征值虚部的绝对值，表征局部旋绕速率。三者应结合有支持的空间导数和相应单位阅读，改变色阶只改变显示。Zhou 等阐述了用复特征值辨认旋绕的依据。",
        "Vorticity measures local rotation and can be nonzero in shear flow. Positive Q means rotation exceeds strain by the tensor-norm criterion. Swirling strength λci is the absolute imaginary part of a complex velocity-gradient eigenvalue and describes a local swirling rate. Interpret each field on valid derivative support with its own units. Zhou et al. give the eigenvalue basis for swirling strength."
      ],
      "formula": "S = (A+Aᵀ)/2     ·     Ω = (A−Aᵀ)/2     ·     Aᵢⱼ = ∂vᵢ/∂xⱼ"
    }
  ]
});
