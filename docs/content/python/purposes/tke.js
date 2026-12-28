Object.assign(data.purposes,{
  "algorithms.data.dispersion.encoding_qc": [
    "检查不同速度编码的信号质量",
    "Check signal quality across encodings"
  ],
  "algorithms.data.dispersion.estimate_sigma": [
    "从编码信号估计速度离散度",
    "Estimate intravoxel velocity dispersion"
  ],
  "algorithms.data.dispersion.tke_sources": [
    "检查计算 TKE 可用的数据来源",
    "Identify available inputs for TKE"
  ],
  "algorithms.metrics.volume.compute_tke_array_from_sigma": [
    "从三向速度离散度计算湍流动能密度",
    "Compute TKE density from velocity dispersion",
    "输入三个方向的体素内速度标准差 σ（cm/s），输出湍流动能密度（J/m³）。仅凭速率无法估计 σ。",
    "Supply the intravoxel velocity standard deviation σ in cm/s for each of the three directions. The output is turbulent kinetic energy density in J/m³. Speed alone cannot determine σ."
  ],
  "algorithms.metrics.volume._prepare_tke_array": [
    "取得已有 TKE 或由速度离散度计算",
    "Use existing TKE or derive it from dispersion"
  ],
  "algorithms.metrics.volume.compute_tke_metrics": [
    "提取掩膜内各时相的湍流动能密度和逐体素峰值",
    "Extract masked TKE density and its peak over time"
  ]
});
