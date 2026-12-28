Object.assign(data.purposes,{
  "algorithms.metrics.wall_steps._sample": [
    "在近壁位置采样",
    "Sample near-wall velocity"
  ],
  "algorithms.metrics.wall_steps._prepare": [
    "准备近壁采样和拟合参数",
    "Prepare sampling and fitting options"
  ],
  "algorithms.metrics.wall_steps._profile": [
    "提取沿壁面法向的速度剖面",
    "Extract a wall-normal velocity profile"
  ],
  "algorithms.metrics.wall_steps._wall_tensor": [
    "计算壁面应力张量",
    "Calculate the wall stress tensor"
  ],
  "algorithms.metrics.wall_steps.WallPhases.__init__": [
    "初始化近壁计算步骤",
    "Initialize phase-wise wall analysis"
  ],
  "algorithms.metrics.wall_steps.WallPhases.phase": [
    "执行单时相壁面计算",
    "Process one cardiac phase"
  ],
  "algorithms.metrics.wall_steps.WallPhases.result": [
    "汇总各时相的壁面结果",
    "Collect wall metrics across phases"
  ],
  "algorithms.metrics.wss.extract_vectors": [
    "提取速度向量",
    "Extract velocity vectors"
  ],
  "algorithms.metrics.wss.get_orthogonal_vectors": [
    "构造与给定方向正交的向量",
    "Construct orthogonal vectors"
  ],
  "algorithms.metrics.wss.get_vector_magnitude": [
    "求向量模长",
    "Calculate vector magnitude"
  ],
  "algorithms.metrics.wss.align_tangential_samples": [
    "对齐近壁切向速度样本",
    "Align tangential velocity samples"
  ],
  "algorithms.metrics.wss.resolve_wss_inward_distance": [
    "确定从壁面向管腔内采样的距离",
    "Determine inward sampling distance"
  ],
  "algorithms.metrics.wss.calculate_gradient": [
    "拟合近壁速度梯度",
    "Fit the near-wall velocity gradient"
  ],
  "algorithms.metrics.wss._WssWallSupport.__init__": [
    "初始化管腔位置判定器",
    "Initialize lumen containment checks"
  ],
  "algorithms.metrics.wss._WssWallSupport.contains": [
    "判断采样点是否在管腔内",
    "Test whether samples lie in the lumen"
  ],
  "algorithms.metrics.wss._prepare_wss_wall": [
    "准备血管壁网格和法向",
    "Prepare wall surfaces and normals"
  ],
  "algorithms.metrics.wss._inside_wss_lumen": [
    "判定近壁采样点的管腔归属",
    "Check probe positions against the lumen"
  ],
  "algorithms.metrics.wss._prepare_wss_probes": [
    "生成管腔内的近壁采样位置",
    "Generate near-wall sampling locations"
  ],
  "algorithms.metrics.wss.cal_wss_from_surf": [
    "从壁面和流速场计算剪切应力",
    "Estimate shear stress using near-wall velocity samples"
  ],
  "algorithms.metrics.wss._compute_wss_serial": [
    "依次计算各时相的 WSS",
    "Compute WSS one phase at a time"
  ],
  "algorithms.metrics.wss._wss_phase_group": [
    "计算一组时相的壁面剪切应力",
    "Compute WSS for a group of phases"
  ],
  "algorithms.metrics.wss.compute_wss_metrics": [
    "计算并汇总壁面剪切应力",
    "Compute and summarize wall shear stress"
  ],
  "algorithms.metrics.wss.compute_wss_metrics.calculate": [
    "执行当前 WSS 计算任务",
    "Run the current WSS calculation"
  ]
});
