handbook.gui({
  "topic": [
    "segment",
    1,
    "血管分割",
    "Vessel segmentation",
    [
      "input",
      "workspace"
    ],
    [
      "Segment & BGC、重新校正与分割编辑",
      "分割与模型 · segmentation.json",
      "标签与分组 · labels.json",
      "标签编号",
      "标签分组"
    ],
    "原始网格标签限定逐期测量边界和 WSS 壁面。中心线拓扑使用 1 mm 网格上的时相投票结果。单期分割在所有时相共享，多期分割按相位对应。",
    "Native-grid labels define phase-specific measurement boundaries and WSS surfaces. Centerline topology uses a temporal vote on a 1 mm grid. A single mask is shared across phases, while dynamic masks are matched by phase.",
    "先查边界与分支，再考虑清理。按帧清理在每一帧独立判断连通性，跨期模式用时空连通分量的单期最大体积作阈值判断。预览会波及的标签，提交后复查细小分支。",
    "Inspect the boundary and branches before cleanup. Per-frame cleanup tests connectivity separately at each phase. Cardiac-cycle cleanup tests the largest single-phase volume of each spatiotemporal component. Preview affected labels and recheck small branches."
  ],
  "settings": {
    "entry": [
      "Preprocessing → Actions → Step parameters → Segment & BGC · 运行 Prepare Case",
      "Preprocessing → Actions → Step parameters → Segment & BGC · Run Prepare Case"
    ],
    "options": [
      [
        "Inference engine",
        "TensorRT FP16",
        "TensorRT 使用 FP16 或 FP32 在 GPU 推理。PyTorch 支持 GPU 和 CPU。",
        "TensorRT runs FP16 or FP32 inference on a GPU. PyTorch supports both GPU and CPU."
      ],
      [
        "Device",
        "Auto",
        "Auto 选择空闲显存最多的 GPU。使用 CPU 时选择 PyTorch。",
        "Auto selects the GPU with the most free memory. Select PyTorch for CPU inference."
      ],
      [
        "Dual-VENC GPU buffer",
        "Double (fast)",
        "Double 分别缓存 LV 和 HV。Single 复用缓冲区以降低显存占用。仅限双编码 GPU 推理。",
        "Double caches LV and HV separately. Single reuses one buffer to reduce GPU memory. Applies to dual-VENC GPU inference only."
      ],
      [
        "Connected components",
        "Per-frame 3D",
        "`Per-frame 3D` 每期独立识别孤岛。`Cardiac-cycle 4D` 跨期连接同一标签，首尾时相相接，按该连通分量的单期最大体积判断。",
        "`Per-frame 3D` identifies islands independently in each phase. `Cardiac-cycle 4D` connects each label across phases, joins the cycle endpoints and tests the largest single-phase volume of each component."
      ],
      [
        "Maximum island volume (mm³)",
        "200 mm³",
        "新预测中仅删除体积严格低于阈值且不接触其他标签的孤岛。`0` 关闭清理。已有分割可用 Actions → Post-process Segmentation… → Preview 预览后确认。",
        "New predictions lose only islands strictly below the threshold that do not touch other labels. `0` disables cleanup. For existing labels, use Actions → Post-process Segmentation… → Preview and confirm."
      ],
      [
        "File → Import Segmentation…",
        "—",
        "支持 H5、NPY、NPZ、NIfTI 和 NRRD。3D 或单期标签沿时间共享，多期标签须与病例时相数一致。",
        "Accepts H5, NPY, NPZ, NIfTI and NRRD. A 3D or single-phase mask applies to every phase. Multiphase masks must match the case phase count."
      ],
      [
        "Align segmentation",
        "Cancel",
        "网格不一致时，`OK` 按提示重排标签轴或用最近邻插值重采样到目标网格。`Cancel` 保留原分割。",
        "For mismatched grids, `OK` reorients label axes or resamples to the target grid with nearest neighbours, as indicated. `Cancel` retains the current mask."
      ],
      [
        "Active Source",
        "—",
        "在 Edit segmentation 面板切换已有的 `Original` 内嵌标签、`Imported` 外部标签或 `Auto` 模型预测。`Provenance` 展开来源和处理记录。",
        "In Edit segmentation, switch between available embedded (`Original`), external (`Imported`) and predicted (`Auto`) labels. `Provenance` shows the source and processing history."
      ],
      [
        "Additional images",
        "None",
        "右击 Edit segmentation，可为 SpatioTemporal Labeler 增加 `Magnitude`、`Flow X`、`Flow Y`、`Flow Z`。默认传入 PC-MRA 和活动分割。",
        "Right-click Edit segmentation to send `Magnitude`, `Flow X`, `Flow Y` or `Flow Z` to SpatioTemporal Labeler alongside the standard PC-MRA and active mask."
      ],
      [
        "Enable cleanup",
        "Off",
        "在编辑面板的 `4D Connected Components` 中，按时相和标签独立筛选连通分量。`Apply / Rebuild` 重建分割并清除已有骨架、图、切面、测量、派生场和轨迹。",
        "In `4D Connected Components`, filter each phase and label independently. `Apply / Rebuild` rebuilds segmentation and clears existing skeleton, graph, planes, measurements, derived fields and trajectories."
      ],
      [
        "Mode",
        "Remove below volume",
        "`Remove below volume` 删除低于 `Minimum volume` 的分量。`Keep largest per label` 在每期仅保留各标签的最大分量。",
        "`Remove below volume` removes components smaller than `Minimum volume`. `Keep largest per label` retains the largest component of each label in each phase."
      ],
      [
        "Minimum volume",
        "GUI 0 mm³ / JSON 200 mm³",
        "仅用于 `Remove below volume`。等于阈值的分量保留。",
        "Applies to `Remove below volume` only. Components equal to the threshold are retained."
      ],
      [
        "File → Save Segmentation As…",
        "H5",
        "只导出多标签分割时，选 `NIfTI - active label grid`，保存为 `labels.nii.gz`。每个体素用整数表示血管类别，0 为背景。未编辑的模型标签保留采集网格，已在 1 mm 网格上编辑的标签保留编辑网格。`NIfTI - 1 mm editing grid`、H5、NPY 和 NPZ 均使用 1 mm 网格。",
        "To export the multi-label mask alone, choose `NIfTI - active label grid` and save `labels.nii.gz`. Each voxel holds an integer vessel label, with 0 for background. Unedited predictions keep the acquisition grid. Edits made on the 1 mm grid retain that grid. `NIfTI - 1 mm editing grid`, H5, NPY and NPZ use the 1 mm grid."
      ]
    ],
    "result": [
      "新预测写入病例目录的 `*_joint_segmentation.h5`。已有分割与背景场分别复用。仅含幅度和速度的 H5 或 DICOM 转换结果需提供标签才能自动布面。",
      "New predictions are saved as `*_joint_segmentation.h5` in the case folder. Existing labels and correction fields are reused independently. Magnitude/velocity H5 and converted DICOM require supplied labels for automatic plane placement."
    ],
    "groups": {
      "0": [
        "联合模型",
        "Joint model"
      ],
      "5": [
        "数据来源与对齐",
        "Source and alignment"
      ],
      "8": [
        "分割编辑与导出",
        "Editing and export"
      ]
    },
    "configs": [
      "segmentation",
      "labels"
    ],
    "image": "aorta-joint-v1",
    "links": [
      "bgc",
      "skeleton"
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
        "选择推理引擎和设备",
        "Choose an inference engine and device"
      ],
      "usage": [
        "支持自动分割的复数 H5 可用 GPU 运行 TensorRT 或 PyTorch。没有可用 GPU 时，将 `Inference engine` 设为 `PyTorch`、`Device` 设为 `CPU`，再运行 `Prepare Case`。",
        "For supported complex H5 inputs, run TensorRT or PyTorch on a GPU. For CPU inference, set `Inference engine` to `PyTorch` and `Device` to `CPU`, then run `Prepare Case`."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "清理模型预测中的孤岛",
        "Remove islands from model predictions"
      ],
      "usage": [
        "默认清理小于 200 mm³ 且未接触其他标签的孤岛。若需保留全部小分量，将 `Maximum island volume` 设为 `0`。",
        "By default, cleanup removes islands below 200 mm³ that do not touch another label. Set `Maximum island volume` to `0` to keep all components."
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
        "导入并切换分割来源",
        "Import and switch segmentations"
      ],
      "usage": [
        "用 File → Import Segmentation… 导入并核对空间对齐，在 Edit segmentation 中确认 Active Source 为 Imported。",
        "Import the mask with File → Import Segmentation…, verify alignment, then confirm that Active Source is Imported in Edit segmentation."
      ],
      "path": "File → Import Segmentation…"
    },
    {
      "options": [
        9,
        10,
        11
      ],
      "title": [
        "筛选已有标签的连通分量",
        "Filter connected components in existing labels"
      ],
      "usage": [
        "选 Keep largest per label 前先保存工作区，执行 Apply / Rebuild 会清除已有切面和测量。",
        "Save the workspace before using Keep largest per label because Apply / Rebuild clears existing planes and measurements."
      ],
      "path": "Edit Segmentation… → 4D Connected Components"
    },
    {
      "options": [
        8
      ],
      "title": [
        "选择分割编辑底图",
        "Choose images for editing"
      ],
      "usage": [
        "打开分割编辑器前，选择要与标签一起显示的图像。",
        "Select which images to show alongside the labels in the segmentation editor."
      ],
      "path": "Edit Segmentation… → Open in SpatioTemporal Labeler"
    },
    {
      "options": [
        12
      ],
      "title": [
        "导出多标签分割",
        "Export a multi-label mask"
      ],
      "usage": [
        "选 `NIfTI - active label grid` 保留当前标签网格。",
        "Choose `NIfTI - active label grid` to preserve the current label grid."
      ],
      "path": "File → Save Segmentation As…"
    }
  ],
  "figures": {
    "segment/0": [
      [
        "gui/joint0",
        630,
        268,
        [
          [
            8,
            53,
            614,
            33,
            "选择推理引擎",
            "Choose inference engine"
          ],
          [
            8,
            88,
            614,
            33,
            "选择运行设备",
            "Choose device"
          ],
          [
            8,
            123,
            614,
            33,
            "设置双 VENC 缓冲",
            "Set dual-VENC buffering"
          ]
        ]
      ]
    ],
    "segment/3": [
      [
        "gui/joint1",
        630,
        268,
        [
          [
            8,
            53,
            614,
            33,
            "选连通分量判定方式",
            "Choose component mode"
          ],
          [
            8,
            88,
            614,
            39,
            "设置体积上限",
            "Set maximum volume"
          ]
        ]
      ]
    ],
    "segment/5": [
      [
        "gui/seg",
        397,
        652,
        [
          [
            8,
            35,
            381,
            33,
            "核对当前分割来源",
            "Check active source"
          ],
          [
            22,
            118,
            177,
            41,
            "导入分割",
            "Import a mask"
          ]
        ]
      ]
    ],
    "segment/9": [
      [
        "gui/seg",
        397,
        652,
        [
          [
            136,
            541,
            239,
            22,
            "启用清理",
            "Enable cleanup"
          ],
          [
            8,
            468,
            381,
            33,
            "选择保留规则",
            "Choose cleanup policy"
          ],
          [
            8,
            503,
            381,
            36,
            "设置体积下限",
            "Set minimum volume"
          ],
          [
            136,
            565,
            239,
            41,
            "应用并重建",
            "Apply and rebuild"
          ]
        ]
      ]
    ],
    "segment/8": [
      [
        "gui/labeler0",
        630,
        365,
        [
          [
            8,
            19,
            614,
            260,
            "勾选需要的幅度图或速度分量",
            "Select magnitude or velocity components"
          ]
        ]
      ]
    ],
    "segment/12": [
      [
        "walk/save-labels",
        267,
        346,
        [
          [
            4,
            249,
            258,
            33,
            "另存多标签分割",
            "Save multi-label segmentation"
          ]
        ]
      ],
      [
        "walk/save-format",
        754,
        104,
        [
          [
            7,
            46,
            645,
            48,
            "保留活动标签网格",
            "Keep the active label grid"
          ],
          [
            650,
            1,
            98,
            49,
            "保存文件",
            "Save the file"
          ]
        ]
      ]
    ]
  },
  "fields": [
    [
      "推理引擎",
      "segmentation.joint_inference_engine",
      "--joint-inference-engine",
      "比较不同引擎的分割边界时，用同一输入重新推理，避免直接读到上次的预测缓存。",
      "When comparing engine outputs, run inference again on the same input so that cached labels do not mask a difference."
    ],
    [
      "计算设备",
      "segmentation.auto_device",
      "--autoseg-device",
      "仅用 CPU 时同时选择 PyTorch，指定多张 GPU 前先核对当前进程可见的设备编号。",
      "Select PyTorch for CPU inference and check which GPU IDs the process can see before selecting multiple devices."
    ],
    [
      "双 VENC 显存缓冲",
      "segmentation.joint_input_buffer",
      "--joint-input-buffer",
      "双 VENC 推理显存不足时可改用 Single，代价是两组输入需要轮流载入。",
      "If dual-VENC inference runs out of GPU memory, try Single to load the two encodings in turn."
    ],
    [
      "跨时相连通性",
      "segmentation.transient_island_mode",
      "",
      "某段血管只在少数时相变细时，跨期连接可保留与较大分量相连的细段。",
      "If a vessel narrows in a few phases, temporal connectivity can preserve a thin segment that connects to a larger component in another phase."
    ],
    [
      "孤岛体积上限",
      "segmentation.transient_island_max_volume_mm3",
      "",
      "若真实小分支在预测后消失，可降低阈值重跑，并在同一时相对照分割轮廓。",
      "If a real small branch disappears after prediction, rerun with a lower threshold and compare contours at the same phase."
    ],
    [
      "导入已有分割",
      "segmentation.import_path",
      "",
      "先载入对应采集再选择分割文件，随后逐期核对标签是否随目标血管移动。",
      "Load the matching scan before importing the mask, then check that the labels follow vessel motion across phases."
    ],
    [
      "对齐标签网格",
      "",
      "",
      "先核对来源和目标网格的尺寸、原点及方向，来自不同采集的解剖错位仍需单独检查。",
      "Compare source and target dimensions, origins and orientations, then check for residual anatomical mismatch if the masks come from another scan."
    ],
    [
      "当前分割来源",
      "",
      "",
      "切换后查看日志，即使中心线和切面得以保留，逐期轮廓变化仍可能需要重算测量。",
      "Check the log after switching masks. A change in phase-specific contours may require new measurements even if the existing planes are retained."
    ],
    [
      "辅助编辑图像",
      "",
      "",
      "PC-MRA 难以辨别血管边界时，可加入幅度图或对应方向的速度分量供编辑时对照。",
      "If PC-MRA does not clearly delineate a vessel, add magnitude or the relevant velocity component as a visual guide during editing."
    ],
    [
      "启用分量清理",
      "segmentation.cleanup_4d_components",
      "",
      "如需保留已有切面和测量，请先保存工作区，再点 Apply / Rebuild。",
      "Save the workspace before choosing Apply / Rebuild if you need to keep the current planes and measurements."
    ],
    [
      "清理方式",
      "segmentation.cleanup_4d_mode",
      "",
      "同一标签含多条互不相连的目标分支时，按体积筛选可避免只留下最大一支。",
      "When several disconnected branches share a label, filter by volume to avoid keeping only the largest branch."
    ],
    [
      "最小保留体积",
      "segmentation.cleanup_4d_min_volume_mm3",
      "",
      "应用前核对编辑面板中的实际阈值，确保要保留的最小分支在各时相都能通过筛选。",
      "Check the threshold shown in the editing panel before applying it so the smallest branch of interest survives in each phase."
    ],
    [
      "导出分割",
      "",
      "",
      "需要与原标签逐体素比较时，选择活动标签网格导出 NIfTI，并核对文件的空间信息。",
      "For voxelwise comparison with the source labels, export NIfTI on the active label grid and verify the saved geometry."
    ]
  ],
  "details": {
    "name": "Segment & BGC",
    "summary": [
      "为复数 H5 补齐缺失的血管分割和背景相位校正。",
      "Generate missing vessel labels and background phase corrections for a complex H5 scan."
    ],
    "path": "Preprocessing → Actions → Step parameters → Segment & BGC",
    "output": [
      "用 `File → Save Segmentation As…` 可单独保存多标签分割。选 `NIfTI - active label grid` 保留当前标签网格。联合模型另在病例目录中写入 `*_joint_segmentation.h5` 和 `*_bgc.h5`。",
      "Use `File → Save Segmentation As…` to save the multi-label mask alone. Choose `NIfTI - active label grid` to preserve its grid. The joint model also writes `*_joint_segmentation.h5` and `*_bgc.h5` in the case folder."
    ],
    "params": [
      [
        "推理引擎",
        "enum",
        "joint_inference_engine"
      ],
      [
        "计算设备",
        "enum",
        "autoseg_device"
      ],
      [
        "双 VENC 显存缓冲",
        "enum",
        "joint_input_buffer"
      ],
      [
        "连通分量模式",
        "enum",
        ""
      ],
      [
        "孤岛体积上限",
        "float",
        ""
      ],
      [
        "导入分割",
        "action",
        ""
      ],
      [
        "对齐标签网格",
        "action",
        ""
      ],
      [
        "当前分割来源",
        "enum",
        ""
      ],
      [
        "辅助编辑图像",
        "enum",
        ""
      ],
      [
        "启用分量清理",
        "bool",
        ""
      ],
      [
        "清理方式",
        "enum",
        ""
      ],
      [
        "最小保留体积",
        "float",
        ""
      ],
      [
        "导出分割",
        "action",
        ""
      ]
    ],
    "returns": [
      "新分割的路径见 summary[\"segmentation_output\"]。使用已有标签时该值可能为空。",
      "The new mask path is in summary[\"segmentation_output\"]. It can be empty when labels are reused."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    segmentation_only=True,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)",
    "call": "PINGUConfig.from_config_dir(segmentation_only=True)"
  },
  "methods": [
    {
      "title": [
        "分割网格与测量边界",
        "Segmentation grids and measurement boundaries"
      ],
      "body": [
        "原始网格标签限定逐期测量边界和 WSS 壁面。中心线拓扑使用 1 mm 网格上的时相投票结果。单期分割在所有时相共享，多期分割按相位对应。",
        "Native-grid labels define phase-specific measurement boundaries and WSS surfaces. Centerline topology uses a temporal vote on a 1 mm grid. A single mask is shared across phases, while dynamic masks are matched by phase."
      ]
    }
  ]
});
