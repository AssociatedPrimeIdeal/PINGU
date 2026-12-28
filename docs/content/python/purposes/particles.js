Object.assign(data.purposes,{
  "algorithms.flow.cuda.trace_temporal_pathlines": [
    "在 GPU 上跨时相追踪粒子",
    "Trace particle paths across phases on the GPU"
  ],
  "algorithms.flow.display.sampled_pathline": [
    "截取指定时刻可见的粒子轨迹",
    "Clip a particle track at the display time"
  ],
  "algorithms.flow.display.pathline_fixed_color": [
    "确定路径线的固定颜色",
    "Select a fixed pathline color"
  ],
  "algorithms.flow.display._particle_sphere": [
    "生成球形粒子几何",
    "Create a spherical particle"
  ],
  "algorithms.flow.display.pathline_surface": [
    "生成当前画面所需的粒子表面",
    "Build the particle surface for this frame"
  ],
  "algorithms.flow.display.pathline_render_kwargs": [
    "整理路径线渲染参数",
    "Assemble pathline rendering options"
  ],
  "algorithms.flow.display.pathline_color_style": [
    "设置粒子与尾迹的颜色规则",
    "Choose colors for particles and trails"
  ],
  "algorithms.flow.display._pathline_seed_subset": [
    "筛选用于路径线的种子点",
    "Select pathline seeds"
  ],
  "algorithms.flow.display._particle_arrow": [
    "构建箭头形粒子",
    "Construct an arrow-shaped particle"
  ],
  "algorithms.flow.display._arrow_particle_heads": [
    "生成粒子前端的方向箭头",
    "Create directional arrowheads"
  ],
  "algorithms.flow.display._with_tracked_lifetime": [
    "记录粒子被追踪的时长",
    "Record particle tracking duration"
  ],
  "algorithms.flow.display.pathline_display": [
    "按当前时间生成可显示的路径线",
    "Clip particle trajectories to the display time"
  ],
  "algorithms.flow.display.limit_polyline_length": [
    "按最大长度截断折线",
    "Limit polyline length"
  ],
  "algorithms.flow.streamlines._validate_pathline_inputs": [
    "检查路径线的输入数据",
    "Check inputs for particle tracing"
  ],
  "algorithms.flow.streamlines._coerce_pathline_seeds": [
    "统一粒子种子点坐标格式",
    "Normalize particle seed coordinates"
  ],
  "algorithms.flow.streamlines._TemporalVelocitySource.__init__": [
    "初始化时变速度场采样器",
    "Initialize the temporal velocity sampler"
  ],
  "algorithms.flow.streamlines._TemporalVelocitySource.cache_all_phases": [
    "缓存各心动时相的速度场",
    "Cache velocity fields for all phases"
  ],
  "algorithms.flow.streamlines._TemporalVelocitySource.peak_speed": [
    "查找峰值速度",
    "Find peak speed"
  ],
  "algorithms.flow.streamlines._TemporalVelocitySource.sample": [
    "按时间和位置插值速度",
    "Interpolate velocity in space and time"
  ],
  "algorithms.flow.streamlines.create_pathline_temporal_source": [
    "准备跨时相追踪使用的速度场",
    "Prepare a time-varying velocity field for particle tracing"
  ],
  "algorithms.flow.streamlines._particle_samples_to_polydata": [
    "把粒子采样点转换为轨迹网格",
    "Convert particle samples to trajectory geometry"
  ],
  "algorithms.flow.streamlines.pathline_prefix_at_phase": [
    "截取截至当前时相的轨迹",
    "Clip a trajectory at a cardiac phase"
  ],
  "algorithms.flow.streamlines.pathline_sample_times": [
    "生成粒子积分的采样时刻",
    "Generate particle sampling times"
  ],
  "algorithms.flow.streamlines._pathline_result": [
    "汇总粒子追踪结果",
    "Collect pathline results"
  ],
  "algorithms.flow.streamlines.generate_pathlines_from_plane_at_t": [
    "从切面释放粒子并跨心动时相追踪",
    "Seed particles on a plane and follow them across phases",
    "观察从同一截面出发的粒子如何随时变速度场移动。起始时相决定释放时刻。",
    "Use to follow particles released from the same cross-section in a time-varying velocity field. The initial phase sets the release time."
  ],
  "algorithms.flow.streamlines.generate_pathlines_from_plane_at_t.gpu_progress": [
    "汇报 GPU 粒子积分进度",
    "Report GPU integration progress"
  ],
  "core.models.pathline_categorical_color": [
    "为路径线选择分类颜色",
    "Select a categorical pathline color"
  ],
  "core.models.Workspace.clear_pathlines": [
    "清空已生成的路径线",
    "Clear pathlines"
  ],
  "core.models.Workspace.pathline_color_for_plane": [
    "取得指定切面的路径线颜色",
    "Read a plane’s pathline color"
  ],
  "core.models.Workspace.set_pathline_color_for_plane": [
    "修改指定切面的路径线颜色",
    "Set a plane’s pathline color"
  ],
  "ui.app.MainWindow._trigger_pathlines": [
    "按当前设置生成路径线",
    "Generate pathlines"
  ],
  "ui.app.MainWindow._refresh_automatic_pathline_colors": [
    "更新路径线的自动配色",
    "Refresh automatic pathline colors"
  ],
  "ui.app.MainWindow._select_pathline_for_plane": [
    "选择指定切面的路径线",
    "Select pathlines by plane"
  ],
  "ui.app.MainWindow._pathline_running_guard": [
    "检查是否已有粒子追踪任务",
    "Check for active particle tracking"
  ],
  "ui.app.MainWindow._start_pathline_task": [
    "启动粒子追踪",
    "Start particle tracking"
  ],
  "ui.app.MainWindow._on_pathline_progress": [
    "更新粒子追踪进度",
    "Update tracking progress"
  ],
  "ui.app.MainWindow._on_pathline_finished": [
    "将追踪完成的路径线加入场景",
    "Display completed particle tracks"
  ],
  "ui.app.MainWindow._on_pathline_failed": [
    "处理路径线计算失败",
    "Report tracking errors"
  ],
  "ui.app.MainWindow._cleanup_pathline_task": [
    "释放粒子追踪任务资源",
    "Release pathline task resources"
  ],
  "ui.app.MainWindow._set_pathline_color": [
    "设置路径线颜色",
    "Set pathline color"
  ],
  "ui.app.MainWindow._choose_pathline_color": [
    "选择路径线颜色",
    "Choose a pathline color"
  ],
  "ui.display.video.timed_pathlines": [
    "按视频时间截取路径线",
    "Sample pathlines at video times"
  ],
  "ui.display.video.PathlineVideoSampling.__init__": [
    "初始化视频参数控件",
    "Initialize temporal sampling controls"
  ],
  "ui.display.video.PathlineVideoSampling.value": [
    "读取视频参数值",
    "Read temporal sampling settings"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._set_fine_pathline_sampling": [
    "将路径线积分步长设为最小体素间距的一半",
    "Set the pathline integration step to half the smallest voxel spacing"
  ],
  "ui.panels.browser._parse_pathline_index": [
    "从对象标识提取路径线编号",
    "Parse a pathline index"
  ],
  "ui.viewer.SceneController.update_export_pathlines": [
    "渲染视频插值时刻的粒子轨迹",
    "Render interpolated pathlines for export"
  ],
  "ui.viewer.SceneController.prepared_report_pathlines": [
    "准备报告中的粒子轨迹",
    "Prepare report pathlines"
  ],
  "ui.viewer.SceneController._get_pathline_mesh": [
    "读取粒子路径线网格",
    "Retrieve pathline geometry"
  ],
  "ui.viewer.SceneController.trigger_pathlines": [
    "启动粒子路径线生成",
    "Start particle tracking"
  ],
  "ui.viewer.SceneController.clear_pathlines": [
    "移除粒子路径线",
    "Clear pathlines"
  ],
  "ui.workers._PathlineTaskWorker.__init__": [
    "准备路径线追踪任务",
    "Prepare particle tracking"
  ],
  "ui.workers._PathlineTaskWorker.run": [
    "在后台跨时相追踪粒子",
    "Trace particles in the background"
  ],
  "ui.workers._PathlineTaskWorker.run.progress": [
    "报告路径线追踪进度",
    "Report tracking progress"
  ]
});
