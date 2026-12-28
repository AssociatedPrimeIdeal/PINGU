Object.assign(data.purposes,{
  "rendering.content.content_label": [
    "获取当前图层的显示名称",
    "Choose a layer label"
  ],
  "rendering.content.available_content_keys": [
    "列出可渲染的物理量",
    "List renderable quantities"
  ],
  "rendering.content.ScalarContentSource.__init__": [
    "初始化渲染内容管理器",
    "Initialize rendering content"
  ],
  "rendering.content.ScalarContentSource._cached": [
    "复用已生成的显示数据",
    "Reuse cached data"
  ],
  "rendering.content.ScalarContentSource._get_volume_shape": [
    "取得体数据的网格尺寸",
    "Read volume dimensions"
  ],
  "rendering.content.ScalarContentSource._get_resolution": [
    "取得显示网格的空间分辨率",
    "Read display resolution"
  ],
  "rendering.content.ScalarContentSource._scene_style": [
    "确定当前场景样式",
    "Resolve scene style"
  ],
  "rendering.content.ScalarContentSource.frame_source_key": [
    "取得当前帧所用数据的标识",
    "Identify the frame source"
  ],
  "rendering.content.ScalarContentSource._get_wss_volume": [
    "读取壁面剪切应力体数据",
    "Retrieve the WSS volume"
  ],
  "rendering.content.ScalarContentSource._get_wss_volume._build": [
    "构建 WSS 显示数据",
    "Prepare WSS display data"
  ],
  "rendering.content.ScalarContentSource._get_tke_volume": [
    "读取湍流动能体数据",
    "Retrieve the TKE volume"
  ],
  "rendering.content.ScalarContentSource._get_tke_volume._build": [
    "构建 TKE 显示数据",
    "Prepare TKE display data"
  ],
  "rendering.content.ScalarContentSource._get_tke_volume._build~222": [
    "准备当前物理量的体数据",
    "Build the selected volume"
  ],
  "rendering.content.ScalarContentSource._get_relative_pressure_volume": [
    "取得相对压力体数据",
    "Retrieve relative pressure"
  ],
  "rendering.content.ScalarContentSource._get_relative_pressure_volume._build": [
    "准备相对压力显示数据",
    "Prepare relative pressure data"
  ],
  "rendering.content.ScalarContentSource._get_pressure_gradient_volume": [
    "取得压力梯度体数据",
    "Retrieve the pressure gradient"
  ],
  "rendering.content.ScalarContentSource._get_vortex_volume": [
    "取得涡旋指标体数据",
    "Retrieve vortex data"
  ],
  "rendering.content.ScalarContentSource.scalar_volume": [
    "按指标和时相取得标量场",
    "Retrieve a scalar field by phase"
  ],
  "rendering.datasets.tke_display_mesh": [
    "生成 TKE 显示网格",
    "Create a TKE mesh"
  ],
  "rendering.datasets.display_support_surface": [
    "生成用于显示的支持表面",
    "Build the display support surface"
  ],
  "rendering.datasets.sample_display_field": [
    "在显示网格上采样原始物理场",
    "Sample a field for display"
  ],
  "rendering.datasets.active_wrap_mesh": [
    "获取当前包裹区域网格",
    "Retrieve the wrapped region mesh"
  ],
  "rendering.datasets.noise_display_points": [
    "提取噪声区域的显示点",
    "Locate displayed noise voxels"
  ],
  "rendering.datasets.metric_display_source_key": [
    "生成指标显示缓存的来源标识",
    "Identify a metric’s display source"
  ],
  "rendering.datasets._display_phase": [
    "选择显示时相",
    "Choose the displayed phase"
  ],
  "rendering.datasets._display_smoothing_operator": [
    "准备显示网格平滑算子",
    "Prepare surface smoothing"
  ],
  "rendering.datasets._smooth_display_values": [
    "平滑用于显示的数值",
    "Smooth displayed values"
  ],
  "rendering.datasets.metric_display_mesh": [
    "生成物理量显示网格",
    "Build a metric display mesh"
  ],
  "rendering.jobs.export_videos_in_process": [
    "在独立进程中导出视频",
    "Export videos in another process"
  ],
  "rendering.jobs.video_outputs": [
    "确定各类视频输出文件",
    "Resolve video output paths"
  ],
  "rendering.jobs.video_jobs": [
    "按请求创建视频任务",
    "Create video export jobs"
  ],
  "rendering.jobs._render_request": [
    "提交一个渲染请求",
    "Submit a rendering request"
  ],
  "rendering.jobs._render_request.emit": [
    "发出视频任务通知",
    "Send an export notification"
  ],
  "rendering.jobs._render_request.frame_progress": [
    "更新视频帧进度",
    "Report frame progress"
  ],
  "rendering.qc_videos._field_at": [
    "提取给定时相的物理场",
    "Read a field at one phase"
  ],
  "rendering.qc_videos.render_qc_field_video": [
    "导出质控用物理场视频",
    "Render a time-resolved field video for QC"
  ],
  "rendering.qc_videos.render_qc_field_video.frames": [
    "逐帧生成物理场画面",
    "Generate field frames"
  ],
  "rendering.qc_videos.render_qc_pathline_video": [
    "用已有粒子轨迹生成质控视频",
    "Render a review video from existing particle tracks"
  ],
  "rendering.qc_videos.render_qc_pathline_video.frames": [
    "逐帧生成路径线画面",
    "Generate pathline frames"
  ],
  "rendering.style.render_style_settings": [
    "读取渲染样式配置",
    "Read rendering preferences"
  ],
  "rendering.style.group_wireframe_color": [
    "确定分组线框颜色",
    "Choose group wireframe colors"
  ],
  "rendering.style.configured_metric_style": [
    "读取已配置的指标样式",
    "Read configured metric styles"
  ],
  "rendering.style.metric_colormap": [
    "选择物理量颜色映射",
    "Choose the metric colormap"
  ],
  "rendering.style.rounded_display_clim": [
    "把色标上下限整理为易读数值",
    "Round display limits"
  ],
  "rendering.style.foreground_color": [
    "根据背景选择前景颜色",
    "Choose a contrasting foreground"
  ],
  "rendering.style.configure_plotter": [
    "应用绘图窗口设置",
    "Configure the plotter"
  ],
  "rendering.style.plane_display_size": [
    "确定切面在场景中的显示大小",
    "Determine plane display size"
  ],
  "rendering.style.surface_style": [
    "设置血管表面样式",
    "Choose a surface style"
  ],
  "rendering.style.scene_object": [
    "查找场景对象",
    "Find a scene object"
  ],
  "rendering.style.pcmra_colormap": [
    "选取 PC-MRA 色图",
    "Choose the PC-MRA colormap"
  ],
  "rendering.style.metric_style": [
    "设置物理量显示方式",
    "Style a metric layer"
  ],
  "rendering.style.scalar_bar_args": [
    "生成色标绘制参数",
    "Prepare color bar settings"
  ],
  "rendering.style.render_font_file": [
    "选择渲染所用字体文件",
    "Locate the rendering font"
  ],
  "rendering.style.style_scalar_bar": [
    "调整色标文字和外观",
    "Style the color bar"
  ],
  "rendering.style.wss_display_surface": [
    "准备 WSS 显示表面",
    "Prepare a WSS surface"
  ],
  "rendering.style.wss_scalar_range": [
    "确定 WSS 数值范围",
    "Determine the WSS range"
  ],
  "rendering.style.metric_volume_kwargs": [
    "准备体渲染参数",
    "Prepare volume rendering options"
  ],
  "rendering.style.apply_metric_volume_opacity": [
    "设置体渲染透明度",
    "Set volume opacity"
  ],
  "rendering.style.metric_clim": [
    "确定当前物理量的色标范围",
    "Determine metric color limits"
  ],
  "rendering.style.VideoOverlay.__init__": [
    "初始化渲染文字控件",
    "Initialize video annotations"
  ],
  "rendering.style.VideoOverlay._add_text": [
    "在画面中添加文字",
    "Add text to the frame"
  ],
  "rendering.style.VideoOverlay.update": [
    "更新画面中的文字",
    "Update overlay text"
  ],
  "rendering.videos._offscreen_mode": [
    "检查是否使用离屏渲染",
    "Check for offscreen rendering"
  ],
  "rendering.videos._path_polydata": [
    "把路径点转换为线网格",
    "Convert paths to line geometry"
  ],
  "rendering.videos._plane_mesh": [
    "构建切面网格",
    "Build a plane mesh"
  ],
  "rendering.videos._video_background": [
    "选择视频背景色",
    "Choose the video background"
  ],
  "rendering.videos._ensure_offscreen": [
    "准备离屏渲染环境",
    "Prepare offscreen rendering"
  ],
  "rendering.videos._make_plotter": [
    "创建视频绘图窗口",
    "Create a video plotter"
  ],
  "rendering.videos._resolve_window_size": [
    "确定导出分辨率",
    "Determine output resolution"
  ],
  "rendering.videos._scalar_bar_mesh_kwargs": [
    "准备网格和色标参数",
    "Prepare mesh and color bar options"
  ],
  "rendering.videos._add_context_surfaces": [
    "添加作为解剖参照的表面",
    "Add anatomical reference surfaces"
  ],
  "rendering.videos._write_video": [
    "将各帧写入视频文件",
    "Write video frames"
  ],
  "rendering.videos._stream_video": [
    "按帧输出渲染结果",
    "Stream frames to the encoder"
  ],
  "rendering.videos._stream_video.decorate": [
    "包装逐帧渲染函数",
    "Wrap the frame renderer"
  ],
  "rendering.videos._stream_video.decorate.render": [
    "渲染当前视频任务",
    "Render the current video"
  ],
  "rendering.videos._surface_center_radius": [
    "计算表面的中心和包围半径",
    "Find surface center and radius"
  ],
  "rendering.videos._resolve_view": [
    "确定相机观察方向",
    "Determine viewing direction"
  ],
  "rendering.videos._camera_from_scene": [
    "从现有场景读取相机状态",
    "Read scene camera settings"
  ],
  "rendering.videos._orbit_camera": [
    "让相机绕目标旋转",
    "Orbit the camera"
  ],
  "rendering.videos._camera_from_view": [
    "按视角预设设置相机",
    "Apply a camera preset"
  ],
  "rendering.videos.pathline_video_factor": [
    "读取路径线视频时间插值倍数",
    "Read pathline interpolation factor"
  ],
  "rendering.videos._time_index": [
    "把视频帧映射到心动时相",
    "Map frames to cardiac phases"
  ],
  "rendering.videos._time_and_azimuth": [
    "计算帧对应的时间和旋转角",
    "Calculate frame time and azimuth"
  ],
  "rendering.videos._build_union_surface": [
    "构建所有血管的联合表面",
    "Build a combined vessel surface"
  ],
  "rendering.videos._build_group_surfaces": [
    "分别提取各组血管表面",
    "Build surfaces by vessel group"
  ],
  "rendering.videos._path_group_name": [
    "取得当前路径的血管组名称",
    "Identify the path group"
  ],
  "rendering.videos._path_color": [
    "取得路径颜色",
    "Choose a path color"
  ],
  "rendering.videos._plane_group_name": [
    "取得切面对应的血管组",
    "Identify the plane group"
  ],
  "rendering.videos._plane_video_style": [
    "取得切面视频的渲染方式",
    "Choose a plane rendering style"
  ],
  "rendering.videos._plane_label_style": [
    "设置切面标签文字样式",
    "Style plane labels"
  ],
  "rendering.videos.render_plane_rotation_video": [
    "渲染展示切面布局的旋转视频",
    "Render a rotating view of the measurement planes"
  ],
  "rendering.videos.render_wss_video": [
    "按时相渲染 WSS 视频",
    "Render WSS over time"
  ],
  "rendering.videos._streamline_speed_max": [
    "计算流线速度的显示上限",
    "Find maximum streamline speed"
  ],
  "rendering.videos._ensure_streamline_scalars": [
    "为流线补齐速度标量",
    "Attach speed values to streamlines"
  ],
  "rendering.videos.render_streamlines_video": [
    "渲染时变流线视频",
    "Render streamlines over time"
  ],
  "rendering.videos.render_streamlines_video._build_streamline": [
    "构建当前帧的流线",
    "Build streamlines for a frame"
  ],
  "rendering.videos._tke_max": [
    "确定 TKE 显示上限",
    "Determine the TKE maximum"
  ],
  "rendering.videos.render_tke_video": [
    "渲染湍流动能视频",
    "Render TKE over time"
  ],
  "rendering.videos._pressure_gradient_max": [
    "确定压力梯度显示上限",
    "Determine maximum pressure gradient"
  ],
  "rendering.videos._relative_pressure_max": [
    "确定相对压力显示上限",
    "Determine maximum relative pressure"
  ],
  "rendering.videos._pressure_frames": [
    "生成各时相的压力视频画面",
    "Generate pressure frames"
  ],
  "rendering.videos.render_pressure_gradient_video": [
    "渲染压力梯度视频",
    "Render pressure gradients"
  ],
  "rendering.videos.render_relative_pressure_video": [
    "渲染相对压力视频",
    "Render relative pressure"
  ],
  "rendering.videos.extract_frame": [
    "提取当前视频帧",
    "Extract a video frame"
  ],
  "ui.app.MainWindow._update_video_export_summary": [
    "把视频导出结果写入摘要",
    "Update video export results"
  ],
  "ui.app.MainWindow._prompt_video_export_options": [
    "打开视频导出选项",
    "Open video export settings"
  ],
  "ui.app.MainWindow._prompt_video_export_options._browse_dir": [
    "浏览并选择目录",
    "Choose a directory"
  ],
  "ui.app.MainWindow._on_export_videos": [
    "发起视频导出",
    "Start video export"
  ],
  "ui.app.MainWindow._on_export_videos.export": [
    "执行视频输出任务",
    "Export the video"
  ],
  "ui.display.video.CurrentViewVideoDialog.__init__": [
    "初始化视频设置窗口",
    "Initialize video settings"
  ],
  "ui.display.video.CurrentViewVideoDialog._update_motion": [
    "刷新运动设置",
    "Refresh camera motion controls"
  ],
  "ui.display.video.CurrentViewVideoDialog.motion_options": [
    "读取相机运动选项",
    "Read motion options"
  ],
  "ui.display.video.CurrentViewVideoDialog.output_resolution": [
    "计算视频输出分辨率",
    "Calculate output resolution"
  ],
  "ui.display.video.validate_resolution": [
    "检查输出分辨率",
    "Validate output resolution"
  ],
  "ui.display.video.MovieCapture.__init__": [
    "初始化视图帧采集",
    "Initialize frame capture"
  ],
  "ui.display.video.MovieCapture.image": [
    "读取当前视图画面",
    "Read the current view"
  ],
  "ui.display.video.MovieCapture.close": [
    "结束视频帧采集",
    "Finish frame capture"
  ],
  "ui.display.video.export_current_view": [
    "把当前视角导出为视频",
    "Export the current view as video"
  ],
  "ui.display.video.export_current_view.restore_camera": [
    "恢复导出前的相机",
    "Restore the original camera"
  ],
  "ui.display.video.export_current_view.turn": [
    "按帧旋转相机",
    "Rotate the camera between frames"
  ],
  "ui.panels.review.ReviewMixin._on_generate_qc_videos": [
    "开始生成质控视频",
    "Generate QC videos"
  ],
  "ui.panels.review.ReviewMixin._on_generate_qc_videos.update_summary": [
    "更新视频导出摘要",
    "Update video export results"
  ],
  "ui.panels.review.ReviewMixin._on_export_current_view_video": [
    "导出当前视角的视频",
    "Export the current view"
  ],
  "ui.panels.review.ReviewMixin._on_export_current_view_video.update": [
    "更新当前视角导出进度",
    "Report export progress"
  ]
});
