handbook.gui({
  "topic": [
    "quality",
    5,
    "Quick QC",
    "Quick QC",
    [
      "placement",
      "flow"
    ],
    [
      "结果完整性、批次和报告"
    ],
    "QC 检查本次要求的切面、有效时相、指标和文件是否齐全。状态分为 Complete、Missing 和 Failed。只做分割时不要求切面和流量。",
    "QC checks the requested planes, valid phases, metrics and files. A case can be Complete, Missing or Failed. Segmentation alone requires no plane or flow result.",
    "结果齐全时右上角不显示 Quick QC。点 Review & Export → Quick QC 可查看计数。连通分量、定位回退、流量一致性和拟合优度仍可查，不影响完整性判断。",
    "When results are complete the Quick QC button is hidden. Choose Review & Export → Quick QC for counts. Connected components, fallback anchors, flow consistency and fit statistics remain available as observations."
  ],
  "settings": {
    "entry": [
      "Review & Export → Quick QC",
      "Review & Export → Quick QC"
    ],
    "options": [
      [
        "Complete",
        "—",
        "请求的处理步骤及结果均齐全，右上角隐藏 Quick QC。",
        "All requested steps and results are present. The Quick QC button stays hidden."
      ],
      [
        "Missing",
        "—",
        "存在缺失、过期或不可用的结果。通过切面和时相链接定位缺项。",
        "A required result is missing, stale or unavailable. Follow the plane and phase links to locate it."
      ],
      [
        "Failed",
        "—",
        "处理或导出报错。查看失败步骤和错误记录。",
        "Processing or export raised an error. Inspect the failed step and error record."
      ],
      [
        "Valid samples",
        "—",
        "按切面和时相统计有效基础采样。WSS 与压力等派生场另查有效域。",
        "Count valid basic samples by plane and phase. Check support separately for derived fields such as WSS or pressure."
      ],
      [
        "Flow details",
        "Closed",
        "展开路径、分叉与流量一致性记录。差值不参与完整性判定。",
        "Show path, junction and flow consistency records. The differences do not change completeness status."
      ],
      [
        "View QC Report",
        "—",
        "可从 Review & Export 直接打开。报告沿用面板的完整性统计，另可在 Overview 对照各期曲线和轮廓，在 Processing 查看处理记录，在 3D Review 核对切面位置。",
        "Open directly from Review & Export. The report uses the same counts as the panel. Compare curves and contours in Overview, check processing records in Processing and locate planes in 3D Review."
      ]
    ],
    "result": [
      "`quality_report.json` 中的 `completeness.status` 和 `completeness.issues` 记录状态与缺项。完整性不评价测量准确性。",
      "`completeness.status` and `completeness.issues` in `quality_report.json` record availability and failures. They do not grade measurement accuracy."
    ],
    "configs": [],
    "image": "walk/quality",
    "secondImage": "walk/report",
    "links": [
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
        "定位缺项和失败步骤",
        "Find missing or failed results"
      ],
      "usage": [
        "只有缺项或失败时，右上角才出现 `Quick QC`。点击面板中的切面或时相即可定位。",
        "The upper-right `Quick QC` alert appears only for missing or failed results. Click a linked plane or phase in the panel to locate it."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "核对基础流量采样",
        "Check basic flow samples"
      ],
      "usage": [
        "`Valid samples` 只统计有效的基础采样。展开 `Flow details` 可另查分叉两侧的流量一致性。",
        "`Valid samples` counts available basic measurements. Open `Flow details` to compare flow across branches."
      ],
      "path": ""
    },
    {
      "options": [
        5
      ],
      "title": [
        "打开完整质控报告",
        "Open the full QC report"
      ],
      "usage": [
        "无需先打开 Quick QC。报告和面板共用完整性统计。",
        "Open the report directly. It uses the same completeness counts as Quick QC."
      ],
      "path": "Review & Export → View QC Report"
    }
  ],
  "figures": {
    "quality/0": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            1558,
            35,
            145,
            46,
            "点击质控状态查看待复核项",
            "Open the QC status"
          ]
        ]
      ]
    ],
    "quality/3": [
      [
        "walk/quality",
        1712,
        972,
        [
          [
            829,
            740,
            432,
            71,
            "核对切面和有效采样数",
            "Check planes and valid samples"
          ],
          [
            1149,
            692,
            118,
            48,
            "展开流量详情",
            "Expand flow details"
          ]
        ]
      ]
    ],
    "quality/5": [
      [
        "walk/quality",
        1712,
        972,
        [
          [
            837,
            815,
            426,
            48,
            "打开完整报告",
            "Open the full report"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Quick QC",
    "summary": [
      "检查各步骤、切面和时相的结果是否齐全。",
      "Check results for each processing step, plane and cardiac phase."
    ],
    "path": "Review & Export → Quick QC",
    "output": [
      "面板列出缺项及对应的切面和时相。打开 `View QC Report` 时，PINGU 在病例目录中生成或更新 `analysis_report.html`。",
      "The panel lists missing results by plane and phase. Opening `View QC Report` creates or refreshes `analysis_report.html` in the case folder."
    ],
    "params": [
      [
        "结果齐全",
        "display",
        ""
      ],
      [
        "结果缺失",
        "display",
        ""
      ],
      [
        "运行失败",
        "display",
        ""
      ],
      [
        "有效采样数",
        "display",
        ""
      ],
      [
        "流量明细",
        "action",
        ""
      ],
      [
        "查看质控报告",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    output_dir=\"results\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "缺失、过期与零值",
        "Missing, stale and zero values"
      ],
      "body": [
        "有效测量的零净流量可以来自正反向流量抵消。缺少速度样本时保留曲线缺口，整搏量留空。检查轮廓后重新运行 Basic metrics。",
        "Forward and reverse flow can cancel to give a measured zero. A missing velocity sample leaves a waveform gap and makes cycle volume unavailable. Inspect the contour and rerun Basic metrics."
      ]
    }
  ]
});
