Object.assign(data.purposes,{
  "algorithms.metrics.export.save_plane_pixelwise_h5": [
    "将逐像素切面结果保存为 H5",
    "Save pixelwise plane measurements to H5"
  ],
  "algorithms.metrics.export._write_plane_pixelwise_h5": [
    "把逐像素测量写入 H5 数据集",
    "Write pixelwise measurements into H5 datasets"
  ],
  "algorithms.metrics.export.load_metrics_as_table": [
    "将已保存的切面指标读成表格",
    "Read saved plane measurements as a table"
  ],
  "algorithms.metrics.export.refresh_pixelwise_validity": [
    "更新逐像素测量的有效性标记",
    "Refresh validity flags for pixelwise data"
  ],
  "io.case_output.save_volume_h5": [
    "保存三维或四维物理场到 H5",
    "Save a volume to H5"
  ],
  "io.case_output.read_volume_field": [
    "从输出文件读取体数据",
    "Read a volume field"
  ],
  "io.case_output.publish_video": [
    "保存已完成的视频输出",
    "Publish an exported video"
  ],
  "io.case_output.atomic_json_write": [
    "通过临时文件安全写入 JSON",
    "Write JSON atomically"
  ],
  "io.case_output._safe_component": [
    "整理可用于文件名的文本",
    "Sanitize a filename component"
  ],
  "io.case_output.case_venc_mode": [
    "取得当前病例的 VENC 选择",
    "Read the VENC mode"
  ],
  "io.case_output.with_case_venc_mode": [
    "把 VENC 选择附加到病例信息",
    "Attach the VENC mode to a case"
  ],
  "io.case_output.case_directory_name": [
    "确定病例的输出目录名",
    "Name the case directory"
  ],
  "io.case_output.case_output_id": [
    "生成区分采集组和编码的输出标识",
    "Identify outputs by acquisition and encoding"
  ],
  "io.case_output.case_directory_owner": [
    "检查结果目录属于哪个病例",
    "Identify the case owning a directory"
  ],
  "io.case_output.case_output_directory": [
    "选择当前病例使用的输出目录",
    "Resolve the case output directory"
  ],
  "io.case_output.video_summary_target": [
    "确定视频摘要的保存位置",
    "Locate the video summary"
  ],
  "io.case_output.timestamped_export_path": [
    "创建带时间标记的导出路径",
    "Create a timestamped export path"
  ],
  "reporting.load_metrics_from_output": [
    "读取输出目录中的测量结果",
    "Load measurements from the output directory"
  ],
  "reporting.print_metrics_summary": [
    "打印测量概况",
    "Print measurement summaries"
  ],
  "reporting._format_path_group": [
    "整理路径组显示文字",
    "Format path group labels"
  ],
  "reporting._fork_side_text": [
    "生成分叉两侧的说明",
    "Describe the two sides of a fork"
  ],
  "reporting.print_qc_summary": [
    "打印质控摘要",
    "Print a QC summary"
  ],
  "reports.batch_html._mapping": [
    "将批处理记录整理为映射",
    "Normalize report data"
  ],
  "reports.batch_html._local_url": [
    "生成本地文件地址",
    "Build a local file URL"
  ],
  "reports.batch_html._local_link": [
    "生成本地结果链接",
    "Link a local result"
  ],
  "reports.batch_html._case_details": [
    "汇总病例详情",
    "Collect case details"
  ],
  "reports.batch_html._case_item": [
    "生成单例在批次列表中的条目",
    "Create a case entry"
  ],
  "reports.batch_html.render_batch_report_html": [
    "根据批处理结果生成 HTML",
    "Render the batch report"
  ],
  "reports.batch_html.save_batch_report_html": [
    "把批处理报告写到磁盘",
    "Save the batch report"
  ],
  "reports.brand.penguin_uri": [
    "生成报告内嵌的 PINGU 标志",
    "Embed the PINGU logo"
  ],
  "reports.case_export.write_case_report": [
    "将病例分析报告写入文件",
    "Write a case report"
  ],
  "reports.geometry.smooth_report_surface": [
    "平滑报告中的血管表面",
    "Smooth report surfaces"
  ],
  "reports.geometry.smooth_report_surface.labels_at": [
    "读取指定位置的标签",
    "Read labels at a location"
  ],
  "reports.geometry._pcmra_slice": [
    "截取 PC-MRA 图像",
    "Extract a PC-MRA slice"
  ],
  "reports.geometry.plane_review_slices": [
    "准备切面复核图像",
    "Prepare plane review images"
  ],
  "reports.geometry._case_paths": [
    "列出当前病例的路径",
    "List case paths"
  ],
  "reports.geometry.read_plane_paths": [
    "从已有输出读取切面路径",
    "Read saved plane paths"
  ],
  "reports.geometry._covers": [
    "检查路径的覆盖范围",
    "Check path coverage"
  ],
  "reports.geometry._same_path": [
    "判断两条路径是否对应",
    "Check for matching paths"
  ],
  "reports.geometry.compare_plane_paths": [
    "比较切面依附的路径",
    "Compare centerline paths"
  ],
  "reports.geometry.add_plane_path_comparison": [
    "把路径比较结果加入报告",
    "Add a path comparison to the report"
  ],
  "reports.html._dict": [
    "将输入整理为字典",
    "Normalize a mapping"
  ],
  "reports.html._list": [
    "将输入整理为列表",
    "Normalize a list"
  ],
  "reports.html._text": [
    "整理报告文字",
    "Prepare display text"
  ],
  "reports.html._number": [
    "读取可显示的数字",
    "Extract a numeric value"
  ],
  "reports.html._first_number": [
    "选取首个可用数字",
    "Find the first usable number"
  ],
  "reports.html._unique": [
    "去除重复项",
    "Remove duplicates"
  ],
  "reports.html._ids": [
    "收集对象编号",
    "Collect object identifiers"
  ],
  "reports.html._point": [
    "读取空间点坐标",
    "Read point coordinates"
  ],
  "reports.html._safe": [
    "规范化报告字段",
    "Normalize report fields"
  ],
  "reports.html._encoded": [
    "编码报告内嵌数据",
    "Encode embedded data"
  ],
  "reports.html._digest": [
    "生成数据标识",
    "Identify data content"
  ],
  "reports.html._esc": [
    "转义 HTML 特殊字符",
    "Escape HTML characters"
  ],
  "reports.html._fmt": [
    "设置数值显示格式",
    "Format a number"
  ],
  "reports.html._status": [
    "读取报告状态",
    "Read report status"
  ],
  "reports.html._worst": [
    "找出最严重的检查状态",
    "Identify the most severe status"
  ],
  "reports.html._state_label": [
    "将状态转换成显示标签",
    "Format a status label"
  ],
  "reports.html._label_definitions": [
    "读取血管标签定义",
    "Read label definitions"
  ],
  "reports.html._label_title": [
    "取得标签显示标题",
    "Name a vessel label"
  ],
  "reports.html._normalise_plane": [
    "规范化切面数据",
    "Normalize plane data"
  ],
  "reports.html._normalise_check": [
    "统一质控检查格式",
    "Normalize a QC check"
  ],
  "reports.html._collect_checks": [
    "汇总质控检查",
    "Collect checks"
  ],
  "reports.html._collect_checks.visit": [
    "遍历检查节点",
    "Visit a check node"
  ],
  "reports.html._normalise_spatial": [
    "整理空间复核信息",
    "Normalize spatial information"
  ],
  "reports.html._build_model": [
    "构建报告所需的数据结构",
    "Assemble report data"
  ],
  "reports.html._badge": [
    "显示检查状态标志",
    "Create a status badge"
  ],
  "reports.html._evidence_markup": [
    "生成证据展示区域",
    "Render review evidence"
  ],
  "reports.html._required_markup": [
    "列出需要完成的项目",
    "List required outputs"
  ],
  "reports.html._measurement_markup": [
    "生成测量结果区",
    "Render measurement results"
  ],
  "reports.html._video_markup": [
    "生成视频播放区",
    "Render video controls"
  ],
  "reports.html._source_evidence": [
    "查找复核证据来源",
    "Find source evidence"
  ],
  "reports.html.render_report_html": [
    "把整份报告渲染成 HTML",
    "Render the complete HTML report"
  ],
  "reports.media.media_signature": [
    "生成媒体缓存标识",
    "Identify cached media"
  ],
  "reports.media.media_signature.token": [
    "为输入生成识别值",
    "Create a content token"
  ],
  "reports.media.review_signature": [
    "判断复核内容是否变化",
    "Check for changes in review data"
  ],
  "reports.media.video_config_signature": [
    "比较视频设置是否变化",
    "Detect video setting changes"
  ],
  "reports.media.metric_family_status": [
    "查询各类指标的完成情况",
    "Check metric family status"
  ],
  "reports.media.available_video_jobs": [
    "列出当前可以制作的视频",
    "List available video jobs"
  ],
  "reports.media.ensure_browser_video": [
    "准备浏览器可播放的视频",
    "Prepare a browser-compatible video"
  ],
  "reports.media.register_report_videos": [
    "登记报告用的视频",
    "Register videos for the report"
  ],
  "reports.media.report_video_records": [
    "读取报告的视频条目",
    "Read video records"
  ],
  "reports.media.prepare_report_media": [
    "准备报告中的图像和视频",
    "Prepare report images and videos"
  ],
  "reports.media.prepare_report_media.publish": [
    "将媒体文件保存到目标位置",
    "Publish prepared media"
  ],
  "reports.overview._coverage": [
    "统计必需项目的覆盖程度",
    "Assess output coverage"
  ],
  "reports.overview.case_overview": [
    "生成病例概览",
    "Build a case overview"
  ],
  "reports.overview._wave": [
    "整理波形数据",
    "Prepare waveform data"
  ],
  "reports.overview.measurement_rows": [
    "构建切面测量表格的行",
    "Create measurement table rows"
  ],
  "reports.overview.alert_markup": [
    "生成报告中的异常提示",
    "Display report alerts"
  ],
  "reports.overview.processing_facts": [
    "提取本次处理的关键信息",
    "Collect processing details"
  ],
  "reports.processing._decision": [
    "整理一个处理步骤的执行决定",
    "Explain a processing decision"
  ],
  "reports.processing.build_processing_audit": [
    "汇总本次病例实际执行的步骤与参数",
    "Summarize executed stages and settings"
  ],
  "reports.review_evidence.encode": [
    "编码复核数据",
    "Encode review data"
  ],
  "reports.review_evidence.encode_json": [
    "将复核信息编码为 JSON",
    "Encode review metadata as JSON"
  ],
  "reports.review_evidence.Frame.__init__": [
    "初始化复核数据容器",
    "Initialize the review data container"
  ],
  "reports.review_evidence.Frame.add": [
    "加入复核数据",
    "Add review data"
  ],
  "reports.review_evidence.Frame.mesh": [
    "整理三维网格",
    "Prepare mesh data"
  ],
  "reports.review_evidence.Frame.geometry": [
    "保存几何信息",
    "Store geometry"
  ],
  "reports.review_evidence.Frame.pack": [
    "打包复核所需的内容",
    "Pack review assets"
  ],
  "reports.review_evidence._correction_applied": [
    "判断背景校正是否已应用",
    "Check whether correction was applied"
  ],
  "reports.review_evidence._uncorrected_input": [
    "取得校正前的输入",
    "Retrieve uncorrected input"
  ],
  "reports.review_evidence._pcmra_frame": [
    "生成单时相 PC-MRA 画面",
    "Generate a PC-MRA frame"
  ],
  "reports.review_evidence._pcmra_assets": [
    "生成报告中的 PC-MRA 图像",
    "Create PC-MRA images"
  ],
  "reports.review_evidence._mask_surface": [
    "从掩膜提取表面",
    "Extract a mask surface"
  ],
  "reports.review_evidence._display_mask": [
    "提取用于显示的掩膜",
    "Select the display mask"
  ],
  "reports.review_evidence._encode_mask_array": [
    "压缩掩膜数组",
    "Encode mask arrays"
  ],
  "reports.review_evidence.build_mask_cleanup_evidence": [
    "比较掩膜清理前后的变化",
    "Compare masks before and after cleanup"
  ],
  "reports.review_evidence._style": [
    "设置复核画面样式",
    "Style the review view"
  ],
  "reports.review_evidence.pathline_frame_settings": [
    "选择粒子轨迹复核帧参数",
    "Select particle frame settings"
  ],
  "reports.review_evidence._pathline_frames": [
    "生成粒子轨迹复核图",
    "Render particle review frames"
  ],
  "reports.review_evidence.build_review_evidence": [
    "汇总报告中的复核数据",
    "Collect evidence for review"
  ],
  "reports.review_html._asset": [
    "提取内嵌媒体",
    "Retrieve embedded media"
  ],
  "reports.review_html._group_order": [
    "确定血管组显示顺序",
    "Order vessel groups"
  ],
  "reports.review_html._stage_data": [
    "取得当前阶段的复核资料",
    "Read review data by stage"
  ],
  "reports.review_html._surface": [
    "生成表面复核内容",
    "Render a surface for review"
  ],
  "reports.review_html._plane": [
    "生成切面复核内容",
    "Render a plane for review"
  ],
  "reports.review_html._pattern_script": [
    "生成交互显示脚本",
    "Prepare interactive display logic"
  ],
  "reports.review_html.render_review_document": [
    "渲染复核页面",
    "Render the review document"
  ],
  "reports.snapshot._report_json_value": [
    "整理可写入报告的 JSON 值",
    "Prepare JSON-compatible report data"
  ],
  "reports.snapshot._processing_steps": [
    "汇总已执行的处理步骤",
    "Summarize completed steps"
  ],
  "reports.snapshot._plane_rule_outcomes": [
    "汇总布面规则的执行结果",
    "Record placement rule outcomes"
  ],
  "reports.snapshot._extracted_paths": [
    "提取中心线路径",
    "Extract centerline paths"
  ],
  "reports.snapshot.build_report_snapshot": [
    "从工作区生成独立报告快照",
    "Capture workspace results for an independent report"
  ],
  "reports.snapshot.render_report_html": [
    "根据快照生成报告网页",
    "Render an HTML report from a snapshot"
  ],
  "reports.snapshot.save_report_html": [
    "把交互报告保存为 HTML",
    "Save the interactive case report as HTML"
  ],
  "reports.spatial._point": [
    "读取复核位置坐标",
    "Read review coordinates"
  ],
  "reports.spatial._integers": [
    "整理索引列表",
    "Prepare index lists"
  ],
  "reports.spatial._paths": [
    "提取可定位的路径",
    "Extract paths for localization"
  ],
  "reports.spatial._path_labels": [
    "查找各路径的血管标签",
    "Resolve path labels"
  ],
  "reports.spatial._label_definitions": [
    "准备分割标签定义",
    "Collect segmentation label definitions"
  ],
  "reports.spatial._local_evaluations": [
    "汇总局部区域检查",
    "Summarize local checks"
  ],
  "reports.spatial._local_evaluations.record": [
    "记录空间定位信息",
    "Record a spatial location"
  ],
  "reports.spatial._boundary_slabs": [
    "确定视野边界附近的区段",
    "Identify regions near the field of view boundary"
  ],
  "reports.spatial._segmentation_context": [
    "整理分割的空间信息",
    "Prepare segmentation context"
  ],
  "reports.spatial._status": [
    "确定局部检查状态",
    "Determine local status"
  ],
  "reports.spatial._aggregate_status": [
    "汇总多项空间检查的状态",
    "Combine spatial check results"
  ],
  "reports.spatial.unavailable_spatial_context": [
    "说明缺少哪些空间复核数据",
    "Explain unavailable spatial data"
  ],
  "reports.spatial._requested_gaps": [
    "查找尚未满足的复核要求",
    "Identify missing review inputs"
  ],
  "reports.spatial.build_spatial_context": [
    "构建可定位到图像的质控信息",
    "Build spatial context for QC"
  ],
  "ui.app.MainWindow._on_export_plane_coordinates": [
    "导出切面中心和法向",
    "Export plane centers and normals"
  ],
  "ui.app.MainWindow._on_export_plane_measurements": [
    "导出切面测量结果",
    "Export plane measurements"
  ],
  "ui.html_view.configure_html_runtime": [
    "配置内嵌网页运行环境",
    "Configure the embedded browser"
  ],
  "ui.html_view._release_3d_context": [
    "释放三维渲染上下文",
    "Release the 3D context"
  ],
  "ui.html_view.HtmlDocumentPane.__init__": [
    "初始化内嵌网页视图",
    "Initialize the HTML view"
  ],
  "ui.html_view.HtmlDocumentPane.load": [
    "打开 HTML 页面",
    "Load an HTML page"
  ],
  "ui.html_view.HtmlDocumentPane.set_stale": [
    "标记网页内容需要刷新",
    "Mark content for refresh"
  ],
  "ui.html_view.HtmlDocumentPane._print_pdf": [
    "将网页导出为 PDF",
    "Export a page to PDF"
  ],
  "ui.html_view.HtmlDocumentPane.shutdown": [
    "关闭内嵌浏览器",
    "Shut down the browser"
  ],
  "ui.html_view.HtmlDocumentDialog.__init__": [
    "初始化网页查看窗口",
    "Initialize the document window"
  ],
  "ui.html_view.HtmlDocumentDialog.reject": [
    "取消网页查看",
    "Cancel viewing"
  ],
  "ui.html_view.HtmlDocumentDialog.done": [
    "结束网页查看",
    "Finish viewing"
  ],
  "ui.html_view.HtmlDocumentDialog.closeEvent": [
    "处理网页窗口关闭",
    "Handle document closure"
  ],
  "ui.html_view.open_html_document": [
    "打开本地 HTML 文档",
    "Open a local HTML document"
  ],
  "ui.html_view.open_html_document.closed": [
    "在网页关闭后恢复界面",
    "Restore the interface after closing"
  ],
  "ui.panels.review._case_report_key": [
    "识别当前病例报告",
    "Identify the case report"
  ],
  "ui.panels.review._export_error": [
    "显示导出失败原因",
    "Display export errors"
  ],
  "ui.panels.review.ReviewMixin._record_export_result": [
    "记录导出结果",
    "Record export results"
  ],
  "ui.panels.review.ReviewMixin._report_attempt": [
    "记录本次报告生成情况",
    "Record report generation status"
  ],
  "ui.panels.review.ReviewMixin._capture_report_images": [
    "采集报告所需的视图图像",
    "Capture report images"
  ],
  "ui.panels.review.ReviewMixin._capture_report_images.encoded": [
    "编码复核画面",
    "Encode a review image"
  ],
  "ui.panels.review.ReviewMixin._on_export_analysis_report": [
    "发起分析报告导出",
    "Start report export"
  ],
  "ui.panels.review.ReviewMixin._on_export_analysis_report.export": [
    "执行分析报告保存",
    "Save the analysis report"
  ],
  "ui.panels.review.ReviewMixin._open_report_file": [
    "打开已生成的报告",
    "Open a report file"
  ],
  "ui.panels.review.ReviewMixin._report_preview_dir": [
    "确定报告预览目录",
    "Locate report previews"
  ]
});
