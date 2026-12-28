handbook.python({
  "topic": "input",
  "examples": [
    [
      "run_case",
      "分析一个病例",
      "病例结果字典。报告生成后可从 analysis_report_file 读取报告路径。",
      "Case summary dictionary. After report generation, analysis_report_file gives the path to the report."
    ],
    [
      "discover_h5_input_cases",
      "列出 H5 采集组",
      "InputCase 列表",
      "List of H5 cases"
    ],
    [
      "inspect_h5_input_case",
      "检查 H5 采集信息",
      "预览和标定信息字典",
      "H5 metadata"
    ],
    [
      "load_h5_data",
      "读取一组 H5 数据",
      "LoadedCase 对象，含 mag、flow、resolution、origin、venc 和 rr",
      "LoadedCase with mag, flow, resolution, origin, venc and rr"
    ],
    [
      "load_input_data",
      "加载并统一输入数据",
      "LoadedCase",
      "LoadedCase"
    ],
    [
      "resolve_input_case",
      "解析单个输入",
      "InputCase",
      "InputCase"
    ]
  ],
  "step": null,
  "functions": {
    "discover_h5_input_cases": {
      "name": "discover_h5_input_cases",
      "module": "pingu.algorithms.data.h5_index",
      "public": false,
      "code": "from pingu.algorithms.data.h5_index import discover_h5_input_cases\n\ncases = discover_h5_input_cases(\"demo_data.h5\")\nprint(len(cases))",
      "signature": "discover_h5_input_cases(path)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ]
      ],
      "needs": []
    },
    "inspect_h5_input_case": {
      "name": "inspect_h5_input_case",
      "module": "pingu.algorithms.data.h5_index",
      "public": false,
      "code": "from pingu.algorithms.data.h5_index import inspect_h5_input_case\n\nfrom pingu.algorithms.data import discover_h5_input_cases\n\ncase = discover_h5_input_cases(\"demo_data.h5\")[0]\ninfo = inspect_h5_input_case(case)",
      "signature": "inspect_h5_input_case(case)",
      "params": [
        [
          "case",
          "InputCase",
          null,
          "已发现的输入病例及采集组",
          "Discovered input and acquisition group"
        ]
      ],
      "needs": []
    },
    "load_h5_data": {
      "name": "load_h5_data",
      "module": "pingu.algorithms.data.h5_loader",
      "public": false,
      "code": "from pingu.case_types import BackgroundPhaseCorrectionConfig\nfrom pingu.algorithms.data.h5_loader import load_h5_data\n\nloaded = load_h5_data(\n    \"demo_data.h5\",\n    correction_config=BackgroundPhaseCorrectionConfig(write_cache=False),\n)\nprint(loaded.mag.shape)",
      "signature": "load_h5_data(path, correction_config=None, progress_callback=None, source_group=None, force_recompute_seg=False, ignore_embedded_segmentation=False, dual_venc_mode='dv', reuse_existing_corr=False, preserve_source_sigma=False, parameter_overrides=None, include_joint_magnitude=False, correction_exclusion=None)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "correction_config",
          "BackgroundPhaseCorrectionConfig",
          "None",
          "背景相位校正配置",
          "Background phase correction settings"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "source_group",
          "str",
          "None",
          "要读取的 H5 采集组名称",
          "Acquisition group within the H5 file"
        ],
        [
          "force_recompute_seg",
          "bool",
          "False",
          "放弃可复用的分割缓存，重新预测。",
          "Bypass embedded segmentation tagged with pingu_source=auto_segmentation. Original and imported masks remain eligible."
        ],
        [
          "ignore_embedded_segmentation",
          "bool",
          "False",
          "忽略文件自带分割，以便显式导入或重算掩膜。",
          "Ignore source H5 segmentation while retaining image/velocity input. Use to test a fresh segmentation path."
        ],
        [
          "dual_venc_mode",
          "str",
          "'dv'",
          "双 VENC 的输入选择。lv 低编码，hv 高编码，dv 联合重建。None 沿用输入选择，未指定时采用 DV。",
          "Select `lv`, `hv` or `dv` for dual-VENC H5. None preserves an explicit input selection or defaults to DV."
        ],
        [
          "reuse_existing_corr",
          "bool",
          "False",
          "允许复用已有的背景场校正",
          "Allow reuse of the existing correction"
        ],
        [
          "preserve_source_sigma",
          "bool",
          "False",
          "保留从源数据得到的速度离散度",
          "Keep the velocity dispersion from source data"
        ],
        [
          "parameter_overrides",
          "dict",
          "None",
          "显式覆盖的输入标定参数",
          "Overrides for input metadata"
        ],
        [
          "include_joint_magnitude",
          "bool",
          "False",
          "保留联合推理所需的幅度数据",
          "Retain magnitude data for joint inference"
        ],
        [
          "correction_exclusion",
          "array",
          "None",
          "拟合背景场时要排除的体素",
          "Voxels excluded from the background fit"
        ]
      ],
      "needs": []
    },
    "load_input_data": {
      "name": "load_input_data",
      "module": "pingu.algorithms.data",
      "public": false,
      "code": "from pingu.case_types import BackgroundPhaseCorrectionConfig\nfrom pingu.algorithms.data import load_input_data\n\nloaded = load_input_data(\n    \"demo_data.h5\",\n    correction_config=BackgroundPhaseCorrectionConfig(write_cache=False),\n)\nprint(loaded.flow.shape)",
      "signature": "load_input_data(input_source, correction_config=None, progress_callback=None, force_recompute_seg=False, ignore_embedded_segmentation=False, dual_venc_mode='dv', dicom_backend='dicom2h5', dicom_h5_dir='', reuse_existing_corr=False, preserve_source_sigma=False, parameter_overrides=None, include_joint_magnitude=False, correction_exclusion=None)",
      "params": [
        [
          "input_source",
          "str / InputCase",
          null,
          "输入路径或已解析的病例",
          "Input path or resolved case"
        ],
        [
          "correction_config",
          "BackgroundPhaseCorrectionConfig",
          "None",
          "背景相位校正配置",
          "Background phase correction settings"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ],
        [
          "force_recompute_seg",
          "bool",
          "False",
          "放弃可复用的分割缓存，重新预测。",
          "Bypass embedded segmentation tagged with pingu_source=auto_segmentation. Original and imported masks remain eligible."
        ],
        [
          "ignore_embedded_segmentation",
          "bool",
          "False",
          "忽略文件自带分割，以便显式导入或重算掩膜。",
          "Ignore source H5 segmentation while retaining image/velocity input. Use to test a fresh segmentation path."
        ],
        [
          "dual_venc_mode",
          "str",
          "'dv'",
          "双 VENC 的输入选择。lv 低编码，hv 高编码，dv 联合重建。None 沿用输入选择，未指定时采用 DV。",
          "Select `lv`, `hv` or `dv` for dual-VENC H5. None preserves an explicit input selection or defaults to DV."
        ],
        [
          "dicom_backend",
          "str",
          "'dicom2h5'",
          "选择把 DICOM 序列组装为可分析速度场的转换后端。",
          "Compatibility setting: DICOM directories always convert through Dicom2H5. Legacy API/config native values migrate to dicom2h5."
        ],
        [
          "dicom_h5_dir",
          "str",
          "''",
          "指定 DICOM 转换生成的 H5 保存目录。",
          "Directory for converted DICOM acquisitions. Empty uses output_dir/_dicom_h5. Matching PINGU conversions may be reopened."
        ],
        [
          "reuse_existing_corr",
          "bool",
          "False",
          "允许复用已有的背景场校正",
          "Allow reuse of the existing correction"
        ],
        [
          "preserve_source_sigma",
          "bool",
          "False",
          "保留从源数据得到的速度离散度",
          "Keep the velocity dispersion from source data"
        ],
        [
          "parameter_overrides",
          "dict",
          "None",
          "显式覆盖的输入标定参数",
          "Overrides for input metadata"
        ],
        [
          "include_joint_magnitude",
          "bool",
          "False",
          "保留联合推理所需的幅度数据",
          "Retain magnitude data for joint inference"
        ],
        [
          "correction_exclusion",
          "array",
          "None",
          "拟合背景场时要排除的体素",
          "Voxels excluded from the background fit"
        ]
      ],
      "needs": []
    },
    "resolve_input_case": {
      "name": "resolve_input_case",
      "module": "pingu.algorithms.data",
      "public": false,
      "code": "from pingu.algorithms.data import resolve_input_case\n\ncase = resolve_input_case(\"demo_data.h5\")",
      "signature": "resolve_input_case(input_source, dicom_backend='dicom2h5', dicom_h5_dir='')",
      "params": [
        [
          "input_source",
          "str / InputCase",
          null,
          "输入路径或已解析的病例",
          "Input path or resolved case"
        ],
        [
          "dicom_backend",
          "str",
          "'dicom2h5'",
          "选择把 DICOM 序列组装为可分析速度场的转换后端。",
          "Compatibility setting: DICOM directories always convert through Dicom2H5. Legacy API/config native values migrate to dicom2h5."
        ],
        [
          "dicom_h5_dir",
          "str",
          "''",
          "指定 DICOM 转换生成的 H5 保存目录。",
          "Directory for converted DICOM acquisitions. Empty uses output_dir/_dicom_h5. Matching PINGU conversions may be reopened."
        ]
      ],
      "needs": []
    }
  }
});
