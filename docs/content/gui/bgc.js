handbook.gui({
  "topic": [
    "bgc",
    1,
    "背景相位校正（BGC）",
    "Background phase correction (BGC)",
    [
      "input"
    ],
    [
      "输入、背景校正和双 VENC · loader.json",
      "Segment & BGC、重新校正与分割编辑"
    ],
    "静止组织也可能带有平滑的相位偏移。每个编码方向拟合一个随空间变化的背景场，再从工作相位中扣除。WRLS + ARTO 从中央区域初始化，用加权正则化拟合和混合模型排除异常组织后反复重拟合。MSAC 通过稳健随机采样寻找静态组织内点，再拟合指定阶数的多项式。",
    "Stationary tissue can carry a smooth phase offset. A spatial background field is estimated for each encoding direction and subtracted from the working phase. WRLS + ARTO starts in a central region, fits a weighted regularized model and rejects outliers with a mixture model before refitting. MSAC uses robust random sampling to find static-tissue inliers for a polynomial fit.",
    "双 VENC 的高低编码分别校正。拟合阶数过高或静态组织覆盖不足时应查看校正场及校正后速度。Regenerate BGC… 可选择现有掩膜排除血管。",
    "Correct the high and low encodings separately. Inspect the fitted field and corrected velocities, especially with a higher-order polynomial or limited static tissue. Regenerate BGC… can exclude the current vessel mask."
  ],
  "settings": {
    "entry": [
      "Preprocessing → Prepare Case · 重新拟合用 Actions → Regenerate BGC… → Save and run。",
      "Preprocessing → Prepare Case · To refit, choose Actions → Regenerate BGC… → Save and run."
    ],
    "options": [
      [
        "Method",
        "Joint model / WRLS + ARTO",
        "复数 H5 默认 `Joint model`。幅度和速度输入默认 `WRLS + ARTO`，用加权正则化拟合并迭代排除异常点。`MSAC` 通过随机采样筛选静止组织内点。",
        "Complex H5 defaults to `Joint model`. Magnitude/velocity inputs default to `WRLS + ARTO`, a weighted regularized fit with iterative outlier rejection. `MSAC` samples candidate fits to identify stationary-tissue inliers."
      ],
      [
        "Exclude segmented vessels",
        "Off",
        "要求当前病例已有分割。任一时相标签非零的空间位置均排除在背景拟合之外。",
        "Requires an active segmentation. Exclude every spatial location with a nonzero label in any phase from the background fit."
      ],
      [
        "Fit order",
        "3",
        "仅对 `WRLS + ARTO` 和 `MSAC` 生效。`0`、`1`、`2`、`3` 分别拟合常量、线性、二次和三次空间背景场。",
        "For `WRLS + ARTO` and `MSAC`, orders `0`, `1`, `2` and `3` fit constant, linear, quadratic and cubic spatial fields."
      ],
      [
        "MSAC threshold",
        "0.2 × VENC",
        "仅用于 `MSAC`。以 VENC 为单位设置内点残差阈值，降低数值会收紧静止组织筛选。",
        "For `MSAC` only. Set the inlier residual threshold in VENC units. Lower values impose stricter stationary-tissue selection."
      ],
      [
        "--bgc",
        "Off",
        "命令行对幅度和速度输入启用传统校正。`--bgc-method` 选 `wrls_arto` 或 `msac`。复数 H5 自动走联合模型。",
        "Enable traditional correction for magnitude/velocity input on the CLI. `--bgc-method` selects `wrls_arto` or `msac`. Complex H5 uses joint inference automatically."
      ],
      [
        "--force-recompute-corr",
        "Off",
        "忽略可复用的校正缓存并重算。传统校正需同时启用 `--bgc` 或 `--correction`。",
        "Bypass reusable correction caches and refit. Traditional correction also requires `--bgc` or `--correction`."
      ],
      [
        "--no-cache-write",
        "Off",
        "禁止将新校正或自动分割缓存写回输入 H5，仍可读取已有缓存并输出独立结果文件。",
        "Prevent new correction or automatic segmentation caches from being written to the input H5. Existing caches can still be read and separate results saved."
      ]
    ],
    "result": [
      "Regenerate BGC… 保留活动分割并输出 `*_bgc.h5`，校正场单位为弧度。使用 DV 时高低编码分别校正。重算后需更新解缠、双 VENC 重建及依赖速度的测量。",
      "Regenerate BGC… preserves the active mask and writes `*_bgc.h5` with fields in radians. DV corrects both encodings separately. Rerun applicable unwrapping, dual-VENC reconstruction and velocity-dependent measurements."
    ],
    "configs": [
      "loader",
      "segmentation"
    ],
    "image": "aorta-bgc",
    "links": [
      "unwrap",
      "noise"
    ]
  },
  "sections": [
    {
      "options": [
        0
      ],
      "title": [
        "按输入类型选择校正方法",
        "Choose a correction method for the input"
      ],
      "usage": [
        "先确认速度是否已校正，缺少校正时复数 H5 默认用 Joint model，只有幅度和速度的数据默认用 WRLS + ARTO。",
        "Check for prior correction first. For uncorrected scans, complex H5 defaults to Joint model and magnitude plus velocity data to WRLS + ARTO."
      ],
      "path": ""
    },
    {
      "options": [
        1
      ],
      "title": [
        "排除血管内的流动信号",
        "Exclude flowing blood from the fit"
      ],
      "usage": [
        "已有分割时勾选 Exclude segmented vessels，任一时相被标为血管的位置都会排除在拟合之外。",
        "With a segmentation loaded, enable Exclude segmented vessels to omit every location labeled as a vessel in any phase."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        3
      ],
      "title": [
        "设置拟合阶数和内点阈值",
        "Set the fit order and inlier threshold"
      ],
      "usage": [
        "降低 MSAC threshold 可收紧残差限制，Fit order 则控制背景场的多项式阶数。",
        "Lower MSAC threshold to tighten the residual limit. Fit order controls the polynomial degree of the background field."
      ],
      "path": ""
    },
    {
      "options": [
        4,
        5,
        6
      ],
      "title": [
        "在命令行重算背景场",
        "Refit the background field from the CLI"
      ],
      "usage": [
        "对幅度和速度输入同时使用 --bgc、--force-recompute-corr 和 --no-cache-write，结果另存到输出目录。",
        "For magnitude and velocity inputs, combine --bgc, --force-recompute-corr and --no-cache-write to save the refit separately."
      ],
      "path": "pingu-run run --bgc"
    }
  ],
  "figures": {
    "bgc/0": [
      [
        "gui/bgc0",
        630,
        220,
        [
          [
            8,
            19,
            614,
            33,
            "按输入选择校正方法",
            "Select a correction method"
          ]
        ]
      ]
    ],
    "bgc/1": [
      [
        "gui/msac0",
        630,
        253,
        [
          [
            8,
            52,
            614,
            22,
            "从拟合区域排除血管",
            "Exclude vessels from the fit"
          ]
        ]
      ]
    ],
    "bgc/2": [
      [
        "gui/msac0",
        630,
        253,
        [
          [
            8,
            19,
            614,
            33,
            "选择 MSAC",
            "Choose MSAC"
          ],
          [
            8,
            78,
            614,
            39,
            "设置拟合阶数",
            "Set fit order"
          ],
          [
            8,
            119,
            614,
            39,
            "设置内点阈值",
            "Set inlier threshold"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Regenerate BGC…",
    "summary": [
      "保留当前分割，重新估计并校正背景相位。",
      "Recompute the background phase correction while keeping the active segmentation."
    ],
    "path": "Preprocessing → Actions → Regenerate BGC…",
    "output": [
      "校正场以弧度为单位保存到病例结果目录的 `*_bgc.h5`。",
      "The case results folder stores the correction field in radians in `*_bgc.h5`."
    ],
    "params": [
      [
        "校正方法",
        "enum",
        "background_phase_method"
      ],
      [
        "排除已分割血管",
        "bool",
        ""
      ],
      [
        "拟合阶数",
        "int",
        "background_phase_corr_fit_order"
      ],
      [
        "MSAC 阈值",
        "float",
        "background_phase_threshold"
      ],
      [
        "启用传统校正",
        "bool",
        "background_phase_correction"
      ],
      [
        "强制重算校正",
        "bool",
        "force_recompute_corr"
      ],
      [
        "禁止写回缓存",
        "bool",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    background_phase_correction=True,\n    force_recompute_corr=True,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "相位偏差与流量误差",
        "Flow error from a phase offset"
      ],
      "body": [
        "例如某方向的速度编码上限（VENC）为 150 cm/s，局部背景相位为 +0.02π 弧度，对应 +3 cm/s。该处测得 +23 cm/s，扣除后为 +20 cm/s。若整个 2 cm² 切面的法向偏差都为 +3 cm/s，瞬时流量就会高估 6 mL/s。这里用的是示意数值。",
        "Illustrative example. At a velocity encoding limit (VENC) of 150 cm/s, a background phase of +0.02π radians adds 3 cm/s in that direction. A measured +23 cm/s becomes +20 cm/s. A uniform +3 cm/s bias normal to a 2 cm² plane would overestimate instantaneous flow by 6 mL/s."
      ],
      "formula": "Δv = VENC × Δφ / π\nΔQ = Δvₙ × A"
    },
    {
      "title": [
        "联合模型估计",
        "Joint model estimation"
      ],
      "body": [
        "v1 模型结合整个心动周期的信息和相邻时相，给更像静止组织的体素较高权重。在每个图像块中，用平均幅度高于块内峰值 4% 的有效体素，对三个方向的平均相位分别拟合三次多项式。汇总各时相和重叠区域后，得到一组全周期共用的平滑背景场。双 VENC 模式下，低、高编码分别校正，再合并速度。",
        "The v1 model uses information from the full cardiac cycle and neighbouring phases to give likely stationary tissue more weight. In each image patch it fits a cubic polynomial to the mean phase in each direction, using supported voxels whose mean magnitude exceeds 4% of the patch peak. It combines phases and overlapping patches and fits a smooth field for the whole cycle. Dual VENC uses separate fields for the low and high encodings before combining velocities."
      ]
    },
    {
      "title": [
        "幅度与速度数据的背景拟合",
        "Fitting magnitude and velocity data"
      ],
      "body": [
        "默认的 WRLS + ARTO 方法至少需要两个时相。先保留平均幅度高于本层峰值 10% 的候选体素，再让相位随时间波动小的有效体素占更大权重。从图像中部开始拟合，默认剔除离群点并重新拟合 4 轮，得到三次多项式背景场。可选的 MSAC 用随机抽样寻找符合背景趋势的体素。对以 cm/s 保存的速度直接减去偏差，保留原来超过 VENC 的速度范围。",
        "The default WRLS + ARTO method needs at least two phases. It starts with voxels whose mean magnitude exceeds 10% of the slice peak and gives more weight to valid samples with less temporal phase variation. After an initial fit in the central region, the default procedure performs 4 rounds of outlier rejection and refitting to estimate a cubic background field. The MSAC alternative uses random samples to find tissue consistent with the background trend. For velocities stored in cm/s, direct subtraction preserves values beyond VENC."
      ]
    },
    {
      "title": [
        "缓存复用与重复校正",
        "Cache reuse and repeated correction"
      ],
      "body": [
        "静止组织持续偏向同一方向时，先核实源数据和 VENC。血管内平稳流动也可能被误当成静止组织。分割可靠时，可在重算窗口勾选 Exclude segmented vessels，排除任一时相被标为血管的位置，校正仍覆盖血管。Rerun Stage 会沿用可用的校正。文件标明已校正时，重算按钮会变灰，要重做需重新打开未校正的原始数据。",
        "If stationary tissue shows a persistent signed offset, check the source data and VENC. Steady blood flow can resemble stationary tissue. With a reliable mask, select Exclude segmented vessels to omit any location labelled as vessel in any phase from the fit. The correction still applies inside vessels. Rerun Stage keeps valid corrections. If the file declares prior correction, refitting is disabled. Reopen the original uncorrected data to fit again."
      ]
    }
  ]
});
