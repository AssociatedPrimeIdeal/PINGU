handbook.gui({
  "topic": [
    "input",
    0,
    "H5 载入与标定",
    "H5 import and calibration",
    [],
    [
      "启动、选择病例与结果目录",
      "校准方向或数值有误时怎么改",
      "演示病例的采集与分割",
      "输入、背景校正和双 VENC · loader.json"
    ],
    "从 DICOM 目录或 H5 采集组开始。复数编码可由模型生成分割，实数幅度和速度数据可导入已有掩膜。",
    "Start with a DICOM directory or an H5 acquisition. Complex encodings support joint inference. Use a supplied mask for real-valued inputs.",
    "DICOM 先预览序列再转换，双 VENC H5 可选 LV、HV 或 DV。保存标定草稿后要 Apply and reload。若截面位置正确而流量符号反向，分别检查速度通道映射及切面法向。",
    "Preview DICOM series before conversion. For dual-VENC H5 choose LV, HV or DV. Apply and reload after editing calibration. If a plane looks correctly positioned but flow has the wrong sign, inspect both velocity-channel mapping and the plane normal."
  ],
  "settings": {
    "entry": [
      "File → Load H5 · File → Input Calibration…",
      "File → Load H5 · File → Input Calibration…"
    ],
    "options": [
      [
        "H5 group",
        "First group",
        "按组名、`VENC (cm/s)` 和 `Phases` 选择采集。`Segmentation` 表示有无内嵌标签。预览报错的组无法载入。",
        "Identify the acquisition by group, `VENC (cm/s)` and `Phases`. `Segmentation` reports embedded labels. Groups with preview errors cannot load."
      ],
      [
        "Flow source",
        "DV",
        "双 VENC 时，`LV` 或 `HV` 仅使用对应编码。`DV` 先显示 HV 速度，运行 Prepare Case 时再合并两组。",
        "For dual VENC, `LV` and `HV` use only the selected encoding. `DV` previews HV velocity and combines both encodings during Prepare Case."
      ],
      [
        "Voxel spacing (mm)",
        "From input",
        "按物理方向 `LR`、`AP`、`FH` 输入三个正值，用于距离、面积和体积换算。",
        "Enter positive spacings in physical `LR`, `AP`, `FH` order for distance, area and volume calculations."
      ],
      [
        "VENC (cm/s)",
        "From input",
        "按 `LR`、`AP`、`FH` 输入速度编码上限。双编码时 `LV` 以低编码为基准，`HV` 和 `DV` 以高编码为基准，另一组按方向同比缩放。",
        "Enter encoding limits in `LR`, `AP`, `FH` order. Dual inputs use the low limits in `LV` and the high limits in `HV` or `DV`. The other set scales proportionally per direction."
      ],
      [
        "Stored spatial dimensions · SpatialOrder",
        "From input",
        "为源数组的轴 0、1、2 分别指定方向。`LR/RL`、`AP/PA`、`FH/HF` 各选一个，决定空间轴的重排与翻转。",
        "Map source axes 0, 1 and 2 to one direction from each pair `LR/RL`, `AP/PA`, `FH/HF`. The mapping permutes and flips the image axes."
      ],
      [
        "Stored velocity channels · VENCOrder",
        "From input",
        "指定三个速度通道的方向和正负号。跳过参考或幅度通道。双 VENC 的两组三通道共用同一映射。",
        "Assign a direction and sign to each velocity channel. Omit the reference or magnitude channel. Both dual-VENC triplets share this mapping."
      ],
      [
        "Restore applied values",
        "—",
        "将编辑框还原为当前已加载的标定值，取消尚未应用的改动。",
        "Reset the fields to the calibration currently in use, discarding unapplied edits."
      ],
      [
        "Save for next reload",
        "—",
        "保留当前病例的标定草稿。File → Reload Input 才应用草稿，参数未变时跳过重载。",
        "Store the case’s draft calibration until File → Reload Input. Unchanged parameters skip reloading."
      ],
      [
        "Apply and reload",
        "—",
        "立即按预览映射重载源数据。标定变化时，原有下游结果失效。",
        "Reload the source with the previewed mapping now. A calibration change invalidates downstream results."
      ],
      [
        "Settings → Results Folder…",
        "Documents/PINGU/Results",
        "设置后续新病例的结果根目录。当前病例的目录保持不变。",
        "Set the results root for newly opened cases. The current case keeps its directory."
      ]
    ],
    "result": [
      "载入后，空间轴和速度分量均按 `LR`、`AP`、`FH` 排列。`pingu-run inspect` 可逐组读取文件头和标定，无需运行分析。",
      "Loaded spatial axes and velocity components follow `LR`, `AP`, `FH` order. `pingu-run inspect` reads group headers and calibration without running analysis."
    ],
    "groups": {
      "0": [
        "采集选择",
        "Acquisition"
      ],
      "2": [
        "标定",
        "Calibration"
      ],
      "6": [
        "应用与保存",
        "Apply and save"
      ]
    },
    "configs": [
      "loader"
    ],
    "image": "walk/welcome",
    "links": [
      "flow"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "打开 H5 并选择采集",
        "Open an H5 acquisition"
      ],
      "usage": [
        "将 H5 文件拖入窗口。文件含多组采集时，按组名、VENC 和时相数选择。",
        "Drop the H5 file into PINGU. For multiple acquisitions, choose by group name, VENC and phase count."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        3
      ],
      "title": [
        "核对体素间距与 VENC",
        "Check voxel spacing and VENC"
      ],
      "usage": [
        "在 Input Calibration… 按 LR、AP、FH 核对体素间距（mm）和速度编码上限（cm/s）。",
        "In Input Calibration…, check voxel spacing in mm and VENC in cm/s for LR, AP and FH."
      ],
      "path": "File → Input Calibration…"
    },
    {
      "options": [
        4,
        5
      ],
      "title": [
        "校正空间轴与速度方向",
        "Correct spatial axes and velocity directions"
      ],
      "usage": [
        "用 SpatialOrder 指定图像轴的排列和翻转，用 VENCOrder 指定速度通道的方向和正负号。",
        "Use SpatialOrder to reorder or flip image axes and VENCOrder to assign velocity channels and signs."
      ],
      "path": "File → Input Calibration…"
    },
    {
      "options": [
        6,
        7,
        8
      ],
      "title": [
        "应用或撤销标定修改",
        "Apply or discard calibration edits"
      ],
      "usage": [
        "Apply and reload 会立即重载，标定变化后须重算受影响的结果，暂不重载可选 Save for next reload。",
        "Apply and reload invalidates results affected by a calibration change. Choose Save for next reload to defer it."
      ],
      "path": "File → Input Calibration…"
    },
    {
      "options": [
        9
      ],
      "title": [
        "设置新病例的结果目录",
        "Set the results folder for new cases"
      ],
      "usage": [
        "Settings → Results Folder… 只更改后续新病例的保存位置。",
        "Settings → Results Folder… changes the destination for new cases only."
      ],
      "path": "Settings → Results Folder…"
    }
  ],
  "figures": {
    "input/0": [
      [
        "walk/welcome",
        1712,
        972,
        [
          [
            658,
            502,
            110,
            56,
            "打开 H5",
            "Open H5"
          ],
          [
            726,
            551,
            256,
            34,
            "也可直接拖入文件",
            "Or drop the file here"
          ]
        ]
      ]
    ],
    "input/2": [
      [
        "gui/input0",
        860,
        430,
        [
          [
            8,
            119,
            844,
            81,
            "核对三轴间距",
            "Check voxel spacing"
          ],
          [
            8,
            226,
            844,
            81,
            "核对速度编码上限",
            "Check VENC"
          ]
        ]
      ]
    ],
    "input/4": [
      [
        "gui/input1",
        860,
        430,
        [
          [
            8,
            119,
            844,
            81,
            "确认存储轴的顺序",
            "Verify stored axes"
          ],
          [
            8,
            226,
            844,
            81,
            "确认速度通道方向",
            "Verify velocity channels"
          ]
        ]
      ]
    ],
    "input/6": [
      [
        "gui/input0",
        860,
        430,
        [
          [
            9,
            380,
            164,
            41,
            "恢复已用参数",
            "Restore applied settings"
          ],
          [
            412,
            380,
            156,
            41,
            "下次加载时生效",
            "Use on next load"
          ],
          [
            570,
            380,
            136,
            41,
            "立即应用并重载",
            "Apply and reload"
          ]
        ]
      ]
    ],
    "input/9": [
      [
        "walk/engine-menu",
        214,
        162,
        [
          [
            4,
            4,
            205,
            33,
            "选择结果根目录",
            "Choose the results folder"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Load H5",
    "summary": [
      "读取 H5 中的幅度图和三向速度场。",
      "Load magnitude images and three velocity components from an H5 file."
    ],
    "path": "File → Load H5",
    "output": [
      "当前采集的图像与速度分量按 LR、AP、FH 排列。",
      "The loaded images and velocity components follow the LR, AP and FH axes."
    ],
    "params": [
      [
        "采集组",
        "enum",
        ""
      ],
      [
        "速度来源",
        "enum",
        "dual_venc_mode"
      ],
      [
        "体素间距",
        "float × 3",
        ""
      ],
      [
        "速度编码上限",
        "float × 3",
        ""
      ],
      [
        "空间轴顺序",
        "enum × 3",
        ""
      ],
      [
        "速度通道方向",
        "enum × 3",
        ""
      ],
      [
        "还原标定值",
        "action",
        ""
      ],
      [
        "保存标定草稿",
        "action",
        ""
      ],
      [
        "应用并重新载入",
        "action",
        ""
      ],
      [
        "结果根目录",
        "path",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "空间与速度标定",
        "Spatial and velocity calibration"
      ],
      "body": [
        "同一份速度数据会同时进入通量积分、空间求导和时延拟合。体素间距错误会改变切面面积与壁面采样距离；分量符号错误会改变通过切面的正向速度；RR 错误会改变每搏积分和压力梯度中的时间导数。先在已知解剖方向上检查速度，再进行派生测量。",
        "The same velocity field feeds flux integration, spatial derivatives and transit-time fitting. A spacing error changes both plane areas and wall probe distances. A sign error changes projected velocity. An RR error changes beat volumes and the temporal pressure term. Check velocity against a known anatomical direction before deriving measurements."
      ]
    }
  ]
});
