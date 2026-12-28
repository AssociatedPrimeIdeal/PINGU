handbook.gui({
  "topic": [
    "pwv",
    3,
    "脉搏波速度（PWV）",
    "Pulse wave velocity (PWV)",
    [
      "skeleton",
      "flow"
    ],
    [
      "Set up PWV…：沿同一血管测脉搏波速度",
      "脉搏波速度 · pwv.json",
      "PWV 组对象"
    ],
    "默认沿解剖主干每隔 5 mm 布面，也可选最长路径或指定路径。用互相关、波足或 Joint 20–80% 估计时延。到达时间对沿程距离的拟合斜率取倒数得到 PWV（m/s）。",
    "The default path follows the anatomical trunk with planes every 5 mm. You can choose the longest path or specify a path. Estimate delay by cross-correlation, wave-foot timing or Joint 20–80%. PWV in m/s is the reciprocal slope of arrival time against distance.",
    "同时看波形、有效切面数和传播距离。拟合时延与采样间隔相近时，结合拟合残差和质量标记解读结果。",
    "Review the waveforms, valid-plane count and covered distance together. When fitted delay approaches one acquired phase interval, inspect residuals and quality flags."
  ],
  "settings": {
    "entry": [
      "Planes & Measurements → Set up PWV · 也可在 Browser 选中连续路径后右击 → Compute PWV on Selected Paths。",
      "Planes & Measurements → Set up PWV · Alternatively, right-click contiguous paths in Browser → Compute PWV on Selected Paths."
    ],
    "options": [
      [
        "Path",
        "Anatomical trunk",
        "`Anatomical trunk` 按 AAO → ARCH → DAO 追踪主动脉，其他组有歧义分支时跳过。`Longest` 取最长路径。`Selected path` 直接使用已有中心线。",
        "`Anatomical trunk` follows AAO → ARCH → DAO for the aorta and skips ambiguous branches in other groups. `Longest` uses the longest route. `Selected path` uses an existing centerline."
      ],
      [
        "PWV groups / Path index",
        "Aorta (AAO, ARCH, DAO) / −1",
        "自动模式按唯一组名及血管标签生成路径。`Selected path` 需指定 Browser 中的有效路径编号，`−1` 表示未选。多段路径须首尾连通、无分支且不成环。",
        "Automatic modes use uniquely named groups of vessel labels. `Selected path` needs a valid Browser index. `−1` means unselected. Multiple segments must form one connected chain without branches or loops."
      ],
      [
        "PWV RR (ms, 0 uses input)",
        "0 ms",
        "`0` 使用输入 RR，正值仅覆盖 PWV 的周期。只有假定 RR 且未提供覆盖值时，不报告速度。",
        "`0` uses input RR. A positive value overrides the period for PWV alone. An assumed RR without an override yields no speed estimate."
      ],
      [
        "Largest group component only",
        "On",
        "自动建路径时只保留组内最大连通域。关闭后保留其余连通域参与选路。",
        "Restricts automatic path selection to the largest connected component in each group. Disable to include other components."
      ],
      [
        "Plane interval / Start distance / End distance",
        "5 mm / 10 mm / 10 mm",
        "沿中心线按弧长等距布面。后两项分别指定路径起点和终点留空的长度。",
        "Spaces planes by centerline arc length. Start and end distances set the margins left clear at each end."
      ],
      [
        "Path smoothing window / Path smoothing order / Path interpolation factor",
        "15 / 2 / 10×",
        "自动生成的路径先插值加密，再按窗口与多项式阶数做 Savitzky–Golay 平滑。`Selected path` 沿用已有几何。",
        "Automatically generated paths are densified and smoothed using the Savitzky–Golay window and polynomial order. `Selected path` retains its existing geometry."
      ],
      [
        "Exclude planes touching the FOV boundary / Minimum valid planes",
        "On / 8",
        "剔除切面管腔接触视野边界的截面。有效到达时间少于设定数量时跳过拟合。",
        "Discards sections whose lumen touches the field-of-view edge. Fitting is skipped if fewer than the required number of planes have valid arrival times."
      ],
      [
        "Waveform",
        "Flow rate",
        "`Flow rate` 取原始法向流量 `flowrate_mL_s`，`Mean velocity` 取面积加权法向均速，`Peak speed` 取法向速度绝对值峰值。",
        "`Flow rate` uses `flowrate_mL_s` along the original normal. `Mean velocity` uses area-weighted normal velocity. `Peak speed` uses the largest absolute normal velocity."
      ],
      [
        "Method",
        "Cross-correlation",
        "`Cross-correlation` 相对首个有效波形取时延。`Foot-to-foot` 定位波足。`Joint 20–80%` 对上升支 20% 至 80% 的七个阈值到达时间取均值。",
        "`Cross-correlation` measures delay against the first valid waveform. `Foot-to-foot` locates the wave foot. `Joint 20–80%` averages seven upstroke crossing times from 20% to 80%."
      ],
      [
        "Correlation window / Correlation interpolation",
        "Full cycle / 10×",
        "仅互相关。`Full cycle` 匹配整周期，`Upstroke` 匹配基线至峰值。插值倍数细化时延搜索步长，保留原始采样间隔用于质控。",
        "For correlation, `Full cycle` matches the entire cycle and `Upstroke` matches baseline to peak. Interpolation refines the delay search. Quality checks use the acquired sample interval."
      ],
      [
        "Foot method / Foot threshold (%)",
        "Tangent / 10%",
        "仅波足法。`Tangent` 取上升支最陡处切线与基线的交点。`Threshold` 取达到基线至峰值指定百分比的时刻。",
        "For foot timing, `Tangent` intersects the steepest upstroke tangent with the baseline. `Threshold` locates the specified fraction of the baseline-to-peak rise."
      ],
      [
        "Foot smoothing window / Foot smoothing order",
        "5 samples / 2",
        "波足检测前做 Savitzky–Golay 平滑，窗口按时相数指定。窗口小于 3 或不足以拟合指定阶数时保留原波形。",
        "Apply Savitzky–Golay smoothing before detecting the wave foot. A window shorter than 3 phases or too short for the chosen order leaves the waveform unchanged."
      ],
      [
        "Allow cycle wrap",
        "On",
        "允许跨周期边界搜索上升支或计算时延。关闭后将搜索限制在当前周期内。",
        "Allows upstroke detection and delay matching across the cycle boundary. Disable to restrict the search to one cycle."
      ],
      [
        "Regression",
        "OLS",
        "`OLS` 用普通最小二乘拟合到达时间与距离的关系，`Theil–Sen` 取成对斜率的中位数。仅对正斜率取倒数得到 PWV。",
        "`OLS` fits arrival time against distance by least squares. `Theil–Sen` uses the median pairwise slope. Only a positive slope is inverted to obtain PWV."
      ],
      [
        "Relative disagreement limit",
        "0.2 (20%)",
        "互相关或波足法与 `Joint 20–80%` 比较，主方法为 `Joint 20–80%` 时与波足法比较。相对主结果的差异超过阈值时标记 `estimator_disagreement`。",
        "Correlation and foot timing are compared with `Joint 20–80%`. Joint timing is compared with foot timing. A difference above the limit relative to the primary PWV flags `estimator_disagreement`."
      ]
    ],
    "result": [
      "Measurements → Display → PWV → PWV Group 显示沿程波形、拟合和速度（m/s）。`pwv.json` 记录每组有效切面数、时延、拟合及质控标记，图形保存为 `pwv_*.png`。",
      "Measurements → Display → PWV → PWV Group shows waveforms, fit and velocity (m/s). `pwv.json` records valid plane counts, timing, fit and quality flags by group. Plots are saved as `pwv_*.png`."
    ],
    "groups": {
      "0": [
        "路径与采样",
        "Path and sampling"
      ],
      "7": [
        "波形与时延",
        "Waveform and transit time"
      ],
      "13": [
        "拟合与一致性",
        "Regression and agreement"
      ]
    },
    "configs": [
      "pwv"
    ],
    "image": "aorta-pwv",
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
        3
      ],
      "title": [
        "选择传播路径",
        "Choose the propagation path"
      ],
      "usage": [
        "将 Path 设为 Selected path 并填入 Browser 中的路径编号，或在 Browser 中选中首尾相连且无分支、无环的路径，右击选择 Compute PWV on Selected Paths。",
        "Set Path to Selected path and enter its Browser index, or select a connected, unbranched chain without loops in Browser and right-click Compute PWV on Selected Paths."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        4,
        5,
        6
      ],
      "title": [
        "设置 RR 和切面筛选条件",
        "Set RR and plane eligibility"
      ],
      "usage": [
        "先核对实测 RR 间期，再确认到达时间有效的切面数达到 Minimum valid planes 的要求，默认为 8 个切面。",
        "Verify the measured RR interval. Check that the number of planes with valid arrival times meets the Minimum valid planes setting (default 8)."
      ],
      "path": ""
    },
    {
      "options": [
        7,
        8,
        9,
        12
      ],
      "title": [
        "估计波形时延",
        "Estimate waveform delays"
      ],
      "usage": [
        "将 Waveform 设为 Flow rate，选择 Cross-correlation，再将 Correlation window 设为 Upstroke，按基线至峰值之间的波形估计时延。",
        "Choose Flow rate and Cross-correlation, then set Correlation window to Upstroke to estimate delays from the baseline-to-peak segment."
      ],
      "path": ""
    },
    {
      "options": [
        10,
        11
      ],
      "title": [
        "确定波足时刻",
        "Locate the wave foot"
      ],
      "usage": [
        "使用 Foot-to-foot 时，将 Foot method 设为 Threshold，再用 Foot threshold (%) 指定从基线到峰值的幅度百分比。",
        "For Foot-to-foot, select Threshold under Foot method and set Foot threshold (%) to the desired fraction of the rise from baseline to peak."
      ],
      "path": ""
    },
    {
      "options": [
        13,
        14
      ],
      "title": [
        "检查沿程拟合",
        "Review the transit-time fit"
      ],
      "usage": [
        "在 Measurements → Display → PWV 查看沿程拟合，两种估计相对主结果的差异超过 Relative disagreement limit 时，pwv.json 会记录 estimator_disagreement。",
        "Inspect the fit in Measurements → Display → PWV and check pwv.json for estimator_disagreement when the relative difference from the primary estimate exceeds Relative disagreement limit."
      ],
      "path": ""
    }
  ],
  "figures": {
    "pwv/0": [
      [
        "gui/pwv0",
        660,
        492,
        [
          [
            8,
            53,
            644,
            33,
            "选择传播路径",
            "Select the propagation path"
          ],
          [
            8,
            88,
            644,
            201,
            "编辑血管组合",
            "Edit vessel groups"
          ]
        ]
      ]
    ],
    "pwv/2": [
      [
        "gui/pwv0",
        660,
        492,
        [
          [
            8,
            291,
            644,
            39,
            "核对 RR 设置",
            "Check the RR interval"
          ],
          [
            8,
            332,
            644,
            39,
            "设置切面间距",
            "Choose plane interval"
          ]
        ]
      ],
      [
        "gui/pwv1",
        750,
        492,
        [
          [
            8,
            110,
            734,
            22,
            "排除接触边缘的切面",
            "Exclude boundary contacts"
          ],
          [
            8,
            341,
            734,
            39,
            "设置有效切面数下限",
            "Set minimum valid planes"
          ]
        ]
      ]
    ],
    "pwv/7": [
      [
        "gui/pwv0",
        660,
        492,
        [
          [
            8,
            373,
            644,
            33,
            "选择时延估计方法",
            "Choose transit time method"
          ]
        ]
      ],
      [
        "gui/pwv2",
        750,
        492,
        [
          [
            8,
            88,
            734,
            33,
            "选取波形",
            "Choose waveform"
          ],
          [
            8,
            199,
            734,
            74,
            "选择互相关窗口和插值倍数",
            "Set correlation window and interpolation"
          ]
        ]
      ]
    ],
    "pwv/10": [
      [
        "gui/foot2",
        750,
        492,
        [
          [
            8,
            199,
            734,
            33,
            "选择波足检测法",
            "Choose foot detection method"
          ],
          [
            8,
            234,
            734,
            80,
            "设置波形平滑",
            "Set waveform smoothing"
          ],
          [
            8,
            316,
            734,
            39,
            "设定波足阈值",
            "Set foot threshold"
          ]
        ]
      ]
    ],
    "pwv/13": [
      [
        "gui/pwv2",
        750,
        492,
        [
          [
            8,
            123,
            734,
            33,
            "选择回归方法",
            "Select regression"
          ],
          [
            8,
            158,
            734,
            39,
            "设置一致性限值",
            "Set agreement limit"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Set up PWV",
    "summary": [
      "沿选定的血管路径测量脉搏波速度。",
      "Measure pulse wave velocity along a selected vessel path."
    ],
    "path": "Planes & Measurements → Set up PWV",
    "output": [
      "Measurements → Display → PWV 显示波形和波速（m/s）。`pwv.json` 保存时延、拟合结果和质控标记。",
      "Measurements → Display → PWV shows waveforms and speed (m/s). `pwv.json` records delays, fit results and quality flags."
    ],
    "params": [
      [
        "路径选择",
        "enum",
        ""
      ],
      [
        "血管分组与路径编号",
        "str / int",
        ""
      ],
      [
        "RR 间期覆盖值",
        "float",
        ""
      ],
      [
        "仅使用最大连通域",
        "bool",
        ""
      ],
      [
        "切面间距与两端预留距离",
        "float / float / float",
        ""
      ],
      [
        "平滑窗口、阶数与插值倍数",
        "int / int / int",
        ""
      ],
      [
        "排除触边切面与最少有效切面数",
        "bool / int",
        ""
      ],
      [
        "波形指标",
        "enum",
        ""
      ],
      [
        "时延估计方法",
        "enum",
        ""
      ],
      [
        "互相关窗口与插值倍数",
        "enum / int",
        ""
      ],
      [
        "波足方法与幅度阈值",
        "enum / float",
        ""
      ],
      [
        "波足平滑窗口与阶数",
        "int / int",
        ""
      ],
      [
        "允许跨周期搜索",
        "bool",
        ""
      ],
      [
        "回归方法",
        "enum",
        ""
      ],
      [
        "相对差异上限",
        "float",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"pwv\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "传播距离与时延拟合",
        "Distance and transit-time regression"
      ],
      "body": [
        "各切面先提取同一种波形，再用波足、互相关或 Joint 20–80%估计到达时间。沿程距离用 m、时间用 s 时，时间对距离拟合直线的斜率单位为 s/m，倒数即 m/s。示例：传播 0.20 m 延迟 0.040 s，速度为 5 m/s。若时延接近原始采样间隔，需结合拟合残差和有效切面数阅读。Wentland 等综述了 MRI 渡越时间测量。",
        "Extract the same waveform type at each plane, then use wave-foot timing, cross-correlation or Joint 20–80% to estimate arrival time. In a fit of time in seconds against distance in meters, the slope has units of s/m. Its reciprocal gives m/s. For example, 0.20 m in 0.040 s corresponds to 5 m/s. Compare fitted delay with the acquired phase spacing, fit residuals and valid-plane count. Wentland et al. review MRI transit-time methods."
      ],
      "formula": "t(s) = t₀ + s/PWV"
    }
  ]
});
