Object.assign(data.purposes,{
  "algorithms.phase.backends.total_field_correction": [
    "根据掩膜内的加权平均相位校正时相间的全场 2π 整数倍偏移",
    "Correct global phase offsets between frames in multiples of 2π using the mask-weighted mean phase"
  ],
  "algorithms.phase.backends._backend_spacing": [
    "校验解缠网格的体素间距",
    "Check voxel spacing for unwrapping"
  ],
  "algorithms.phase.backends._backend_weight_mask": [
    "准备解缠所用的权重掩膜",
    "Prepare unwrapping weights"
  ],
  "algorithms.phase.backends._deep_backend_params": [
    "整理学习型解缠方法的参数",
    "Collect learned model settings"
  ],
  "algorithms.phase.backends._as_phase_xyz_t3": [
    "统一相位数组的空间、时间和分量顺序",
    "Standardize phase dimensions and component order"
  ],
  "algorithms.phase.backends._as_mask_xyz_t": [
    "统一各时相掩膜的维度",
    "Normalize mask dimensions by phase"
  ],
  "algorithms.phase.backends._as_mask_or_weight_xyz_t": [
    "整理各时相掩膜或权重",
    "Prepare phase-specific masks or weights"
  ],
  "algorithms.phase.backends._coerce_venc": [
    "校验解缠所用的 VENC 值",
    "Validate VENC for unwrapping"
  ],
  "algorithms.phase.backends._canonical_method": [
    "统一解缠方法名称",
    "Normalize the method name"
  ],
  "algorithms.phase.backends.mask_sources_for_method": [
    "列出当前方法可用的掩膜来源",
    "List supported mask sources"
  ],
  "algorithms.phase.backends.resolve_mask_source": [
    "选择实际使用的解缠掩膜",
    "Select the effective mask source"
  ],
  "algorithms.phase.backends.backend_available": [
    "检查所选解缠后端能否使用",
    "Check whether the backend is available"
  ],
  "algorithms.phase.backends._load_external_backend": [
    "加载可选的外部解缠实现",
    "Load an optional unwrapping backend"
  ],
  "algorithms.phase.backends._backend_device": [
    "确定解缠后端使用的设备",
    "Select a processing device"
  ],
  "algorithms.phase.backends._resolve_gpu_device": [
    "选择可用的 GPU 设备",
    "Select an available GPU"
  ],
  "algorithms.phase.graphcut.puma": [
    "用图割优化相位的整周偏移",
    "Optimize integer phase shifts with graph cuts"
  ],
  "algorithms.phase.graphcut.puma.V": [
    "计算图割势函数的代价",
    "Evaluate the graph-cut potential"
  ],
  "algorithms.phase.graphcut.puma.cal_Ek": [
    "计算当前整数偏移的能量",
    "Compute the energy of an integer shift"
  ],
  "algorithms.phase.graphcut.get_3d_masked_edges": [
    "建立三维掩膜内的邻接边",
    "Build edges within a 3D mask"
  ],
  "algorithms.phase.graphcut.get_4d_masked_edges": [
    "建立含时间维的四维邻接边",
    "Construct spatiotemporal graph edges"
  ],
  "algorithms.phase.graphcut.gc3D_unwrap": [
    "逐体积执行三维图割解缠",
    "Unwrap each volume with 3D graph cuts"
  ],
  "algorithms.phase.graphcut.gc4D_unwrap": [
    "在时空邻域执行四维图割解缠",
    "Unwrap phase on a spatiotemporal graph"
  ],
  "algorithms.phase.graphcut._gc3d_torch_edges": [
    "用 PyTorch 构建三维图边",
    "Build 3D edges with PyTorch"
  ],
  "algorithms.phase.graphcut._gc3d_unwrap_torch": [
    "用 PyTorch 准备并执行三维图割解缠",
    "Prepare and run 3D graph cuts using PyTorch"
  ],
  "algorithms.phase.laplacian.lap4": [
    "计算四维拉普拉斯算子",
    "Compute the 4D Laplacian"
  ],
  "algorithms.phase.laplacian.lap3": [
    "计算三维拉普拉斯算子",
    "Compute the 3D Laplacian"
  ],
  "algorithms.phase.laplacian.unwrap_4D": [
    "执行四维拉普拉斯相位解缠",
    "Apply 4D Laplacian phase unwrapping"
  ],
  "algorithms.phase.laplacian.unwrap_3D": [
    "执行三维拉普拉斯相位解缠",
    "Apply 3D Laplacian phase unwrapping"
  ],
  "algorithms.phase.laplacian._fftshift_torch": [
    "用 PyTorch 将零频移至中心",
    "Center the frequency spectrum in PyTorch"
  ],
  "algorithms.phase.laplacian._ifftshift_torch": [
    "用 PyTorch 逆移频谱",
    "Reverse the frequency shift in PyTorch"
  ],
  "algorithms.phase.laplacian._lap4d_gpu": [
    "在 GPU 上执行四维拉普拉斯解缠",
    "Unwrap 4D phase on the GPU"
  ],
  "algorithms.phase.laplacian._lap4d_gpu.lap": [
    "计算当前频域拉普拉斯项",
    "Evaluate a Fourier-domain Laplacian term"
  ],
  "algorithms.phase.learned._gust_unwrap": [
    "调用 GUST-Flow 后端恢复包裹相位",
    "Unwrap phase with GUST-Flow"
  ],
  "algorithms.phase.learned._pudip_unwrap": [
    "调用 PUDIP-Flow 后端恢复包裹相位",
    "Unwrap phase with PUDIP-Flow"
  ],
  "algorithms.phase.nprs.pad_array": [
    "填充或裁剪数组边界",
    "Pad or crop array boundaries"
  ],
  "algorithms.phase.nprs.upsample": [
    "通过频域补零提高空间采样密度",
    "Upsample by zero-padding in Fourier space"
  ],
  "algorithms.phase.nprs.downsample": [
    "在频域降低空间采样密度",
    "Downsample in Fourier space"
  ],
  "algorithms.phase.nprs.unwrap_nprs": [
    "用重采样和空间解缠恢复相位",
    "Recover phase by resampling and spatial unwrapping"
  ],
  "algorithms.phase.nprs._torch_pad_or_crop": [
    "用 PyTorch 填充或裁剪数据",
    "Pad or crop tensors in PyTorch"
  ],
  "algorithms.phase.nprs._torch_fft_resample": [
    "用 PyTorch 在频域重采样",
    "Resample in Fourier space using PyTorch"
  ],
  "algorithms.phase.nprs._nprs_gpu_fft": [
    "用 GPU 加速 NPRS 的傅里叶重采样",
    "Accelerate NPRS resampling on the GPU"
  ],
  "algorithms.phase.unwrapping.compute_discontinuities": [
    "检测相邻体素之间的相位跳变",
    "Detect phase jumps between adjacent voxels"
  ],
  "algorithms.phase.unwrapping.compute_local_gradient": [
    "计算局部相位梯度",
    "Calculate local phase gradients"
  ],
  "algorithms.phase.unwrapping.brute_unwrap": [
    "逐候选值尝试消除相位跳变",
    "Test candidate shifts to remove phase jumps"
  ],
  "algorithms.phase.unwrapping.unwrap_data": [
    "按所选方法处理包裹数据",
    "Apply the selected unwrapping method"
  ],
  "algorithms.phase.unwrapping.unwrap_phase": [
    "按指定后端恢复连续相位",
    "Recover continuous phase with the selected unwrapping algorithm"
  ],
  "case_types.normalize_dual_venc_settings": [
    "校验双 VENC 采集和重建选项",
    "Validate dual-VENC settings"
  ],
  "case_types.PhaseUnwrappingConfig.to_dict": [
    "将相位解缠配置整理为字典",
    "Export phase unwrapping settings"
  ],
  "case_types.PhaseUnwrappingConfig.from_dict": [
    "从字典恢复相位解缠配置",
    "Restore phase unwrapping settings"
  ],
  "core.models.Workspace.uses_dual_venc_reconstruction": [
    "判断是否使用双 VENC 联合重建",
    "Check whether dual-VENC reconstruction is selected"
  ],
  "core.models.Workspace.needs_dual_venc_reconstruction": [
    "检查是否还需执行双 VENC 重建",
    "Check if dual-VENC reconstruction is pending"
  ],
  "core.pipeline.PipelineEngine._invalidate_dual_venc_reconstruction": [
    "标记双 VENC 重建需要更新",
    "Invalidate dual-VENC reconstruction"
  ],
  "core.pipeline.PipelineEngine._active_dv_unwrap": [
    "取得当前双 VENC 解缠结果",
    "Read the active dual-VENC unwrapping result"
  ],
  "core.pipeline.PipelineEngine._step_reconstruct_dual_venc": [
    "把高低 VENC 信号合并为一个速度场",
    "Reconstruct dual-VENC velocities"
  ],
  "core.pipeline.PipelineEngine._step_unwrap_phase": [
    "按所选方法修复速度编码中的相位折叠",
    "Unwrap the selected velocity encoding"
  ],
  "core.pipeline.PipelineEngine._unwrap_encoding": [
    "对当前编码执行相位解缠",
    "Unwrap one encoding"
  ],
  "core.pipeline.PipelineEngine.revert_phase_unwrap": [
    "撤销相位解缠",
    "Undo phase unwrapping"
  ],
  "ui.app.MainWindow._revert_phase_unwrap": [
    "撤销相位解缠",
    "Undo phase unwrapping"
  ],
  "ui.panels.inputs.InputActionsMixin._prompt_dual_venc_choice": [
    "选择双 VENC 的处理模式",
    "Choose a dual-VENC mode"
  ]
});
