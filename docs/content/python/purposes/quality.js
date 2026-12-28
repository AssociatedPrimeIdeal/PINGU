Object.assign(data.purposes,{
  "quality._json_value": [
    "将质控数据转成 JSON 可保存的值",
    "Prepare QC values for JSON"
  ],
  "quality._check": [
    "构建单项质控检查",
    "Create a quality check"
  ],
  "quality._sample_flow": [
    "采样流量数据",
    "Sample flow data"
  ],
  "quality._graph_topology": [
    "汇总血管图连接关系",
    "Summarize graph topology"
  ],
  "quality._path_tangent": [
    "估计切面附近的路径切向量",
    "Estimate the local path tangent"
  ],
  "quality._plane_geometry_stats": [
    "计算切面的几何质控指标",
    "Calculate plane geometry statistics"
  ],
  "quality._finite_summary": [
    "汇总有限数值的统计量",
    "Summarize finite values"
  ],
  "quality._peak_flow_rate": [
    "提取峰值流量",
    "Extract peak flow rate"
  ],
  "quality._metric_statistics": [
    "统计已有的测量指标",
    "Summarize measurements"
  ],
  "quality._path_owner_labels": [
    "确定路径所属的血管标签",
    "Identify vessel labels by path"
  ],
  "quality._label_names": [
    "将标签编号转换为名称",
    "Resolve vessel names"
  ],
  "quality._flow_hierarchy_report": [
    "生成分支流量层级报告",
    "Build a flow hierarchy report"
  ],
  "quality._flow_hierarchy_report.label_name": [
    "查找单个标签的名称",
    "Look up one label"
  ],
  "quality._flow_hierarchy_report.sort_flow": [
    "按流量排列分支",
    "Order branches by flow"
  ],
  "quality._flow_hierarchy_report.assign_names": [
    "为分支分配显示名称",
    "Assign branch names"
  ],
  "quality._flow_hierarchy_report.build_node": [
    "构建流量层级中的节点",
    "Construct a hierarchy node"
  ],
  "quality.build_quality_report": [
    "汇总当前病例的质量检查",
    "Collect quality checks for the current case"
  ],
  "quality.save_quality_report": [
    "保存病例质控报告",
    "Save the case quality report"
  ],
  "quality.checks._edge_key": [
    "统一边的端点标识",
    "Canonicalize edge endpoints"
  ],
  "quality.checks._cleanup_evidence": [
    "提取血管图清理前后的证据",
    "Collect graph cleanup evidence"
  ],
  "quality.checks._retention_units": [
    "确定保留率的统计单位",
    "Determine retention units"
  ],
  "quality.checks.build_cycle_check": [
    "检查环路清理结果",
    "Check cycle removal"
  ],
  "quality.checks._percent": [
    "将比例转换为百分数",
    "Convert a ratio to a percentage"
  ],
  "quality.checks._detail": [
    "生成检查项的详细信息",
    "Describe a check"
  ],
  "quality.checks._label_summary": [
    "汇总各分割标签的状态",
    "Summarize label status"
  ],
  "quality.checks.build_exclusion_checks": [
    "检查被排除的路径和区域",
    "Check excluded paths and regions"
  ],
  "quality.checks.build_plane_placement_checks": [
    "检查切面位置及跳过的原因",
    "Check plane positions and reasons for skipped placements"
  ],
  "quality.checks.build_plane_placement_checks.append": [
    "加入一项布面检查",
    "Append a placement check"
  ],
  "quality.completeness._finite": [
    "判断数值是否有限",
    "Check for finite values"
  ],
  "quality.completeness.valid_samples": [
    "统计有效时相测量点",
    "Count valid samples"
  ],
  "quality.completeness.valid_samples.present": [
    "检查所需结果是否存在",
    "Check result availability"
  ],
  "quality.completeness.export_metric": [
    "准备导出的指标记录",
    "Prepare a metric for export"
  ],
  "quality.completeness._plan_gaps": [
    "找出方案中未生成的切面",
    "Find missing planned planes"
  ],
  "quality.completeness._requested_families": [
    "列出本次请求的指标类别",
    "List requested metric families"
  ],
  "quality.completeness.pwv_available": [
    "判断脉搏波速度结果是否可用",
    "Check PWV availability"
  ],
  "quality.completeness._metric_gaps": [
    "查找未完成的指标测量",
    "Identify incomplete measurements"
  ],
  "quality.completeness.build_completeness": [
    "汇总切面与指标的完整性",
    "Assess result completeness"
  ],
  "quality.completeness.build_completeness.add": [
    "加入一项完整性检查",
    "Append a completeness check"
  ],
  "quality.locations.qc_status": [
    "确定质控状态",
    "Determine QC status"
  ],
  "quality.locations._issue": [
    "整理一项质控问题",
    "Describe a QC issue"
  ],
  "quality.locations.annotate_checks": [
    "将定位信息附加到质控检查",
    "Attach locations to checks"
  ],
  "quality.locations.annotate_checks.legacy_details": [
    "读取较早格式的检查结果",
    "Read legacy check details"
  ],
  "quality.locations.iter_issues": [
    "遍历质控问题",
    "Iterate over QC issues"
  ],
  "quality.locations.iter_issues.visit": [
    "遍历检查记录",
    "Visit check records"
  ],
  "quality.locations.issue_anchors": [
    "为问题生成可跳转的定位信息",
    "Link issues to image locations"
  ],
  "ui.panels.review._quality_state_key": [
    "生成当前质控状态标识",
    "Identify QC state"
  ],
  "ui.panels.review.ReviewMixin._build_review_params": [
    "整理复核参数",
    "Prepare review parameters"
  ],
  "ui.panels.review.ReviewMixin._toggle_flow_details": [
    "切换流量详情显示",
    "Toggle flow details"
  ],
  "ui.panels.review.ReviewMixin._fit_completeness_panel": [
    "调整完整性面板尺寸",
    "Fit the completeness panel"
  ],
  "ui.panels.review.ReviewMixin._set_completeness_visible": [
    "切换完整性面板可见性",
    "Set panel visibility"
  ],
  "ui.panels.review.ReviewMixin._toggle_stage_qc_panel": [
    "显示或隐藏阶段质控区",
    "Toggle stage QC"
  ],
  "ui.panels.review.ReviewMixin._qc_busy": [
    "检查质控任务是否正在执行",
    "Check QC task status"
  ],
  "ui.panels.review.ReviewMixin._schedule_result_check": [
    "安排结果完整性检查",
    "Schedule an output check"
  ],
  "ui.panels.review.ReviewMixin._refresh_stage_qc": [
    "刷新阶段质控信息",
    "Refresh stage QC"
  ],
  "ui.panels.review.ReviewMixin._update_completeness_button": [
    "更新完整性按钮",
    "Update the completeness button"
  ],
  "ui.panels.review.ReviewMixin._clear_result_rows": [
    "清空结果条目",
    "Clear result rows"
  ],
  "ui.panels.review.ReviewMixin._show_completeness_message": [
    "显示结果完整性提示",
    "Display completeness status"
  ],
  "ui.panels.review.ReviewMixin._completeness_count": [
    "统计已完成结果数量",
    "Count completed results"
  ],
  "ui.panels.review.ReviewMixin._completeness_issue": [
    "解释缺少的结果",
    "Explain missing outputs"
  ],
  "ui.panels.review.ReviewMixin._locate_missing_result": [
    "定位未完成的测量或步骤",
    "Locate an incomplete result"
  ],
  "ui.panels.review.ReviewMixin._quality_error": [
    "显示质量检查错误",
    "Display a QC error"
  ],
  "ui.panels.review.ReviewMixin._refresh_quality_panel": [
    "刷新质控面板",
    "Refresh quality checks"
  ],
  "ui.panels.review.ReviewMixin._refresh_quality_panel.generate": [
    "生成当前病例的质控结果",
    "Generate case checks"
  ],
  "ui.panels.review.ReviewMixin._display_quality_report": [
    "在界面展示质控报告",
    "Show the QC report"
  ],
  "ui.panels.review.ReviewMixin._quality_mean_sd": [
    "计算质控数值均值和标准差",
    "Calculate mean and standard deviation"
  ],
  "ui.panels.review.ReviewMixin._quality_flow_statistics_text": [
    "整理流量统计文字",
    "Format flow statistics"
  ],
  "ui.panels.review.ReviewMixin._quality_consistency_text": [
    "整理流量一致性说明",
    "Describe flow consistency"
  ],
  "ui.panels.review.ReviewMixin._add_quality_flow_path_item": [
    "将血管路径加入流量树",
    "Add a path to the flow tree"
  ],
  "ui.panels.review.ReviewMixin._add_quality_flow_path_item.number": [
    "格式化质控数值",
    "Format QC values"
  ],
  "ui.panels.review.ReviewMixin._populate_quality_flow_tree": [
    "构建血管流量层级树",
    "Build the flow hierarchy"
  ],
  "ui.panels.review.ReviewMixin._on_export_quality_report": [
    "导出质控报告",
    "Export a QC report"
  ],
  "ui.panels.review.ReviewMixin._open_qc_placeholder": [
    "在生成报告前打开预览窗口",
    "Open the preview window"
  ],
  "ui.panels.review.ReviewMixin._generate_case_qc": [
    "创建当前病例的质控内容",
    "Generate case review content"
  ],
  "ui.panels.review.ReviewMixin._write_case_qc": [
    "保存病例质控文件",
    "Write the case review"
  ],
  "ui.panels.review.ReviewMixin._write_case_qc.generate": [
    "执行病例质控任务",
    "Run case QC"
  ],
  "ui.panels.review.ReviewMixin._on_open_case_qc": [
    "打开当前病例质控结果",
    "Open case QC"
  ]
});
