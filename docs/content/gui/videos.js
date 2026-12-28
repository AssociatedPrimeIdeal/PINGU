handbook.gui({
  "topic": [
    "videos",
    5,
    "视频导出",
    "Video export",
    [
      "display",
      "reports"
    ],
    [
      "选择导出内容：数值、坐标、QC 视频或当前视图",
      "视频 · video_exporting.json",
      "按组覆盖视频样式"
    ],
    "指标视频按选中的系列和输出分辨率渲染。QC 视频基于已计算且有效的图层；当前三维视图导出保留相机、可见性、颜色及范围，以选定帧率编码。旋转视频根据角度与角速度确定时长，心动期在旋转过程中重复播放。",
    "Metric videos render selected available fields at the requested resolution. QC videos use current computed layers. Current-view export captures the camera, visibility, colors and ranges at the chosen frame rate. Rotation angle and angular speed determine orbit duration while cardiac phases repeat.",
    "要指定运动轴，选屏幕竖直/水平或患者 LR、AP、FH。比较视频时记录 FPS、周期数、色域和方向标。PWV 的主要输出是曲线与表格。",
    "Choose a screen axis or patient LR, AP or FH for rotation. Record FPS, cycles, color limits and orientation when comparing videos. PWV is principally a curve and table output."
  ],
  "settings": {
    "entry": [
      "Review & Export → Current 3D View / Rotating 3D View / Metric Videos / QC Videos (MP4)…",
      "Review & Export → Current 3D View / Rotating 3D View / Metric Videos / QC Videos (MP4)…"
    ],
    "options": [
      [
        "Camera",
        "—",
        "Current 3D View 默认固定相机。Rotating 3D View 从当前视角旋转。两者都保留可见图层和色阶。",
        "Current 3D View defaults to a fixed camera. Rotating 3D View orbits from the current viewpoint. Both retain visible layers and color limits."
      ],
      [
        "Frames per second",
        "Timeline FPS",
        "当前视图取时间轴帧率，可设 0.1–120 fps。帧率不改变采集时相或 RR。",
        "Current-view capture inherits the timeline rate, adjustable from 0.1 to 120 fps. Phase timing and RR are unchanged."
      ],
      [
        "Cardiac cycles",
        "3",
        "固定视角下从当前时相起记录 1–100 个周期，默认每个时相一帧。",
        "For a fixed camera, record 1–100 cycles from the displayed phase, one frame per phase by default."
      ],
      [
        "Rotation axis",
        "Screen vertical",
        "按初始画面垂直轴、水平轴或患者 LR、AP、FH 轴旋转。",
        "Rotate about the initial screen vertical or horizontal axis, or a patient LR, AP or FH axis."
      ],
      [
        "Angle / Rotation speed",
        "360° / 30°/s",
        "旋转角度 1–3600°，角速度 1–360°/s。旋转期间循环播放时相。",
        "Set the orbit angle (1–3600°) and rate (1–360°/s). Phases repeat over the orbit."
      ],
      [
        "Direction",
        "Forward",
        "Reverse 仅反转相机旋向，保留时相顺序。",
        "Reverse changes the orbit direction while preserving phase order."
      ],
      [
        "Resolution",
        "1920 × 1080",
        "可用当前视图尺寸、1080p、1440p、4K 或自定义宽高。奇数边长补一像素。",
        "Use the view size, 1080p, 1440p, 4K or custom dimensions. Odd dimensions receive one padding pixel."
      ],
      [
        "Hide lower-left orientation marker",
        "Off",
        "隐藏导出画面左下角的方向标记。",
        "Hide the orientation marker in the exported frames."
      ],
      [
        "Metric Videos (MP4)…",
        "—",
        "按切面、WSS、TKE、压力梯度、流线分别导出。独立渲染参数见 `video_exporting.json`。",
        "Export plane, WSS, TKE, pressure-gradient or streamline videos separately. Rendering uses `video_exporting.json`."
      ],
      [
        "QC Videos (MP4)…",
        "—",
        "按当前可用结果生成报告视频。",
        "Generate report clips from the available results."
      ],
      [
        "Interpolate pathlines",
        "Off · 3×",
        "仅在导出当前视图、旋转视图或 QC 路径线视频时可选。勾选后设为 2–8 倍。3 倍时在每两个采集时相之间沿原轨迹补两个位置，编码帧率也提高到 3 倍，播放速度不变。其他图层保留当前采集时相。",
        "Optional for current-view, rotating-view and QC pathline videos. Choose 2×–8×. At 3×, add two positions per interval along each recorded track and triple the encoded FPS to preserve playback speed. Other layers keep the current native phase."
      ]
    ],
    "result": [
      "当前视图导出为 `current_view_cycle.mp4` 或 `current_view_rotation.mp4`，可在保存时改名。",
      "Current-view filenames default to `current_view_cycle.mp4` and `current_view_rotation.mp4`."
    ],
    "groups": {
      "0": [
        "当前视图与旋转视图",
        "Current and rotating views"
      ],
      "8": [
        "独立渲染",
        "Separate renders"
      ]
    },
    "configs": [
      "video_exporting",
      "render_style",
      "colorbar"
    ],
    "image": "walk/review",
    "links": []
  },
  "sections": [
    {
      "options": [
        0,
        1,
        2
      ],
      "title": [
        "录制当前视角",
        "Record the current view"
      ],
      "usage": [
        "选择 `Current 3D View`，用 `Cardiac cycles` 设置周期数。帧率只改变播放速度。",
        "Select `Current 3D View` and set `Cardiac cycles`. Frame rate controls playback speed."
      ],
      "path": "Review & Export → Current 3D View (MP4)…"
    },
    {
      "options": [
        10
      ],
      "title": [
        "导出路径线插值视频",
        "Interpolate pathlines on export"
      ],
      "usage": [
        "在三维视图中显示路径线，选 `Current 3D View` 或 `Rotating 3D View`。勾选 `Interpolate pathlines` 后可调倍率。导出 `QC Videos` 时，此项仅影响已有的路径线。",
        "Show a pathline layer and choose `Current 3D View` or `Rotating 3D View`. Enable `Interpolate pathlines` and choose a factor. In `QC Videos`, the option affects only recorded pathlines."
      ],
      "path": "Review & Export → Current 3D View (MP4)… → Export only"
    },
    {
      "options": [
        3,
        4,
        5
      ],
      "title": [
        "设置相机旋转",
        "Set camera rotation"
      ],
      "usage": [
        "在 `Rotating 3D View` 中将 `Direction` 设为 `Reverse`，相机反向旋转，时相仍按原顺序播放。",
        "In `Rotating 3D View`, set `Direction` to `Reverse`. Only the camera changes direction."
      ],
      "path": "Review & Export → Rotating 3D View (MP4)…"
    },
    {
      "options": [
        6,
        7
      ],
      "title": [
        "设置分辨率与方向标记",
        "Set resolution and orientation marker"
      ],
      "usage": [
        "在 `Resolution` 中选择预设或输入宽高。左下角方向标记可单独隐藏。",
        "Choose a preset in `Resolution` or enter the width and height. You can hide the lower-left orientation marker separately."
      ],
      "path": ""
    },
    {
      "options": [
        8
      ],
      "title": [
        "导出指标视频",
        "Export metric videos"
      ],
      "usage": [
        "选择要渲染的指标和输出目录。",
        "Choose the metrics to render and the output folder."
      ],
      "path": "Review & Export → Metric Videos (MP4)…"
    },
    {
      "options": [
        9
      ],
      "title": [
        "生成质控视频",
        "Generate QC videos"
      ],
      "usage": [
        "用当前病例已有的计算结果生成质控视频。",
        "Use the results already computed for the case."
      ],
      "path": "Review & Export → QC Videos (MP4)…"
    }
  ],
  "figures": {
    "videos/0": [
      [
        "gui/fixedvideo",
        485,
        320,
        [
          [
            8,
            91,
            469,
            33,
            "选择固定视角",
            "Choose a fixed camera"
          ],
          [
            8,
            9,
            469,
            39,
            "设定帧率",
            "Set frame rate"
          ],
          [
            8,
            50,
            469,
            39,
            "设置心动周期数",
            "Set cardiac cycles"
          ]
        ]
      ]
    ],
    "videos/10": [
      [
        "gui/samplevideo",
        484,
        370,
        [
          [
            131,
            58,
            152,
            22,
            "仅为导出启用插值",
            "Enable export interpolation"
          ],
          [
            285,
            50,
            111,
            39,
            "设置每期采样数",
            "Set samples per phase"
          ],
          [
            5,
            167,
            434,
            22,
            "核对时长、帧数和帧率",
            "Check duration, frames and FPS"
          ]
        ]
      ]
    ],
    "videos/3": [
      [
        "gui/rotvideo",
        480,
        450,
        [
          [
            8,
            125,
            464,
            33,
            "选择旋转轴",
            "Choose rotation axis"
          ],
          [
            8,
            160,
            464,
            79,
            "设置角度和速度",
            "Set angle and speed"
          ],
          [
            8,
            241,
            464,
            33,
            "指定旋转方向",
            "Set rotation direction"
          ]
        ]
      ]
    ],
    "videos/6": [
      [
        "gui/rotvideo",
        480,
        450,
        [
          [
            8,
            324,
            464,
            33,
            "设置导出分辨率",
            "Select resolution"
          ],
          [
            9,
            300,
            462,
            22,
            "隐藏左下角方向标记",
            "Hide orientation marker"
          ]
        ]
      ]
    ],
    "videos/8": [
      [
        "walk/review",
        250,
        346,
        [
          [
            4,
            220,
            240,
            34,
            "导出指标视频",
            "Export metric videos"
          ]
        ]
      ]
    ],
    "videos/9": [
      [
        "walk/review",
        250,
        346,
        [
          [
            4,
            308,
            241,
            35,
            "生成质控视频",
            "Generate QC videos"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Current 3D View / Rotating 3D View",
    "summary": [
      "录制当前三维视图，或导出指标和质控视频。",
      "Record the current 3D view or export metric and QC videos."
    ],
    "path": "Review & Export → Current 3D View (MP4)… / Rotating 3D View (MP4)…",
    "output": [
      "当前视图录制为 MP4，保存时可修改目录和文件名。",
      "The current view is recorded as an MP4 file. Choose the folder and filename when saving."
    ],
    "params": [
      [
        "相机模式",
        "enum",
        ""
      ],
      [
        "播放帧率",
        "float",
        ""
      ],
      [
        "心动周期数",
        "int",
        ""
      ],
      [
        "旋转轴",
        "enum",
        ""
      ],
      [
        "旋转角度与角速度",
        "float / float",
        ""
      ],
      [
        "旋转方向",
        "enum",
        ""
      ],
      [
        "视频分辨率",
        "enum / int × 2",
        ""
      ],
      [
        "隐藏左下角方向标记",
        "bool",
        ""
      ],
      [
        "导出指标视频",
        "action",
        "requested_videos"
      ],
      [
        "生成质控视频",
        "action",
        ""
      ],
      [
        "路径线时间插值",
        "bool / int",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_videos=[\"plane\", \"streamlines\"],\n    fps=10,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "帧率与时相映射",
        "Frame rate and cardiac phases"
      ],
      "body": [
        "帧率控制播放时间，心动期来自采集。转台视频还改变相机角度。比较两个期相的血流或颜色时，尽量固定相机和色阶，并核对屏幕所示期相；提高导出帧率不会增加实际采样的心动期。",
        "Frame rate controls playback time, while cardiac phases come from acquisition. An orbit also changes the camera angle. When comparing flow across phases, hold the camera and color range fixed and check the displayed phase. Increasing export frame rate adds no acquired cardiac samples."
      ]
    }
  ]
});
