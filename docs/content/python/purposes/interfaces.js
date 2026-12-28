Object.assign(data.purposes,{
  "pingu.__getattr__": [
    "按需加载顶层公开接口",
    "Load top-level interfaces on demand"
  ],
  "api.PINGUConfig.from_config_dir": [
    "读取配置目录并应用显式参数",
    "Read JSON configuration files and apply explicit overrides"
  ],
  "api.build_workspace": [
    "把分析配置转换为可逐步操作的工作区",
    "Prepare a workspace from analysis settings",
    "用于自己控制加载和处理顺序。创建工作区后仍需载入病例。",
    "Use this to control the processing order. Load a case after creating the workspace."
  ],
  "api._select_case_venc": [
    "选择本次病例使用的速度编码",
    "Select the velocity encoding for this case"
  ],
  "api.run_case": [
    "对一个病例执行配置好的分析流程",
    "Run the configured analysis for one case",
    "从 H5 或其他受支持的输入开始，需要一次完成加载、分析与导出时使用。只运行某一步可用 `PipelineEngine.run_step`。",
    "Use this to process one input through loading, analysis and export. Use `PipelineEngine.run_step` for a single stage."
  ],
  "api.run_batch": [
    "对多个病例应用同一套分析配置",
    "Process multiple cases with one configuration",
    "传入病例路径或目录。需要跨病例核对状态和输出时，从这里开始。",
    "Supply paths or directories to run the same analysis and review results across cases."
  ],
  "api.run_batch.process": [
    "按当前批处理设置分析一个病例",
    "Process one case in a batch"
  ],
  "batch.processing.case_status": [
    "判断单例处理状态",
    "Determine case status"
  ],
  "batch.processing.checkpoint_batch": [
    "保存当前批处理进度",
    "Save batch progress"
  ],
  "batch.processing.record_batch_result": [
    "记录一个病例的处理结果",
    "Record one case result"
  ],
  "batch.processing._normalize_requested_items": [
    "统一请求的计算项目",
    "Normalize requested outputs"
  ],
  "batch.processing._requested_metric_flags": [
    "确定应计算的附加指标",
    "Select additional metrics"
  ],
  "batch.processing._requested_video_flags": [
    "确定要导出的视频",
    "Select videos to export"
  ],
  "batch.processing._record_timing": [
    "记录步骤耗时",
    "Record step duration"
  ],
  "batch.processing._timing_payload": [
    "整理各阶段的运行时间",
    "Collect stage timings"
  ],
  "batch.processing._dissipation_summary": [
    "汇总黏性耗散结果",
    "Summarize viscous dissipation"
  ],
  "batch.processing._format_timing_parts": [
    "整理耗时显示文字",
    "Format timing information"
  ],
  "batch.processing._case_config": [
    "汇总实际使用的病例参数",
    "Collect effective case settings"
  ],
  "batch.processing._case_config.serializable": [
    "将配置项转换成可保存的数据",
    "Convert settings for serialization"
  ],
  "batch.processing._export_phase_unwrap": [
    "导出相位解缠结果",
    "Export phase unwrapping results"
  ],
  "batch.processing._make_cli_autoseg_progress_handler": [
    "构建终端自动分割进度回调",
    "Create a CLI progress callback for segmentation"
  ],
  "batch.processing._make_cli_autoseg_progress_handler._handler": [
    "显示分割进度",
    "Display segmentation progress"
  ],
  "batch.processing.process_single": [
    "按配置执行单个病例的计算和导出",
    "Process and export one case"
  ],
  "batch.processing.process_single.progress": [
    "报告当前处理进度",
    "Report processing progress"
  ],
  "batch.processing.process_single._run_video": [
    "执行单个视频任务",
    "Run one video job"
  ],
  "batch.processing._check_exports": [
    "核对请求的输出是否齐全",
    "Verify required outputs"
  ],
  "batch.processing._finish_reports": [
    "完成病例报告与摘要导出",
    "Finish case reports and summaries"
  ],
  "batch.processing._finish_reports.rebuild": [
    "重新构建报告内容",
    "Rebuild report content"
  ],
  "batch.processing._finish_reports.publish_json": [
    "发布 JSON 结果",
    "Publish JSON results"
  ],
  "batch.processing._case_summary": [
    "汇总病例信息和测量结果",
    "Summarize case data and measurements"
  ],
  "batch.processing._export_case_html_report": [
    "导出病例 HTML 报告",
    "Export a case report to HTML"
  ],
  "batch.processing._video_status": [
    "检查视频输出状态",
    "Check video export status"
  ],
  "batch.processing._refresh_output_status": [
    "重新检查病例输出完整性",
    "Recheck case output completeness"
  ],
  "batch.processing.merge_video_export": [
    "把视频导出记录合并到病例摘要",
    "Merge video records into the case summary"
  ],
  "batch.processing._write_case_summary": [
    "写入病例摘要文件",
    "Write the case summary"
  ],
  "batch.processing.collect_input_items": [
    "从输入路径收集待处理项目",
    "Collect input cases"
  ],
  "batch.processing.build_base_workspace": [
    "准备批处理使用的基础工作区",
    "Initialize the batch workspace"
  ],
  "batch.processing.run_batch": [
    "按批处理配置处理全部输入",
    "Process the configured batch"
  ],
  "batch.processing.run_batch.process": [
    "按批处理设置运行当前病例",
    "Process the current batch item"
  ],
  "batch.runner._write_time_summary": [
    "写入各病例的耗时汇总",
    "Summarize processing times by case"
  ],
  "batch.runner.run_batch_cases": [
    "调度批次中的病例并记录处理结果",
    "Schedule cases and record results"
  ],
  "batch.status.completion_status": [
    "根据必需输出判断任务完成状态",
    "Check required outputs"
  ],
  "batch.status.counts_text": [
    "将有效数量和总数整理为文本",
    "Format valid and total counts"
  ],
  "batch.status.output_exists": [
    "检查输出文件是否存在",
    "Check for an output file"
  ],
  "cli.build_parser": [
    "构建命令行参数解析器",
    "Define command-line arguments"
  ],
  "cli._task_help": [
    "显示当前子命令的帮助和示例",
    "Show help for a command"
  ],
  "cli._inspect_inputs": [
    "预览各 H5 采集组和标定信息",
    "Preview acquisitions and calibration"
  ],
  "cli._print_run_summary": [
    "打印病例成功状态和有效测量数",
    "Print processing status and valid counts"
  ],
  "cli._run_analysis": [
    "根据命令行配置启动分析",
    "Start the configured analysis"
  ],
  "cli.main": [
    "解析命令并调用相应的检查、预编译或处理流程",
    "Parse arguments and dispatch the selected task"
  ],
  "config.resolve_config_dir": [
    "确定配置文件所在目录",
    "Locate the configuration directory"
  ],
  "config._deep_merge": [
    "递归合并嵌套配置",
    "Merge nested settings"
  ],
  "config.normalize_render_style_cfg": [
    "统一渲染样式参数",
    "Normalize rendering styles"
  ],
  "config.normalize_render_style_cfg.number": [
    "校验数值选项",
    "Validate numeric input"
  ],
  "config.normalize_render_style_cfg.boolean": [
    "解析开关值",
    "Parse a switch value"
  ],
  "config.normalize_render_style_cfg.color": [
    "解析颜色值",
    "Parse color settings"
  ],
  "config._resolve_render_style_cfg": [
    "计算实际使用的渲染样式",
    "Resolve effective rendering styles"
  ],
  "config.load_config_module": [
    "读取一个模块的配置文件",
    "Load one configuration module"
  ],
  "config.load_config_bundle": [
    "加载整套 JSON 配置",
    "Load the JSON configuration bundle"
  ],
  "config._pathline_model_payload": [
    "整理路径线模型参数",
    "Prepare pathline model settings"
  ],
  "config._pathline_model_payload.pick": [
    "选取指定的配置项",
    "Select one setting"
  ],
  "config._coerce_render_clim": [
    "整理色标上下限",
    "Normalize color limits"
  ],
  "config._coerce_window_size": [
    "校验渲染窗口尺寸",
    "Validate window dimensions"
  ],
  "config._feature_render_cfg": [
    "提取指定功能的渲染配置",
    "Read rendering settings by feature"
  ],
  "config.migrate_plane_material": [
    "转换旧版切面材质配置",
    "Convert legacy plane materials"
  ],
  "config._plane_render_cfg": [
    "生成切面渲染参数",
    "Prepare plane rendering settings"
  ],
  "config._legacy_plane_video_cfg": [
    "读取旧版切面视频配置",
    "Read legacy video settings"
  ],
  "config._resolve_clim": [
    "确定当前颜色映射范围",
    "Resolve color limits"
  ],
  "config._resolve_bar_cfg": [
    "确定色标的显示方式",
    "Determine color bar settings"
  ],
  "config.resolve_render_settings": [
    "合并渲染设置",
    "Combine rendering settings"
  ],
  "config._build_derived_metrics_config": [
    "建立派生指标的计算配置",
    "Configure derived metrics"
  ],
  "config.apply_config_bundle_to_workspace": [
    "将整套参数应用到工作区",
    "Apply settings to the workspace"
  ],
  "config.bundle_to_pingu_kwargs": [
    "将配置转换为 PINGUConfig 的构造参数",
    "Prepare PINGUConfig arguments"
  ],
  "core.__getattr__": [
    "按需加载核心模块中的对象",
    "Load core objects on demand"
  ],
  "runtime.paths.portable_root": [
    "定位便携版根目录",
    "Locate the portable installation"
  ],
  "runtime.paths.default_config_dir": [
    "查找随程序提供的配置目录",
    "Find bundled settings"
  ],
  "runtime.paths.portable_models_dir": [
    "定位便携版模型目录",
    "Locate portable models"
  ],
  "runtime.paths.portable_model_folder": [
    "查找指定模型文件夹",
    "Find a model directory"
  ],
  "runtime.paths._verified_model_digest": [
    "获取已核实的模型文件标识",
    "Read the verified model identifier"
  ],
  "runtime.paths.model_file_digest": [
    "计算模型文件的内容标识",
    "Calculate the model file digest"
  ],
  "runtime.paths.verify_joint_model": [
    "检查联合模型文件是否完整",
    "Verify joint model integrity"
  ],
  "runtime.paths.joint_checkpoint_path": [
    "确定联合模型权重路径",
    "Locate joint model weights"
  ],
  "runtime.resources.available_cpu_threads": [
    "查询可用的 CPU 线程数",
    "Count available CPU threads"
  ],
  "runtime.resources.available_cpu_cores": [
    "查询可用的 CPU 核心数",
    "Count available CPU cores"
  ],
  "runtime.resources.metric_memory_budget": [
    "估算指标计算可用的内存",
    "Estimate the measurement memory budget"
  ],
  "runtime.resources.recent_metric_workers": [
    "读取上次测量使用的进程数",
    "Read the previous worker count"
  ],
  "runtime.resources.metric_processes": [
    "决定测量进程数量",
    "Select measurement processes"
  ],
  "runtime.resources.memory_budget_bytes": [
    "将内存预算换算为字节",
    "Calculate memory limits in bytes"
  ],
  "runtime.resources.bounded_workers": [
    "按可用资源限制并行任务数",
    "Limit concurrency to available resources"
  ],
  "runtime.resources.cache_bytes": [
    "统计缓存占用的字节数",
    "Measure cache usage"
  ],
  "runtime.resources.ByteLRUCache.__init__": [
    "初始化有容量上限的缓存",
    "Initialize a bounded cache"
  ],
  "runtime.resources.ByteLRUCache.__getitem__": [
    "按键查找缓存",
    "Look up a cached value"
  ],
  "runtime.resources.ByteLRUCache.get": [
    "读取缓存或返回默认值",
    "Read a value or its default"
  ],
  "runtime.resources.ByteLRUCache.__setitem__": [
    "写入缓存并控制占用",
    "Cache a value within the size limit"
  ],
  "runtime.resources.ByteLRUCache.__delitem__": [
    "删除缓存项",
    "Delete an entry"
  ],
  "runtime.resources.ByteLRUCache.pop": [
    "取出并移除缓存项",
    "Retrieve and remove an entry"
  ],
  "runtime.resources.ByteLRUCache.clear": [
    "清空缓存",
    "Clear the cache"
  ],
  "runtime.tasks.CancellationToken.__init__": [
    "初始化任务取消标志",
    "Initialize cancellation state"
  ],
  "runtime.tasks.CancellationToken.cancel": [
    "请求取消当前任务",
    "Request cancellation"
  ],
  "runtime.tasks.CancellationToken.cancelled": [
    "查看任务是否已取消",
    "Check cancellation status"
  ],
  "runtime.tasks.CancellationToken.check": [
    "遇到取消请求时停止当前操作",
    "Stop if cancellation was requested"
  ],
  "runtime.tasks.check_cancelled": [
    "检查当前任务的取消状态",
    "Check the current cancellation token"
  ],
  "runtime.tasks.report_progress": [
    "发送任务进度信息",
    "Report task progress"
  ],
  "runtime.tasks.current_cancellation_token": [
    "获取当前的任务取消标志",
    "Retrieve the current cancellation token"
  ],
  "runtime.tasks.task_scope": [
    "为一段计算设置任务上下文",
    "Set the task context"
  ],
  "runtime.tasks.stop_process": [
    "停止工作进程",
    "Stop a worker process"
  ],
  "ui.__getattr__": [
    "加载图形界面公开对象",
    "Load GUI interfaces"
  ],
  "ui.launcher._is_forwarded_x11": [
    "检查是否为 X11 转发会话",
    "Detect X11 forwarding"
  ],
  "ui.launcher._display_is_reachable": [
    "检查图形显示服务是否可达",
    "Check display connectivity"
  ],
  "ui.launcher._reachable_local_displays": [
    "查找可访问的本地显示器",
    "Find accessible local displays"
  ],
  "ui.launcher._configure_ssh_rendering": [
    "配置远程连接时的渲染方式",
    "Configure remote rendering"
  ],
  "ui.launcher.validate_display": [
    "检查图形显示环境",
    "Validate the display environment"
  ],
  "ui.launcher.build_parser": [
    "解析界面启动参数",
    "Parse GUI launch options"
  ],
  "ui.launcher.launch_gui": [
    "启动图形应用并打开主窗口",
    "Open the PINGU desktop application"
  ],
  "ui.launcher.main": [
    "从命令行启动界面",
    "Launch the GUI from the command line"
  ],
  "PINGUConfig": [
    "集中设置输入、算法和导出参数",
    "Configure inputs, analysis and exports",
    "把同一套设置传给单例或批处理入口。要以配置文件为基础，使用 `PINGUConfig.from_config_dir`。",
    "Share the same settings across one case or a batch. Use `PINGUConfig.from_config_dir` to start with configuration files."
  ]
});
