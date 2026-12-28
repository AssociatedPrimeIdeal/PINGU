handbook.gui({
  "topic": [
    "flow",
    3,
    "流量、速度与面积",
    "Flow rate, velocity and area",
    [
      "edit",
      "noise"
    ],
    [
      "Basic Metrics、曲线与压力差",
      "批处理与基本测量 · batch.json"
    ],
    "将速度投影到切面的正向法线上，再乘以对应的相交面积。每个时相分别累加正向和反向贡献的绝对值，得到两个方向的流量。对等间隔时相取均值，再乘以 RR 间期（秒），得到各方向的每搏血量。同一时相的双向血流在净流量曲线上会相互抵消，因此仅对曲线负值部分积分会漏计部分反向血量。",
    "Project velocity onto the positive plane normal and multiply by the corresponding intersection area. At each phase, sum the magnitudes of forward and reverse contributions separately. For each direction, average the flow rates over equally spaced phases and multiply by the RR interval in seconds to obtain volume per beat. Simultaneous forward and reverse flow cancel in the net flow rate curve, so integrating its negative portion alone can underestimate reverse volume.",
    "正向由切面法向和 forward_sign 共同确定。缺期时不报告整搏量。曲线插值不改变原始采样或周期汇总。",
    "The plane normal and forward_sign define positive flow. Missing phases invalidate cycle volumes. Display interpolation does not affect samples or cycle summaries."
  ],
  "settings": {
    "entry": [
      "Planes & Measurements → Basic metrics · 选中切面后在 Measurements → Plane Curve 切换指标。",
      "Planes & Measurements → Basic metrics · Select a plane, then choose the metric in Measurements → Plane Curve."
    ],
    "options": [
      [
        "Parallel plane metrics / Maximum processes",
        "On / 0 (Automatic)",
        "并行计算各切面。`0` 自动分配进程，正整数限制进程数。关闭并行时使用单进程。",
        "Process planes in parallel. `0` allocates workers automatically. A positive integer caps the count. Turning off parallel processing uses one process."
      ],
      [
        "Curve interpolation order",
        "3",
        "`1` 直线、`2` 二次、`3` 三次插值。仅改变曲线显示，保留原始时相值、积分和导出结果。",
        "`1` draws straight lines, `2` quadratic curves and `3` cubic curves. Interpolation affects only the plot. Samples, integrals and exports stay unchanged."
      ],
      [
        "Metric",
        "Flowrate (mL/s)",
        "`Flowrate` 按切面正方向显示瞬时净流量 `flowrate_signed_mL_s`。`flowrate_mL_s` 按原始法向计符号。",
        "`Flowrate` shows the instantaneous net flow rate relative to the selected positive direction (`flowrate_signed_mL_s`). The sign of `flowrate_mL_s` follows the original plane normal."
      ],
      [
        "Mean Velocity / Peak Velocity",
        "—",
        "`Mean Velocity` 为有效区内带符号法向速度的面积加权均值。`Peak Velocity` 取法向速度绝对值的最大值，均为 cm/s。",
        "`Mean Velocity` is the area-weighted signed normal velocity over retained samples. `Peak Velocity` is the largest absolute normal velocity. Both use cm/s."
      ],
      [
        "Effective Area / Mean area",
        "—",
        "`Effective Area` 显示各期筛除噪声后的 `effective_area_mm2`。`Mean area` 对完整 ROI 的 `area_mm2`（同 `roi_area_mm2`）取周期均值，单位 mm²。",
        "`Effective Area` shows `effective_area_mm2` after noise screening at each phase. `Mean area` averages the full ROI (`area_mm2`, also `roi_area_mm2`) over the cycle in mm²."
      ],
      [
        "Pinned metrics → Show",
        "7 selected",
        "切换曲线时保留勾选的周期统计项。默认显示四项每搏血量指标、平均速度、峰值速度和峰值流量。`Peak flow` 取各时相净流量绝对值的最大值。",
        "Selected cycle summaries stay visible when you switch curves. The defaults include four volume measures per beat, mean and peak velocity, and peak flow rate. `Peak flow` is the largest absolute net flow rate across phases."
      ],
      [
        "Forward flow / Reverse flow",
        "On / On",
        "每个时相分别对正、负法向速度做面积积分，再对整个 RR 间期做时间积分。正向血量和反向血量均取非负值，单位为 mL/搏。",
        "Integrate positive and negative velocities normal to the plane separately over its area at each phase, then integrate over the RR interval. Forward and reverse volumes are both reported as nonnegative values in mL/beat."
      ],
      [
        "Signed net flow / Net flow",
        "On / On",
        "`Signed net flow` 为每搏正向血量减去反向血量（`net_netflow_signed_mL_beat`）。`Net flow` 取该差值的绝对值（`netflow_mL_beat`）。",
        "`Signed net flow` is forward volume minus reverse volume per beat (`net_netflow_signed_mL_beat`). `Net flow` is the absolute value of that difference (`netflow_mL_beat`)."
      ],
      [
        "Reflux fraction",
        "Off",
        "反向血量除以正向血量即为反流分数。界面显示百分比，`reflux_fraction` 保存比值。正向血量 ≤ 10⁻¹² mL/搏时，程序返回 `0`。",
        "The reverse flow fraction is reverse volume divided by forward volume. The GUI shows a percentage and `reflux_fraction` stores the ratio. PINGU returns `0` when forward volume is ≤ 10⁻¹² mL/beat."
      ],
      [
        "Reverse Positive Flow Direction",
        "—",
        "在 Browser 中右击切面执行。重算后，正向与反向血量互换，带符号的流量和平均法向速度反号，面积不变。",
        "Right-click the plane in the Browser. After recalculation, forward and reverse volumes swap. Signed flow rate and mean normal velocity change sign. Area remains unchanged."
      ]
    ],
    "result": [
      "`plane_metrics.json` 中的 `sample_valid_t` 标记各期采样是否有效。缺少有效时相时，Measurements 的周期统计显示 `—`。",
      "In `plane_metrics.json`, `sample_valid_t` marks usable phases. Measurements shows `—` for cycle summaries if any phase lacks valid samples."
    ],
    "groups": {
      "0": [
        "测量与显示",
        "Measurement and display"
      ],
      "6": [
        "周期汇总与正向",
        "Cycle summary and orientation"
      ]
    },
    "configs": [
      "batch",
      "measurement_noise"
    ],
    "image": "walk/curve",
    "links": [
      "quality"
    ]
  },
  "sections": [
    {
      "options": [
        2,
        1,
        5
      ],
      "title": [
        "查看逐期流量",
        "Read the flow rate curve"
      ],
      "usage": [
        "选中切面，在 `Plane Curve` 的 `Metric` 中选 `Flowrate (mL/s)`。改变曲线插值阶数只影响显示，导出的逐期数值保持不变。",
        "Select the plane and set `Metric` in `Plane Curve` to `Flowrate (mL/s)`. Interpolation changes how the curve is drawn and leaves exported phase values unchanged."
      ],
      "path": "Measurements → Display → Plane Curve"
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "核对速度与面积",
        "Check velocity and area"
      ],
      "usage": [
        "用同一时相的 `Mean Velocity`（cm/s）乘 `Effective Area`（mm²），再除以 100 得到 mL/s。`Mean area` 是完整轮廓面积的周期均值。",
        "Multiply `Mean Velocity` (cm/s) by `Effective Area` (mm²) from the same phase and divide by 100 for mL/s. `Mean area` averages the full contour area over the cycle."
      ],
      "path": "Measurements → Plane Curve → Metric"
    },
    {
      "options": [
        6,
        7,
        8
      ],
      "title": [
        "查看正向、反向和净血量",
        "Read forward, reverse and net volumes"
      ],
      "usage": [
        "同一时相内，切面上的血流可以同时有正向和反向分量。PINGU 分别积分这两个分量。以 Demo 的 AAO 1 为例，反向血量为 6.43 mL/搏。若只对净流量曲线的负值部分积分并取绝对值，结果仅为 0.33 mL/搏。",
        "Forward and reverse flow can coexist in a plane at the same phase. PINGU integrates them separately. For AAO 1 in the demo, reverse volume is 6.43 mL/beat. Integrating only the negative portion of the net flow rate curve and taking its absolute value gives just 0.33 mL/beat."
      ],
      "path": "Measurements → Cycle summary"
    },
    {
      "options": [
        9
      ],
      "title": [
        "核对流量正方向",
        "Check the flow sign"
      ],
      "usage": [
        "在 `Browser` 右击切面，选 `Reverse Positive Flow Direction`。重算后正向与反向血量互换，带符号的流量反号，面积保持不变。",
        "Right-click the plane in `Browser` and choose `Reverse Positive Flow Direction`. Forward and reverse volumes swap, signed flow changes sign and area stays the same."
      ],
      "path": "Browser → Reverse Positive Flow Direction"
    },
    {
      "options": [
        0
      ],
      "title": [
        "限制计算进程数",
        "Limit worker processes"
      ],
      "usage": [
        "将 `Maximum processes` 设为正整数可限制进程数，设为 `0` 自动分配。关闭 `Parallel plane metrics` 后使用单进程。",
        "Set `Maximum processes` to a positive limit or use `0` for automatic allocation. Turn off `Parallel plane metrics` to use one process."
      ],
      "path": "Planes & Measurements → Basic metrics"
    }
  ],
  "figures": {
    "flow/2": [
      [
        "walk/quality",
        1712,
        972,
        [
          [
            76,
            585,
            172,
            38,
            "选中 AAO 1",
            "Select AAO 1"
          ],
          [
            1295,
            327,
            384,
            45,
            "选择流量指标",
            "Choose flow rate"
          ],
          [
            1300,
            374,
            306,
            68,
            "读取当前时相的流量",
            "Read the current flow rate"
          ]
        ]
      ],
      [
        "walk/wave",
        1712,
        972,
        [
          [
            1292,
            351,
            385,
            267,
            "查看逐期曲线",
            "Inspect the waveform"
          ],
          [
            899,
            879,
            294,
            42,
            "切换心动时相",
            "Change phase"
          ]
        ]
      ]
    ],
    "flow/3": [
      [
        "walk/quality",
        1712,
        972,
        [
          [
            1301,
            670,
            330,
            62,
            "核对平均和峰值速度",
            "Read mean and peak velocity"
          ],
          [
            1295,
            327,
            384,
            45,
            "切换测量指标",
            "Change the metric"
          ]
        ]
      ],
      [
        "gui/metric4",
        630,
        397,
        [
          [
            8,
            53,
            614,
            258,
            "选择固定显示的指标",
            "Choose pinned measurements"
          ]
        ]
      ]
    ],
    "flow/6": [
      [
        "walk/wave",
        1712,
        972,
        [
          [
            1290,
            101,
            390,
            59,
            "读取净血量",
            "Read net volume"
          ],
          [
            1290,
            162,
            390,
            55,
            "核对正向和反向血量",
            "Read forward and reverse volumes"
          ]
        ]
      ]
    ],
    "flow/9": [
      [
        "gui/pmenu",
        304,
        316,
        [
          [
            4,
            96,
            296,
            34,
            "反转正流方向",
            "Reverse positive flow"
          ]
        ]
      ]
    ],
    "flow/0": [
      [
        "gui/metric0",
        630,
        221,
        [
          [
            8,
            51,
            614,
            22,
            "启用并行计算",
            "Enable parallel processing"
          ],
          [
            8,
            77,
            614,
            39,
            "限制进程数",
            "Limit worker count"
          ]
        ]
      ],
      [
        "gui/metric3",
        630,
        220,
        [
          [
            8,
            53,
            614,
            39,
            "设置曲线插值阶数",
            "Set curve interpolation order"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Basic metrics",
    "summary": [
      "逐期测量切面流量、速度和面积，并汇总每搏血量。",
      "Measure flow rate, velocity and area at each phase and summarize flow volumes per beat."
    ],
    "path": "Planes & Measurements → Basic metrics",
    "output": [
      "在 Measurements → Plane Curve 查看曲线。`plane_metrics.json` 保存逐期测量值和周期汇总。",
      "View curves in Measurements → Plane Curve. `plane_metrics.json` stores phase values and cycle summaries."
    ],
    "params": [
      [
        "并行计算与进程上限",
        "bool / int",
        "use_multithread, plane_metric_worker_limit"
      ],
      [
        "曲线插值阶数",
        "int",
        ""
      ],
      [
        "曲线指标",
        "enum",
        ""
      ],
      [
        "平均速度与峰值速度",
        "display",
        ""
      ],
      [
        "有效面积与平均面积",
        "display",
        ""
      ],
      [
        "固定显示的指标",
        "display",
        ""
      ],
      [
        "正向与反向血量",
        "display",
        ""
      ],
      [
        "带符号净血量与净血量",
        "display",
        ""
      ],
      [
        "反流分数",
        "display",
        ""
      ],
      [
        "反转流量正向",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    use_multithread=True,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "切面通量与周期积分",
        "Plane flux and cycle integration"
      ],
      "body": [
        "将速度投影到切面的正向法线上，再乘以对应的相交面积。每个时相分别累加正向和反向贡献的绝对值，得到两个方向的流量。对等间隔时相取均值，再乘以 RR 间期（秒），得到各方向的每搏血量。同一时相的双向血流在净流量曲线上会相互抵消，因此仅对曲线负值部分积分会漏计部分反向血量。",
        "Project velocity onto the positive plane normal and multiply by the corresponding intersection area. At each phase, sum the magnitudes of forward and reverse contributions separately. For each direction, average the flow rates over equally spaced phases and multiply by the RR interval in seconds to obtain volume per beat. Simultaneous forward and reverse flow cancel in the net flow rate curve, so integrating its negative portion alone can underestimate reverse volume."
      ],
      "formula": "Q⁺ = Σ max(vᵢ · n, 0) Aᵢ     Q⁻ = Σ max(−vᵢ · n, 0) Aᵢ\nV± = meanₜ(Q±) × RR     Vnet = V⁺ − V⁻"
    },
    {
      "title": [
        "AAO 1 · 正向、反向与净血量",
        "AAO 1 · Forward, reverse and net volume"
      ],
      "body": [
        "AAO 1 共 30 个时相，RR 间期为 1.00 s。正向血量为 77.71 mL/搏，反向血量为 6.43 mL/搏，净血量为 71.28 mL/搏。若仅对净流量曲线的负值部分积分并取绝对值，得到的反向血量仅为 0.33 mL/搏。",
        "For AAO 1, the 30 phases span an RR interval of 1.00 s. Forward, reverse and net volumes are 77.71, 6.43 and 71.28 mL/beat, respectively. Integrating only the negative portion of the net flow rate curve and taking its absolute value gives just 0.33 mL/beat."
      ]
    }
  ]
});
