handbook.gui({
  "topic": [
    "tke",
    3,
    "湍流动能（TKE）",
    "Turbulent kinetic energy (TKE)",
    [
      "input",
      "segment"
    ],
    [
      "Advanced Metrics：按需选择物理量",
      "流体常数 · fluid.json",
      "湍流动能 · tke.json"
    ],
    "可直接使用已有的 TKE 场。若复数信号支持估计体素内速度离散度（IVSD），则用三个方向的速度标准差计算湍流动能密度 TKE = ½ρ(σx² + σy² + σz²)，单位为 J/m³。每个时相仅在对应的有效掩膜内计算。",
    "Use a supplied TKE field or estimate intravoxel velocity standard deviation (IVSD) from compatible complex data. The three directional standard deviations give the turbulent kinetic energy density TKE = ½ρ(σx² + σy² + σz²) in J/m³. Each phase uses its own valid mask.",
    "只有幅度和平均速度时无法通过速度模长恢复 TKE。检查输入能力和 σ 的来源，其他切面指标仍可正常运行。",
    "Mean velocity and magnitude alone do not determine TKE. Check input capabilities and the origin of σ. Other supported measurements can still run."
  ],
  "settings": {
    "entry": [
      "右击 Advanced metrics → Basic → Calculate → TKE · 详细设置见 Advanced → TKE",
      "Right-click Advanced metrics → Basic → Calculate → TKE · Settings under Advanced → TKE"
    ],
    "options": [
      [
        "Source",
        "Auto",
        "`Auto` 优先使用内嵌 TKE，否则用可用的速度离散度 σ。`Embedded TKE` 直接读能量密度，`Embedded σ` 读三向离散度，`Complex encodings` 用复数编码估计 σ。",
        "`Auto` prefers embedded TKE, then available velocity dispersion σ. `Embedded TKE` reads energy density, `Embedded σ` reads three directional dispersions, and `Complex encodings` estimates σ from complex data."
      ],
      [
        "IVSD",
        "Auto",
        "仅适用于复数编码。`Auto` 对单 VENC 使用 `Magnitude ratio` 计算幅度衰减，对双 VENC 使用 `Dual-VENC joint fit` 联合拟合两组衰减。`Dual-VENC Bayesian (experimental)` 按噪声模型估计后验均值。",
        "For complex encodings only. `Auto` selects `Magnitude ratio` for single VENC and `Dual-VENC joint fit` for both attenuations in dual VENC. `Dual-VENC Bayesian (experimental)` estimates the posterior mean using a noise model."
      ],
      [
        "Noise σ (raw units, 0 off)",
        "0",
        "输入原始信号单位下的实测噪声标准差。`0` 关闭幅度去偏，贝叶斯估计要求正值。",
        "Measured noise standard deviation in raw signal units. `0` disables magnitude debiasing. Bayesian estimation requires a positive value."
      ],
      [
        "Fluid → Density (kg/m³)",
        "1060 kg/m³",
        "将三向 σ 换算为能量密度。直接读取的 TKE 不再按密度缩放。",
        "Converts the three directional dispersions to energy density. Directly imported TKE keeps its original scale."
      ]
    ],
    "result": [
      "Content → TKE (J/m³) 显示各期分布，Plane Curve → TKE Mean (J/m³) 显示切面面积加权均值。缺少所选信号或编码衰减检查失败时跳过 TKE。",
      "Content → TKE (J/m³) displays phase maps. Plane Curve → TKE Mean (J/m³) shows area-weighted means. TKE is skipped when the selected source is absent or the required attenuation check fails."
    ],
    "configs": [
      "tke",
      "fluid"
    ],
    "image": "aorta-advanced",
    "links": [
      "flow",
      "quality"
    ]
  },
  "sections": [
    {
      "options": [
        0
      ],
      "title": [
        "核对 TKE 来源",
        "Check the TKE source"
      ],
      "usage": [
        "在 `Source` 选 `Auto` 并检查来源状态。计算需要已有 TKE、三向速度离散度 σ 或可估计 σ 的复数编码，只有平均速度时会跳过。",
        "Select `Auto` under `Source` and check the reported status. PINGU requires embedded TKE, three velocity dispersion components or complex encodings that yield dispersion. It skips TKE when only mean velocity is available."
      ],
      "path": ""
    },
    {
      "options": [
        1,
        2
      ],
      "title": [
        "估计体素内速度离散度",
        "Estimate intravoxel velocity dispersion"
      ],
      "usage": [
        "复数数据的 `IVSD` 选 `Auto` 时，单 VENC 用幅度比，双 VENC 用联合拟合。若选实验性贝叶斯估计，需填写正的实测噪声标准差。",
        "With complex data, `IVSD` set to `Auto` uses the magnitude ratio for single VENC and a joint fit for dual VENC. The experimental Bayesian estimator requires a positive measured noise standard deviation."
      ],
      "path": ""
    },
    {
      "options": [
        3
      ],
      "title": [
        "核对能量密度换算",
        "Check the energy density conversion"
      ],
      "usage": [
        "`Density` 只用于将三向 σ 换算为能量密度。直接读取的 `Embedded TKE` 已是能量密度，保持原值。",
        "`Density` converts the three dispersion components to energy density. `Embedded TKE` already contains energy density and retains its original values."
      ],
      "path": ""
    }
  ],
  "figures": {
    "tke/0": [
      [
        "gui/adv3",
        750,
        531,
        [
          [
            8,
            88,
            734,
            33,
            "选择湍流动能来源",
            "Select the TKE source"
          ]
        ]
      ]
    ],
    "tke/1": [
      [
        "gui/adv3",
        750,
        531,
        [
          [
            8,
            123,
            734,
            33,
            "选择 IVSD 估计方法",
            "Choose IVSD estimator"
          ],
          [
            8,
            158,
            734,
            39,
            "填写噪声标准差",
            "Set noise sigma"
          ]
        ]
      ]
    ],
    "tke/3": [
      [
        "gui/adv1",
        750,
        261,
        [
          [
            8,
            129,
            734,
            39,
            "核对流体密度",
            "Check density"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "TKE",
    "summary": [
      "读取或估计各时相的湍流动能密度。",
      "Read or estimate turbulent kinetic energy density at each phase."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Advanced Metrics → Basic → Calculate → TKE",
    "output": [
      "Content → TKE (J/m³) 显示空间分布，Plane Curve → TKE Mean (J/m³) 显示切面均值。",
      "Content → TKE (J/m³) shows the spatial distribution. Plane Curve → TKE Mean (J/m³) shows the plane mean."
    ],
    "params": [
      [
        "信号来源",
        "enum",
        ""
      ],
      [
        "体素内速度离散度估计",
        "enum",
        ""
      ],
      [
        "噪声标准差",
        "float",
        ""
      ],
      [
        "流体密度",
        "float",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"tke\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "信号衰减与速度离散度",
        "Signal attenuation and velocity dispersion"
      ],
      "body": [
        "单 VENC 幅度比法使用一个参考通道和三个速度编码通道。对每个方向，将参考幅度与编码幅度之比的下限设为 1，据此估计体素内速度标准差 σ。VENC 决定编码灵敏度 kᵥ。将 σ 换算为 m/s 后，三个方向的方差之和乘以 ρ/2，即得湍流动能密度（J/m³）。仅有平均速度且没有可用的 σ 或 TKE 输入时，无法计算该指标。",
        "The single-VENC magnitude ratio method uses one reference channel and three velocity-encoded channels. For each direction, it estimates the intravoxel velocity standard deviation σ from the reference-to-encoded magnitude ratio, with a lower bound of 1 on the ratio. VENC determines the encoding sensitivity kᵥ. After converting σ to m/s, multiply the sum of the three variances by ρ/2 to obtain turbulent kinetic energy density in J/m³. Mean velocity alone is insufficient without σ or supplied TKE."
      ],
      "formula": "kᵥ = π/VENC     ·     σ = √[2 ln(max(1, |Sref|/|Senc|))]/kᵥ"
    }
  ]
});
