Object.assign(data.purposes,{
  "algorithms.data.correction_cache._progress_prefix": [
    "给进度消息添加当前步骤",
    "Prefix correction progress messages"
  ],
  "algorithms.data.correction_cache._progress_prefix._wrapped": [
    "转发带前缀的进度消息",
    "Forward progress with a stage label"
  ],
  "algorithms.data.correction_cache._loader_correction_config": [
    "读取加载时使用的背景校正配置",
    "Read correction settings for loading"
  ],
  "algorithms.data.correction_cache._background_phase_corr_attr_scalar": [
    "读取校正缓存的单个属性",
    "Read a scalar cache attribute"
  ],
  "algorithms.data.correction_cache._read_background_phase_corr_cache": [
    "读取校正场并核对形状和参数",
    "Check the shape and settings of a cached correction"
  ],
  "algorithms.data.correction_cache._read_background_phase_corr_cache_from_scopes": [
    "在采集组和文件中查找校正缓存",
    "Find cached corrections across acquisition groups"
  ],
  "algorithms.data.correction_cache._prepare_background_phase_corr_cache": [
    "判断现有背景校正场能否复用",
    "Determine whether a correction can be reused"
  ],
  "algorithms.data.correction_cache._merge_background_phase_cache_report": [
    "合并校正计算和缓存记录",
    "Merge cache and correction diagnostics"
  ],
  "algorithms.data.correction_cache._write_background_phase_corr_cache": [
    "将背景校正场及其参数写入 H5",
    "Write the correction field and settings to H5"
  ],
  "algorithms.phase.background._available_torch_cuda": [
    "检查 PyTorch 和 CUDA 是否可用",
    "Check PyTorch and CUDA availability"
  ],
  "algorithms.phase.background._normalize_correction_method": [
    "统一背景校正方法名称",
    "Normalize the correction method name"
  ],
  "algorithms.phase.background.background_phase_correction_cache_metadata": [
    "生成背景校正缓存的参数记录",
    "Record correction parameters for caching"
  ],
  "algorithms.phase.background._emit_progress": [
    "报告背景拟合进度",
    "Report fitting progress"
  ],
  "algorithms.phase.background.coerce_background_phase_correction_config": [
    "校验背景相位校正配置",
    "Validate background phase settings"
  ],
  "algorithms.phase.background.background_phase_report_for_metadata": [
    "提取适合写入元数据的校正摘要",
    "Extract correction metadata"
  ],
  "algorithms.phase.background._min_samples_for_order": [
    "计算当前阶数拟合所需的最少样本",
    "Determine minimum sample counts by fit order"
  ],
  "algorithms.phase.background._magnitude_threshold": [
    "从幅度图确定有效信号门限",
    "Derive a signal threshold from magnitude"
  ],
  "algorithms.phase.background._zero_corr_nvtzyx": [
    "生成指定形状的零校正场",
    "Create a zero correction field"
  ],
  "algorithms.phase.background.apply_background_phase_correction_to_complex": [
    "从复数编码估计并扣除背景相位",
    "Estimate and correct background phase in complex encodings"
  ],
  "algorithms.phase.background.apply_background_phase_correction_to_mag_flow": [
    "用幅度和速度场进行背景校正",
    "Correct velocities using the magnitude image and a fitted bias field"
  ],
  "algorithms.phase.background._polynomial_exponents_3d": [
    "列出三维多项式的各项指数",
    "Enumerate exponents of a 3D polynomial"
  ],
  "algorithms.phase.background._build_normalized_polynomial_basis": [
    "构造归一化空间坐标上的多项式基底",
    "Build a normalized polynomial basis"
  ],
  "algorithms.phase.background._fista_l1_normal_equations": [
    "用 FISTA 求解带 L1 正则的拟合问题",
    "Solve an L1-regularized problem with FISTA"
  ],
  "algorithms.phase.background._wrls_fit": [
    "执行加权正则最小二乘拟合",
    "Fit a weighted regularized least-squares model"
  ],
  "algorithms.phase.background._middle_fov_mask": [
    "提取视野中央的初始拟合区域",
    "Select the central field of view for initialization"
  ],
  "algorithms.phase.background._gmm_arto_cpu": [
    "在 CPU 上用高斯混合模型筛除离群点",
    "Reject outliers using a Gaussian mixture on the CPU"
  ],
  "algorithms.phase.background._gmm_arto_torch": [
    "用 PyTorch 对残差进行离群点筛选",
    "Screen residuals using PyTorch"
  ],
  "algorithms.phase.background._gmm_arto": [
    "选择 ARTO 离群点筛选实现",
    "Select an ARTO implementation"
  ],
  "algorithms.phase.background._execute_wrls_arto_impl": [
    "在 CPU 上迭代拟合 WRLS + ARTO 背景场",
    "Fit a WRLS and ARTO field on the CPU"
  ],
  "algorithms.phase.background._wrls_fit_torch": [
    "用 PyTorch 进行 WRLS 拟合",
    "Fit WRLS using PyTorch"
  ],
  "algorithms.phase.background._execute_wrls_arto_gpu": [
    "在 GPU 上迭代拟合 WRLS + ARTO 背景场",
    "Fit a WRLS and ARTO field on the GPU"
  ],
  "algorithms.phase.background.execute_wrls_arto": [
    "用 WRLS 拟合背景相位，并用 ARTO 迭代剔除离群体素",
    "Fit a background phase field with WRLS and reject outliers with ARTO",
    "需要检查拟合结果或静止组织范围时使用。优先尝试 CUDA，无法使用时转到 CPU。",
    "Use to inspect the fitted bias or stationary tissue. The function tries CUDA first and falls back to the CPU.",
    "返回校正场、静止组织掩膜和拟合诊断信息。若要直接得到校正后的速度，可用 `apply_background_phase_correction_to_mag_flow`。",
    "Returns a correction field, stationary-tissue mask and fit diagnostics. Use `apply_background_phase_correction_to_mag_flow` for corrected velocities."
  ],
  "algorithms.phase.background._fit_exclusion": [
    "整理拟合时应排除的体素",
    "Prepare voxels to exclude from fitting"
  ],
  "algorithms.phase.background.execute_msac": [
    "通过稳健采样找到静止组织并估计背景场",
    "Estimate background phase with robust MSAC sampling",
    "选用 MSAC 时调用，可指定拟合阶数和需要排除的体素。",
    "Use for an MSAC fit with a specified polynomial order and optional excluded voxels.",
    "返回校正场、静止组织掩膜和拟合诊断信息。",
    "Returns a correction field, a stationary-tissue mask and diagnostic information."
  ],
  "algorithms.phase.background.execute_msac._report_trial": [
    "报告 MSAC 尝试进度",
    "Report progress across MSAC trials"
  ],
  "algorithms.phase.background.get_functions": [
    "选择 MSAC 拟合和残差函数",
    "Select MSAC fit and residual functions"
  ],
  "algorithms.phase.background.get_functions._dist4d_cached": [
    "复用缓存计算四维拟合残差",
    "Evaluate 4D residuals using cached terms"
  ],
  "algorithms.phase.background.get_in_out_4d": [
    "拆分四维拟合的输入与观察值",
    "Separate predictors and observations for 4D fitting"
  ],
  "algorithms.phase.background.fit4d": [
    "拟合四维数据的多项式系数",
    "Fit polynomial coefficients to 4D data"
  ],
  "algorithms.phase.background.eval4d": [
    "在给定点计算四维拟合值",
    "Evaluate a 4D fit at specified points"
  ],
  "algorithms.phase.background.get_in_out_2d": [
    "拆分二维拟合的输入与观察值",
    "Separate predictors and observations for 2D fitting"
  ],
  "algorithms.phase.background.fit2d": [
    "拟合二维数据的多项式系数",
    "Fit polynomial coefficients to 2D data"
  ],
  "algorithms.phase.background.dist2d": [
    "计算二维模型与样本的残差",
    "Compute residuals for a 2D model"
  ],
  "algorithms.phase.background.eval2d": [
    "在给定点计算二维拟合值",
    "Evaluate a 2D fit at specified points"
  ],
  "algorithms.phase.background.msac": [
    "用随机采样和稳健代价选择模型",
    "Select a robust model by random sampling"
  ],
  "case_types.BackgroundPhaseCorrectionConfig.to_dict": [
    "将背景相位校正参数整理为字典",
    "Export background correction settings"
  ],
  "case_types.BackgroundPhaseCorrectionConfig.from_dict": [
    "从字典恢复背景相位校正参数",
    "Restore background correction settings"
  ],
  "core.pipeline.PipelineEngine._step_segment_and_bgc": [
    "按需加载或计算血管分割和背景校正",
    "Load or compute segmentation and background correction"
  ],
  "core.pipeline.PipelineEngine._finish_background_correction": [
    "完成背景校正并更新相关结果状态",
    "Finalize background correction"
  ],
  "core.pipeline.PipelineEngine._step_background_correction": [
    "按工作区设置重算背景相位校正",
    "Recompute background phase correction"
  ],
  "ui.app.MainWindow._open_background_color_settings": [
    "打开背景颜色设置",
    "Open background color settings"
  ],
  "ui.viewer.SceneController.set_background": [
    "设置三维场景背景色",
    "Set the scene background"
  ]
});
