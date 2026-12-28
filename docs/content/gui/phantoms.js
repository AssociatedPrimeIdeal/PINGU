handbook.gui({
  "topic": [
    "phantoms",
    6,
    "体模验证",
    "Phantom validation",
    [
      "input",
      "flow"
    ],
    [
      "启动、选择病例与结果目录"
    ],
    "解析体模提供已知管腔与流场。六种构型包括两种圆管、椭圆、斜椭圆、同心环形管和 Womersley 搏动流，各有四种采样间距。用与采集网格匹配的独立参考值检查面积、速度、流量及可用的导数量。",
    "Analytic phantoms supply known lumens and flow fields. Two circular tubes, an ellipse, an oblique ellipse, an annulus and pulsatile Womersley flow are sampled at four spacings each. Independent discrete references matched to each grid support checks of area, velocity, flow and applicable derivatives.",
    "参考值须与离散网格、切面位置及正向一致。",
    "Match the reference grid, plane position and orientation."
  ],
  "settings": {
    "entry": [
      "源码目录 → data/scripts/ · File → Load H5 → Build Centerlines & Planes → Basic metrics",
      "Project root → data/scripts/ · File → Load H5 → Build Centerlines & Planes → Basic metrics"
    ],
    "options": [
      [
        "regenerate_all_phantoms.py",
        "data/phantoms",
        "生成 24 组刚性管道数据和动态管腔体模，使用 `--output` 指定新目录。",
        "Generate 24 rigid-tube cases and a moving lumen. Set a new destination with `--output`."
      ],
      [
        "generate_analytic_phantoms.py",
        "data/analytic_phantoms",
        "单独生成多分辨率解析体模。",
        "Generate the multiresolution analytic benchmark separately."
      ],
      [
        "pressure_benchmark.py",
        "data/pressure_phantoms",
        "以下选项仅用于双切面压差基准。默认只生成输入。",
        "The remaining options apply to the two-plane pressure benchmark. By default only inputs are generated."
      ],
      [
        "--kinds",
        "All",
        "选择 `stenosis`、`dilation`、`bend`、`pulsatile` 或 `straight`，可多选。",
        "Select one or more of `stenosis`, `dilation`, `bend`, `pulsatile` and `straight`."
      ],
      [
        "--cases",
        "0–44",
        "指定管径、倾角、偏移量组合编号，可同时传入多组。",
        "Select geometry indices for diameter, angle and offset combinations."
      ],
      [
        "--sampling",
        "noise",
        "`center` 在体素中心采样，`average` 取亚体素均值，`noise` 在均值上叠加噪声。",
        "`center` samples voxel centers, `average` averages subvoxels and `noise` adds noise to the average."
      ],
      [
        "--spacing / --mesh",
        "2.5 mm / 12",
        "体素间距 0.5–3 mm。参考网格参数至少为 3。",
        "Set voxel spacing from 0.5 to 3 mm and a reference mesh parameter of at least 3."
      ],
      [
        "--workers",
        "1",
        "设置并行任务数，下限为 1。",
        "Set the number of parallel workers, minimum 1."
      ],
      [
        "--measure / --measure-only",
        "Off / Off",
        "前者生成后测量，后者读取已有 `manifest.json` 直接测量。两者互斥。",
        "Generate and measure, or measure from an existing `manifest.json`. The flags are mutually exclusive."
      ]
    ],
    "result": [
      "比较 `plane_metrics.json` 与体模参考值时，匹配采样网格、切面位置及正向。",
      "Compare `plane_metrics.json` with the reference at matched sampling, plane position and orientation."
    ],
    "groups": {
      "0": [
        "生成脚本",
        "Generators"
      ],
      "3": [
        "压差体模参数",
        "Pressure benchmark settings"
      ]
    },
    "configs": [],
    "links": [
      "flow",
      "quality"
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
        "选择体模脚本",
        "Choose a phantom generator"
      ],
      "usage": [
        "`regenerate_all_phantoms.py` 生成管道和动态管腔体模。双切面压差验证使用 `pressure_benchmark.py`。",
        "Use `regenerate_all_phantoms.py` for tube and dynamic lumen phantoms. Use `pressure_benchmark.py` for two-plane pressure differences."
      ],
      "path": "data/scripts/"
    },
    {
      "options": [
        3,
        4,
        5,
        6
      ],
      "title": [
        "指定压差体模的几何与采样",
        "Set pressure phantom geometry and sampling"
      ],
      "usage": [
        "固定体模类型、病例编号和网格，分别用 `center`、`average` 或 `noise` 生成输入。",
        "Keep the phantom type, case number and grids fixed. Generate inputs with `center`, `average` or `noise`."
      ],
      "path": "data/scripts/pressure_benchmark.py"
    },
    {
      "options": [
        7,
        8
      ],
      "title": [
        "运行压差测量",
        "Run pressure measurements"
      ],
      "usage": [
        "用 `--measure-only` 读取已有的 `manifest.json`。首次生成后立即测量则用 `--measure`。",
        "Use `--measure-only` to read an existing `manifest.json`. To measure immediately after generation, use `--measure`."
      ],
      "path": "data/scripts/pressure_benchmark.py"
    }
  ],
  "figures": {
    "phantoms/0": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            4,
            259,
            33,
            "打开体模 H5",
            "Load a phantom H5"
          ]
        ]
      ],
      [
        "walk/planes",
        1712,
        972,
        [
          [
            264,
            82,
            220,
            46,
            "生成中心线与切面",
            "Build centerlines and planes"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "regenerate_all_phantoms.py / pressure_benchmark.py",
    "summary": [
      "生成体模数据，用参考值核对切面测量或压差。",
      "Generate phantom datasets and compare plane measurements or pressure differences with reference values."
    ],
    "path": "data/scripts/ → File → Load H5 → Build Centerlines & Planes → Basic metrics",
    "output": [
      "脚本生成 H5 体模，压差基准另写 `manifest.json`，执行测量后生成 `case_errors.csv`。",
      "The scripts generate H5 phantoms. The pressure benchmark also writes `manifest.json` and, after measurement, `case_errors.csv`."
    ],
    "params": [
      [
        "生成管道与动态管腔体模",
        "action",
        ""
      ],
      [
        "生成解析体模",
        "action",
        ""
      ],
      [
        "生成压差体模",
        "action",
        ""
      ],
      [
        "体模类型",
        "enum",
        ""
      ],
      [
        "几何组合编号",
        "int",
        ""
      ],
      [
        "采样方式",
        "enum",
        ""
      ],
      [
        "体素间距与参考网格",
        "float / int",
        ""
      ],
      [
        "并行进程数",
        "int",
        ""
      ],
      [
        "生成后测量与仅测量",
        "bool / bool",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "采样与估计误差",
        "Sampling and estimation errors"
      ],
      "body": [
        "先在同一离散网格上比较截面积、速度投影和流量，再看 WSS 或 PG 等导数量。斜切椭圆会检验面积权重和法向，窄管会检验壁面探针支持。同一连续解在粗、细网格上有不同的离散参考，比较时保留各自的体素间距。",
        "Compare area, projected velocity and flux on the same sampled grid before interpreting derivative metrics such as WSS or PG. An oblique ellipse exercises area weighting and plane orientation. A narrow tube tests wall-probe support. Retain each grid’s spacing when comparing its discrete reference with the underlying continuous solution."
      ]
    }
  ]
});
