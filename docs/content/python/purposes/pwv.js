Object.assign(data.purposes,{
  "algorithms.metrics.pwv._sanitize_name": [
    "为输出文件生成合法名称",
    "Sanitize a filename"
  ],
  "algorithms.metrics.pwv._path_length_mm": [
    "计算路径长度（mm）",
    "Calculate path length in mm"
  ],
  "algorithms.metrics.pwv._smooth_signal": [
    "平滑时序波形",
    "Smooth a waveform"
  ],
  "algorithms.metrics.pwv._wrap_time_to_reference_ms": [
    "按参考时刻对齐周期内时间（ms）",
    "Align cyclic times to a reference in milliseconds"
  ],
  "algorithms.metrics.pwv._upsample_cyclic_signal": [
    "对周期波形进行时间插值",
    "Interpolate a periodic waveform"
  ],
  "algorithms.metrics.pwv._foot_search_state": [
    "确定波形起始点搜索范围",
    "Set the search window for the waveform foot"
  ],
  "algorithms.metrics.pwv._annotate_cycle_indices": [
    "标记波形在心动周期中的索引",
    "Assign cardiac cycle indices"
  ],
  "algorithms.metrics.pwv._threshold_foot_time_ms": [
    "用阈值法估计波足时间",
    "Detect the waveform foot by thresholding"
  ],
  "algorithms.metrics.pwv._tangent_foot_time_ms": [
    "用切线法估计波足时间",
    "Estimate the foot by tangent intersection"
  ],
  "algorithms.metrics.pwv.detect_waveform_foot_time_ms": [
    "检测波足到达时间（ms）",
    "Detect the arrival time of the wave foot in ms"
  ],
  "algorithms.metrics.pwv._waveform_segment_for_xcorr": [
    "截取用于互相关的波形区段",
    "Select a waveform segment for cross-correlation"
  ],
  "algorithms.metrics.pwv.compute_cross_correlation_delay_ms": [
    "用互相关估计传播延迟（ms）",
    "Estimate delay by cross-correlation in milliseconds"
  ],
  "algorithms.metrics.pwv.save_pwv_plot": [
    "保存 PWV 拟合图",
    "Save a PWV regression plot"
  ],
  "algorithms.metrics.pwv.build_pwv_results_payload": [
    "整理可导出的 PWV 结果",
    "Assemble PWV results for export"
  ],
  "algorithms.metrics.pwv.save_pwv_results": [
    "保存脉搏波速度及拟合信息",
    "Save pulse wave velocity results and fit information"
  ],
  "algorithms.metrics.pwv._longest_path": [
    "查找最长候选路径",
    "Find the longest candidate path"
  ],
  "algorithms.metrics.pwv._edge_weighted_graph": [
    "按边长构建加权血管图",
    "Build a graph weighted by edge length"
  ],
  "algorithms.metrics.pwv._node_path_to_points": [
    "把图节点路径换成空间坐标",
    "Convert graph paths to spatial points"
  ],
  "algorithms.metrics.pwv._path_info_from_points": [
    "从空间点生成路径描述",
    "Describe a path from its coordinates"
  ],
  "algorithms.metrics.pwv._orient_graph_path_by_flow": [
    "按血流方向排列图路径",
    "Orient a path along the flow direction"
  ],
  "algorithms.metrics.pwv._longest_endpoint_pair_path": [
    "查找端点间的最长路径",
    "Find the longest route between endpoints"
  ],
  "algorithms.metrics.pwv._plot_pwv_axes": [
    "绘制 PWV 拟合坐标图",
    "Plot the PWV fit"
  ],
  "algorithms.metrics.pwv._plot_plane_flowrate_axes": [
    "绘制切面流量曲线",
    "Plot plane flow waveforms"
  ],
  "algorithms.metrics.pwv._fit_pwv": [
    "拟合传播距离与延时以估计波速",
    "Estimate wave speed from distance and delay"
  ],
  "algorithms.metrics.pwv._largest_group_component": [
    "提取血管组最大的连通分量",
    "Select the largest connected component in a group"
  ],
  "algorithms.metrics.pwv._screen_pwv_planes": [
    "筛选可用于估计 PWV 的切面",
    "Screen planes for PWV analysis"
  ],
  "algorithms.metrics.pwv.compute_pwv_groups": [
    "按血管路径组计算脉搏波速度",
    "Estimate pulse wave velocity for each vessel group"
  ],
  "algorithms.metrics.pwv.compute_pwv_groups.aortic_route": [
    "确定用于测量的主动脉路线",
    "Identify the aortic measurement route"
  ],
  "algorithms.metrics.transit.joint_arrival_ms": [
    "估计波形到达时间（ms）",
    "Estimate arrival time in milliseconds"
  ],
  "algorithms.metrics.transit.labels_on_path": [
    "查询路径经过的血管标签",
    "Read labels along a path"
  ],
  "algorithms.metrics.transit.resolve_path": [
    "解析用于传播分析的路径",
    "Resolve a propagation path"
  ],
  "algorithms.metrics.transit.ordered_route": [
    "按传播顺序排列路线",
    "Order segments along the propagation route"
  ],
  "algorithms.metrics.transit.connected_path": [
    "连接相邻的路径段",
    "Join consecutive path segments"
  ],
  "core.models.PwvGroupParams.to_dict": [
    "将PWV 分组参数整理为字典",
    "Export PWV group settings"
  ],
  "core.models.PwvParams.to_dict": [
    "将PWV 参数整理为字典",
    "Export PWV settings"
  ],
  "core.models.PwvParams._coerce_labels": [
    "统一分割标签的格式",
    "Normalize vessel labels"
  ],
  "core.models.PwvParams.from_dict": [
    "从字典恢复PWV 参数",
    "Restore PWV settings"
  ],
  "core.pipeline.PipelineEngine._clear_pwv_state": [
    "清除旧的脉搏波速度结果",
    "Clear PWV results"
  ],
  "core.pipeline.PipelineEngine._register_pwv_scene_object": [
    "将 PWV 结果注册到三维场景",
    "Register the PWV scene object"
  ],
  "core.pipeline.PipelineEngine._compute_pwv_internal": [
    "按当前路径和波形计算 PWV",
    "Calculate PWV from paths and waveforms"
  ],
  "core.pipeline.PipelineEngine._step_compute_pwv": [
    "按血管路径组估计 PWV",
    "Estimate PWV by vessel group"
  ],
  "ui.viewer._pwv_planes_polydata": [
    "为 PWV 测量切面生成网格",
    "Build PWV plane geometry"
  ]
});
