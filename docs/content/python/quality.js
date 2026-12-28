handbook.python({
  "topic": "quality",
  "examples": [
    [
      "build_quality_report",
      "汇总病例质量检查",
      "质控报告字典",
      "QC dictionary"
    ],
    [
      "save_quality_report",
      "保存质控报告",
      "输出路径",
      "Output path"
    ],
    [
      "summarize_internal_consistency",
      "检查内部一致性",
      "一致性统计",
      "Consistency summary"
    ]
  ],
  "step": null,
  "functions": {
    "build_quality_report": {
      "name": "build_quality_report",
      "module": "pingu.quality",
      "public": false,
      "code": "from pingu.quality import build_quality_report\n\nqc = build_quality_report(ws)",
      "signature": "build_quality_report(workspace, source_path='', run_context=None, *, dependency_signature=None)",
      "params": [
        [
          "workspace",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "source_path",
          "str",
          "''",
          "原始输入文件路径",
          "Original input path"
        ],
        [
          "run_context",
          "dict",
          "None",
          "记录本次处理的运行信息",
          "Metadata for this run"
        ],
        [
          "dependency_signature",
          "dict",
          "None",
          "标记计算所依赖的数据和设置",
          "Signature of data and settings used by the computation"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "save_quality_report": {
      "name": "save_quality_report",
      "module": "pingu.quality",
      "public": false,
      "code": "from pingu.quality import save_quality_report\n\nsaved = save_quality_report(ws, \"quality_report.json\")",
      "signature": "save_quality_report(workspace, out_path, source_path='', run_context=None, report=None)",
      "params": [
        [
          "workspace",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "out_path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "source_path",
          "str",
          "''",
          "原始输入文件路径",
          "Original input path"
        ],
        [
          "run_context",
          "dict",
          "None",
          "记录本次处理的运行信息",
          "Metadata for this run"
        ],
        [
          "report",
          "dict",
          "None",
          "要保存或嵌入的报告内容",
          "Report data to save or embed"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "summarize_internal_consistency": {
      "name": "summarize_internal_consistency",
      "module": "pingu.algorithms.metrics.planes",
      "public": false,
      "code": "from pingu.algorithms.metrics.planes import summarize_internal_consistency\n\nresult = summarize_internal_consistency(plane_metrics)",
      "signature": "summarize_internal_consistency(plane_metrics, path_info=None, forks=None)",
      "params": [
        [
          "plane_metrics",
          "dict / list",
          null,
          "按切面组织的测量结果",
          "Measurement results by plane"
        ],
        [
          "path_info",
          "sequence",
          "None",
          "各条路径的分支和层级信息",
          "Branch and hierarchy metadata for each path"
        ],
        [
          "forks",
          "sequence",
          "None",
          "分叉坐标或分叉信息",
          "Fork coordinates or metadata"
        ]
      ],
      "needs": [
        "plane_metrics"
      ]
    }
  }
});
