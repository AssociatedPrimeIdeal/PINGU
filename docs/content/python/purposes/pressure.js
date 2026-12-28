Object.assign(data.purposes,{
  "algorithms.metrics.pressure.spatial_momentum": [
    "计算动量方程中的空间项",
    "Compute spatial terms of the momentum equation"
  ],
  "algorithms.metrics.pressure._momentum_phase": [
    "计算单时相动量项",
    "Calculate momentum terms at one phase"
  ],
  "algorithms.metrics.pressure.gradient_variance": [
    "估计压力梯度的方差",
    "Estimate pressure gradient variance"
  ],
  "algorithms.metrics.pressure.gradient_variance.smooth": [
    "平滑压力计算中的场数据",
    "Smooth the input field"
  ],
  "algorithms.metrics.pressure.weighted_system": [
    "组装加权压力方程",
    "Assemble the weighted pressure system"
  ],
  "algorithms.metrics.pressure._SparsePressureFactor.__init__": [
    "初始化压力求解器",
    "Initialize the pressure solver"
  ],
  "algorithms.metrics.pressure._SparsePressureFactor.__call__": [
    "应用压力求解运算",
    "Apply the pressure solver"
  ],
  "algorithms.metrics.pressure._periodic_central_difference": [
    "沿周期时间轴做中心差分",
    "Compute periodic central differences in time"
  ],
  "algorithms.metrics.pressure._finite_percentile_abs": [
    "对有限数值的绝对值取百分位数",
    "Calculate a percentile of finite absolute values"
  ],
  "algorithms.metrics.pressure._normalize_pressure_method": [
    "统一压力求解方法名称",
    "Normalize the pressure solver name"
  ],
  "algorithms.metrics.pressure._solve_reconstruction_system": [
    "求解离散压力重建方程",
    "Solve the discrete pressure system"
  ],
  "algorithms.metrics.pressure._build_pressure_reconstruction_system": [
    "组装压力重建的系数矩阵",
    "Assemble the pressure reconstruction matrix"
  ],
  "algorithms.metrics.pressure._pressure_reconstruction_rhs": [
    "构建压力方程的右端项",
    "Build the right-hand side of the pressure system"
  ],
  "algorithms.metrics.pressure._build_ste_mac_system": [
    "为 STE 构建交错网格系统",
    "Assemble the staggered-grid Stokes system"
  ],
  "algorithms.metrics.pressure._solve_ste_mac_pressure": [
    "在交错网格上求解 STE 压力",
    "Solve for pressure on the staggered grid"
  ],
  "algorithms.metrics.pressure._solve_ste_system": [
    "求解辅助 Stokes 方程组",
    "Solve the auxiliary Stokes system"
  ],
  "algorithms.metrics.pressure._solve_ste_system.apply_preconditioner": [
    "应用线性系统预条件器",
    "Apply the preconditioner"
  ],
  "algorithms.metrics.pressure.reconstruct_relative_pressure_map": [
    "从压力梯度重建相对压力场",
    "Recover a relative pressure map from gradients"
  ],
  "algorithms.metrics.pressure._points_as_voxels": [
    "把空间点转换为体素坐标",
    "Convert physical points to voxel coordinates"
  ],
  "algorithms.metrics.pressure._sample_volume_at_points": [
    "在给定位置采样三维体数据",
    "Sample a volume at specified positions"
  ],
  "algorithms.metrics.pressure.compute_centerline_pressure_profiles": [
    "沿中心线提取相对压力曲线",
    "Extract relative pressure profiles along centerlines"
  ],
  "algorithms.metrics.pressure.compute_pressure_gradient_metrics": [
    "计算压力梯度和相对压力场",
    "Compute pressure gradients and relative pressure fields"
  ],
  "algorithms.metrics.pressure_comparison.compute_plane_pressure_difference": [
    "按选定顺序计算两张切面的压差",
    "Compute the pressure difference in the selected plane order"
  ],
  "algorithms.metrics.pressure_comparison.compute_plane_pressure_difference.sample": [
    "在切面采样压力或速度",
    "Sample pressure or velocity on a plane"
  ],
  "algorithms.metrics.pressure_comparison._cap_load": [
    "计算虚功法端面负载",
    "Compute end-cap loads for virtual work"
  ],
  "algorithms.metrics.pressure_comparison._virtual_drop": [
    "通过虚功法估计压差",
    "Estimate a pressure drop by virtual work"
  ],
  "algorithms.metrics.pressure_comparison.compute_velocity_pressure_difference": [
    "由速度场估计切面间压差",
    "Estimate pressure differences from velocity fields"
  ],
  "algorithms.metrics.virtual_work._boundary_curvature": [
    "估计边界曲率",
    "Estimate boundary curvature"
  ],
  "algorithms.metrics.virtual_work._boundary_curvature.sample": [
    "采样边界附近的场数据",
    "Sample fields near the boundary"
  ],
  "algorithms.metrics.virtual_work.strong_momentum": [
    "计算强形式动量项",
    "Evaluate strong-form momentum terms"
  ],
  "algorithms.metrics.virtual_work.weak_gradients": [
    "计算弱形式所需梯度",
    "Evaluate weak-form gradients"
  ],
  "algorithms.metrics.virtual_work.weak_drop": [
    "用弱形式虚功法估计压差",
    "Estimate pressure drop in the weak formulation"
  ],
  "algorithms.metrics.virtual_work.build_weak_weights": [
    "构建弱形式虚功积分权重",
    "Build weights for virtual work integration"
  ],
  "ui.panels.pressure_comparisons.calculate_pressure_comparison": [
    "计算指定切面对的压差",
    "Compare pressure between planes"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_history_source": [
    "确定压差历史记录的来源",
    "Locate comparison history"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._ensure_pressure_history": [
    "加载或初始化压差记录",
    "Initialize comparison history"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._save_pressure_history": [
    "保存压差比较历史",
    "Save comparison history"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_record_indices": [
    "提取有序切面对编号",
    "Read the ordered plane pair"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_plane_name": [
    "取得压力分析中的切面名",
    "Identify a pressure plane"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_method_label": [
    "取得压差算法名称",
    "Label the pressure method"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_parameter_receipt": [
    "记录本次压差计算参数",
    "Record calculation parameters"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_comparison_signature": [
    "判断压差输入条件是否变化",
    "Detect changes to pressure inputs"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_pair_unavailable": [
    "检查切面对为何不能计算",
    "Explain unavailable plane pairs"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_payload": [
    "准备压差计算的输入数据",
    "Prepare pressure inputs"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._accept_pressure_comparison": [
    "接收计算完成的压差结果",
    "Accept pressure comparison results"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._pressure_comparison_failed": [
    "显示压差计算失败原因",
    "Report comparison errors"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._refresh_pressure_comparisons": [
    "更新压差记录列表",
    "Refresh comparison records"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._on_pressure_pair_changed": [
    "切换用于比较的切面对",
    "Change the plane pair"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._on_pressure_method_changed": [
    "更换压差计算方法",
    "Switch pressure methods"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._calculate_plane_pressure_difference": [
    "启动两张切面之间的压差计算",
    "Start a pressure comparison"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._run_pressure_pair": [
    "执行当前压差任务",
    "Process the current pair"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._plot_plane_pressure_difference": [
    "绘制切面间压差曲线",
    "Plot pressure differences"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._plot_plane_pressure_difference.number": [
    "格式化压差数值",
    "Format numeric values"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._plot_plane_pressure_difference.mmhg": [
    "把压力换算为 mmHg",
    "Convert pressure to mmHg"
  ],
  "ui.panels.pressure_comparisons.PressureComparisonMixin._plot_plane_pressure_difference.both": [
    "同时显示两种压力单位",
    "Display both pressure units"
  ]
});
