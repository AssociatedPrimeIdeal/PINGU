handbook.gui({
  "topic": [
    "dicom",
    0,
    "DICOM 转换",
    "DICOM conversion",
    [
      "input"
    ],
    [
      "启动、选择病例与结果目录",
      "校准方向或数值有误时怎么改",
      "输入、背景校正和双 VENC · loader.json"
    ],
    "先选一次扫描的目录和 H5 保存位置。预览后确认转换，若有多组再选择采集。",
    "Choose the acquisition folder and H5 destination. Review the preview and confirm conversion, then choose a group if prompted.",
    "同源转换可直接重开。进入预处理前核对通道顺序、速度单位、期相数和 VENC。可在载入后导入 3D/4D 掩膜。仅提供 mag + flow 的病例可做切面分析，TKE 另需信号离散度信息或已有的能量场。",
    "Reopen a matching conversion when available. Before preprocessing, check channel order, velocity units, phases and VENC. Import a 3D or 4D mask after loading. A magnitude-and-velocity case supports plane measurements. TKE additionally needs dispersion information or a supplied energy field."
  ],
  "settings": {
    "entry": [
      "File → Load DICOM → Save Converted H5 → DICOM Preview",
      "File → Load DICOM → Save Converted H5 → DICOM Preview"
    ],
    "options": [
      [
        "Load DICOM",
        "—",
        "可保留序列子目录。单独的血管造影图或速度模长图缺少三个方向的分量。",
        "Series may be in subfolders. Angiograms or speed maps alone lack the three directional components."
      ],
      [
        "Save Converted H5",
        "_dicom_h5/\u003cfolder>_converted.h5",
        "默认保存在结果根目录下。已有文件仅在来源目录匹配时复用。补充或更换源序列后，用新文件名重新转换。",
        "The suggested path is under the results root. Existing conversions require a matching source folder. Choose a new filename to reconvert changed or added series."
      ],
      [
        "DICOM Preview",
        "OK",
        "展开详情查看厂商、序列、去重后的对象数、VENC、时相数和患者方向。`OK` 开始转换，`Cancel` 终止。",
        "Expand the details for vendor, series, unique objects, VENC, phase count and patient orientation. `OK` starts conversion. `Cancel` stops it."
      ],
      [
        "Select H5 Case",
        "First group",
        "转换出多个采集组时，按 `H5 group`、`VENC (cm/s)` 和 `Phases` 选择载入项。此时取消仍保留转换文件。",
        "For multiple acquisitions, select the group by `H5 group`, `VENC (cm/s)` and `Phases`. Cancelling here keeps the converted file."
      ],
      [
        "--output-dir",
        "./results",
        "指定批处理结果根目录。每例分析结果和默认转换目录位于该目录下。",
        "Set the batch results root for case outputs and the default conversion folder."
      ],
      [
        "--dicom-h5-dir",
        "\u003coutput-dir>/_dicom_h5",
        "单独指定命令行转换目录。文件名含源目录名和路径摘要，已有文件不会被覆盖。",
        "Override the CLI conversion folder. Filenames include the source folder name and a path hash. Existing files are preserved."
      ]
    ],
    "result": [
      "转换文件可通过 File → Load H5 重开。旧版转换缺少患者空间标定时，PINGU 另建或复用 `*.geometry-v2.h5`，原标签和缓存保留在旧文件中。",
      "Reopen the conversion with File → Load H5. For older conversions missing patient geometry, PINGU creates or reuses `*.geometry-v2.h5`. Original labels and caches remain in the older file."
    ],
    "configs": [
      "loader",
      "batch"
    ],
    "links": [
      "flow"
    ]
  },
  "sections": [
    {
      "options": [
        0
      ],
      "title": [
        "选择一次完整采集",
        "Select one complete acquisition"
      ],
      "usage": [
        "选取包含同一次采集的幅度和三向速度编码数据的上级目录，保留各序列子目录。",
        "Select the parent folder containing the magnitude and all three velocity encodings for one acquisition, keeping the series subfolders intact."
      ],
      "path": ""
    },
    {
      "options": [
        1
      ],
      "title": [
        "指定转换文件",
        "Choose the converted H5 file"
      ],
      "usage": [
        "在 Save Converted H5 中另选一个新文件名，避免复用原目录对应的旧 H5。",
        "Choose a new filename in Save Converted H5 to prevent reuse of the previous conversion for that folder."
      ],
      "path": "File → Load DICOM → Save Converted H5"
    },
    {
      "options": [
        2,
        3
      ],
      "title": [
        "核对预览并载入采集组",
        "Check the preview and load a group"
      ],
      "usage": [
        "在 DICOM Preview 核对序列及可用的 VENC、时相数，点 OK 转换，再从 Select H5 Case 选择采集组。",
        "Check the series and available VENC and phase count in DICOM Preview, click OK to convert, then choose the group in Select H5 Case."
      ],
      "path": "DICOM Preview"
    },
    {
      "options": [
        4,
        5
      ],
      "title": [
        "分开保存批量转换和分析结果",
        "Separate converted scans from batch results"
      ],
      "usage": [
        "用 --dicom-h5-dir 指定转换目录，--output-dir 仍控制分析结果的位置。",
        "Set --dicom-h5-dir for the converted scans and --output-dir for the analysis results."
      ],
      "path": "pingu-run run"
    }
  ],
  "figures": {
    "dicom/0": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            34,
            258,
            33,
            "载入一次采集的目录",
            "Load one acquisition"
          ]
        ]
      ]
    ],
    "dicom/1": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            34,
            258,
            33,
            "从这里进入转换流程",
            "Start conversion here"
          ]
        ]
      ]
    ],
    "dicom/2": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            34,
            258,
            33,
            "选择目录后核对预览",
            "Select a directory to preview the scan"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Load DICOM",
    "summary": [
      "将一次 DICOM 采集转换为 H5 并载入。",
      "Convert one DICOM acquisition to H5 and load it."
    ],
    "path": "File → Load DICOM",
    "output": [
      "默认将转换文件保存到结果根目录下的 `_dicom_h5/\u003cfolder>_converted.h5`，其中 folder 为源目录名。",
      "By default, the GUI saves `_dicom_h5/\u003cfolder>_converted.h5` under the results root, where folder is the source folder name."
    ],
    "params": [
      [
        "采集目录",
        "path",
        ""
      ],
      [
        "转换文件路径",
        "path",
        ""
      ],
      [
        "转换预览",
        "display",
        ""
      ],
      [
        "载入采集组",
        "enum",
        ""
      ],
      [
        "批处理结果目录",
        "path",
        "output_dir"
      ],
      [
        "批处理转换目录",
        "path",
        "dicom_h5_dir"
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    dicom_h5_dir=\"./converted\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"./dicom\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "速度分量与尺度",
        "Velocity components and scale"
      ],
      "body": [
        "按心动时相匹配幅度序列和速度序列后，检查 LR、AP、FH 三个分量和各自的 VENC。切面流量带符号。若速度分量的方向颠倒，即使速率图看起来正常，穿过切面的流量也可能反号。",
        "After matching magnitude and velocity series by cardiac phase, inspect LR, AP and FH components and their respective VENC values. A channel sign error can reverse signed plane flow while leaving a speed-magnitude image visually plausible."
      ]
    }
  ]
});
