Object.assign(data.purposes,{
  "core.artifacts._array_fingerprint": [
    "计算数组内容标识",
    "Identify array contents"
  ],
  "core.artifacts._payload_fingerprint": [
    "计算配置和数据的标识",
    "Identify settings and data"
  ],
  "core.artifacts.derived_artifact_signatures": [
    "按指标类别生成缓存有效性标识",
    "Generate cache keys by metric family"
  ],
  "core.artifacts.drop_stale_pixelwise_family": [
    "移除失效的逐像素派生结果",
    "Discard stale pixelwise results"
  ],
  "core.artifacts.derived_artifact_validity": [
    "检查派生结果与当前输入是否匹配",
    "Validate derived results against current inputs"
  ],
  "core.models.parse_indexed_data_key": [
    "解析带索引的数据标识",
    "Parse an indexed data key"
  ],
  "core.models.StepId.label": [
    "读取步骤的显示名称",
    "Read the step label"
  ],
  "core.models.StepId.top_row_steps": [
    "列出工作流上排步骤",
    "List upper workflow steps"
  ],
  "core.models.StepId.bottom_row_steps": [
    "列出工作流下排步骤",
    "List lower workflow steps"
  ],
  "core.models.StepId.extra_row_steps": [
    "列出附加处理步骤",
    "List additional steps"
  ],
  "core.models.PreprocessParams.to_dict": [
    "将预处理参数整理为字典",
    "Export preprocessing settings"
  ],
  "core.models.PreprocessParams.from_dict": [
    "从字典恢复预处理参数",
    "Restore preprocessing settings"
  ],
  "core.models._validate_flow_c_threshold": [
    "校验流量筛选阈值",
    "Validate the flow consistency threshold"
  ],
  "core.models._label_ids": [
    "读取标签编号",
    "Read label identifiers"
  ],
  "core.models._parse_label_groups": [
    "将标签设置解析成血管组",
    "Parse vessel groups"
  ],
  "core.models._LabelSettings.label_settings": [
    "查找当前标签设置",
    "Look up label settings"
  ],
  "core.models._LabelSettings.browser_color_for_group": [
    "确定分组在对象列表中的颜色",
    "Select the browser group color"
  ],
  "core.models._LabelSettings.scene_color_for_group": [
    "确定分组在三维视图中的颜色",
    "Select the scene group color"
  ],
  "core.models._label_options": [
    "列出可选的分割标签",
    "List label choices"
  ],
  "core.models.DerivedMetricsParams.to_dict": [
    "将派生指标设置整理为字典",
    "Export derived metric settings"
  ],
  "core.models.DerivedMetricsParams.from_dict": [
    "从字典恢复派生指标设置",
    "Restore derived metric settings"
  ],
  "core.models.DerivedMetricsParams.smoothing_iteration": [
    "读取平滑迭代次数",
    "Read smoothing iterations"
  ],
  "core.models.DerivedMetricsParams.smoothing_iteration.setter": [
    "设置平滑迭代次数",
    "Set smoothing iterations"
  ],
  "core.models.DerivedMetricsParams.viscosity": [
    "读取动力黏度",
    "Read dynamic viscosity"
  ],
  "core.models.DerivedMetricsParams.viscosity.setter": [
    "设置动力黏度",
    "Set dynamic viscosity"
  ],
  "core.models.DerivedMetricsParams.inward_distance": [
    "读取向管腔内采样的距离",
    "Read inward sampling distance"
  ],
  "core.models.DerivedMetricsParams.inward_distance.setter": [
    "设置向管腔内采样的距离",
    "Set inward sampling distance"
  ],
  "core.models.DerivedMetricsParams.parabolic_fitting": [
    "读取抛物线拟合开关",
    "Check the parabolic fit option"
  ],
  "core.models.DerivedMetricsParams.parabolic_fitting.setter": [
    "设置抛物线拟合开关",
    "Enable or disable parabolic fitting"
  ],
  "core.models.DerivedMetricsParams.no_slip_condition": [
    "读取无滑移边界条件",
    "Check the no-slip condition"
  ],
  "core.models.DerivedMetricsParams.no_slip_condition.setter": [
    "设置无滑移边界条件",
    "Set the no-slip condition"
  ],
  "core.models.DerivedMetricsParams.rho": [
    "读取流体密度",
    "Read fluid density"
  ],
  "core.models.DerivedMetricsParams.rho.setter": [
    "设置流体密度",
    "Set fluid density"
  ],
  "core.models.LabelParams.to_dict": [
    "将标签设置整理为字典",
    "Export label settings"
  ],
  "core.models.LabelParams.from_dict": [
    "从字典恢复标签设置",
    "Restore label settings"
  ],
  "core.models.LoaderParams.to_dict": [
    "将数据加载设置整理为字典",
    "Export loader settings"
  ],
  "core.models.LoaderParams.from_dict": [
    "从字典恢复数据加载设置",
    "Restore loader settings"
  ],
  "core.models.PipelineFlags.mark_done": [
    "将处理步骤标为完成",
    "Mark a step as complete"
  ],
  "core.models.PipelineFlags.is_done": [
    "检查指定步骤是否完成",
    "Check step completion"
  ],
  "core.models.PipelineFlags.reset": [
    "重置工作流进度",
    "Reset pipeline progress"
  ],
  "core.models.Workspace.copy_for_task": [
    "复制后台计算需要的工作区状态",
    "Copy workspace state for a task"
  ],
  "core.models.Workspace.copy_for_task.clone": [
    "复制任务需要的工作区字段",
    "Copy task-specific fields"
  ],
  "core.models.Workspace.time_count": [
    "取得心动时相数",
    "Count cardiac phases"
  ],
  "core.models.Workspace.availability": [
    "检查分割来源是否可用",
    "Check source availability"
  ],
  "core.models.Workspace.has_flow": [
    "检查工作区是否已有速度场",
    "Check for velocity data"
  ],
  "core.models.Workspace.unique_labels": [
    "枚举分割中的不同标签",
    "List unique labels"
  ],
  "core.models.Workspace.add_object": [
    "把对象加入工作区",
    "Add a workspace object"
  ],
  "core.models.Workspace.remove_object": [
    "从工作区删除对象",
    "Remove a workspace object"
  ],
  "core.models.Workspace.remove_object_by_data_key": [
    "按数据标识删除对象",
    "Remove objects by data key"
  ],
  "core.models.Workspace.remove_objects_by_prefix": [
    "按标识前缀批量删除对象",
    "Remove objects by key prefix"
  ],
  "core.models.Workspace.set_object_visible_by_data_key": [
    "按数据标识切换对象可见性",
    "Toggle visibility by data key"
  ],
  "core.models.Workspace.clear_derived_layers": [
    "清空派生物理量图层",
    "Remove derived layers"
  ],
  "core.models.Workspace._clear_geometry": [
    "清除当前几何分析结果",
    "Clear geometric results"
  ],
  "core.models.Workspace.reset_all": [
    "重置整个工作区",
    "Reset the workspace"
  ],
  "core.models.Workspace.snapshot_dict": [
    "生成可保存的工作区快照",
    "Capture workspace state"
  ],
  "core.models.Workspace.snapshot_dict.arr": [
    "整理快照中的数组",
    "Prepare an array for storage"
  ],
  "core.models.Workspace.restore_dict": [
    "从快照恢复工作区",
    "Restore workspace state"
  ],
  "core.models.Workspace.restore_dict.nparr": [
    "将保存值还原为数组",
    "Recover a stored array"
  ],
  "core.pipeline.StepResult.__init__": [
    "记录单步处理的成功状态、跳过原因和输出",
    "Record step outcome and outputs"
  ],
  "core.pipeline._pack_review_stages": [
    "整理供复核的中间阶段",
    "Pack intermediate review stages"
  ],
  "core.pipeline.PipelineEngine._group_data_key": [
    "生成血管组的数据标识",
    "Identify vessel group data"
  ],
  "core.pipeline.PipelineEngine._group_object_name": [
    "生成血管组的对象名称",
    "Name a vessel group object"
  ],
  "core.pipeline.PipelineEngine._special_label_values": [
    "读取特殊血管组的标签值",
    "Read special vessel labels"
  ],
  "core.pipeline.PipelineEngine._indexed_object_name": [
    "生成带序号的对象名称",
    "Name indexed objects"
  ],
  "core.pipeline.PipelineEngine._label_name_for_value": [
    "按标签数值查找血管名称",
    "Look up a vessel by label"
  ],
  "core.pipeline.PipelineEngine._build_group_specs": [
    "整理各血管组的计算范围",
    "Define processing groups"
  ],
  "core.pipeline.PipelineEngine._register_derived_scene_objects": [
    "把派生结果加入可显示对象",
    "Register derived scene objects"
  ],
  "core.pipeline.PipelineEngine._output_dir": [
    "确定病例结果目录",
    "Locate the output directory"
  ],
  "core.pipeline.PipelineEngine._json_safe": [
    "将分析数据转换为 JSON 可保存的值",
    "Prepare data for JSON"
  ],
  "core.pipeline.PipelineEngine.load_data": [
    "将病例数据装入工作区",
    "Load a case into the workspace"
  ],
  "core.pipeline.PipelineEngine.preprocess": [
    "按当前参数预处理数据",
    "Preprocess workspace data"
  ],
  "core.pipeline.PipelineEngine.run_step": [
    "按 StepId 执行一个工作区处理步骤",
    "Run one workspace processing step by its StepId"
  ],
  "core.pipeline.PipelineEngine._install_joint_fields": [
    "将联合推理得到的场写入工作区",
    "Install joint model outputs"
  ],
  "core.pipeline.PipelineEngine._mark_velocity_downstream_pending": [
    "标记依赖速度场的处理步骤需要重算",
    "Flag velocity-dependent steps for recalculation"
  ],
  "core.pipeline.PipelineEngine._recovered_lv_mask": [
    "取得低 VENC 已恢复区域的掩膜",
    "Identify recovered low-VENC voxels"
  ],
  "core.pipeline.PipelineEngine._restore_corrected_dv_sides": [
    "恢复已完成校正的高低 VENC 数据",
    "Restore corrected low and high VENC data"
  ],
  "core.pipeline.PipelineEngine._ensure_derived_metrics": [
    "按需计算缺少或失效的派生量",
    "Recompute missing or stale metrics"
  ],
  "core.pipeline.PipelineEngine._clear_global_family_stale": [
    "清除全局指标的失效标记",
    "Clear stale flags for global metrics"
  ],
  "core.pipeline.PipelineEngine._step_compute_derived_metrics": [
    "按当前选择计算附加物理量",
    "Compute requested derived quantities"
  ],
  "core.preprocessing.correction_report": [
    "读取特定编码的背景校正信息",
    "Read correction diagnostics by encoding"
  ],
  "core.preprocessing.case_source": [
    "取得当前病例来源",
    "Identify the input source"
  ],
  "core.preprocessing.joint_source_stamp": [
    "生成联合推理输入的识别标记",
    "Identify joint model inputs"
  ],
  "core.preprocessing.retain_joint_inputs": [
    "保留联合模型所需的输入",
    "Retain joint model inputs"
  ],
  "core.preprocessing.case_loader_options": [
    "整理病例加载选项",
    "Prepare loading options"
  ],
  "core.preprocessing.assert_same_input": [
    "检查重载时的输入是否一致",
    "Check that the input is unchanged"
  ],
  "core.preprocessing.vessels_for_fit": [
    "确定背景拟合时的血管排除区",
    "Select vessels to exclude from fitting"
  ],
  "core.preprocessing.supports_joint_model": [
    "检查输入能否使用联合模型",
    "Check compatibility with joint inference"
  ],
  "core.preprocessing._joint_correction_targets": [
    "找出需要重新校正的速度编码",
    "Identify encodings requiring correction"
  ],
  "core.preprocessing.missing_background_correction": [
    "检查是否缺少背景校正场",
    "Check for missing background correction"
  ],
  "core.preprocessing.joint_preprocess": [
    "按需联合执行分割与背景校正",
    "Run joint preprocessing as needed"
  ],
  "core.preprocessing.preprocessing_output": [
    "整理预处理输出",
    "Collect preprocessing outputs"
  ],
  "core.workflow.stage_steps": [
    "列出当前阶段包含的处理步骤",
    "List steps for a stage"
  ],
  "core.workflow._skip_reason": [
    "解释某一步为何被跳过",
    "Explain why a step was skipped"
  ],
  "core.workflow.stage_plan": [
    "形成当前分析阶段的执行计划",
    "Plan a processing stage"
  ],
  "core.workflow.execution_order": [
    "按依赖关系确定执行顺序",
    "Order steps by dependency"
  ],
  "core.workflow.run_steps": [
    "依次运行所选工作区步骤",
    "Run selected workspace steps"
  ],
  "core.workflow.run_steps.detail": [
    "整理当前步骤的执行信息",
    "Describe step execution"
  ],
  "io.workspace._current_review_keys": [
    "列出工作区需要保存的复核数据",
    "List review data to retain"
  ],
  "io.workspace.save_workspace_file": [
    "将当前分析状态保存为工作区文件",
    "Save the current analysis as a workspace"
  ],
  "io.workspace.save_workspace_file.encode": [
    "编码工作区中的数组和对象",
    "Encode workspace arrays and objects"
  ],
  "io.workspace.load_workspace_file": [
    "从工作区文件恢复分析状态",
    "Restore a saved analysis workspace"
  ],
  "io.workspace.load_workspace_file.decode": [
    "解码工作区中的数组和对象",
    "Decode workspace arrays and objects"
  ],
  "ui.app._StagePlanMenu.mouseReleaseEvent": [
    "处理鼠标松开",
    "Handle mouse release"
  ],
  "ui.app._StagePlanMenu.keyPressEvent": [
    "响应按键操作",
    "Handle a key press"
  ],
  "ui.app._StepActionsMenu.mousePressEvent": [
    "处理鼠标按下",
    "Handle mouse press"
  ],
  "ui.app._StepActionsMenu.mouseReleaseEvent": [
    "结束鼠标操作",
    "Finish mouse interaction"
  ],
  "ui.app.MainWindow.__init__": [
    "初始化主窗口",
    "Initialize the main window"
  ],
  "ui.app.MainWindow._setup_focus_behavior": [
    "构建主窗口布局与控件",
    "Build the main window layout"
  ],
  "ui.app.MainWindow._build_ui": [
    "设置控件获得焦点的行为",
    "Configure keyboard focus"
  ],
  "ui.app.MainWindow._open_demo_guide": [
    "打开演示指南",
    "Open the demo guide"
  ],
  "ui.app.MainWindow._build_stage_actions": [
    "创建处理阶段按钮",
    "Create stage actions"
  ],
  "ui.app.MainWindow._workflow_stage_key": [
    "确定当前流程阶段的标识",
    "Identify the workflow stage"
  ],
  "ui.app.MainWindow._workflow_stage_state": [
    "检查处理阶段状态",
    "Check stage status"
  ],
  "ui.app.MainWindow._refresh_case_title": [
    "更新窗口中的病例名称",
    "Update the case title"
  ],
  "ui.app.MainWindow._refresh_workflow_status": [
    "更新处理流程的完成状态",
    "Refresh workflow status"
  ],
  "ui.app.MainWindow._refresh_stage_actions": [
    "刷新阶段按钮的可用性",
    "Refresh stage controls"
  ],
  "ui.app.MainWindow._on_workflow_stage_changed": [
    "切换工作流阶段",
    "Switch workflow stages"
  ],
  "ui.app.MainWindow._build_selection_info": [
    "创建选中对象的信息区",
    "Create the selection summary"
  ],
  "ui.app.MainWindow._build_log": [
    "建立运行消息窗口",
    "Create the message log"
  ],
  "ui.app.MainWindow._build_menu": [
    "创建菜单栏",
    "Build the menu bar"
  ],
  "ui.app.MainWindow._prepare_joint_engine": [
    "准备联合推理引擎",
    "Prepare the joint inference engine"
  ],
  "ui.app.MainWindow._on_content_drag_position": [
    "拖动渲染内容到新位置",
    "Drag content to a new position"
  ],
  "ui.app.MainWindow._file_action_blocked": [
    "检查能否执行文件操作",
    "Check whether file operations are blocked"
  ],
  "ui.app.MainWindow._on_save_workspace": [
    "保存工作区",
    "Save the workspace"
  ],
  "ui.app.MainWindow._on_open_workspace": [
    "选择并打开工作区",
    "Open a saved workspace"
  ],
  "ui.app.MainWindow._on_open_workspace.load": [
    "载入工作区数据",
    "Load workspace data"
  ],
  "ui.app.MainWindow._bind_scene": [
    "连接场景与主窗口事件",
    "Connect scene events"
  ],
  "ui.app.MainWindow._on_3d_path_picked": [
    "处理三维视图中选中的路径",
    "Select a path in 3D"
  ],
  "ui.app.MainWindow._find_uid_by_data_key": [
    "按数据标识查找对象编号",
    "Find an object by data key"
  ],
  "ui.app.MainWindow._find_uid_by_indexed_data_key": [
    "按数据类型与索引查找对象编号",
    "Look up an indexed object"
  ],
  "ui.app.MainWindow._log_selected_path_info": [
    "显示所选路径信息",
    "Show selected path information"
  ],
  "ui.app.MainWindow._select_browser_item_by_uid": [
    "按编号在对象树中选中项目",
    "Select a browser item by ID"
  ],
  "ui.app.MainWindow._clear_browser_selection": [
    "取消对象树中的选择",
    "Clear the browser selection"
  ],
  "ui.app.MainWindow._set_path_info_text": [
    "更新路径信息文字",
    "Update path information"
  ],
  "ui.app.MainWindow._refresh_selection_info": [
    "更新选中对象的摘要",
    "Refresh the selection summary"
  ],
  "ui.app.MainWindow._refresh_selection_details": [
    "更新选中对象的详细信息",
    "Refresh selection details"
  ],
  "ui.app.MainWindow.log": [
    "向界面输出运行消息",
    "Write a status message"
  ],
  "ui.app.MainWindow._create_progress_dialog": [
    "创建任务进度窗口",
    "Create a progress dialog"
  ],
  "ui.app.MainWindow._bind_task_progress": [
    "把计算进度连接到界面",
    "Connect task progress"
  ],
  "ui.app.MainWindow._run_modal_task": [
    "在进度窗口中运行任务",
    "Run a task in a modal dialog"
  ],
  "ui.app.MainWindow._close_progress_dialog": [
    "关闭任务进度窗口",
    "Close the progress dialog"
  ],
  "ui.app.MainWindow._refresh_all": [
    "刷新全部界面和视图",
    "Refresh all views"
  ],
  "ui.app.MainWindow._selected_uid": [
    "获取选中对象的唯一编号",
    "Identify the selected object"
  ],
  "ui.app.MainWindow._browser_selected_objects": [
    "获取对象树里选中的对象",
    "List selected browser objects"
  ],
  "ui.app.MainWindow._refresh_browser_opacity_control": [
    "刷新对象透明度控件",
    "Refresh the opacity control"
  ],
  "ui.app.MainWindow._set_browser_opacity_for_items": [
    "修改多个对象的透明度",
    "Set opacity for selected objects"
  ],
  "ui.app.MainWindow._on_browser_opacity_changed": [
    "应用对象树中的透明度变化",
    "Apply browser opacity changes"
  ],
  "ui.app.MainWindow._on_selection_on_top_changed": [
    "切换选中对象是否置顶",
    "Toggle selection on top"
  ],
  "ui.app.MainWindow._apply_browser_selection": [
    "将对象树选择同步到场景",
    "Apply the browser selection"
  ],
  "ui.app.MainWindow._on_tree_item_changed": [
    "处理树节点属性变化",
    "Handle tree item changes"
  ],
  "ui.app.MainWindow._on_browser_ctx_menu": [
    "打开对象树右键菜单",
    "Show the browser context menu"
  ],
  "ui.app.MainWindow._set_group_vis": [
    "切换血管组的可见性",
    "Toggle vessel group visibility"
  ],
  "ui.app.MainWindow._on_delete_object": [
    "删除选中的对象",
    "Delete a selected object"
  ],
  "ui.app.MainWindow._refresh_scene": [
    "刷新三维场景",
    "Refresh the scene"
  ],
  "ui.app.MainWindow._on_close_workspace": [
    "关闭当前工作区",
    "Close the workspace"
  ],
  "ui.app.MainWindow._pipeline_running_guard": [
    "检查是否有正在运行的处理流程",
    "Check for an active pipeline"
  ],
  "ui.app.MainWindow._start_pipeline_task": [
    "启动后台分析任务",
    "Start background analysis"
  ],
  "ui.app.MainWindow._on_pipeline_progress": [
    "同步处理进度",
    "Report pipeline progress"
  ],
  "ui.app.MainWindow._finish_pipeline_scene_refresh": [
    "完成分析后的场景刷新",
    "Finalize the scene update"
  ],
  "ui.app.MainWindow._on_pipeline_finished": [
    "载入分析任务的结果",
    "Load analysis results"
  ],
  "ui.app.MainWindow._show_blocking_error": [
    "显示阻止继续操作的错误",
    "Show a blocking error"
  ],
  "ui.app.MainWindow._on_pipeline_failed": [
    "处理分析任务失败",
    "Report analysis errors"
  ],
  "ui.app.MainWindow._cleanup_pipeline_task": [
    "释放分析任务资源",
    "Release pipeline resources"
  ],
  "ui.app.MainWindow._run_single_step": [
    "执行指定分析步骤",
    "Run a single step"
  ],
  "ui.app.MainWindow._stage_choices": [
    "列出可选处理阶段",
    "List processing stages"
  ],
  "ui.app.MainWindow._populate_stage_plan_menu": [
    "创建阶段计划菜单",
    "Build the stage plan menu"
  ],
  "ui.app.MainWindow._open_step_parameters": [
    "打开步骤参数设置",
    "Open step settings"
  ],
  "ui.app.MainWindow._populate_stage_actions_menu": [
    "更新阶段操作菜单",
    "Refresh the stage menu"
  ],
  "ui.app.MainWindow._can_analyze_new_case": [
    "检查能否分析新病例",
    "Check readiness for a new case"
  ],
  "ui.app.MainWindow._analysis_available": [
    "判断分析功能是否可用",
    "Check analysis availability"
  ],
  "ui.app.MainWindow._analyze_new_case": [
    "启动新病例自动分析",
    "Analyze a new case"
  ],
  "ui.app.MainWindow._run_all_pipeline": [
    "运行整个分析流程",
    "Run the full pipeline"
  ],
  "ui.app.MainWindow._get_spacing_xyz_from_resolution": [
    "从分辨率取得三轴间距",
    "Read voxel spacing by axis"
  ],
  "ui.app.MainWindow._snapshot_edit_visibility": [
    "记录编辑前的图层可见性",
    "Capture layer visibility"
  ],
  "ui.app.MainWindow._restore_edit_visibility": [
    "恢复编辑前的图层可见性",
    "Restore layer visibility"
  ],
  "ui.app.MainWindow._edit_group_candidates": [
    "列出可编辑的血管组",
    "List editable vessel groups"
  ],
  "ui.app.MainWindow._choose_edit_group": [
    "选择待编辑血管组",
    "Choose a group to edit"
  ],
  "ui.app.MainWindow.closeEvent": [
    "处理关闭主窗口的请求",
    "Handle window closure"
  ],
  "ui.app.main": [
    "启动 PINGU 图形界面",
    "Launch the PINGU GUI"
  ],
  "ui.panels.action_settings._RatioSpinBox.textFromValue": [
    "把数值转换成显示文字",
    "Format a numeric value"
  ],
  "ui.panels.action_settings._RatioSpinBox.valueFromText": [
    "从文字解析数值",
    "Parse a numeric value"
  ],
  "ui.panels.action_settings._VoxelSpinBox.__init__": [
    "初始化数值输入控件",
    "Initialize voxel input"
  ],
  "ui.panels.action_settings._VoxelSpinBox.textFromValue": [
    "格式化参数数值",
    "Format seed spacing"
  ],
  "ui.panels.action_settings._VoxelSpinBox.valueFromText": [
    "解析输入的参数文字",
    "Parse seed spacing"
  ],
  "ui.panels.action_settings._SeedSpacingSpinBox.__init__": [
    "初始化步长控件",
    "Initialize the spacing control"
  ],
  "ui.panels.action_settings._SeedSpacingSpinBox.stepEnabled": [
    "判断允许的数值调整方向",
    "Check allowed step directions"
  ],
  "ui.panels.action_settings._SeedSpacingSpinBox.stepBy": [
    "按步长修改当前值",
    "Adjust the value by increments"
  ],
  "ui.panels.action_settings.option": [
    "定义一个选项",
    "Define a choice"
  ],
  "ui.panels.action_settings.number": [
    "创建数值参数",
    "Create a numeric setting"
  ],
  "ui.panels.action_settings.flag": [
    "创建开关参数",
    "Create a switch"
  ],
  "ui.panels.action_settings._flow_display_setting": [
    "读取血流显示设置",
    "Read flow display settings"
  ],
  "ui.panels.action_settings._get": [
    "读取控件当前数值",
    "Read control values"
  ],
  "ui.panels.action_settings._set": [
    "写入控件数值",
    "Write control values"
  ],
  "ui.panels.action_settings._action_sections": [
    "组织处理步骤的参数组",
    "Group step settings"
  ],
  "ui.panels.action_settings.action_sections": [
    "构建当前操作的参数分区",
    "Build action sections"
  ],
  "ui.panels.action_settings.input_values": [
    "读取输入栏的设置",
    "Read input settings"
  ],
  "ui.panels.action_settings._manual_section": [
    "匹配当前设置对应的手册章节",
    "Find the corresponding manual section"
  ],
  "ui.panels.action_settings._manual_url": [
    "生成手册页面地址",
    "Build the manual link"
  ],
  "ui.panels.action_settings.ActionSettingsDialog.__init__": [
    "初始化参数设置窗口",
    "Initialize the settings dialog"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._open_manual": [
    "打开对应的手册章节",
    "Open the relevant manual section"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._read_workspace": [
    "读取工作区参数",
    "Read workspace settings"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._make_control": [
    "按参数类型生成控件",
    "Build a parameter control"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._make_control.choose_file": [
    "选择输入文件",
    "Choose an input file"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._make_control.add_group": [
    "添加参数分组",
    "Add a parameter group"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._load_plane_config": [
    "加载切面方案",
    "Load a plane plan"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._load_plane_rules_source": [
    "从指定来源读取布面规则",
    "Read placement rules from the selected source"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._save_plane_config": [
    "保存当前布面方案",
    "Save the current plan"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._populate_plane_rules": [
    "把布面规则填入表格",
    "Populate the rule table"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._populate_plane_rules.refresh_mode": [
    "按布面模式刷新控件",
    "Refresh placement mode controls"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._plane_plan_context_menu": [
    "显示布面方案菜单",
    "Show the plane plan menu"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._refresh_plane_plan_table": [
    "刷新布面方案表格",
    "Refresh the plane plan table"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._edit_label_rule": [
    "编辑单个标签的规则",
    "Edit a label rule"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._edit_landmark_rule": [
    "编辑解剖标志定位规则",
    "Edit a landmark rule"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._choose_group_vessels": [
    "选择血管组包含的血管",
    "Select vessels for a group"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._remove_groups": [
    "删除选中的分组",
    "Delete selected groups"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._apply_flow_preset": [
    "应用血流显示预设",
    "Apply a flow display preset"
  ],
  "ui.panels.action_settings.ActionSettingsDialog.set_values": [
    "给参数控件赋值",
    "Set control values"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._update_input_mapping": [
    "更新输入映射",
    "Update input mapping"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._raw_value": [
    "读取未转换的参数值",
    "Read an unconverted value"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._settings_page_changed": [
    "切换当前参数页",
    "Switch settings pages"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._update_visibility": [
    "更新参数项可见性",
    "Update parameter visibility"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._update_masks": [
    "刷新可用掩膜列表",
    "Refresh mask choices"
  ],
  "ui.panels.action_settings.ActionSettingsDialog.values": [
    "收集参数面板中的数值",
    "Collect parameter values"
  ],
  "ui.panels.action_settings.ActionSettingsDialog.accept": [
    "确认并应用参数",
    "Accept the settings"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._save_and_run": [
    "保存参数并开始操作",
    "Save settings and run"
  ],
  "ui.panels.action_settings.ActionSettingsDialog._choose_operation": [
    "选择要执行的处理",
    "Choose an action"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._prepare_unwrap_action": [
    "准备解缠操作",
    "Prepare phase unwrapping"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._attach_action_settings": [
    "把参数入口关联到操作",
    "Attach settings to an action"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._settings_sections": [
    "确定当前步骤的参数分区",
    "Determine setting groups"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._open_action_settings": [
    "打开操作参数面板",
    "Open action settings"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._publish_action_settings": [
    "应用当前步骤的设置",
    "Apply step settings"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._mark_action_settings_pending": [
    "标记设置变化后需要重算的步骤",
    "Mark affected steps for recalculation"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._sync_params_to_ws": [
    "将界面参数写入工作区",
    "Copy settings to the workspace"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._sync_params_to_ui": [
    "把工作区参数显示到界面",
    "Display workspace settings"
  ],
  "ui.panels.action_settings.ActionSettingsMixin._input_parameters_from_ui": [
    "读取界面中的输入标定参数",
    "Read calibration from the interface"
  ],
  "ui.panels.progress._ActivityDots.__init__": [
    "初始化任务进度图形",
    "Initialize progress graphics"
  ],
  "ui.panels.progress._ActivityDots.paintEvent": [
    "绘制当前任务进度",
    "Draw task progress"
  ],
  "ui.panels.progress.TaskProgressDialog.__init__": [
    "初始化进度对话框",
    "Initialize the progress dialog"
  ],
  "ui.panels.progress.TaskProgressDialog.eventFilter": [
    "处理进度窗口事件",
    "Process dialog events"
  ],
  "ui.panels.progress.TaskProgressDialog._tick": [
    "推进进度显示",
    "Advance the progress display"
  ],
  "ui.panels.progress.TaskProgressDialog.setRange": [
    "设置进度范围",
    "Set the progress range"
  ],
  "ui.panels.progress.TaskProgressDialog.setValue": [
    "更新进度数值",
    "Update progress values"
  ],
  "ui.panels.progress.TaskProgressDialog.setLabelText": [
    "显示当前步骤名称",
    "Display the current step"
  ],
  "ui.panels.progress.TaskProgressDialog.update_progress": [
    "同步后台任务进度",
    "Synchronize task progress"
  ],
  "ui.panels.progress.TaskProgressDialog.reject": [
    "响应取消任务请求",
    "Request cancellation"
  ],
  "ui.panels.progress.TaskProgressDialog.closeEvent": [
    "处理关闭进度窗口的请求",
    "Handle dialog closure"
  ],
  "ui.panels.progress.TaskProgressDialog.finish": [
    "结束任务进度显示",
    "Finish progress reporting"
  ],
  "ui.panels.settings.parameter_help": [
    "查找参数帮助文字",
    "Find parameter help"
  ],
  "ui.panels.settings.compact_label": [
    "生成简洁控件名称",
    "Shorten a control label"
  ],
  "ui.panels.settings.bind_help": [
    "将帮助说明关联到控件",
    "Attach help to controls"
  ],
  "ui.panels.settings.compact_action_sections": [
    "精简参数分区布局",
    "Simplify settings sections"
  ],
  "ui.panels.workspace_layout.FrameNavigationFilter.__init__": [
    "初始化工作区焦点处理器",
    "Initialize focus handling"
  ],
  "ui.panels.workspace_layout.FrameNavigationFilter._focus_changed": [
    "响应当前控件焦点变化",
    "Respond to focus changes"
  ],
  "ui.panels.workspace_layout.FrameNavigationFilter._eligible": [
    "检查控件是否允许获得焦点",
    "Check focus eligibility"
  ],
  "ui.panels.workspace_layout.FrameNavigationFilter.eventFilter": [
    "过滤工作区交互事件",
    "Filter workspace events"
  ],
  "ui.panels.workspace_layout.StageShortcuts.__init__": [
    "初始化可自适应按钮栏",
    "Initialize responsive buttons"
  ],
  "ui.panels.workspace_layout.StageShortcuts.set_buttons": [
    "设置按钮列表",
    "Set action buttons"
  ],
  "ui.panels.workspace_layout.StageShortcuts.resizeEvent": [
    "响应按钮栏尺寸变化",
    "Respond to resizing"
  ],
  "ui.panels.workspace_layout.StageShortcuts._fit_buttons": [
    "按可用空间排列按钮",
    "Fit buttons to available space"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_layer_appearance": [
    "创建图层外观设置区",
    "Create layer appearance controls"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._finish_compact_workspace": [
    "完成紧凑工作区布局",
    "Complete the compact layout"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_selection_details": [
    "建立对象详情区",
    "Build selection details"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._toggle_selection_appearance": [
    "展开或收起选中对象的外观设置",
    "Toggle appearance settings"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._queue_detail_refresh": [
    "安排选中对象详情刷新",
    "Schedule a detail refresh"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_detail_controls": [
    "刷新详情面板控件",
    "Refresh detail controls"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._setup_layout_controls": [
    "设置布局控制项",
    "Prepare layout controls"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._setup_layout_controls.lock": [
    "锁定工作区布局",
    "Lock the layout"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._reset_layout": [
    "恢复默认窗口布局",
    "Restore the default layout"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._select_workflow_page": [
    "切换工作流页面",
    "Select a workflow page"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._sync_workspace_docks": [
    "同步各停靠面板的显示状态",
    "Synchronize dock visibility"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_review_menu": [
    "创建复核与导出菜单",
    "Build the review menu"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_review_menu.add": [
    "添加复核操作项",
    "Add a review action"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._results_root": [
    "取得结果根目录",
    "Locate the results root"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._case_results_path": [
    "确定当前病例的结果路径",
    "Resolve the case output path"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_open_results_folder": [
    "在文件管理器打开结果目录",
    "Open the results folder"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._select_case_export_path": [
    "选择当前病例的导出路径",
    "Select an export path"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_choose_results_folder": [
    "更改结果保存位置",
    "Choose a results folder"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_review_menu": [
    "刷新复核菜单",
    "Refresh review actions"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_browser_tools": [
    "创建对象浏览工具",
    "Create browser tools"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._add_plane_from_browser": [
    "从对象浏览面板添加切面",
    "Add a plane from the browser"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._show_measurements": [
    "显示测量面板",
    "Display measurements"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_browser_select": [
    "响应对象树中的选择",
    "Handle browser selection"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._sync_context_panels": [
    "切换当前对象对应的属性面板",
    "Synchronize context panels"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_layer_appearance": [
    "刷新图层外观",
    "Refresh layer appearance"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._set_layer_cmap": [
    "修改图层色图",
    "Set the layer colormap"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._set_layer_scalar_bar": [
    "显示或隐藏图层色标",
    "Toggle the layer color bar"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._choose_layer_color": [
    "选择图层颜色",
    "Choose a layer color"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._build_timeline": [
    "创建心动时相时间轴",
    "Create the cardiac timeline"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_timeline": [
    "刷新时间轴范围和位置",
    "Update timeline bounds"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._show_timeline_phase": [
    "显示当前时间轴时相",
    "Display the current phase"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_t_changed": [
    "响应时间轴数值变化",
    "Handle timeline changes"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._apply_pending_timeline_value": [
    "应用待处理的时相切换",
    "Apply a pending phase change"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._queue_keyboard_time_step": [
    "排队处理键盘切帧",
    "Queue a keyboard phase step"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._finish_keyboard_time_step": [
    "结束键盘切帧",
    "Finish keyboard stepping"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._finish_timeline_scrub": [
    "完成时间轴拖动",
    "Finish timeline scrubbing"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_ortho_time_step": [
    "从正交视图调整时相",
    "Step through phases from orthogonal views"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_prev_frame": [
    "回到上一时相",
    "Show the previous phase"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_next_frame": [
    "进入下一时相",
    "Show the next phase"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._step_frame": [
    "按给定步数切换时相",
    "Advance by a specified frame count"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_phase_details": [
    "刷新当前时相的详细信息",
    "Refresh phase details"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._refresh_time_views": [
    "按时相更新各视图",
    "Update time-dependent views"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._toggle_playback": [
    "在播放和暂停间切换",
    "Toggle playback"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._show_playback_action": [
    "更新播放按钮",
    "Update playback controls"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_play": [
    "开始播放心动周期",
    "Start playback"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_pause": [
    "暂停播放",
    "Pause playback"
  ],
  "ui.panels.workspace_layout.WorkspaceLayoutMixin._on_play_tick": [
    "推进一个播放时相",
    "Advance one playback frame"
  ],
  "ui.workers._cancellable_worker": [
    "为后台工作添加取消支持",
    "Enable worker cancellation"
  ],
  "ui.workers._cancellable_worker.run": [
    "执行可取消的任务",
    "Run a cancellable task"
  ],
  "ui.workers._TaskWorker.__init__": [
    "初始化后台任务",
    "Initialize a worker"
  ],
  "ui.workers._FunctionTaskWorker.__init__": [
    "封装待异步运行的函数",
    "Wrap a background function"
  ],
  "ui.workers._FunctionTaskWorker.run": [
    "在工作线程执行指定函数",
    "Run a function in the background"
  ],
  "ui.workers._PipelineTaskWorker.__init__": [
    "准备工作区分析任务",
    "Prepare pipeline execution"
  ],
  "ui.workers._PipelineTaskWorker.run": [
    "在后台执行指定处理步骤",
    "Run analysis steps in the background"
  ]
});
