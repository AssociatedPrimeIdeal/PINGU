Object.assign(data.purposes,{
  "algorithms.metrics.boundary.extend_tensor": [
    "延拓边界附近的张量场",
    "Extend tensor fields near boundaries"
  ],
  "algorithms.metrics.boundary.partial_volume": [
    "估计部分容积贡献",
    "Estimate partial-volume contributions"
  ],
  "algorithms.metrics.boundary.integration_samples": [
    "准备边界积分采样点",
    "Prepare boundary integration samples"
  ],
  "algorithms.metrics.plane_derived._nanpercentile_safe": [
    "忽略缺失值计算百分位数",
    "Calculate a percentile excluding missing values"
  ],
  "algorithms.metrics.plane_derived._weighted_mean": [
    "计算加权平均值",
    "Compute a weighted mean"
  ],
  "algorithms.metrics.plane_derived._append_summary": [
    "把汇总指标加入切面结果",
    "Append summary metrics to plane results"
  ],
  "algorithms.metrics.plane_derived._available_pressure_statistics": [
    "筛选可用的压力统计量",
    "Identify available pressure statistics"
  ],
  "algorithms.metrics.plane_derived._append_available_summary": [
    "加入已有的汇总指标",
    "Append available summary values"
  ],
  "algorithms.metrics.plane_derived._prepare_plane_tke": [
    "准备切面湍流动能数据",
    "Prepare TKE data for a plane"
  ],
  "algorithms.metrics.plane_derived.summarize_plane_derived_metrics": [
    "汇总切面上的派生指标",
    "Summarize derived metrics on a plane"
  ],
  "algorithms.metrics.plane_derived._augment_plane_metrics_serial": [
    "依次计算并补充各切面派生量",
    "Add derived measurements one plane at a time"
  ],
  "algorithms.metrics.plane_derived._augment_plane_metrics_serial.item": [
    "提取单个结果",
    "Retrieve an individual result"
  ],
  "algorithms.metrics.plane_derived._augment_plane_metrics_chunk": [
    "按切面分块补算派生量",
    "Calculate derived metrics for a block of planes"
  ],
  "algorithms.metrics.plane_derived.augment_plane_metrics_with_derived": [
    "把派生指标合并到切面测量结果",
    "Merge derived metrics with plane measurements"
  ],
  "algorithms.metrics.plane_derived.augment_plane_metrics_with_derived.calculate": [
    "计算当前切面的派生指标",
    "Calculate derived metrics for the current plane"
  ],
  "algorithms.metrics.planes.summarize_internal_consistency": [
    "比较分叉处各分支流量的一致性",
    "Compare flow rates across connected branches"
  ],
  "algorithms.metrics.planes.apply_internal_consistency_to_metrics": [
    "将流量一致性结果写入切面指标",
    "Attach flow consistency results to plane measurements"
  ],
  "algorithms.metrics.planes._prepare_noise_keep_mask": [
    "准备测量中允许保留的体素掩膜",
    "Prepare the mask of retained measurement voxels"
  ],
  "algorithms.metrics.planes.compute_plane_metrics": [
    "在切面内采样速度，计算各时相流量、速度与面积",
    "Measure flow rate, velocity and area at each cardiac phase",
    "指定切面中心、法向和分割后使用。按所选正方向计算带符号的净流量，分别积分正向和反向血流，得到每搏血量。",
    "Use after defining plane centers, normals and segmentation. The selected positive direction sets the sign of the net flow rate. Integrating forward and reverse flow separately gives the corresponding volumes per beat."
  ],
  "algorithms.metrics.planes._compute_single_plane_metric": [
    "测量一个切面的各心动时相",
    "Measure a single plane across cardiac phases"
  ],
  "algorithms.metrics.planes._compute_plane_metrics_process_chunk": [
    "在工作进程中测量一组切面",
    "Measure a group of planes in a worker process"
  ],
  "algorithms.metrics.planes._compute_plane_metrics_process_chunk.mark_progress": [
    "更新切面测量进度",
    "Update measurement progress"
  ],
  "algorithms.metrics.planes._measure_group": [
    "执行当前分组的切面测量",
    "Measure the current group of planes"
  ],
  "algorithms.metrics.planes._run_plane_metric_processes": [
    "调度多个进程完成切面测量",
    "Schedule plane measurements across processes"
  ],
  "algorithms.metrics.planes._run_plane_metric_processes.calculate": [
    "执行一份切面测量任务",
    "Run one measurement task"
  ],
  "algorithms.metrics.planes._plane_workload": [
    "估计切面测量的计算量",
    "Estimate measurement workload"
  ],
  "algorithms.metrics.planes._plane_seconds": [
    "估计给定进程数下的切面测量耗时",
    "Estimate measurement time for a worker count"
  ],
  "algorithms.metrics.planes.plane_metric_worker_count": [
    "根据任务量和资源确定测量进程数",
    "Choose a worker count based on workload and resources"
  ],
  "algorithms.metrics.planes.compute_plane_metrics_multithread": [
    "并行测量多个切面并汇总指标",
    "Measure multiple planes in parallel and combine the results"
  ],
  "algorithms.metrics.planes.measure_plane_set": [
    "按当前设置测量指定的切面集合",
    "Measure the specified set of planes"
  ],
  "algorithms.metrics.sampling.measure_fov_boundary_contact": [
    "测量切面轮廓与视野边界接触程度",
    "Measure contact with the field-of-view boundary"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__init__": [
    "初始化采样缓存",
    "Initialize a thread-local mesh cache"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.data": [
    "取得缓存数据",
    "Access the current thread’s data"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__getitem__": [
    "按键读取缓存项",
    "Retrieve a cached mesh"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__setitem__": [
    "写入缓存项",
    "Cache a mesh by key"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__delitem__": [
    "删除缓存项",
    "Remove a cached mesh"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__iter__": [
    "遍历缓存项",
    "Iterate over cached mesh keys"
  ],
  "algorithms.metrics.sampling._ThreadLocalMeshCache.__len__": [
    "统计缓存项数量",
    "Count cached meshes"
  ],
  "algorithms.metrics.sampling.PlaneSamplingContext.__init__": [
    "初始化切面采样所需资源",
    "Prepare plane sampling resources"
  ],
  "algorithms.metrics.sampling.PlaneSamplingContext.validate": [
    "检查切面采样数据",
    "Validate sampling inputs"
  ],
  "algorithms.metrics.sampling.PlaneSamplingContext.slice_cache": [
    "取得切片缓存",
    "Access the slice cache"
  ],
  "algorithms.metrics.sampling.PlaneSamplingContext.trim": [
    "回收多余的缓存项",
    "Trim the sampling cache"
  ],
  "algorithms.metrics.sampling.PlaneSamplingContext.close": [
    "释放切面采样资源",
    "Release plane sampling resources"
  ],
  "algorithms.metrics.sampling._target_label_for_plane": [
    "确定切面对应的目标血管标签",
    "Identify the vessel label for a plane"
  ],
  "algorithms.metrics.sampling._build_mask_phase_lookup": [
    "建立各时相掩膜的查找表",
    "Index masks by cardiac phase"
  ],
  "algorithms.metrics.sampling._build_plane_support_mesh": [
    "构建判断切面支持区域的网格",
    "Build a support mesh for plane placement"
  ],
  "algorithms.metrics.sampling._build_plane_support_mesh_cache": [
    "缓存切面支持区域的网格",
    "Cache support meshes by phase"
  ],
  "algorithms.metrics.sampling._add_labeled_plane_support_meshes": [
    "加入按血管标签区分的支持网格",
    "Add support meshes for individual labels"
  ],
  "algorithms.metrics.sampling.NativeFOVProbe.__init__": [
    "准备在原始图像网格上检查视野边界",
    "Prepare native-grid boundary checks"
  ],
  "algorithms.metrics.sampling.NativeFOVProbe._union": [
    "合并指定标签在各时相的占据区域",
    "Combine label regions across phases"
  ],
  "algorithms.metrics.sampling.NativeFOVProbe._union.present": [
    "查找指定标签或所有前景体素",
    "Identify the target label or foreground"
  ],
  "algorithms.metrics.sampling.NativeFOVProbe.measure": [
    "在原始采集网格上测量切面与视野边界的接触",
    "Measure plane contact with the native field of view"
  ],
  "algorithms.metrics.sampling.filter_planes_by_branch_support": [
    "按血管分支的覆盖情况筛选切面",
    "Filter planes by vessel branch coverage"
  ],
  "algorithms.metrics.sampling._build_plane_slice_region": [
    "构建切面的采样区域",
    "Define the plane sampling region"
  ],
  "algorithms.metrics.sampling._points_in_polygon": [
    "判断二维点是否位于多边形内",
    "Test point inclusion in a polygon"
  ],
  "algorithms.metrics.sampling._plane_roi_point_mask": [
    "生成切面 ROI 内采样点掩膜",
    "Identify sample points inside the plane ROI"
  ],
  "algorithms.metrics.sampling._build_plane_slice_spec": [
    "确定切面采样网格与坐标",
    "Define the plane sampling grid"
  ],
  "algorithms.metrics.sampling._get_cached_plane_slice_spec": [
    "复用已缓存的切面采样布局",
    "Reuse a cached sampling grid"
  ],
  "algorithms.metrics.sampling._resolve_plane_roi_frame": [
    "取得指定时相的切面轮廓",
    "Retrieve the plane contour for one phase"
  ],
  "algorithms.metrics.sampling._get_plane_metric_slice_spec": [
    "准备切面定量的采样布局",
    "Prepare the sampling grid for quantification"
  ],
  "algorithms.metrics.sampling._get_plane_metric_slice_spec.build": [
    "构建当前切面的采样布局",
    "Construct the plane sampling grid"
  ],
  "algorithms.metrics.sampling._get_plane_metric_slice_spec.interpolate": [
    "插值得到目标采样值",
    "Interpolate sample values"
  ],
  "algorithms.metrics.sampling._get_raw_plane_metric_slice_spec": [
    "取得原始网格上的切面采样布局",
    "Retrieve the native-grid sampling layout"
  ],
  "algorithms.metrics.sampling._plane_slice_point_mask": [
    "确定切面上参与采样的点",
    "Select points for plane sampling"
  ],
  "algorithms.metrics.sampling._sample_field_from_slice_spec": [
    "按切面布局采样物理场",
    "Sample a field using the plane grid"
  ],
  "algorithms.metrics.spatial_gradient._lumen_gradient": [
    "在管腔内计算梯度",
    "Calculate gradients within the lumen"
  ],
  "algorithms.metrics.spatial_gradient._lumen_gradient.shifted": [
    "按指定偏移移动网格数据",
    "Shift grid data by a specified offset"
  ],
  "algorithms.metrics.spatial_gradient._window_offsets": [
    "生成局部窗口中的体素偏移",
    "Generate offsets for a local window"
  ],
  "algorithms.metrics.spatial_gradient._wls_stencil": [
    "构建加权最小二乘差分模板",
    "Construct a weighted least-squares stencil"
  ],
  "algorithms.metrics.spatial_gradient._fit_groups": [
    "分组拟合局部梯度",
    "Fit local gradients by group"
  ],
  "algorithms.metrics.spatial_gradient._local_wls": [
    "用局部加权最小二乘估计梯度",
    "Estimate local gradients by weighted least squares"
  ],
  "algorithms.metrics.spatial_gradient._evaluate_stencils": [
    "使用差分模板计算导数",
    "Evaluate derivative stencils"
  ],
  "algorithms.metrics.spatial_gradient._adaptive_groups": [
    "组织自适应梯度计算的分组",
    "Group neighborhoods for adaptive fitting"
  ],
  "algorithms.metrics.spatial_gradient._adaptive": [
    "根据邻域调整梯度估计",
    "Adapt gradient estimation to local support"
  ],
  "algorithms.metrics.spatial_gradient._green_gauss": [
    "用 Green–Gauss 方法计算梯度",
    "Estimate gradients by the Green–Gauss method"
  ],
  "algorithms.metrics.spatial_gradient.select_spatial_gradient": [
    "选择空间梯度算法",
    "Select a spatial gradient method"
  ],
  "algorithms.metrics.spatial_gradient.SpatialDerivatives._support": [
    "确定可参与运算的邻域",
    "Determine valid neighboring voxels"
  ],
  "algorithms.metrics.spatial_gradient.SpatialDerivatives.gradient_support": [
    "确定梯度可用的邻域",
    "Determine support for gradient estimation"
  ],
  "algorithms.metrics.spatial_gradient.SpatialDerivatives.laplacian_support": [
    "确定拉普拉斯计算的邻域",
    "Determine support for the Laplacian"
  ],
  "algorithms.metrics.spatial_gradient._centered_laplacian": [
    "用中心差分计算拉普拉斯算子",
    "Compute the centered discrete Laplacian"
  ],
  "algorithms.metrics.spatial_gradient.spatial_derivatives": [
    "计算各方向的空间导数",
    "Calculate spatial derivatives"
  ],
  "algorithms.metrics.spatial_gradient.divergence_operator": [
    "组装散度算子",
    "Assemble the divergence operator"
  ],
  "algorithms.metrics.spatial_gradient.divergence_operator.append": [
    "向算子加入一个离散项",
    "Add a term to the discrete operator"
  ],
  "algorithms.metrics.support._ensure_mask4d": [
    "将掩膜整理为四维时相数据",
    "Normalize a mask to four dimensions"
  ],
  "algorithms.metrics.support._ensure_flow5d": [
    "将流速场整理为三维空间、时间和速度分量五个维度",
    "Arrange velocity by space, time and component"
  ],
  "algorithms.metrics.support._PlaneProcessToken.__init__": [
    "初始化并行测量进度管理器",
    "Initialize the worker cancellation token"
  ],
  "algorithms.metrics.support._PlaneProcessToken.check": [
    "检查当前测量任务",
    "Check for cancellation"
  ],
  "algorithms.metrics.support._mark_plane_process_progress": [
    "更新切面测量进程的进度",
    "Update plane worker progress"
  ],
  "algorithms.metrics.support._wait_plane_processes": [
    "等待并收集切面测量结果",
    "Wait for plane workers and collect results"
  ],
  "algorithms.metrics.support._wait_plane_processes.run": [
    "执行测量任务",
    "Run a measurement job"
  ],
  "algorithms.metrics.support._wait_plane_processes.emit_completion": [
    "发出测量完成通知",
    "Send a completion notification"
  ],
  "algorithms.metrics.support._wait_plane_processes.update": [
    "更新测量状态",
    "Update measurement status"
  ],
  "algorithms.metrics.volume.compute_derived_metrics": [
    "按请求计算可用的派生物理量",
    "Compute available derived metrics on request"
  ],
  "algorithms.metrics.volume.compute_derived_metrics.collect_pressure": [
    "收集已计算的压力结果",
    "Collect pressure results"
  ],
  "core.pipeline.PipelineEngine._compute_plane_metrics_internal": [
    "测量当前切面并更新结果",
    "Measure planes and update results"
  ],
  "core.pipeline.PipelineEngine._step_compute_plane_metrics": [
    "计算工作区中各切面的流量、速度和面积",
    "Measure workspace planes"
  ],
  "gradient_config.normalize_spatial_gradient": [
    "校验空间梯度计算配置",
    "Validate spatial gradient settings"
  ],
  "gradient_config.active_spatial_gradient": [
    "取得实际生效的空间梯度方法",
    "Identify the active gradient method"
  ],
  "ui.display.measurement_view.initialize_review": [
    "初始化测量复核视图",
    "Initialize measurement review"
  ],
  "ui.display.measurement_view._default_group_style": [
    "读取血管组的默认样式",
    "Read default group appearance"
  ],
  "ui.display.measurement_view.GroupAppearance.__init__": [
    "初始化测量视图状态",
    "Initialize group appearance settings"
  ],
  "ui.display.measurement_view.GroupAppearance.remember": [
    "记住当前复核设置",
    "Remember review preferences"
  ],
  "ui.display.measurement_view.GroupAppearance.sync": [
    "同步复核状态",
    "Synchronize review settings"
  ],
  "ui.display.measurement_view.style_generated_objects": [
    "为新生成的对象设置外观",
    "Style newly generated objects"
  ],
  "ui.display.measurement_view.compact_planes": [
    "精简切面显示",
    "Simplify plane display"
  ],
  "ui.display.measurement_view.review_group": [
    "切换要复核的血管组",
    "Switch review groups"
  ],
  "ui.panels.measurements.remember_unsampled_curves": [
    "记录缺少采样值的曲线",
    "Remember curves without samples"
  ],
  "ui.panels.measurements.previous_curve_metric": [
    "取得之前选择的曲线指标",
    "Retrieve the previous curve metric"
  ],
  "ui.panels.measurements.measurement_options": [
    "列出切面可选测量项",
    "List measurement choices"
  ],
  "ui.panels.measurements.measurement_unavailable_reason": [
    "说明当前指标无法显示的原因",
    "Explain unavailable measurements"
  ],
  "ui.panels.measurements.pinned_metric_keys": [
    "列出固定显示的指标",
    "List pinned metric identifiers"
  ],
  "ui.panels.measurements.pinned_metric_rows": [
    "生成固定指标显示行",
    "Build pinned metric rows"
  ],
  "ui.panels.measurements.MeasurementSummary.__init__": [
    "初始化测量详情区",
    "Initialize measurement details"
  ],
  "ui.panels.measurements.MeasurementSummary._label": [
    "创建指标文字标签",
    "Create a metric label"
  ],
  "ui.panels.measurements.MeasurementSummary.setText": [
    "设置指标文字",
    "Set metric text"
  ],
  "ui.panels.measurements.MeasurementSummary.text": [
    "读取指标文字",
    "Read metric text"
  ],
  "ui.panels.measurements.MeasurementSummary.set_measurement": [
    "设置当前测量结果",
    "Display a measurement"
  ],
  "ui.panels.measurements.MeasurementSummary._set_details": [
    "显示测量详情",
    "Show measurement details"
  ],
  "ui.panels.measurements.MeasurementSummary._toggle_details": [
    "展开或收起测量详情",
    "Toggle details"
  ],
  "ui.panels.measurements.MeasurementSummary.set_pinned_metrics": [
    "设置固定显示的指标",
    "Pin selected metrics"
  ],
  "ui.panels.measurements.consistency_rows": [
    "整理流量一致性数据行",
    "Prepare consistency rows"
  ],
  "ui.panels.measurements.consistency_rows.display": [
    "格式化测量显示值",
    "Format a measurement"
  ],
  "ui.panels.measurements.SelectionInfoPanel.__init__": [
    "初始化测量摘要控件",
    "Initialize the measurement summary"
  ],
  "ui.panels.measurements.SelectionInfoPanel._label": [
    "创建摘要标签",
    "Create a summary label"
  ],
  "ui.panels.measurements.SelectionInfoPanel.setPlainText": [
    "更新摘要文字",
    "Update summary text"
  ],
  "ui.panels.measurements.SelectionInfoPanel.toPlainText": [
    "读取摘要文字",
    "Read summary text"
  ],
  "ui.panels.measurements.SelectionInfoPanel.set_summary": [
    "设置测量摘要",
    "Set the summary"
  ],
  "ui.panels.measurements.SelectionInfoPanel.hide_duplicate_rows": [
    "隐藏重复指标行",
    "Hide duplicate rows"
  ],
  "ui.panels.plots.analysis_palette": [
    "获取分析曲线配色",
    "Choose plot colors"
  ],
  "ui.panels.plots._chart_font": [
    "选择图表字体",
    "Select a chart font"
  ],
  "ui.panels.plots._UiScalarFormatter.fix_minus": [
    "修正负号显示",
    "Correct minus signs"
  ],
  "ui.panels.plots.style_analysis_figure": [
    "统一分析图表的外观",
    "Style analysis figures"
  ],
  "ui.panels.plots._capture_curve_background": [
    "缓存曲线图背景",
    "Cache the plot background"
  ],
  "ui.panels.plots._position_cursor": [
    "移动时相指示线",
    "Position the phase cursor"
  ],
  "ui.panels.plots.update_plane_curve": [
    "刷新切面时相曲线",
    "Refresh the plane waveform"
  ],
  "ui.panels.plots.wall_sample_tooltip": [
    "生成壁面采样说明",
    "Explain wall sampling"
  ],
  "ui.panels.plots.move_phase_cursor": [
    "移动心动时相光标",
    "Move the phase cursor"
  ],
  "ui.panels.plots._flowrate_display_curve": [
    "取得用于显示的流量曲线",
    "Retrieve the displayed flow curve"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._configure_pwv": [
    "配置 PWV 分析",
    "Configure PWV analysis"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._build_pwv_dock": [
    "创建 PWV 分析面板",
    "Create the PWV dock"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._on_measurement_visibility_changed": [
    "响应测量面板的显示变化",
    "Handle measurement visibility changes"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._analysis_mode": [
    "取得当前分析模式",
    "Read analysis mode"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._sync_analysis_controls": [
    "更新分析控件状态",
    "Synchronize analysis controls"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._on_analysis_mode_changed": [
    "切换分析模式",
    "Switch analysis modes"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._on_pwv_group_changed": [
    "切换 PWV 血管组",
    "Select a PWV group"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._flowrate_spline_order": [
    "获取流量曲线样条阶数",
    "Determine spline order"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._on_plane_curve_metric_changed": [
    "更换切面曲线的测量指标",
    "Change the plotted metric"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._on_centerline_pressure_path_changed": [
    "选择中心线压力路径",
    "Select a pressure path"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._refresh_centerline_pressure_path_selector": [
    "更新可用压力路径列表",
    "Refresh pressure path choices"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._selected_centerline_pressure_profile": [
    "取得所选路径的压力剖面",
    "Retrieve the selected pressure profile"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._plot_centerline_pressure": [
    "绘制沿中心线的压力变化",
    "Plot centerline pressure"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._plot_centerline_pressure.pressure_text": [
    "格式化压力显示文字",
    "Format pressure values"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._selected_pwv_result": [
    "取得所选 PWV 结果",
    "Read the selected PWV result"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._selected_plane_metric": [
    "取得所选切面测量值",
    "Read the selected plane metric"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._available_plane_curve_series": [
    "列出可绘制的切面数据序列",
    "List available curve series"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._refresh_plane_curve_metric_options": [
    "刷新曲线指标选项",
    "Refresh metric choices"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._clear_pwv_axes": [
    "清空 PWV 图表",
    "Clear PWV axes"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._plot_pwv_result": [
    "绘制 PWV 拟合结果",
    "Plot PWV results"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._recompute_curve": [
    "重算当前曲线",
    "Recalculate the curve"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._plot_plane_curve": [
    "绘制切面波形",
    "Plot the plane waveform"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._plot_plane_curve.display_number": [
    "格式化图中数值",
    "Format plotted values"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._refresh_pwv_group_selector": [
    "刷新 PWV 分组选项",
    "Refresh PWV group choices"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._refresh_analysis_panel": [
    "更新分析面板",
    "Refresh analysis controls"
  ],
  "ui.panels.plots.MeasurementPlotsMixin._refresh_pwv_plot": [
    "重绘 PWV 图表",
    "Redraw the PWV plot"
  ]
});
