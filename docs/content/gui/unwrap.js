handbook.gui({
  "topic": [
    "unwrap",
    1,
    "相位解缠与双 VENC 重建",
    "Phase unwrapping and dual-VENC reconstruction",
    [
      "input",
      "bgc"
    ],
    [
      "Unwrap Phase 与 Dual-VENC Reconstruction",
      "相位解缠 · phase_unwrapping.json",
      "学习型解缠后端"
    ],
    "解缠从包裹相位估计整数圈数 k，使恢复相位为 φ + 2πk。gc3D 利用三维图模型，lap4D 联合空间和时间的拉普拉斯信息，NPRS 使用其重采样与恢复流程。PUDIP-Flow、GUST-Flow 是需要相应后端的可选方法。用圈数与差图定位真正发生改动的体素。",
    "Unwrapping estimates an integer wrap count k so the recovered phase is φ + 2πk. gc3D uses a spatial graph model, lap4D uses spatial and temporal Laplacian information, and NPRS uses a resampling and recovery procedure. PUDIP-Flow and GUST-Flow require their optional backends. Inspect wrap counts and difference images to locate changed voxels.",
    "右击 Dual-VENC Reconstruction 选择 SDV（默认）或 ODV。Temporal Difference 默认关闭。开启后，若速度分量与上一帧之差的绝对值超过低 VENC，就用同帧 26 邻域中位数重新选圈，共做两轮。首帧与末帧相接，建议仅对完整周期启用。",
    "Right-click Dual-VENC Reconstruction to choose SDV (default) or ODV. Temporal Difference is off by default. It rechecks components that change by more than low VENC since the preceding phase, using the median of 26 spatial neighbors to select the wrap count. The two passes compare the first and last phases, so use a full cycle."
  ],
  "settings": {
    "entry": [
      "Preprocessing → 右击 Unwrap phase · 双 VENC 合并位于 Actions → Step parameters → Dual-VENC Reconstruction",
      "Preprocessing → Right-click Unwrap phase · For dual VENC, use Actions → Step parameters → Dual-VENC Reconstruction"
    ],
    "options": [
      [
        "Method",
        "Off",
        "`Off` 关闭解缠。`Laplacian 4D` 联合空间和时间求解。`Graph-cut 3D` 逐期图割，需 PyMaxflow。`NPRS` 逐期重采样解缠。`PUDIP-Flow`、`GUST-Flow` 仅在对应后端可用时显示。",
        "`Off` disables unwrapping. `Laplacian 4D` uses space and time jointly. `Graph-cut 3D` solves each phase with PyMaxflow. `NPRS` resamples each phase. `PUDIP-Flow` and `GUST-Flow` appear only with their respective backends."
      ],
      [
        "DV target",
        "HV",
        "仅在 `DV` 模式显示。`LV`、`HV` 或 `Both` 指定合并前解缠的编码。`Off` 仅关闭解缠，保留双编码重建。",
        "In `DV` mode, choose `LV`, `HV` or `Both` for unwrapping before fusion. `Off` skips unwrapping while retaining dual-VENC reconstruction."
      ],
      [
        "Mask / initialization",
        "auto",
        "传统方法默认 `None (whole volume)`。有活动分割时可选 `Segmentation` 限定范围。学习型方法还可按 PC-MRA 的时间标准差 `PC-MRA SD`（默认）或均值 `PC-MRA mean` 加权。",
        "Classical methods default to `None (whole volume)`. `Segmentation` limits processing to active labels. Learned methods also offer weighting by temporal standard deviation (`PC-MRA SD`, default) or mean (`PC-MRA mean`)."
      ],
      [
        "Device",
        "Auto",
        "`Auto` 在支持的步骤优先使用可用 GPU。`CPU` 选择处理器，`CUDA` 请求 GPU 加速。学习型方法受各自后端限制。",
        "`Auto` prefers an available GPU for supported operations. `CPU` selects the processor and `CUDA` requests GPU acceleration. Learned methods follow backend requirements."
      ],
      [
        "Temporal weight",
        "2",
        "仅用于 `Laplacian 4D`。增大数值会提高时间项相对空间项的权重。",
        "For `Laplacian 4D`, increase the value to give the temporal term more weight relative to the spatial terms."
      ],
      [
        "Upsampling factor",
        "2",
        "`NPRS` 空间上采样倍数，范围 `1–32`。`1` 在原网格解缠，倍数越大，临时数组越大。",
        "`NPRS` spatial upsampling factor, `1–32`. `1` uses the original grid. Larger factors increase temporary array size."
      ],
      [
        "π unwrap",
        "On",
        "`NPRS` 将恢复相位与原相位的差值取整到 `2π` 的整数倍。关闭后保留重采样恢复值。",
        "`NPRS` rounds the recovered phase change to an integer multiple of `2π`. Turning it off retains the resampled estimate."
      ],
      [
        "Auto crop",
        "On",
        "`NPRS` 按每期掩膜的包围框加边界裁剪计算区域，再恢复到输入网格。",
        "`NPRS` restricts computation to a padded mask bounding box per phase and restores the result to the input grid."
      ],
      [
        "Revert unwrapping",
        "—",
        "恢复解缠前速度，保留诊断信息。使用 `DV` 时需重新合并两组编码。",
        "Restore pre-unwrapping velocity and retain diagnostics. In `DV` mode, rerun dual-VENC reconstruction."
      ],
      [
        "Dual-VENC Reconstruction → Method",
        "SDV",
        "`SDV` 选择最接近 HV 测量的 LV 解缠值。`ODV` 在两组编码的联合范围内最小化相位失配，VENC 须能精确到 `0.001 cm/s`。",
        "`SDV` chooses the LV candidate closest to the HV measurement. `ODV` minimizes phase mismatch over the joint encoding range and requires VENC values representable to `0.001 cm/s`."
      ],
      [
        "Temporal Difference",
        "Off",
        "双编码合并后，若速度分量相邻两期之差的绝对值超过低 VENC，按同帧 26 邻域中位数重选圈数。执行两轮，首尾时相相接。",
        "After fusion, a component change greater than low VENC in absolute value triggers a new wrap count based on the median of 26 same-phase neighbours. Two passes connect the first and last phases."
      ]
    ],
    "result": [
      "批处理启用解缠并写出结果时，`phase_unwrap.h5` 保存相位、恢复速度、圈数和掩膜。命令行 `--correction` 在未指定有效解缠方法时使用 `lap4D`。",
      "When batch unwrapping and output are enabled, `phase_unwrap.h5` contains phases, recovered velocities, wrap counts and masks. The CLI `--correction` group uses `lap4D` when no active method is specified."
    ],
    "groups": {
      "0": [
        "相位解缠",
        "Phase unwrapping"
      ],
      "9": [
        "双 VENC 重建",
        "Dual-VENC reconstruction"
      ]
    },
    "configs": [
      "phase_unwrapping",
      "loader"
    ],
    "image": "aorta-unwrap",
    "links": [
      "noise"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "选择解缠方法与目标编码",
        "Choose an unwrapping method and encoding"
      ],
      "usage": [
        "选择解缠方法后，用 `DV target` 指定要处理的编码。例如选 `LV`，只对合并前的低 VENC 数据解缠。",
        "Select the unwrapping method and use `DV target` to choose the encoding. For example, `LV` unwraps only the low-VENC data before merging."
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
        "限定解缠范围与计算设备",
        "Set the unwrapping region and device"
      ],
      "usage": [
        "在 Mask / initialization 中选 Segmentation 以限定范围，Device 可单独指定计算设备。",
        "Choose Segmentation under Mask / initialization to restrict the region and use Device to select the processor."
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
        "调整 NPRS 重采样",
        "Adjust NPRS resampling"
      ],
      "usage": [
        "开启 Auto crop 并降低 Upsampling factor，设为 1 时直接在原网格解缠。",
        "Enable Auto crop and reduce Upsampling factor. A factor of 1 uses the original grid."
      ],
      "path": ""
    },
    {
      "options": [
        9,
        10
      ],
      "title": [
        "合并高低 VENC",
        "Combine low and high VENC"
      ],
      "usage": [
        "SDV 用 HV 选取最接近的 LV 解缠值，ODV 在两组编码的联合范围内寻找相位失配最小的解。",
        "SDV selects the unwrapped LV value closest to HV. ODV minimizes phase mismatch over the joint encoding range."
      ],
      "path": "Preprocessing → Dual-VENC Reconstruction"
    },
    {
      "options": [
        8
      ],
      "title": [
        "撤销相位解缠",
        "Revert phase unwrapping"
      ],
      "usage": [
        "Revert unwrapping 恢复解缠前的速度，DV 模式下还需重跑 Dual-VENC Reconstruction。",
        "Revert unwrapping restores the original pre-unwrapping velocities. In DV mode, run Dual-VENC Reconstruction again."
      ],
      "path": "Preprocessing → Revert unwrapping"
    }
  ],
  "figures": {
    "unwrap/0": [
      [
        "gui/unwrap0",
        630,
        336,
        [
          [
            8,
            19,
            614,
            33,
            "选择解缠方法",
            "Choose the method"
          ],
          [
            8,
            54,
            614,
            33,
            "指定双 VENC 目标",
            "Select the dual-VENC target"
          ],
          [
            365,
            286,
            111,
            41,
            "保存并执行",
            "Save and run"
          ]
        ]
      ]
    ],
    "unwrap/2": [
      [
        "gui/unwrap0",
        630,
        336,
        [
          [
            8,
            89,
            614,
            33,
            "选择掩膜或初始化方式",
            "Select mask or initialization"
          ],
          [
            8,
            124,
            614,
            33,
            "选择计算设备",
            "Choose the device"
          ],
          [
            8,
            159,
            614,
            39,
            "设置时间权重",
            "Set temporal weight"
          ]
        ]
      ]
    ],
    "unwrap/5": [
      [
        "gui/nprs0",
        630,
        384,
        [
          [
            8,
            19,
            614,
            33,
            "选择 NPRS",
            "Select NPRS"
          ],
          [
            8,
            159,
            614,
            39,
            "设置重采样倍数",
            "Set upsampling factor"
          ],
          [
            8,
            198,
            614,
            22,
            "启用 π 解缠",
            "Enable π unwrapping"
          ],
          [
            8,
            222,
            614,
            22,
            "自动裁剪",
            "Enable auto crop"
          ]
        ]
      ]
    ],
    "unwrap/9": [
      [
        "gui/dual0",
        630,
        220,
        [
          [
            8,
            19,
            614,
            33,
            "选择高低 VENC 合并方法",
            "Choose reconstruction method"
          ],
          [
            8,
            52,
            614,
            22,
            "启用时相差分",
            "Use temporal differences"
          ]
        ]
      ]
    ],
    "unwrap/8": [
      [
        "gui/unwrap0",
        630,
        336,
        [
          [
            9,
            243,
            612,
            41,
            "撤销解缠",
            "Revert unwrapping"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Unwrap phase",
    "summary": [
      "对选定的速度编码执行相位解缠。",
      "Unwrap the phase for the selected velocity encoding."
    ],
    "path": "Preprocessing → Unwrap phase",
    "output": [
      "批处理将解缠相位、速度、圈数和掩膜保存到 `phase_unwrap.h5`。",
      "Batch processing saves unwrapped phase, velocity, wrap counts and mask in `phase_unwrap.h5`."
    ],
    "params": [
      [
        "解缠方法",
        "enum",
        "phase_unwrap_method"
      ],
      [
        "双 VENC 解缠对象",
        "enum",
        ""
      ],
      [
        "掩膜与初始化",
        "enum",
        "phase_unwrap_mask"
      ],
      [
        "计算设备",
        "enum",
        "phase_unwrap_device"
      ],
      [
        "时间权重",
        "float",
        "phase_unwrap_lap4d_ts"
      ],
      [
        "上采样倍数",
        "int",
        "phase_unwrap_nprs_upsampling_factor"
      ],
      [
        "按整圈修正",
        "bool",
        "phase_unwrap_nprs_pi_unwrap"
      ],
      [
        "自动裁剪",
        "bool",
        "phase_unwrap_nprs_auto_crop"
      ],
      [
        "撤销解缠",
        "action",
        ""
      ],
      [
        "双 VENC 合并方法",
        "enum",
        "dual_venc_method"
      ],
      [
        "时相差分修正",
        "bool",
        "dual_venc_temporal_difference"
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    phase_unwrap_enabled=True,\n    phase_unwrap_method=\"lap4D\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "时空解缠与双编码合并",
        "Spatiotemporal unwrapping and dual-VENC synthesis"
      ],
      "body": [
        "LAP4D 使用空间和时间信息解缠。双 VENC 重建随后按分量为 LV 加上整数个速度周期，每个周期为低 VENC 的两倍。SDV 选择最接近当前 HV 的候选值。ODV 在两种 VENC 最小公倍数限定的范围内匹配两组相位。以 50/150 cm/s 为例，ODV 搜索范围是 ±150 cm/s。",
        "LAP4D uses spatial and temporal information to unwrap phase. Dual-VENC reconstruction then adds whole periods to LV, each twice the low VENC. SDV selects the candidate nearest the current HV velocity. ODV compares both phases within a range set by the least common multiple of the VENC limits. For 50/150 cm/s, ODV searches within ±150 cm/s."
      ]
    }
  ]
});
