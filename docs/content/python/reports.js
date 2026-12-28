handbook.python({
  "topic": "reports",
  "examples": [
    [
      "build_report_snapshot",
      "生成报告快照",
      "报告数据字典",
      "Report snapshot"
    ],
    [
      "save_report_html",
      "保存交互报告",
      "HTML 文件路径",
      "HTML path"
    ],
    [
      "load_metrics_as_table",
      "读取测量结果",
      "表格行、指标和质控",
      "Rows, measurements and QC"
    ]
  ],
  "step": null,
  "functions": {
    "load_metrics_as_table": {
      "name": "load_metrics_as_table",
      "module": "pingu.algorithms.metrics.export",
      "public": false,
      "code": "from pingu.algorithms.metrics.export import load_metrics_as_table\n\nrows, metrics, qc = load_metrics_as_table(\"plane_metrics.json\")",
      "signature": "load_metrics_as_table(metrics_json_path, qc_json_path=None)",
      "params": [
        [
          "metrics_json_path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "qc_json_path",
          "str",
          "None",
          "配套的质控 JSON 路径",
          "Path to the QC JSON file"
        ]
      ],
      "needs": []
    },
    "build_report_snapshot": {
      "name": "build_report_snapshot",
      "module": "pingu.reports.snapshot",
      "public": false,
      "code": "from pingu.reports.snapshot import build_report_snapshot\n\nsnapshot = build_report_snapshot(ws)",
      "signature": "build_report_snapshot(workspace, *, images=(), selected_plane_ids=None, quality_report=None, include_spatial=True, spatial_limits=None)",
      "params": [
        [
          "workspace",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "images",
          "sequence",
          "()",
          "要嵌入报告的图像",
          "Images to embed in the report"
        ],
        [
          "selected_plane_ids",
          "sequence",
          "None",
          "报告选中的切面标识",
          "Plane identifiers selected for the report"
        ],
        [
          "quality_report",
          "dict",
          "None",
          "要保存或嵌入的报告内容",
          "Report data to save or embed"
        ],
        [
          "include_spatial",
          "bool",
          "True",
          "包含空间分布结果",
          "Include spatial results"
        ],
        [
          "spatial_limits",
          "sequence",
          "None",
          "空间坐标范围",
          "Spatial coordinate bounds"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "save_report_html": {
      "name": "save_report_html",
      "module": "pingu.reports.snapshot",
      "public": false,
      "code": "from pingu.reports.snapshot import save_report_html\n\nsaved = save_report_html(snapshot, \"analysis_report.html\")",
      "signature": "save_report_html(snapshot, path, *, sections=None)",
      "params": [
        [
          "snapshot",
          "dict",
          null,
          "用于生成 HTML 的报告快照",
          "Report snapshot for HTML output"
        ],
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "sections",
          "sequence",
          "None",
          "要纳入报告的章节",
          "Report sections to include"
        ]
      ],
      "needs": [
        "snapshot"
      ]
    }
  }
});
