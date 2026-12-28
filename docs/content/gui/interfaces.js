handbook.gui({
  "topic": [
    "interfaces",
    6,
    "批量处理",
    "Batch processing",
    [
      "input",
      "workspace"
    ],
    [
      "任务命令与项目结构",
      "命令行参数 · pingu-run"
    ],
    "单病例和批处理共用一套任务命令，选项覆盖对应配置文件的值。",
    "Single cases and batch jobs share the same commands. Explicit flags override configuration values.",
    "从 batch_report.json 查看逐例状态，从 summary.json 查看输出和耗时。",
    "Read batch_report.json for case status and summary.json for outputs and timings."
  ],
  "settings": {
    "entry": [
      "`pingu-run run` · H5 文件、H5 目录或 DICOM 采集目录。",
      "`pingu-run run` · H5 files, an H5 directory or a DICOM acquisition directory."
    ],
    "options": [
      [
        "inputs",
        "—",
        "H5 目录仅扫描第一层。每个可用采集组单独处理，不继承 GUI 草稿。",
        "Scan only the top directory level. Process each supported group independently, without GUI drafts."
      ],
      [
        "--output-dir",
        "./results",
        "指定批次根目录。病例结果写入各自子目录。",
        "Set the batch root. Each case has its own subdirectory."
      ],
      [
        "--config-dir",
        "configs/",
        "载入指定配置目录，显式 CLI 参数优先。",
        "Load a configuration directory. Explicit CLI flags take precedence."
      ],
      [
        "--dicom-h5-dir",
        "_dicom_h5",
        "DICOM 转换目录默认位于批次根目录。保留已有 H5。",
        "Converted DICOM files go under the batch root by default. Existing H5 files are preserved."
      ],
      [
        "--import-planes",
        "—",
        "指定坐标文件或按病例匹配的目录。只复用几何，不继承轮廓或测量值。",
        "Use one coordinates file or a case-matched directory. Only geometry is reused."
      ],
      [
        "--with",
        "—",
        "追加可选指标 `wss`、`tke`、`pg`、`vortex`、`dissipation` 或 `pwv`，多项以逗号分隔。",
        "Add comma-separated metrics from `wss`, `tke`, `pg`, `vortex`, `dissipation` and `pwv`."
      ],
      [
        "--no-cache-write",
        "Off",
        "禁止将新校正或分割缓存写回输入 H5，保留病例目录输出。",
        "Prevent correction or segmentation cache writes to the input H5. Case files are still written."
      ],
      [
        "--single-thread",
        "Off",
        "关闭切面测量并行计算，不改变切面布局。",
        "Disable parallel plane measurement without changing placement."
      ],
      [
        "--plane-metric-worker-limit",
        "0",
        "`0` 按工作量、CPU 和内存自动分配。正整数限制测量进程数。",
        "`0` allocates workers by workload, CPU and memory. A positive value caps worker count."
      ]
    ],
    "result": [
      "`batch_report.html` 汇总病例状态，`processing.log` 记录处理过程，各病例的 `analysis_report.html` 用于逐例复核。",
      "`batch_report.html` lists case status. `processing.log` records execution. Each case has its own `analysis_report.html`."
    ],
    "groups": {
      "0": [
        "输入与目录",
        "Inputs and directories"
      ],
      "4": [
        "计算与写入",
        "Processing and writes"
      ]
    },
    "configs": [
      "batch",
      "loader"
    ],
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
        "指定输入与结果目录",
        "Set input and output paths"
      ],
      "usage": [
        "将 H5 所在目录传给 `pingu-run run`。程序只扫描该目录的第一层，每个采集组分别处理。",
        "Pass the folder to `pingu-run run`. It reads H5 files at the top level and processes each acquisition group separately."
      ],
      "path": ""
    },
    {
      "options": [
        2
      ],
      "title": [
        "指定配置目录",
        "Choose a config folder"
      ],
      "usage": [
        "使用自定义模块设置。",
        "Use a custom set of module settings."
      ],
      "path": ""
    },
    {
      "options": [
        4,
        5
      ],
      "title": [
        "复用坐标与指定指标",
        "Reuse positions and select metrics"
      ],
      "usage": [
        "导入已保存的切面，按需添加派生指标。",
        "Import saved planes and request additional measurements as needed."
      ],
      "path": ""
    },
    {
      "options": [
        6
      ],
      "title": [
        "保留源 H5",
        "Preserve the input H5"
      ],
      "usage": [
        "添加 `--no-cache-write`，新结果仍会保存在病例目录。",
        "Use `--no-cache-write`. Results are still saved in the case directory."
      ],
      "path": ""
    },
    {
      "options": [
        7,
        8
      ],
      "title": [
        "限制并行进程",
        "Limit worker processes"
      ],
      "usage": [
        "将 `--plane-metric-worker-limit` 设为正整数。设为 `0` 时自动分配。",
        "Set `--plane-metric-worker-limit` to a positive integer. Use `0` for automatic allocation."
      ],
      "path": ""
    }
  ],
  "figures": {
    "interfaces/0": [
      [
        "walk/loaded",
        1712,
        972,
        [
          [
            260,
            74,
            150,
            54,
            "在 GUI 中分析单个病例",
            "Analyze a single case in the GUI"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "pingu-run run",
    "summary": [
      "批量处理 H5 文件、H5 目录或 DICOM 采集目录。",
      "Process H5 files, H5 directories or DICOM acquisitions in a batch."
    ],
    "path": "pingu-run run",
    "output": [
      "批次目录包含 `batch_report.html`、`processing.log` 和各病例的结果子目录。",
      "The batch folder contains `batch_report.html`, `processing.log` and a results subfolder for each case."
    ],
    "params": [
      [
        "输入路径",
        "path",
        "inputs"
      ],
      [
        "结果根目录",
        "path",
        "output_dir"
      ],
      [
        "配置目录",
        "path",
        "config_dir"
      ],
      [
        "DICOM 转换目录",
        "path",
        "dicom_h5_dir"
      ],
      [
        "导入切面坐标",
        "path",
        "reuse_planes"
      ],
      [
        "附加指标",
        "str",
        "requested_metrics"
      ],
      [
        "禁写输入缓存",
        "bool",
        "background_phase_write_cache, write_segmentation_cache"
      ],
      [
        "单进程测量",
        "bool",
        "use_multithread"
      ],
      [
        "测量进程数上限",
        "int",
        "plane_metric_worker_limit"
      ]
    ],
    "returns": [
      "run_batch 返回结果列表和最后一个病例的输出目录。",
      "run_batch returns a results list and the last case directory."
    ],
    "python": "from pingu import PINGUConfig, run_batch\n\ncfg = PINGUConfig.from_config_dir(\n    inputs=[\"./cases\"],\n    output_dir=\"results/batch\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nresults, last_case_dir = run_batch(cfg)"
  },
  "methods": [
    {
      "title": [
        "配置优先级与记录",
        "Configuration precedence and provenance"
      ],
      "body": [
        "复现测量时要保存输入标定、选用的模块配置和显式覆盖值。尤其注意 RR 的 ms、速度的 cm/s、几何的 mm 与各输出的显示单位。对照结果文件中的参数再比较图像，可以避免把不同标定或单位当成算法差异。",
        "To reproduce a measurement, retain input calibration, module settings and explicit overrides. Track RR in ms, velocity in cm/s, geometry in mm and the display units of derived fields. Compare recorded parameters before attributing differences between maps to the algorithm."
      ]
    }
  ]
});
