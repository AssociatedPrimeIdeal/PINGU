Object.assign(data.purposes,{
  "algorithms.flow.cuda._temporal_kernel": [
    "准备时间积分的 GPU 内核",
    "Prepare the temporal integration kernel"
  ],
  "algorithms.flow.cuda._kernel": [
    "准备空间追踪内核",
    "Prepare a spatial tracing kernel"
  ],
  "algorithms.flow.cuda.trace_sampled_volume": [
    "在采样体积内追踪轨迹",
    "Trace trajectories through a sampled volume"
  ],
  "algorithms.flow.display._point_subset": [
    "选择需要显示的点",
    "Select points for display"
  ],
  "algorithms.flow.display.clip_flow_lines": [
    "裁剪流动轨迹",
    "Clip flow trajectories"
  ],
  "algorithms.flow.display.trace_planar_streamlines": [
    "在切片平面内追踪二维流线",
    "Trace 2D streamlines in a slice"
  ],
  "algorithms.flow.display.trace_planar_streamlines.direction": [
    "确定积分方向",
    "Choose an integration direction"
  ],
  "algorithms.flow.display.trace_planar_streamlines.integrate": [
    "执行平面内速度积分",
    "Integrate in-plane velocities"
  ],
  "algorithms.flow.display.project_streamline_slab": [
    "把切片附近的三维流线投影到平面",
    "Project streamlines in a slab onto the slice"
  ],
  "algorithms.flow.streamlines.streamline_inputs_available": [
    "检查生成流线所需的输入",
    "Check inputs for streamline tracing"
  ],
  "algorithms.flow.streamlines._spatial": [
    "提取空间网格信息",
    "Read spatial grid information"
  ],
  "algorithms.flow.streamlines.phase_mask": [
    "取得指定时相的掩膜",
    "Retrieve the mask for one phase"
  ],
  "algorithms.flow.streamlines.volume_seed_domain": [
    "确定体积播种区域",
    "Define the volume seeding region"
  ],
  "algorithms.flow.streamlines.points_in_volume": [
    "判断种子点是否在体积内",
    "Test points for inclusion in a volume"
  ],
  "algorithms.flow.streamlines._grid_chunks": [
    "分块遍历网格",
    "Iterate over grid blocks"
  ],
  "algorithms.flow.streamlines.volume_seed_points": [
    "在体积内生成种子点",
    "Generate seeds inside a volume"
  ],
  "algorithms.flow.streamlines.plane_basis": [
    "计算切面的局部坐标轴",
    "Calculate the local plane basis"
  ],
  "algorithms.flow.streamlines.plane_seed_points": [
    "在切面内生成种子点",
    "Generate seeds on a plane"
  ],
  "algorithms.flow.streamlines.plane_seed_points.build": [
    "构建一组切面种子",
    "Build a set of plane seeds"
  ],
  "algorithms.flow.streamlines.automatic_streamline_clim": [
    "由速度分布确定流线色标范围",
    "Choose velocity color limits from streamline speeds"
  ],
  "algorithms.flow.streamlines._set_streamline_velocity_scalar": [
    "将速度值设置为流线颜色数据",
    "Assign speed values for streamline coloring"
  ],
  "algorithms.flow.streamlines.generate_seed_points": [
    "根据播种区域生成追踪起点",
    "Generate starting positions for streamline tracing"
  ],
  "algorithms.flow.streamlines._crop_vector_domain_to_mask": [
    "按掩膜裁剪速度场的计算范围",
    "Crop the velocity field to the mask"
  ],
  "algorithms.flow.streamlines.generate_streamlines_at_t": [
    "在一个心动时相内沿局部速度方向生成流线",
    "Trace streamlines in a single velocity frame",
    "用于观察某一时刻的空间流向。需要跟踪粒子随时间的运动时，选 `generate_pathlines_from_plane_at_t`。",
    "Use for instantaneous flow directions. For particle motion across phases use `generate_pathlines_from_plane_at_t`."
  ],
  "algorithms.flow.streamlines.generate_streamlines_at_t.finish": [
    "整理流线追踪结果",
    "Collect streamline results"
  ],
  "algorithms.flow.streamlines._plane_seeds": [
    "获取当前切面的种子点",
    "Retrieve seeds for the current plane"
  ],
  "algorithms.flow.streamlines.generate_streamlines_from_plane_at_t": [
    "从指定切面追踪当前时相的流线",
    "Trace streamlines from a plane at one phase"
  ],
  "core.models.StreamlineParams.render_tube_radius": [
    "计算渲染管线的半径",
    "Determine the displayed tube radius"
  ],
  "core.models.StreamlineParams.to_dict": [
    "将流线和路径线设置整理为字典",
    "Export streamline settings"
  ],
  "core.models.StreamlineParams.from_dict": [
    "从字典恢复流线和路径线设置",
    "Restore streamline settings"
  ],
  "core.models.StreamlineParams.from_dict.optional_step": [
    "判断步骤是否可选",
    "Check whether a step is optional"
  ],
  "core.models.Workspace.clear_streamlines": [
    "清空已生成的流线",
    "Clear streamlines"
  ],
  "core.models.Workspace.clear_plane_streamlines": [
    "清除从切面生成的流线",
    "Clear plane-seeded streamlines"
  ],
  "core.pipeline.PipelineEngine._step_generate_streamlines": [
    "追踪当前时相中速度场的流线",
    "Trace 3D streamlines"
  ],
  "core.pipeline.PipelineEngine._step_plane_streamlines": [
    "以切面为起点生成流线",
    "Trace streamlines from a plane"
  ],
  "ui.app.MainWindow._on_plane_streamlines_step": [
    "执行切面流线生成步骤",
    "Trace streamlines from planes"
  ],
  "ui.display.streamline_jobs.streamline_segmentation": [
    "取得流线所用分割",
    "Retrieve streamline segmentation"
  ],
  "ui.display.streamline_jobs.streamline_phase_mask": [
    "取得当前时相的流线掩膜",
    "Get the phase-specific mask"
  ],
  "ui.display.streamline_jobs._context": [
    "准备流线计算环境",
    "Prepare the tracing context"
  ],
  "ui.display.streamline_jobs.streamline_arguments": [
    "整理流线计算参数",
    "Collect tracing arguments"
  ],
  "ui.display.streamline_jobs._MeshTask.__init__": [
    "初始化流线后台任务",
    "Initialize a background task"
  ],
  "ui.display.streamline_jobs._MeshTask.run": [
    "执行流线计算",
    "Compute streamline geometry"
  ],
  "ui.display.streamline_jobs.StreamlineRequests.__init__": [
    "初始化流线任务管理器",
    "Initialize streamline scheduling"
  ],
  "ui.display.streamline_jobs.StreamlineRequests.invalidate": [
    "使流线缓存失效",
    "Invalidate cached streamlines"
  ],
  "ui.display.streamline_jobs.StreamlineRequests.cache_is_current": [
    "检查流线缓存是否对应当前设置",
    "Check cache validity"
  ],
  "ui.display.streamline_jobs.StreamlineRequests.adopt_current_cache": [
    "接收当前流线缓存",
    "Adopt the current cache"
  ],
  "ui.display.streamline_jobs.StreamlineRequests.request": [
    "提交流线计算请求",
    "Submit a tracing request"
  ],
  "ui.display.streamline_jobs.StreamlineRequests._start": [
    "启动流线计算",
    "Start tracing"
  ],
  "ui.display.streamline_jobs.StreamlineRequests._finish": [
    "收集流线计算结果",
    "Collect tracing results"
  ],
  "ui.display.streamline_jobs.streamline_requests": [
    "整理待处理的流线请求",
    "List pending requests"
  ],
  "ui.display.streamline_jobs.streamline_requests.release": [
    "释放流线任务资源",
    "Release task resources"
  ],
  "ui.viewer.SceneController._trace_streamline_cycle": [
    "追踪一个心动周期的流线",
    "Trace streamlines across a cycle"
  ],
  "ui.viewer.SceneController._trace_streamline_cycle.trace": [
    "追踪当前时相的流线",
    "Trace one cardiac phase"
  ],
  "ui.viewer.SceneController._get_streamline_mesh": [
    "读取流线网格",
    "Retrieve streamline geometry"
  ],
  "ui.viewer.SceneController._streamline_mesh_ready": [
    "接收已计算的流线网格",
    "Receive computed streamlines"
  ],
  "ui.viewer.SceneController.trigger_streamlines": [
    "启动流线生成",
    "Start streamline generation"
  ],
  "ui.viewer.SceneController.trigger_plane_streamlines": [
    "启动指定切面的流线生成",
    "Trace plane-seeded streamlines"
  ],
  "ui.viewer.SceneController.clear_streamlines": [
    "清空三维流线",
    "Clear streamlines"
  ],
  "ui.viewer.SceneController.clear_plane_streamlines": [
    "清除切面播种的流线",
    "Clear plane-seeded streamlines"
  ]
});
