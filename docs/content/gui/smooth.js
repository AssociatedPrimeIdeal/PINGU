handbook.gui({
  "topic": [
    "smooth",
    2,
    "中心线平滑",
    "Centerline smoothing",
    [
      "skeleton"
    ],
    [
      "中心线与切面 · planes.json"
    ],
    "默认按弧长每 0.5 mm 重采样。由距离变换估计局部管腔半径 r，沿路径平滑半径后，在左右各 2r 的窗口做加权二次拟合。默认限制移动量为 0.15r，并检查移动轨迹留在原血管组内。端点和分叉位置固定。",
    "The default resamples paths at 0.5 mm arc-length intervals. A distance transform estimates local lumen radius r. After smoothing the radius profile, a weighted quadratic fit uses a 2r half-window. The default movement cap is 0.15r and the displacement must stay inside the source vessel group. Endpoints and junction coordinates stay fixed.",
    "平滑方向参与切面法向计算。血管急弯附近若切面偏斜，比较原始及平滑中心线，查看采样间距、半窗口和最大位移，再生成切面。",
    "The smoothed tangent affects plane orientation. If a plane tilts unexpectedly near a bend, compare the raw and smoothed paths, review sample spacing, half-window and displacement cap, and regenerate the planes."
  ],
  "settings": {
    "entry": [
      "Centerline & Planes → 右击 Place planes → Advanced → Path smoothing",
      "Centerline & Planes → Right-click Place planes → Advanced → Path smoothing"
    ],
    "options": [
      [
        "Path smoothing",
        "Radius adaptive",
        "默认按局部管腔半径平滑。可选 Savitzky–Golay 或 None（仅插值）。",
        "Smooth using the local vessel radius. Choose Savitzky–Golay for the legacy fit or None for interpolation only."
      ],
      [
        "Half-window / lumen radius",
        "2",
        "从每个采样点沿中心线向两侧各取指定倍数的局部半径。",
        "Set the window on either side of a sample in units of local lumen radius."
      ],
      [
        "Maximum displacement / radius",
        "0.15",
        "限制单点移动距离。局部半径为 10 mm 时，默认最多移动 1.5 mm。",
        "Limit how far a point can move. At a local radius of 10 mm, the default cap is 1.5 mm."
      ],
      [
        "Physical sample spacing (mm)",
        "0.5 mm",
        "沿中心线的采样间距，与切面间距独立。",
        "Set the spacing between centerline samples independently of plane spacing."
      ],
      [
        "Radius smoothing scale (mm)",
        "3 mm",
        "平滑沿线的半径变化。设为 0 关闭。",
        "Smooth the radius profile along the path. Set to 0 to disable."
      ],
      [
        "Fit backend",
        "Auto (CPU for paths)",
        "Auto 默认在 CPU 上拟合。选择 GPU with CPU fallback 时优先使用 GPU。",
        "Auto uses the CPU. Select GPU with CPU fallback to try the GPU first."
      ],
      [
        "Legacy SG window / Legacy SG order",
        "15 / 2",
        "仅对 Savitzky–Golay 生效，分别设置窗口长度和多项式阶数。",
        "Set window length and polynomial order for Savitzky–Golay only."
      ],
      [
        "Path interpolation factor",
        "10",
        "控制 Savitzky–Golay 和 None 模式的路径插值密度。",
        "Set interpolation density for Savitzky–Golay and None."
      ]
    ],
    "result": [
      "重新布面时用路径切线确定法向。半径自适应保留端点，限制拟合点移出原血管组。缺少分割参考时仅重采样。",
      "Plane placement derives normals from path tangents. Adaptive fitting fixes endpoints and limits movement outside the source vessel group. Without a segmentation reference, it only resamples."
    ],
    "configs": [
      "planes"
    ],
    "image": "aorta-smooth",
    "links": [
      "placement",
      "flow"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1,
        2,
        4
      ],
      "title": [
        "选择平滑方法与位移上限",
        "Set smoothing and displacement"
      ],
      "usage": [
        "提取骨架后，PINGU 会在布面前平滑中心线。",
        "PINGU smooths the centerlines after skeleton extraction and before plane placement."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        7
      ],
      "title": [
        "调整路径采样密度",
        "Adjust path sampling density"
      ],
      "usage": [
        "在半径自适应模式下减小 `Physical sample spacing (mm)`。切面间距由布面规则单独指定。",
        "Reduce `Physical sample spacing (mm)` in radius-adaptive mode. Placement rules control plane spacing separately."
      ],
      "path": ""
    },
    {
      "options": [
        6
      ],
      "title": [
        "复用旧版平滑参数",
        "Reuse legacy smoothing settings"
      ],
      "usage": [
        "选择 `Savitzky-Golay (legacy)` 后，`Legacy SG window` 和 `Legacy SG order` 才参与拟合。",
        "Choose `Savitzky-Golay (legacy)` to apply `Legacy SG window` and `Legacy SG order`."
      ],
      "path": ""
    },
    {
      "options": [
        5
      ],
      "title": [
        "选择拟合设备",
        "Choose the fitting device"
      ],
      "usage": [
        "`Auto` 使用 CPU。要尝试 GPU 拟合，选择 `GPU with CPU fallback`。",
        "`Auto` uses the CPU. Choose `GPU with CPU fallback` to try GPU fitting."
      ],
      "path": ""
    }
  ],
  "figures": {
    "smooth/0": [
      [
        "gui/plane1",
        800,
        489,
        [
          [
            8,
            118,
            784,
            33,
            "选择平滑方法",
            "Choose smoothing method"
          ],
          [
            8,
            153,
            784,
            39,
            "按半径设置窗口",
            "Scale the window by radius"
          ],
          [
            8,
            194,
            784,
            39,
            "限制最大位移",
            "Limit displacement"
          ]
        ]
      ]
    ],
    "smooth/3": [
      [
        "gui/plane1",
        800,
        489,
        [
          [
            8,
            235,
            784,
            39,
            "设置采样步长",
            "Set sampling step"
          ],
          [
            8,
            276,
            784,
            39,
            "设置半径平滑尺度",
            "Set radius smoothing"
          ],
          [
            8,
            352,
            784,
            39,
            "设置路径插值倍数",
            "Set path interpolation"
          ]
        ]
      ]
    ],
    "smooth/6": [
      [
        "gui/legacy1",
        800,
        372,
        [
          [
            8,
            118,
            784,
            33,
            "选择 Savitzky–Golay",
            "Select Savitzky–Golay"
          ],
          [
            8,
            153,
            784,
            39,
            "设置窗口大小",
            "Set smoothing window"
          ],
          [
            8,
            194,
            784,
            39,
            "设置多项式阶数",
            "Choose polynomial order"
          ]
        ]
      ]
    ],
    "smooth/5": [
      [
        "gui/plane1",
        800,
        489,
        [
          [
            8,
            317,
            784,
            33,
            "选择拟合设备",
            "Select fitting backend"
          ]
        ]
      ]
    ]
  },
  "fields": [
    [
      "平滑算法",
      "planes.smoothing_method",
      "--path-smoothing",
      "检查平滑对切面方向的影响时，固定布面规则，分别生成平滑和未平滑的结果。",
      "To evaluate the effect on plane orientation, keep the placement rules fixed and generate results with and without smoothing."
    ],
    [
      "拟合半窗口",
      "planes.smoothing_radius_factor",
      "--path-smoothing-radius-factor",
      "局部半径为 4 mm、系数为 2 时，在远离端点的位置沿中心线向两侧各取 8 mm。",
      "With a local radius of 4 mm and a factor of 2, the window extends 8 mm along the path on each side away from the endpoints."
    ],
    [
      "最大位移",
      "planes.smoothing_max_displacement_ratio",
      "--path-smoothing-max-displacement-ratio",
      "例如局部半径为 10 mm、比例为 0.15 时，单点最多移动 1.5 mm，管腔边界可进一步限制位移。",
      "At a local radius of 10 mm and a ratio of 0.15, a point can move at most 1.5 mm, and the lumen boundary can constrain it further."
    ],
    [
      "重采样间距",
      "planes.smoothing_sample_step_mm",
      "--path-smoothing-step-mm",
      "需要更密地描述弯曲段时可减小该值，若要增加切面数量则需调整布面规则。",
      "Reduce this value to sample a bend more densely. Use the placement rules to increase the number of planes."
    ],
    [
      "半径平滑尺度",
      "planes.smoothing_radius_sigma_mm",
      "--path-smoothing-radius-sigma-mm",
      "局部管径估计起伏明显时，增大尺度可使邻近点的拟合窗口变化更平缓。",
      "If radius estimates fluctuate along a vessel, increase this scale to make the fitting window vary more gradually."
    ],
    [
      "拟合设备",
      "planes.smoothing_backend",
      "--path-smoothing-backend",
      "比较 CPU 与 GPU 拟合速度时，请检查实际使用的设备，GPU 失败后程序会转回 CPU。",
      "Check the device actually used for timing comparisons because an unsuccessful GPU fit falls back to the CPU."
    ],
    [
      "SG 窗口与阶数",
      "planes.smoothing_window | planes.smoothing_polyorder",
      "",
      "短路径上若可用奇数窗口不大于多项式阶数，程序保留插值后的坐标。",
      "On a short path, the interpolated coordinates are retained if the available odd window length does not exceed the polynomial order."
    ],
    [
      "路径插值倍数",
      "planes.inter_time",
      "",
      "复现旧版 SG 结果时需同时核对插值倍数和窗口长度，两者共同决定拟合所用的点数。",
      "Check both the interpolation factor and window length when reproducing a legacy SG fit because together they determine the sample count."
    ]
  ],
  "details": {
    "name": "Path smoothing",
    "summary": [
      "骨架处理完成后，PINGU 会平滑中心线，再放置切面。",
      "After processing the skeleton, PINGU smooths the centerlines before placing planes."
    ],
    "path": "Centerline & Planes → Actions → Step parameters → Generate Planes → Advanced → Path smoothing",
    "output": [
      "平滑后的中心线。`plane_qc.json` 的 `path_smoothing` 记录全局平滑设置。",
      "Smoothed centerlines. The `path_smoothing` entry in `plane_qc.json` records the shared settings."
    ],
    "params": [
      [
        "平滑方法",
        "enum",
        "path_smoothing_method"
      ],
      [
        "拟合半窗口",
        "float",
        "path_smoothing_radius_factor"
      ],
      [
        "最大位移",
        "float",
        "path_smoothing_max_displacement_ratio"
      ],
      [
        "重采样间距",
        "float",
        "path_smoothing_sample_step_mm"
      ],
      [
        "半径平滑尺度",
        "float",
        "path_smoothing_radius_sigma_mm"
      ],
      [
        "拟合设备",
        "enum",
        "path_smoothing_backend"
      ],
      [
        "SG 窗口与多项式阶数",
        "int / int",
        ""
      ],
      [
        "路径插值倍数",
        "int",
        ""
      ]
    ],
    "returns": [
      "在 summary[\"plane_qc\"][\"path_smoothing\"] 中查看平滑设置。",
      "Read the smoothing settings in summary[\"plane_qc\"][\"path_smoothing\"]."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    path_smoothing_method=\"radius_adaptive\",\n    path_smoothing_max_displacement_ratio=0.15,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)",
    "call": "PINGUConfig.from_config_dir(\n    path_smoothing_method=\"radius_adaptive\",\n    path_smoothing_max_displacement_ratio=0.15\n)"
  },
  "methods": [
    {
      "title": [
        "局部拟合与曲率",
        "Local fitting and curvature"
      ],
      "body": [
        "按弧长重采样后，默认算法用局部管腔半径确定拟合范围。弯曲血管的切向随后决定切面方向。与原路径叠加时，同时检查曲线是否越过内侧壁以及分叉位置是否固定。可选 Savitzky–Golay 方法在滑动窗口中对坐标做局部多项式拟合，该文献适用于此选项。",
        "The default fit uses local lumen radius to choose its neighborhood after arc-length resampling. The resulting tangent controls plane orientation. Overlay the original path to check both the inner wall of a bend and fixed junctions. The optional Savitzky–Golay method fits local polynomials to coordinates over a moving window."
      ]
    }
  ]
});
