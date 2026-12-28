handbook.python({
  "topic": "videos",
  "examples": [
    [
      "render_qc_pathline_video",
      "导出已有粒子轨迹的旋转视频",
      "MP4 文件路径。无可用轨迹时返回 None。",
      "Path to the MP4 file, or None if no tracks are available."
    ],
    [
      "render_streamlines_video",
      "渲染流线视频",
      "输出视频路径",
      "Video path"
    ],
    [
      "render_plane_rotation_video",
      "渲染切面旋转视频",
      "输出视频路径",
      "Video path"
    ]
  ],
  "step": null,
  "functions": {
    "render_qc_pathline_video": {
      "name": "render_qc_pathline_video",
      "module": "pingu.rendering.qc_videos",
      "public": false,
      "code": "from pingu.rendering.qc_videos import render_qc_pathline_video\n\nvideo = render_qc_pathline_video(ws, \"./videos\", fps=10, pathline_interpolation=3)",
      "signature": "render_qc_pathline_video(ws, out_dir, *, fps=12, smoothing_iteration=80, view='iso', distance_scale=1.5, rotate=True, rotation_frames=180, elevation_deg=10.0, time_repeat=3, window_size=None, pathline_interpolation=1)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "out_dir",
          "str",
          null,
          "导出目录",
          "Output directory"
        ],
        [
          "fps",
          "int",
          "12",
          "基础帧率（帧/秒）",
          "Base frame rate in frames per second"
        ],
        [
          "smoothing_iteration",
          "int",
          "80",
          "表面平滑的迭代次数",
          "Number of surface smoothing iterations"
        ],
        [
          "view",
          "str",
          "'iso'",
          "相机的初始视角",
          "Initial camera view"
        ],
        [
          "distance_scale",
          "float",
          "1.5",
          "相机视距的倍数",
          "Scale the camera distance"
        ],
        [
          "rotate",
          "bool",
          "True",
          "导出过程中是否旋转相机",
          "Rotate the camera during export"
        ],
        [
          "rotation_frames",
          "int",
          "180",
          "旋转视频的帧数",
          "Frame count for a rotation"
        ],
        [
          "elevation_deg",
          "float",
          "10.0",
          "相机仰角（度）",
          "Camera elevation in degrees"
        ],
        [
          "time_repeat",
          "int",
          "3",
          "每个路径线时间采样点连续显示的帧数，含插值采样点",
          "Consecutive video frames per pathline time sample, including interpolated samples"
        ],
        [
          "window_size",
          "tuple",
          "None",
          "画面宽、高（像素）",
          "Frame width and height in pixels"
        ],
        [
          "pathline_interpolation",
          "int",
          "1",
          "仅用于导出，1 关闭，2–8 为每期采样数",
          "Export only, 1 disables interpolation, 2 to 8 samples per phase"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "render_streamlines_video": {
      "name": "render_streamlines_video",
      "module": "pingu.rendering.videos",
      "public": false,
      "code": "from pingu.rendering.videos import render_streamlines_video\n\nresult = render_streamlines_video(ws, out_dir)",
      "signature": "render_streamlines_video(ws, out_dir, fps=24, smoothing_iteration=200, view='iso', distance_scale=1.0, streamline_clim=None, streamline_bar_cfg=None, show_scalar_bar=True, rotate=False, rotation_frames=None, elevation_deg=None, time_repeat=1, window_size=None, capture_review=False)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "out_dir",
          "str",
          null,
          "导出目录",
          "Output directory"
        ],
        [
          "fps",
          "int",
          "24",
          "基础帧率（帧/秒）",
          "Base frame rate in frames per second"
        ],
        [
          "smoothing_iteration",
          "int",
          "200",
          "表面平滑的迭代次数",
          "Number of surface smoothing iterations"
        ],
        [
          "view",
          "str",
          "'iso'",
          "相机的初始视角",
          "Initial camera view"
        ],
        [
          "distance_scale",
          "float",
          "1.0",
          "相机视距的倍数",
          "Scale the camera distance"
        ],
        [
          "streamline_clim",
          "tuple",
          "None",
          "流速颜色标尺范围",
          "Speed color limits"
        ],
        [
          "streamline_bar_cfg",
          "dict",
          "None",
          "渲染参数配置",
          "Rendering settings"
        ],
        [
          "show_scalar_bar",
          "bool",
          "True",
          "显示颜色标尺",
          "Show the color scale"
        ],
        [
          "rotate",
          "bool",
          "False",
          "导出过程中是否旋转相机",
          "Rotate the camera during export"
        ],
        [
          "rotation_frames",
          "int",
          "None",
          "旋转视频的帧数",
          "Frame count for a rotation"
        ],
        [
          "elevation_deg",
          "float",
          "None",
          "相机仰角（度）",
          "Camera elevation in degrees"
        ],
        [
          "time_repeat",
          "int",
          "1",
          "每个心动时相连续显示的帧数",
          "Consecutive video frames per cardiac phase"
        ],
        [
          "window_size",
          "tuple",
          "None",
          "画面宽、高（像素）",
          "Frame width and height in pixels"
        ],
        [
          "capture_review",
          "bool",
          "False",
          "记录供复核的中间结果",
          "Capture intermediate data for review"
        ]
      ],
      "needs": [
        "ws",
        "out_dir"
      ]
    },
    "render_plane_rotation_video": {
      "name": "render_plane_rotation_video",
      "module": "pingu.rendering.videos",
      "public": false,
      "code": "from pingu.rendering.videos import render_plane_rotation_video\n\nresult = render_plane_rotation_video(ws, out_dir)",
      "signature": "render_plane_rotation_video(ws, out_dir, fps=24, n_frames=180, smoothing_iteration=200, elevation_deg=0.0, distance_scale=1.0, add_plane_idx=True, add_path_idx=False, plane_video_cfg=None, window_size=None)",
      "params": [
        [
          "ws",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "out_dir",
          "str",
          null,
          "导出目录",
          "Output directory"
        ],
        [
          "fps",
          "int",
          "24",
          "基础帧率（帧/秒）",
          "Base frame rate in frames per second"
        ],
        [
          "n_frames",
          "int",
          "180",
          "旋转视频的帧数",
          "Frame count for a rotation"
        ],
        [
          "smoothing_iteration",
          "int",
          "200",
          "表面平滑的迭代次数",
          "Number of surface smoothing iterations"
        ],
        [
          "elevation_deg",
          "float",
          "0.0",
          "相机仰角（度）",
          "Camera elevation in degrees"
        ],
        [
          "distance_scale",
          "float",
          "1.0",
          "相机视距的倍数",
          "Scale the camera distance"
        ],
        [
          "add_plane_idx",
          "bool",
          "True",
          "在切面视频标注切面编号。",
          "Show plane numbers in the plane video."
        ],
        [
          "add_path_idx",
          "bool",
          "False",
          "在切面视频标注对应路径编号。",
          "Annotate the owning path index in plane-video labels."
        ],
        [
          "plane_video_cfg",
          "dict",
          "None",
          "渲染参数配置",
          "Rendering settings"
        ],
        [
          "window_size",
          "tuple",
          "None",
          "画面宽、高（像素）",
          "Frame width and height in pixels"
        ]
      ],
      "needs": [
        "ws",
        "out_dir"
      ]
    }
  }
});
