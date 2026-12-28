handbook.gui({
  "topic": [
    "noise",
    1,
    "去噪掩膜与 PC-MRA",
    "Noise masks and PC-MRA",
    [
      "input",
      "bgc"
    ],
    [
      "Noise Removal 与 Generate PC-MRA",
      "显示去噪 · noise_removal.json",
      "测量去噪 · measurement_noise.json"
    ],
    "PC-MRA 每期取幅度乘速度模长 M(t)‖v(t)‖。显示掩膜决定哪些体素进入血管对比显示。magnitude_temporal 用时间平均幅度与速度标准差筛选，magnitude_local_velocity 结合全局幅度下限、局部高斯参考幅度与归一化速度百分位判断。",
    "PC-MRA multiplies magnitude by speed at each phase, M(t)‖v(t)‖. The rendering mask selects voxels for angiographic display. magnitude_temporal screens temporal mean magnitude and speed variation. magnitude_local_velocity uses a global magnitude floor, a Gaussian local magnitude reference and a VENC-normalized speed percentile.",
    "Measurements 标签单独决定定量保留的采样点。开启后同时核对解剖 ROI 面积与有效面积。修改测量门限后重算 Basic Metrics。",
    "The Measurements tab independently screens quantitative samples. Compare anatomical ROI area with effective sampled area, then rerun Basic Metrics after changing measurement thresholds."
  ],
  "settings": {
    "entry": [
      "Preprocessing → 右击 Noise removal → PC-MRA rendering / Measurements",
      "Preprocessing → Right-click Noise removal → PC-MRA rendering / Measurements"
    ],
    "options": [
      [
        "PC-MRA rendering → Enable",
        "On",
        "控制三维 PC-MRA 的显示筛选。切片上的 `Noise mask` 默认用红色标记该掩膜排除的体素。二维 PC-MRA 保留原值。",
        "Screen the 3D PC-MRA rendering. The slice `Noise mask` overlay marks excluded voxels in red by default. The 2D PC-MRA retains its original values."
      ],
      [
        "Measurements → Enable",
        "On",
        "仅筛选基础切面流量和速度采样点。`Effective Area (mm²)` 反映有效采样面积，完整轮廓面积和 TKE、WSS、压力场保持不变。",
        "Screen basic plane flow and velocity samples. `Effective Area (mm²)` reports the sampled area. Full contour area, TKE, WSS and pressure fields stay unchanged."
      ],
      [
        "Method",
        "Global/local magnitude + velocity",
        "两页独立选择。`Global/local magnitude + velocity` 结合全局和局部幅度及可选速度条件。`Magnitude + temporal speed SD` 按全局幅度和速度模长的时间标准差筛选。",
        "Choose independently on each tab. `Global/local magnitude + velocity` combines global and local magnitude with an optional speed gate. `Magnitude + temporal speed SD` tests global magnitude and temporal speed variation."
      ],
      [
        "Magnitude fraction of maximum",
        "0.025",
        "两种方法均排除时间平均幅度不超过全图最大平均幅度 `2.5%` 的体素。设为 `0` 仍排除非正值。",
        "Both methods reject temporal mean magnitude at or below `2.5%` of its volume maximum by default. `0` still excludes nonpositive values."
      ],
      [
        "Local magnitude ratio",
        "0.75",
        "局部法将时间平均幅度不超过局部高斯均值 `75%` 的体素列为待剔除点。降低比例可保留更多体素。",
        "The local method flags voxels with mean magnitude at or below `75%` of the local Gaussian mean by default. Lower ratios retain more voxels."
      ],
      [
        "Gaussian sigma (mm)",
        "2 mm",
        "局部参考幅度的三维高斯标准差。按各轴体素间距换算，数值越大，参考范围越宽。",
        "Set the 3D Gaussian standard deviation for the local reference. Each axis uses its voxel spacing. Larger values widen the neighbourhood."
      ],
      [
        "Velocity gate",
        "On",
        "开启时，局部低幅度点还须满足速度条件才被剔除。关闭时直接剔除这些点。全局幅度下限始终生效。",
        "When enabled, locally dim voxels must also pass the speed test for rejection. Turning it off rejects them directly. The global floor always applies."
      ],
      [
        "Speed percentile",
        "90",
        "将各方向速度分别除以对应 VENC，再取向量模长。对每个体素沿时间计算指定百分位数，范围 `0–100`。",
        "Divide each velocity component by its VENC, then take the vector norm. At each voxel, calculate the selected percentile of this norm over time (range `0–100`)."
      ],
      [
        "Normalized speed threshold",
        "0.1",
        "仅当归一化速度百分位数严格大于该无量纲阈值时，局部低幅度点才通过速度剔除条件。",
        "A locally dim voxel meets the speed rejection condition only if its normalized speed percentile strictly exceeds this dimensionless threshold."
      ],
      [
        "Temporal SD fraction of maximum",
        "0.8",
        "时间标准差法排除速度模长标准差超过全图最大标准差 `80%` 的体素。使用未按 VENC 归一化的速度。`0` 或仅有一期时跳过此项。",
        "The temporal method rejects speed SD above `80%` of the volume maximum by default, using speed without VENC normalization. `0` or a single phase skips this test."
      ],
      [
        "Reset noise masks",
        "—",
        "清除两张掩膜及其缓存，保留参数。已有测量掩膜被清除后，相关切面测量需重算。",
        "Clear both masks and their caches while retaining settings. Clearing an existing measurement mask invalidates affected plane measurements."
      ]
    ],
    "result": [
      "调整测量筛选后重跑 Planes & Measurements → Basic metrics。批处理的 `pcmra_noise_mask.h5` 中 `mask` 标记显示保留点，`pcmra.h5` 保存未遮挡的数值图。",
      "Rerun Planes & Measurements → Basic metrics after changing measurement screening. In batch output, `mask` in `pcmra_noise_mask.h5` marks retained display voxels. `pcmra.h5` stores unmasked values."
    ],
    "groups": {
      "0": [
        "作用范围",
        "Scope"
      ],
      "2": [
        "判定参数",
        "Screening criteria"
      ]
    },
    "configs": [
      "noise_removal",
      "measurement_noise"
    ],
    "image": "aorta-noise",
    "secondImage": "aorta-measurement",
    "links": [
      "skeleton",
      "flow"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "区分显示和测量掩膜",
        "Separate display and measurement masks"
      ],
      "usage": [
        "只调整 PC-MRA rendering，保持 Measurements 不变，切面流量和速度的采样范围就不会改变。",
        "Change only PC-MRA rendering and leave Measurements unchanged to preserve the samples used for plane flow and velocity."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        3
      ],
      "title": [
        "选择筛选方法与全局阈值",
        "Choose a method and global threshold"
      ],
      "usage": [
        "两种方法都先按 Magnitude fraction of maximum 排除低幅度点，默认阈值为全图最大时间平均幅度的 2.5%。",
        "Both methods first exclude voxels at or below the global magnitude threshold, which defaults to 2.5% of the maximum time-averaged magnitude."
      ],
      "path": ""
    },
    {
      "options": [
        4,
        5
      ],
      "title": [
        "调整局部幅度筛选",
        "Adjust local magnitude filtering"
      ],
      "usage": [
        "按局部平滑后的幅度设定阈值。",
        "Set the threshold relative to the smoothed local magnitude."
      ],
      "path": ""
    },
    {
      "options": [
        6,
        7,
        8
      ],
      "title": [
        "设置速度筛选",
        "Set the velocity gate"
      ],
      "usage": [
        "启用速度筛选后，按参考速度设定阈值。",
        "Enable the velocity gate to set a threshold relative to the reference speed."
      ],
      "path": ""
    },
    {
      "options": [
        9
      ],
      "title": [
        "筛除速度波动过大的体素",
        "Filter voxels with excessive speed variation"
      ],
      "usage": [
        "选 Magnitude + temporal speed SD，用 Temporal SD fraction of maximum 限制速度模长的时间标准差。",
        "Choose Magnitude + temporal speed SD and set Temporal SD fraction of maximum to limit the temporal standard deviation of speed."
      ],
      "path": ""
    },
    {
      "options": [
        10
      ],
      "title": [
        "重置掩膜并更新测量",
        "Reset masks and update measurements"
      ],
      "usage": [
        "Reset noise masks 清除两张掩膜并保留参数，随后重跑 Planes & Measurements → Basic metrics。",
        "Reset noise masks clears both masks while preserving settings. Rerun Planes & Measurements → Basic metrics to update the curves."
      ],
      "path": ""
    }
  ],
  "figures": {
    "noise/0": [
      [
        "gui/noise0",
        630,
        465,
        [
          [
            9,
            9,
            149,
            38,
            "切换到显示掩膜",
            "Open rendering settings"
          ],
          [
            8,
            51,
            614,
            22,
            "启用显示筛选",
            "Enable display filtering"
          ]
        ]
      ],
      [
        "gui/noise1",
        630,
        465,
        [
          [
            148,
            9,
            128,
            38,
            "切换到测量掩膜",
            "Open measurement settings"
          ],
          [
            8,
            51,
            614,
            22,
            "启用测量筛选",
            "Enable measurement filtering"
          ]
        ]
      ]
    ],
    "noise/2": [
      [
        "gui/noise1",
        630,
        465,
        [
          [
            8,
            77,
            614,
            33,
            "选择筛选算法",
            "Choose the method"
          ],
          [
            8,
            112,
            614,
            38,
            "设定全局幅度阈值",
            "Set magnitude fraction"
          ]
        ]
      ]
    ],
    "noise/4": [
      [
        "gui/noise1",
        630,
        465,
        [
          [
            8,
            152,
            614,
            39,
            "设定局部幅度比",
            "Set local magnitude ratio"
          ],
          [
            8,
            193,
            614,
            38,
            "设定平滑尺度",
            "Set Gaussian sigma"
          ]
        ]
      ]
    ],
    "noise/6": [
      [
        "gui/noise1",
        630,
        465,
        [
          [
            8,
            231,
            614,
            22,
            "启用速度筛选",
            "Enable velocity gate"
          ],
          [
            8,
            257,
            614,
            39,
            "设置参考百分位",
            "Choose reference percentile"
          ],
          [
            8,
            298,
            614,
            38,
            "设置归一化阈值",
            "Set normalized threshold"
          ]
        ]
      ]
    ],
    "noise/9": [
      [
        "gui/sd0",
        630,
        327,
        [
          [
            8,
            77,
            614,
            33,
            "选择时相速度标准差法",
            "Choose temporal SD"
          ],
          [
            8,
            153,
            614,
            39,
            "设置波动上限",
            "Set temporal SD limit"
          ]
        ]
      ]
    ],
    "noise/10": [
      [
        "gui/noise1",
        630,
        465,
        [
          [
            9,
            372,
            612,
            41,
            "重置两张掩膜",
            "Reset noise masks"
          ],
          [
            365,
            415,
            111,
            41,
            "按新设置运行",
            "Save and run"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Noise removal",
    "summary": [
      "分别设置 PC-MRA 显示和切面测量的去噪掩膜。",
      "Set separate noise masks for PC-MRA display and plane measurements."
    ],
    "path": "Preprocessing → Noise removal",
    "output": [
      "批处理将显示掩膜保存到 `pcmra_noise_mask.h5`，测量掩膜用于筛选流量和速度采样点。",
      "Batch processing saves the display mask in `pcmra_noise_mask.h5`. The measurement mask filters flow and velocity samples."
    ],
    "params": [
      [
        "启用显示掩膜",
        "bool",
        "noise_removal"
      ],
      [
        "启用测量掩膜",
        "bool",
        ""
      ],
      [
        "去噪方法",
        "enum",
        "noise_removal_method"
      ],
      [
        "全局幅度阈值",
        "float",
        "noise_magnitude_fraction"
      ],
      [
        "局部幅度比",
        "float",
        "noise_local_magnitude_ratio"
      ],
      [
        "高斯标准差",
        "float",
        "noise_local_sigma_mm"
      ],
      [
        "启用速度筛选",
        "bool",
        "noise_velocity_gate_enabled"
      ],
      [
        "速度百分位数",
        "float",
        "noise_velocity_percentile"
      ],
      [
        "归一化速度阈值",
        "float",
        "noise_velocity_threshold"
      ],
      [
        "时序标准差阈值",
        "float",
        "noise_velocity_std_max"
      ],
      [
        "重置去噪掩膜",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    noise_removal=True,\n    generate_pcmra=True,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "幅度与速度联合判定",
        "Magnitude and velocity criteria"
      ],
      "body": [
        "先把每个体素在整个心动周期的幅度取平均。以全图最大的平均幅度为基准，排除平均幅度不超过该值 2.5% 的体素。再用三维高斯平滑（σ = 2 mm）估计各处的邻域平均幅度。对其余点，如果平均幅度不超过邻域平均值的 75%，并且归一化速度的第 90 百分位数（P90）大于 0.1，也会排除。任一时相的幅度或速度含无效值时也会排除该点。每张掩膜都是三维的，所有时相共用。",
        "Average each voxel’s magnitude over the cardiac cycle. Exclude values at or below 2.5% of the largest mean magnitude in the volume. Use a 3D Gaussian (σ = 2 mm) to estimate the local average. Of the remaining voxels, exclude those whose mean is at most 75% of that local average and whose 90th percentile of normalized speed (P90) exceeds 0.1. A nonfinite magnitude or velocity in any phase also excludes that point. Each 3D mask applies to every phase."
      ],
      "formula": "M = meanₜ(magnitude)\nL = Gaussian(max(M, 0), σ = 2 mm)\nexclude = (M ≤ 0.025 × max(M)) OR (M ≤ 0.75 × L AND P90 > 0.1)"
    },
    {
      "title": [
        "单体素 P90 计算",
        "Single-voxel P90"
      ],
      "body": [
        "每个时相把三个方向的速度分别除以对应的速度编码上限（VENC），再求向量长度。将一个点各时相的结果从小到大排列，取第 90 百分位数。举例，若全图最大平均幅度为 1000，邻域平均为 100，这个点的平均幅度为 60，则它超过全局门限 25，但低于局部门限 75。若三个方向的 VENC 都是 150 cm/s，速度大小的 P90 为 30 cm/s，则归一化 P90 为 0.2，排除。若为 15 cm/s，则恰好是 0.1，保留。",
        "At each phase divide each velocity component by its own velocity encoding limit (VENC), then take the vector length. P90 is the 90th percentile of those lengths over time. Suppose the volume maximum is 1000, the local average is 100 and the voxel mean is 60. It clears the global cutoff of 25 but falls below the local cutoff of 75. If each VENC is 150 cm/s, a speed P90 of 30 cm/s gives 0.2 and excludes the point. At 15 cm/s the result is exactly 0.1, so the point stays."
      ],
      "formula": "s(t) = √[(vₓ/VENCₓ)² + (vᵧ/VENCᵧ)² + (v_z/VENC_z)²]\nP90 = percentileₜ(s, 90)"
    },
    {
      "title": [
        "轮廓面积与有效面积",
        "Contour and effective areas"
      ],
      "body": [
        "用默认设置处理 Demo，在 Browser 选择左肺动脉 LPA 1，拖到第 1 帧。在 Measurements 选择 Plane Curve → Effective Area (mm²)。本次 PyTorch 验证中，该帧轮廓面积为 188.32 mm²，筛选后参与测量的是 181.71 mm²。可对照 plane_metrics.json 的 roi_area_mm2 和 effective_area_mm2。全图保留比例不能替代某个切面的面积。",
        "Run the demo with default screening. Select LPA 1 (left pulmonary artery) in Browser and move to the first phase. Choose Plane Curve → Effective Area (mm²) in Measurements. In the PyTorch validation run, the outlined area was 188.32 mm² and the sampled area was 181.71 mm². Compare roi_area_mm2 and effective_area_mm2 in plane_metrics.json. The whole-volume retention fraction cannot establish a plane’s coverage."
      ]
    },
    {
      "title": [
        "管腔误排与阈值调整",
        "Thresholds and lumen exclusion"
      ],
      "body": [
        "先确认当前修改的是显示还是测量。全图弱信号都被排除时，可试着调低 Magnitude fraction of maximum。只有局部暗点被排除时，可调低 Local magnitude ratio，或保留 Velocity gate 并调高 Normalized speed threshold。关闭 Velocity gate 会让所有符合局部低幅度条件的点都被排除。Gaussian sigma (mm) 控制邻域范围，Speed percentile 控制取哪个百分位。每次只改一项，在同一切面复查。",
        "Choose the relevant tab first. For weak signal across the volume, try a lower Magnitude fraction of maximum. For isolated dark points, try a lower Local magnitude ratio or leave Velocity gate on and raise Normalized speed threshold. Turning the gate off excludes every locally dim point. Gaussian sigma (mm) sets the neighborhood size and Speed percentile selects the percentile. Change one setting at a time and recheck the same plane."
      ]
    },
    {
      "title": [
        "测量掩膜对流量的影响",
        "Masking effects on flow"
      ],
      "body": [
        "Measurements 只用切面轮廓内保留下来的样本计算流量和速度。有效面积是这些样本覆盖的面积，也是求平均速度时的分母。某个时相没有可用样本时，有效面积为零，该时相的流量无法判断，整搏积分也不可用。要对照未筛选结果，在 Measurements 取消 Enable，点 Save and run，再重算 Basic metrics。取消勾选 Noise mask 只会隐藏叠加颜色。",
        "Measurements uses the retained samples inside the contour for flow and velocity. Their combined area is the effective area and the denominator for mean velocity. If a phase has no usable sample, its effective area is zero. Flow at that phase and whole-beat integrals are unavailable. To compare without screening, clear Enable under Measurements, click Save and run and rerun Basic metrics. Clearing Noise mask only hides the overlay."
      ]
    },
    {
      "title": [
        "时序标准差筛选",
        "Temporal SD screening"
      ],
      "body": [
        "Magnitude + temporal speed SD 使用相同的全局幅度门限，再计算每个点速度大小随时间变化的标准差。默认排除标准差超过全图最大值 80% 的点。只有一个时相，或将 Temporal SD fraction of maximum 设为 0 时，跳过这一步。它不检查速度方向，因此等速反向不会增加这个标准差。",
        "Magnitude + temporal speed SD uses the same global magnitude threshold, then computes the temporal standard deviation of speed at each point. By default it excludes points above 80% of the largest such deviation in the volume. One phase or a Temporal SD fraction of maximum set to 0 disables this second test. Reversing direction at constant speed leaves this deviation unchanged."
      ]
    },
    {
      "title": [
        "PC-MRA 显示强度",
        "PC-MRA display intensity"
      ],
      "body": [
        "PC-MRA 是用幅度和速度生成的血管对比图。每个时相将幅度乘三向速度的向量长度。慢流和低幅度都可能让血管变暗。对照同一时相的 Magnitude、Speed 和分割，再检查红色叠加。Bock 等讨论过幅度加权和噪声筛选，本页的默认门限来自 PINGU 的配置。",
        "PC-MRA is an angiogram computed from magnitude and speed at each phase. Either slow flow or low magnitude can dim a vessel. Compare Magnitude, Speed and the segmentation at the same phase, then check the overlay. Bock et al. describe magnitude weighting and noise screening. The thresholds here come from the PINGU configuration."
      ],
      "formula": "PC-MRA(t) = M(t) √(vₓ² + vᵧ² + v_z²)"
    }
  ]
});
