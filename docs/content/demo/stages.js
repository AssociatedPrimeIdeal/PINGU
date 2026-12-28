data.stages = [
  [
    "载入与校准",
    "Load and calibrate",
    "Open case → Load H5 / Load DICOM",
    "打开 demo_data.h5。核对 30 个时相、2.5 mm 等距体素、150 cm/s VENC 和 1000 ms RR 字段。",
    "Check 30 phases, 2.5 mm isotropic voxels, VENC of 150 cm/s and the 1000 ms RR field in demo_data.h5.",
    "walk/loaded",
    "input"
  ],
  [
    "准备数据",
    "Prepare the case",
    "Preprocessing → Prepare Case",
    "打开阶段计划，确认要生成缺失的分割和校正。检查 PC-MRA。",
    "Review the plan for missing segmentation and correction. Inspect PC-MRA.",
    "walk/prepare",
    "segment"
  ],
  [
    "生成中心线与切面",
    "Build geometry",
    "Centerline & Planes → Build Centerlines & Planes",
    "检查中心线是否沿管腔通过分叉。选中目标切面，核对中心、法向和轮廓；修正后点 Apply。",
    "Follow the centerline through the branch. Select a plane and inspect its center, normal and contour. Commit edits with Apply.",
    "walk/planes",
    "placement"
  ],
  [
    "测量与复核",
    "Measure and review",
    "Planes & Measurements → Calculate Metrics",
    "点选切面，在右侧查看净流量曲线。对照同一期的 ROI，确认正向约定后再比较前向、反向和每搏净流量。",
    "Select a plane to inspect its net-flow curve. Check its ROI at the same phase and verify the positive normal before comparing forward, reverse and net volumes per beat.",
    "walk/curve",
    "flow"
  ],
  [
    "质控和导出",
    "Review QC and export",
    "Review & Export → View QC Report",
    "在 Overview 选择切面和时相，切到 Processing 查来源，用 3D Review 核对位置。需要交付数值时选 Plane Measurements (JSON)…，复用位置时选 Plane Coordinates (JSON)…。",
    "Select a plane and phase in Overview, check the recorded steps in Processing and inspect its position in 3D Review. Use Plane Measurements (JSON)… for values or Plane Coordinates (JSON)… for reusable coordinates.",
    "walk/review",
    "reports"
  ]
];
