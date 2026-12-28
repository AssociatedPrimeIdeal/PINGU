handbook.gui({
  "topic": [
    "reports",
    5,
    "报告与数据导出",
    "Reports and data export",
    [
      "flow"
    ],
    [
      "结果完整性、批次和报告",
      "选择导出内容：数值、坐标、QC 视频或当前视图"
    ],
    "在 Overview 选切面，拖动 Phase 查看流量和面积。点 Open in 3D 核对切面位置。Processing 保留各处理步骤。",
    "In Overview, select a plane and move the Phase slider to read flow and area. Choose Open in 3D to check its position. Use Processing to inspect intermediate steps.",
    "Plane Measurements (JSON)… 保存当前有效测量，Plane Coordinates (JSON)… 只导出可复用的中心、法向与参考元数据。重新计算后再分享报告，并保留报告媒体相对路径。",
    "Plane Measurements (JSON)… saves current valid measurements. Plane Coordinates (JSON)… writes reusable centers, normals and reference metadata. Refresh the report after recomputation and keep relative paths to its companion media."
  ],
  "settings": {
    "entry": [
      "Review & Export → Analysis Report (HTML)… → Report sections",
      "Review & Export → Analysis Report (HTML)… → Report sections"
    ],
    "options": [
      [
        "Metrics / Flow curves",
        "On / On",
        "分别控制测量值和逐期流量曲线。完整性和数据来源始终保留。",
        "Include measurement values and phase-resolved flow curves independently. Completeness and sources are always included."
      ],
      [
        "3D view and selected-plane image",
        "On",
        "保留三维复核数据和当前时相的三维图。选中切面时附加截面与轮廓。",
        "Include spatial review and a 3D view at the displayed phase. A selected plane adds the section and contour."
      ],
      [
        "Processing details and plane placement rules",
        "On",
        "附处理记录与自动布面规则。",
        "Include processing records and automatic placement rules."
      ],
      [
        "Parameters and methods",
        "On",
        "附计算参数和方法记录。",
        "Include analysis settings and methods."
      ],
      [
        "Rotation and playback videos",
        "On",
        "纳入可用视频。生成视频使用 QC Videos (MP4)…。",
        "Include available clips. Use QC Videos (MP4)… to generate them."
      ],
      [
        "Plane Measurements (JSON)…",
        "—",
        "导出全部仍有效的切面测量值，不受当前选择限制。",
        "Export all current plane measurements, independent of the selection."
      ],
      [
        "Plane Coordinates (JSON)…",
        "—",
        "只导出所选切面的位置与法向。没有选择时导出全部。",
        "Export positions and normals for selected planes, or all planes when none are selected."
      ],
      [
        "Open results folder",
        "—",
        "打开自动保存目录。手动导出使用另选的路径。",
        "Open the automatic output folder. Manual exports use the selected destination."
      ]
    ],
    "result": [
      "病例目录中的 `analysis_report.html` 用于复核，`plane_metrics.json` 保存测量值，`plane_positions.json` 保存坐标。",
      "The case directory contains `analysis_report.html` for review, `plane_metrics.json` for measurements and `plane_positions.json` for geometry."
    ],
    "groups": {
      "0": [
        "报告内容",
        "Report sections"
      ],
      "5": [
        "文件导出",
        "File export"
      ]
    },
    "configs": [
      "batch"
    ],
    "image": "walk/review",
    "links": []
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "选择报告图像和曲线",
        "Select images and curves"
      ],
      "usage": [
        "先选中切面和时相，再选择要写入 HTML 的测量值和图像。",
        "Select a plane and phase, then choose the measurements and images for the HTML report."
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
        "附加记录、参数与视频",
        "Include records and videos"
      ],
      "usage": [
        "选择随报告保存的处理记录、参数和已有视频。",
        "Choose which processing records, settings and existing videos to include."
      ],
      "path": ""
    },
    {
      "options": [
        5
      ],
      "title": [
        "导出测量值",
        "Export measurements"
      ],
      "usage": [
        "保存当前病例各切面的测量结果。",
        "Save the measurements for the current case."
      ],
      "path": "Review & Export → Plane Measurements (JSON)…"
    },
    {
      "options": [
        6
      ],
      "title": [
        "导出切面坐标",
        "Export plane positions"
      ],
      "usage": [
        "要只保存部分切面，先在 `Browser` 中选中它们。",
        "To export a subset, select those planes in `Browser` first."
      ],
      "path": "Review & Export → Plane Coordinates (JSON)…"
    },
    {
      "options": [
        7
      ],
      "title": [
        "找到自动保存的结果",
        "Locate automatic outputs"
      ],
      "usage": [
        "`Open results folder` 打开自动保存目录。手动导出的文件保存在你选择的路径。",
        "`Open results folder` opens the automatic output directory. Manual exports go to the location you choose."
      ],
      "path": "Review & Export → Open results folder"
    }
  ],
  "figures": {
    "reports/0": [
      [
        "gui/reports",
        500,
        227,
        [
          [
            9,
            33,
            482,
            46,
            "附上测量值和曲线",
            "Include metrics and curves"
          ],
          [
            9,
            81,
            482,
            22,
            "附上三维和切面图像",
            "Include 3D and plane images"
          ]
        ]
      ]
    ],
    "reports/2": [
      [
        "gui/reports",
        500,
        227,
        [
          [
            9,
            105,
            482,
            46,
            "附上处理过程和参数",
            "Include processing and settings"
          ],
          [
            9,
            153,
            482,
            22,
            "附上视频",
            "Include movies"
          ]
        ]
      ]
    ],
    "reports/5": [
      [
        "walk/review",
        250,
        346,
        [
          [
            4,
            188,
            242,
            34,
            "导出切面测量结果",
            "Export plane measurements"
          ]
        ]
      ]
    ],
    "reports/6": [
      [
        "walk/review",
        250,
        346,
        [
          [
            4,
            157,
            242,
            34,
            "导出切面坐标",
            "Export plane coordinates"
          ]
        ]
      ]
    ],
    "reports/7": [
      [
        "walk/review",
        250,
        346,
        [
          [
            4,
            66,
            242,
            34,
            "打开结果目录",
            "Open results folder"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Analysis Report (HTML)…",
    "summary": [
      "选择报告章节，导出分析报告、切面测量值或坐标。",
      "Choose report sections and export an analysis report, plane measurements or coordinates."
    ],
    "path": "Review & Export → Analysis Report (HTML)… → Report sections",
    "output": [
      "手动导出的 HTML 报告和 JSON 文件保存到所选路径，建议文件名带时间戳。",
      "Manual HTML and JSON exports use the selected path. Suggested filenames include a timestamp."
    ],
    "params": [
      [
        "测量值与流量曲线",
        "bool / bool",
        ""
      ],
      [
        "三维视图与所选切面图",
        "bool",
        ""
      ],
      [
        "处理记录与布面规则",
        "bool",
        ""
      ],
      [
        "参数与方法",
        "bool",
        ""
      ],
      [
        "旋转与播放视频",
        "bool",
        ""
      ],
      [
        "导出切面测量值",
        "action",
        ""
      ],
      [
        "导出切面坐标",
        "action",
        ""
      ],
      [
        "打开结果目录",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    export_planes=\"plane_positions.json\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "报告与数值字段",
        "Report fields and measurements"
      ],
      "body": [
        "Overview 的 Area 是轮廓面积（area_mm2）。流量复算使用有效面积（effective_area_mm2）和有符号平均速度。LPA 1 第 1 期的轮廓面积为 188.32 mm²，有效面积为 181.71 mm²，平均速度为 6.36 cm/s，流量为 11.55 mL/s。",
        "Area in Overview is the contour area (area_mm2). Recalculate flow with effective_area_mm2 and signed mean velocity. In LPA 1, phase 1, contour area is 188.32 mm², effective area is 181.71 mm², mean velocity is 6.36 cm/s and flow is 11.55 mL/s."
      ],
      "formula": "Q [mL/s] = Aeffective [mm²] × vmean [cm/s] / 100"
    }
  ]
});
