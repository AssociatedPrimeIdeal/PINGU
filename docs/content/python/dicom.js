handbook.python({
  "topic": "dicom",
  "examples": [
    [
      "preview_dicom_input",
      "预览 DICOM 采集",
      "可选采集信息列表",
      "Acquisition descriptions"
    ],
    [
      "convert_dicom_input",
      "转换 DICOM 数据",
      "转换后的病例列表",
      "Converted input cases"
    ],
    [
      "collect_input_cases",
      "收集输入病例",
      "InputCase 列表",
      "List of input cases"
    ]
  ],
  "step": null,
  "functions": {
    "preview_dicom_input": {
      "name": "preview_dicom_input",
      "module": "pingu.algorithms.data.dicom",
      "public": false,
      "code": "from pingu.algorithms.data.dicom import preview_dicom_input\n\npreview = preview_dicom_input(\"./dicom\")",
      "signature": "preview_dicom_input(dicom_directory, progress_callback=None)",
      "params": [
        [
          "dicom_directory",
          "str",
          null,
          "DICOM 采集目录",
          "Directory holding a DICOM acquisition"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ]
      ],
      "needs": []
    },
    "convert_dicom_input": {
      "name": "convert_dicom_input",
      "module": "pingu.algorithms.data.dicom",
      "public": false,
      "code": "from pingu.algorithms.data.dicom import convert_dicom_input\n\ncases = convert_dicom_input(\"./dicom\", \"./converted.h5\")",
      "signature": "convert_dicom_input(dicom_directory, output_h5, progress_callback=None)",
      "params": [
        [
          "dicom_directory",
          "str",
          null,
          "DICOM 采集目录",
          "Directory holding a DICOM acquisition"
        ],
        [
          "output_h5",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "progress_callback",
          "Callable",
          "None",
          "接收进度信息的回调函数",
          "Callback for progress updates"
        ]
      ],
      "needs": []
    },
    "collect_input_cases": {
      "name": "collect_input_cases",
      "module": "pingu.algorithms.data",
      "public": false,
      "code": "from pingu.algorithms.data import collect_input_cases\n\ncases = collect_input_cases([\"demo_data.h5\"])",
      "signature": "collect_input_cases(inputs, dicom_backend='dicom2h5', dicom_h5_dir='')",
      "params": [
        [
          "inputs",
          "sequence",
          null,
          "输入文件或目录列表",
          "Input files or directories"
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
