Object.assign(data.purposes,{
  "algorithms.data.noise.pcmra_display_frame": [
    "提取指定心动时相的 PC-MRA 显示帧",
    "Prepare a PC-MRA frame for display",
    "先选取时相，再应用可选的二值掩膜和 0 到 1 的权重。",
    "Selects a phase and then applies the optional binary mask and weights clamped to the range 0–1.",
    "返回独立的三维 float32 图像。",
    "Returns an independent 3D float32 image."
  ],
  "algorithms.data.noise.noise_mask_arguments": [
    "把去噪配置整理成计算函数可直接接收的参数",
    "Convert noise settings to keyword arguments",
    "传递给 `pcmra_render_mask` 时去掉由上层处理的 `enabled` 开关。",
    "Omits the caller-controlled `enabled` flag before passing options to `pcmra_render_mask`."
  ],
  "algorithms.data.noise.pcmra_render_mask": [
    "标出 PC-MRA 显示时保留的体素",
    "Identify voxels to keep in the PC-MRA display",
    "根据平均幅度筛选，再按配置检查速度时间波动或局部幅度与速度。要获取切面测量掩膜，请使用 `build_measurement_noise_mask`。",
    "Screen by mean magnitude, then by temporal variation in speed or by local magnitude and speed. For plane measurements, use `build_measurement_noise_mask`.",
    "返回所有时相共用的三维布尔掩膜和统计报告。True 表示保留，取反得到噪声区域。示例直接使用工作区的阈值和方法，即使界面关闭去噪也会执行筛选。",
    "Returns a 3D Boolean keep mask shared across phases and a report. True marks retained voxels. Invert the mask to identify excluded voxels. The example uses the workspace method and thresholds even when display filtering is off."
  ],
  "algorithms.data.noise._local_velocity_mask": [
    "用局部幅度和归一化流速筛除可疑噪声体素",
    "Screen local signal and VENC-normalized speed",
    "启用速度门限时，额外剔除同时满足局部低幅度和高归一化速度条件的体素。",
    "With the velocity gate on, additional exclusions require both low local magnitude and high normalized speed."
  ],
  "algorithms.data.noise.measurement_noise_parameters": [
    "提取会改变测量掩膜的筛选参数",
    "Extract settings that affect the measurement mask",
    "只收集所选方法实际使用的参数，供新旧设置比较。",
    "Includes only the parameters used by the selected method so that settings can be compared."
  ],
  "algorithms.data.noise.measurement_noise_signature": [
    "生成判断测量掩膜能否复用的标识",
    "Build a cache key for the measurement mask",
    "比较数组对象、形状和生效参数。局部速度法还检查体素间距和 VENC。原地改写数组内容不会改变对象标识。",
    "Uses array identities, shapes and active settings. The local method also includes spacing and VENC. In-place edits do not change the array identity."
  ],
  "algorithms.data.noise.build_measurement_noise_mask": [
    "直接用幅度图和速度场生成定量掩膜",
    "Build a measurement mask directly from magnitude and velocity arrays",
    "手头只有图像数组或想比较不同筛选参数时使用。已有工作区且希望复用缓存时，选 `ensure_measurement_noise_mask`。",
    "Use this for arrays or to compare screening settings. With a workspace, use `ensure_measurement_noise_mask` to reuse cached results.",
    "返回掩膜和筛选报告。禁用时掩膜为 None，报告仍会注明关闭状态。",
    "Returns a mask and a report. If screening is disabled the mask is None and the report records that state."
  ],
  "algorithms.data.noise.ensure_measurement_noise_mask": [
    "复用或更新切面定量所需的去噪掩膜",
    "Reuse or refresh the noise mask for plane measurements",
    "已有工作区时使用。输入数组和筛选配置未变时直接复用掩膜。若原地修改了幅度或速度数组，请传 `force=True` 重新计算。",
    "Use with a loaded workspace. An unchanged input signature reuses the mask. After editing the magnitude or velocity array in place, pass `force=True` to recompute.",
    "返回三维布尔掩膜，True 表示保留该体素。关闭筛选时返回 None。重算时更新工作区中的掩膜和筛选报告，不改动原始速度场。",
    "Returns a 3D Boolean mask. True keeps a voxel. Returns None when disabled. Recalculation updates the workspace mask and report and leaves the original velocities intact."
  ],
  "algorithms.data.noise.applied_measurement_noise_parameters": [
    "从上一次筛选报告中读回生效参数",
    "Read the screening settings used for an earlier measurement",
    "检查现有切面结果是否因参数变化而需要重算。无报告或未启用时返回 None。",
    "Use when checking if settings changed after measurement. Returns None for an absent or disabled report."
  ],
  "case_types._NoiseConfig.__post_init__": [
    "校验去噪范围和方法",
    "Validate noise screening parameters"
  ],
  "case_types._NoiseConfig.to_dict": [
    "将噪声筛选参数转换为字典",
    "Export noise settings"
  ],
  "case_types._noise_options": [
    "整理可用的噪声筛选选项",
    "Collect supported screening options"
  ],
  "case_types.NoiseRemovalConfig.from_dict": [
    "从字典加载显示去噪参数",
    "Load display filtering settings"
  ],
  "case_types.MeasurementNoiseConfig.__post_init__": [
    "校验测量掩膜的去噪设置",
    "Validate measurement mask settings"
  ],
  "case_types.MeasurementNoiseConfig.from_dict": [
    "从字典加载测量去噪参数",
    "Load measurement filtering settings"
  ],
  "core.pipeline.PipelineEngine._step_remove_noise": [
    "按工作区配置分别更新显示与测量掩膜",
    "Refresh display and measurement masks in the workspace",
    "测量掩膜改变后，原有切面测量会被标记为需要重算。",
    "A change to the measurement mask marks existing plane measurements for recalculation."
  ],
  "core.pipeline.PipelineEngine._step_remove_noise.render_mask": [
    "计算 PC-MRA 显示掩膜",
    "Compute the PC-MRA display mask"
  ],
  "core.pipeline.PipelineEngine._step_remove_noise.measurement_mask_for_case": [
    "构建当前病例的测量掩膜",
    "Build the case measurement mask"
  ],
  "core.pipeline.PipelineEngine._step_generate_pcmra": [
    "将幅度图与速度合成为 PC-MRA 血管图",
    "Combine magnitude and speed into PC-MRA"
  ],
  "core.pipeline.PipelineEngine._step_generate_pcmra.compute_phase": [
    "生成单个时相的 PC-MRA",
    "Calculate one PC-MRA frame"
  ],
  "core.pipeline.PipelineEngine._step_generate_pcmra.phase_worker": [
    "处理分配的 PC-MRA 时相",
    "Process assigned PC-MRA phases"
  ],
  "core.pipeline.PipelineEngine._step_generate_pcmra.progress": [
    "报告 PC-MRA 生成进度",
    "Report PC-MRA progress"
  ],
  "ui.app.MainWindow._reset_noise_removal": [
    "重置去噪设置",
    "Reset noise filtering"
  ],
  "ui.viewer.SceneController._set_noise_point_opacity": [
    "设置噪声点的透明度",
    "Adjust noise point opacity"
  ]
});
