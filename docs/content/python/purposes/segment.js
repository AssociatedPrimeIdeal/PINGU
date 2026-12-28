Object.assign(data.purposes,{
  "algorithms.geometry.measurement_segmentation": [
    "获取切面定量使用的分割网格",
    "Retrieve the segmentation grid used for plane measurements"
  ],
  "algorithms.geometry.segmentation_digest": [
    "计算分割内容的标识值",
    "Identify segmentation content"
  ],
  "algorithms.geometry.resample_labels": [
    "把分割标签重采样到目标网格",
    "Resample labels onto a target grid"
  ],
  "algorithms.geometry.save_geometry_cache": [
    "保存几何和分割缓存",
    "Cache geometry and segmentation data"
  ],
  "algorithms.geometry.read_geometry_cache": [
    "读取几何和分割缓存",
    "Read cached geometry and labels"
  ],
  "algorithms.geometry.prepare_segmentation_geometry": [
    "准备分割分析几何",
    "Prepare segmentation geometry for analysis"
  ],
  "algorithms.geometry.segmentation_geometry_data": [
    "读取分割的几何数据",
    "Retrieve segmentation geometry"
  ],
  "algorithms.geometry.bind_segmentation_geometry": [
    "将分割几何绑定到工作区",
    "Attach segmentation geometry to the workspace"
  ],
  "algorithms.geometry.resample_label_linear": [
    "用线性插值重采样标签区域",
    "Resample label regions by linear interpolation"
  ],
  "algorithms.segmentation.devices.detected_cuda_devices": [
    "枚举可用的 CUDA 设备",
    "List available CUDA devices"
  ],
  "algorithms.segmentation.devices.parse_device_spec": [
    "解析推理设备选择参数",
    "Parse the device selection for inference"
  ],
  "algorithms.segmentation.joint_model.checkpoint_path": [
    "定位联合模型的权重文件",
    "Locate the joint model checkpoint"
  ],
  "algorithms.segmentation.joint_model._CubicBasis.__init__": [
    "准备背景校正的三次多项式基底",
    "Prepare a cubic basis for background correction"
  ],
  "algorithms.segmentation.joint_model._CubicBasis.unit_grid": [
    "生成归一化采样网格",
    "Generate a normalized sampling grid"
  ],
  "algorithms.segmentation.joint_model._CubicBasis.slabs": [
    "分块生成三次多项式基底矩阵",
    "Generate basis matrices in slabs"
  ],
  "algorithms.segmentation.joint_model._CubicBasis.evaluate": [
    "由多项式系数求三方向背景场",
    "Evaluate a three-component polynomial field"
  ],
  "algorithms.segmentation.joint_model._LinkedNetwork.__init__": [
    "初始化联合网络组件",
    "Initialize the joint network"
  ],
  "algorithms.segmentation.joint_model._LinkedNetwork.features": [
    "提取网络特征",
    "Extract network features"
  ],
  "algorithms.segmentation.joint_model._LinkedNetwork._head": [
    "从特征计算预测值",
    "Predict outputs from features"
  ],
  "algorithms.segmentation.joint_model._LinkedNetwork.forward": [
    "执行网络前向传播",
    "Run a forward pass"
  ],
  "algorithms.segmentation.joint_model._sampling_grid": [
    "生成模型输入的重采样网格",
    "Build the input resampling grid"
  ],
  "algorithms.segmentation.joint_model._Encoding.__init__": [
    "准备联合推理输入",
    "Prepare joint inference inputs"
  ],
  "algorithms.segmentation.joint_model._Encoding.copy_for_device": [
    "将输入复制到指定设备",
    "Copy inputs to the selected device"
  ],
  "algorithms.segmentation.joint_model._Encoding._values": [
    "获取当前推理所需数组",
    "Retrieve inference arrays"
  ],
  "algorithms.segmentation.joint_model._Encoding._decoded_frame": [
    "解码单个时相的输入",
    "Decode one input phase"
  ],
  "algorithms.segmentation.joint_model._Encoding._normalize": [
    "归一化网络输入",
    "Normalize network inputs"
  ],
  "algorithms.segmentation.joint_model._Encoding._resample": [
    "将输入重采样到模型网格",
    "Resample data onto the model grid"
  ],
  "algorithms.segmentation.joint_model._Encoding.frame": [
    "准备单时相推理数据",
    "Prepare one phase for inference"
  ],
  "algorithms.segmentation.joint_model._Encoding.native_probabilities": [
    "将预测概率映射回原始网格",
    "Map probabilities to the native grid"
  ],
  "algorithms.segmentation.joint_model._Encoding.native_labels": [
    "将标签映射回原始分辨率",
    "Map labels to native resolution"
  ],
  "algorithms.segmentation.joint_model._CorrectionFit.__init__": [
    "准备联合模型的背景校正拟合",
    "Prepare correction field fitting"
  ],
  "algorithms.segmentation.joint_model._CorrectionFit.field": [
    "融合各图像块的校正结果并拟合全局背景场",
    "Combine patch estimates into a global correction field"
  ],
  "algorithms.segmentation.joint_model._devices": [
    "确定参加推理的设备",
    "Select inference devices"
  ],
  "algorithms.segmentation.joint_model._finish_predictions": [
    "将各时相预测合并为最终结果",
    "Merge predictions across phases"
  ],
  "algorithms.segmentation.joint_model._release_cupy_cache": [
    "释放 CuPy 的空闲显存缓存",
    "Release unused CuPy memory"
  ],
  "algorithms.segmentation.joint_model.predict_joint": [
    "联合预测血管分割与背景校正",
    "Predict vessel labels and background correction jointly"
  ],
  "algorithms.segmentation.joint_model.predict_joint.check": [
    "检查联合推理任务状态",
    "Check inference status"
  ],
  "algorithms.segmentation.joint_model.predict_joint.update": [
    "更新联合推理进度",
    "Report inference progress"
  ],
  "algorithms.segmentation.joint_model.predict_joint.worker": [
    "在指定设备上处理分配的时相",
    "Process assigned phases on a device"
  ],
  "algorithms.segmentation.joint_model._load_joint_network": [
    "加载联合分割与校正网络",
    "Load the joint model"
  ],
  "algorithms.segmentation.joint_model.precompile_joint_model": [
    "预编译或检查 TensorRT 推理引擎",
    "Build or check the TensorRT inference engine"
  ],
  "algorithms.segmentation.joint_model._prepare_encodings": [
    "准备模型所需的多路速度编码",
    "Prepare velocity encodings for inference"
  ],
  "algorithms.segmentation.joint_model._predict_frames": [
    "按时相执行推理并汇总预测",
    "Predict and combine cardiac phases"
  ],
  "algorithms.segmentation.joint_tensorrt._FeatureExport.__init__": [
    "初始化 TensorRT 特征网络",
    "Initialize the TensorRT feature network"
  ],
  "algorithms.segmentation.joint_tensorrt._FeatureExport.forward": [
    "执行特征网络前向计算",
    "Compute network features"
  ],
  "algorithms.segmentation.joint_tensorrt._build": [
    "构建 TensorRT 引擎",
    "Build a TensorRT engine"
  ],
  "algorithms.segmentation.joint_tensorrt._matches_bindings": [
    "检查引擎输入输出是否匹配",
    "Validate input and output bindings"
  ],
  "algorithms.segmentation.joint_tensorrt._FeatureEngine.__init__": [
    "初始化 TensorRT 推理上下文",
    "Initialize the inference context"
  ],
  "algorithms.segmentation.joint_tensorrt._FeatureEngine.__call__": [
    "调用引擎并返回网络输出",
    "Run inference and return network outputs"
  ],
  "algorithms.segmentation.joint_tensorrt.prepare_feature_engine": [
    "准备可复用的特征引擎",
    "Prepare a reusable feature engine"
  ],
  "algorithms.segmentation.joint_tensorrt.load_feature_engine": [
    "从缓存加载特征推理引擎",
    "Load the cached feature engine"
  ],
  "algorithms.segmentation.masks.segmentation_timestamp": [
    "生成分割保存时间标记",
    "Generate a timestamp for segmentation export"
  ],
  "algorithms.segmentation.masks.collapse_segmentation_to_3d": [
    "将多时相分割合并为三维",
    "Merge labels across phases into 3D"
  ],
  "algorithms.segmentation.masks.broadcast_segmentation_to_time": [
    "将静态分割扩展到全部时相",
    "Extend a static segmentation over the requested phases"
  ],
  "algorithms.segmentation.masks.normalize_segmentation_volume": [
    "校验并统一分割标签的尺寸和类型",
    "Check segmentation dimensions and normalize labels"
  ],
  "algorithms.segmentation.masks._collect_h5_datasets": [
    "列出 H5 文件中的数据集",
    "List datasets in an H5 file"
  ],
  "algorithms.segmentation.masks._collect_h5_datasets._visitor": [
    "检查当前 H5 节点",
    "Inspect an H5 node"
  ],
  "algorithms.segmentation.masks._load_segmentation_from_h5": [
    "从 H5 中读取分割标签",
    "Read segmentation labels from H5"
  ],
  "algorithms.segmentation.masks._load_segmentation_from_h5.metadata": [
    "读取分割文件的元数据",
    "Read segmentation file metadata"
  ],
  "algorithms.segmentation.masks.load_segmentation_file": [
    "加载外部分割及其几何信息",
    "Load an external segmentation and its geometry"
  ],
  "algorithms.segmentation.masks.segmentation_alignment": [
    "检查分割与原始图像的空间对齐",
    "Check alignment with the original image"
  ],
  "algorithms.segmentation.masks.align_segmentation": [
    "把标签映射到目标图像网格",
    "Map labels onto the target grid"
  ],
  "algorithms.segmentation.masks.align_segmentation.sample": [
    "对分割标签进行采样",
    "Sample segmentation labels"
  ],
  "algorithms.segmentation.masks._export_grid": [
    "获取导出分割所用的空间网格",
    "Select the export grid"
  ],
  "algorithms.segmentation.masks.save_segmentation_file": [
    "保存血管分割及其空间信息",
    "Save vessel labels and their spatial geometry"
  ],
  "algorithms.segmentation.masks.save_nifti_volume": [
    "将带空间标定的体数据写成 NIfTI",
    "Write a calibrated volume to NIfTI"
  ],
  "algorithms.segmentation.masks.save_segmentation_to_source_h5": [
    "把分割写入源 H5 的指定采集组",
    "Write segmentation into the source H5 acquisition"
  ],
  "algorithms.segmentation.masks.compute_reference_scalar": [
    "计算端点连接所用的参考量",
    "Calculate a reference for endpoint connections"
  ],
  "algorithms.segmentation.masks._connect_cycle_endpoints": [
    "连接闭合结构的端点",
    "Connect cycle endpoints"
  ],
  "algorithms.segmentation.masks._label_boxes": [
    "计算各标签的包围范围",
    "Find label bounding boxes"
  ],
  "algorithms.segmentation.masks._label_contact_halo": [
    "确定标签接触区附近的体素",
    "Identify voxels near label contacts"
  ],
  "algorithms.segmentation.masks._remove_components": [
    "移除不满足条件的连通域",
    "Remove ineligible components"
  ],
  "algorithms.segmentation.masks.remove_transient_islands": [
    "清除只在部分时相出现的孤立区域",
    "Remove transient isolated components"
  ],
  "algorithms.segmentation.masks.remove_transient_islands.clean_frame": [
    "清理当前时相的分割",
    "Clean a single segmentation frame"
  ],
  "case_types.LoadedCase.segmask": [
    "获取分割掩膜",
    "Retrieve the segmentation mask"
  ],
  "core.models.SegmentationVersion.to_dict": [
    "将分割版本整理为字典",
    "Export a segmentation version"
  ],
  "core.models.SegmentationVersion.from_dict": [
    "从字典恢复分割版本",
    "Restore a segmentation version"
  ],
  "core.models.SegmentationState.to_dict": [
    "将分割状态整理为字典",
    "Export segmentation state"
  ],
  "core.models.SegmentationState.from_dict": [
    "从字典恢复分割状态",
    "Restore segmentation state"
  ],
  "core.models.Workspace._segmentation_version": [
    "取得当前分割版本",
    "Identify the segmentation version"
  ],
  "core.models.Workspace._pack_segmentation_geometry": [
    "打包分割的空间几何",
    "Pack segmentation geometry"
  ],
  "core.models.Workspace.segmentation_source_names": [
    "列出已有分割来源",
    "List segmentation sources"
  ],
  "core.models.Workspace.get_segmentation_source": [
    "按名称读取分割来源",
    "Find a named segmentation"
  ],
  "core.models.Workspace.set_segmentation_source": [
    "写入指定的分割来源",
    "Set a segmentation source"
  ],
  "core.models.Workspace.get_active_segmentation": [
    "取得当前生效的分割掩膜",
    "Access the active segmentation"
  ],
  "core.models.Workspace.get_active_segmentation_provenance": [
    "查询当前分割的来源和生成信息",
    "Check segmentation provenance"
  ],
  "core.models.Workspace.activate_segmentation_source": [
    "切换到指定的分割来源",
    "Switch the active segmentation"
  ],
  "core.models.Workspace.clear_working_segmentation": [
    "清空工作中的分割数据",
    "Clear working labels"
  ],
  "core.models.Workspace.invalidate_segmentation_display": [
    "标记分割显示缓存需要重建",
    "Invalidate cached segmentation displays"
  ],
  "core.models.Workspace.segmentation_spacing": [
    "取得分割网格的体素间距",
    "Read label grid spacing"
  ],
  "core.models.Workspace.segmentation_geometry_data": [
    "取得分割的几何描述",
    "Retrieve segmentation geometry"
  ],
  "core.models.Workspace.segmentation_display_4d": [
    "生成分时相显示的四维分割",
    "Prepare time-resolved labels"
  ],
  "core.models.Workspace.segmentation_surface_grid": [
    "确定分割表面使用的空间网格",
    "Select the surface grid"
  ],
  "core.models.Workspace.segmentation_display_3d": [
    "取得三维显示用分割",
    "Prepare a 3D label display"
  ],
  "core.models.Workspace.has_segmentation": [
    "检查工作区是否已有分割",
    "Check for segmentation data"
  ],
  "core.models.Workspace.reset_segmentation_results": [
    "重置分割及相关结果",
    "Reset segmentation and dependent results"
  ],
  "core.pipeline.PipelineEngine._missing_segmentation_message": [
    "说明当前步骤缺少的分割条件",
    "Explain missing segmentation requirements"
  ],
  "core.pipeline.PipelineEngine.generate_segmentation_preprocess_qc": [
    "生成分割预处理的质控信息",
    "Check segmentation preprocessing"
  ],
  "core.pipeline.PipelineEngine.refresh_segmentation_dependents": [
    "更新依赖分割的工作区结果",
    "Refresh segmentation-dependent results"
  ],
  "io.labels.checked_labels": [
    "校验分割标签值",
    "Validate label values"
  ],
  "io.labels.static_label_frame": [
    "取得静态标签对应的帧",
    "Retrieve a static label frame"
  ],
  "io.labels.label_time_view": [
    "按时相查看分割标签",
    "View labels by phase"
  ],
  "io.labels.repeat_mask_to_time": [
    "将静态掩膜扩展到各时相",
    "Repeat a static mask across phases"
  ],
  "ui.editing.labeler.LabelerExchangeSession.__init__": [
    "初始化外部分割编辑任务",
    "Initialize an external editing session"
  ],
  "ui.editing.labeler.LabelerExchangeSession.cleanup": [
    "清理本次编辑交换文件",
    "Clean up exchange files"
  ],
  "ui.editing.labeler.labeler_sidecar_path": [
    "确定分割附属文件路径",
    "Locate the sidecar file"
  ],
  "ui.editing.labeler.labeler_features": [
    "列出可送往编辑器的图像",
    "List transferable images"
  ],
  "ui.editing.labeler.labeler_segmentation_grid": [
    "取得编辑所需的分割网格",
    "Read the label grid"
  ],
  "ui.editing.labeler._array_digest": [
    "计算数组内容标识",
    "Identify array content"
  ],
  "ui.editing.labeler._save_nrrd_sequence": [
    "保存多时相 NRRD 数据",
    "Save a time-resolved NRRD sequence"
  ],
  "ui.editing.labeler.export_labeler_exchange": [
    "生成与外部编辑器交换的数据",
    "Prepare external editor data"
  ],
  "ui.editing.labeler.export_labeler_exchange.write": [
    "写入交换文件",
    "Write exchange files"
  ],
  "ui.editing.labeler.save_sidecar": [
    "保存关联信息文件",
    "Save the sidecar file"
  ],
  "ui.editing.labeler.ActiveHistoryMixin._active_history_index": [
    "查询当前编辑历史位置",
    "Read the history position"
  ],
  "ui.editing.labeler.ActiveHistoryMixin.undo": [
    "撤销分割修改",
    "Undo a segmentation edit"
  ],
  "ui.editing.labeler.ActiveHistoryMixin.redo": [
    "重做分割修改",
    "Redo a segmentation edit"
  ],
  "ui.editing.labeler.ActiveHistoryMixin._update_enabled_state": [
    "更新按钮的可用性",
    "Refresh control availability"
  ],
  "ui.editing.labeler.main": [
    "启动分割编辑器",
    "Start the segmentation editor"
  ],
  "ui.editing.labeler.main.save": [
    "保存当前编辑结果",
    "Save edited labels"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector.__init__": [
    "为分割推理创建 CPU 和 GPU 选择器",
    "Initialize the inference device selector"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector.value": [
    "读取已选的推理设备",
    "Read selected inference devices"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector.eventFilter": [
    "处理设备列表中的空格和回车操作",
    "Process device selection events"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector.setValue": [
    "按设备设置更新选择",
    "Set the selected devices"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector._toggle": [
    "切换目标 GPU 或改用 CPU 和自动模式",
    "Toggle GPU selection or choose CPU or automatic selection"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector._sync_checks": [
    "同步设备勾选状态",
    "Synchronize device check marks"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector._sync_text": [
    "更新所选设备的显示文字",
    "Update device selection text"
  ],
  "ui.editing.segmentation.SegmentationDeviceSelector.hidePopup": [
    "控制多选 GPU 时设备列表是否收起",
    "Control closing of the device list"
  ],
  "ui.editing.segmentation.SegmentationDock.__init__": [
    "初始化分割编辑面板",
    "Initialize segmentation editing"
  ],
  "ui.editing.segmentation.SegmentationDock._build_ui": [
    "构建分割编辑控件",
    "Build editing controls"
  ],
  "ui.editing.segmentation.SegmentationDock.set_provenance": [
    "显示分割来源信息",
    "Show segmentation provenance"
  ],
  "ui.editing.segmentation.SegmentationDock._toggle_provenance": [
    "展开或收起分割来源",
    "Toggle provenance details"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._build_segmentation_dock": [
    "建立分割停靠面板",
    "Build the segmentation dock"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._edit_segmentation_from_workflow": [
    "从处理流程进入分割编辑",
    "Edit segmentation from the workflow"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._regenerate_background_correction": [
    "重新计算背景相位校正",
    "Recalculate background phase correction"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._preview_transient_islands": [
    "预览短暂出现的孤立分割区域",
    "Preview transient islands"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_apply_4d_cleanup": [
    "应用四维分割清理",
    "Apply 4D segmentation cleanup"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_apply_4d_cleanup.rebuild": [
    "重建清理后的分割显示",
    "Rebuild the cleaned display"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._segmentation_object_name": [
    "取得分割对象名称",
    "Identify segmentation objects"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._ensure_segmentation_label_metadata": [
    "准备分割标签信息",
    "Prepare vessel label metadata"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._has_working_segmentation": [
    "检查是否已有可编辑的分割",
    "Check for editable labels"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._segmentation_labels_for_ui": [
    "列出界面可选的分割标签",
    "List available vessel labels"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._sync_segmentation_scene_object": [
    "更新三维场景中的分割对象",
    "Update segmentation in the scene"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._refresh_segmentation_ui": [
    "刷新分割界面",
    "Refresh the segmentation interface"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._sync_segmentation_action_state": [
    "更新分割命令的可用性",
    "Refresh action availability"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._commit_segmentation_source_change": [
    "确认当前分割来源切换",
    "Commit a segmentation source change"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._commit_segmentation_source_change.prepare": [
    "准备切换分割来源",
    "Prepare a source switch"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._import_segmentation_path": [
    "从指定文件导入分割",
    "Import labels from a selected file"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._default_segmentation_sidecar_path": [
    "确定默认分割附属路径",
    "Determine the default sidecar path"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_import_segmentation": [
    "选择并导入外部分割",
    "Select and import segmentation"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_save_active_segmentation": [
    "保存当前分割",
    "Save the active segmentation"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._labeler_exchange_metadata": [
    "记录与编辑器交换的图像信息",
    "Record exchange metadata"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._labeler_busy": [
    "检查编辑器是否忙碌",
    "Check external editor status"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._labeler_case_change_blocked": [
    "检查是否可以切换病例",
    "Check whether case switching is allowed"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._cleanup_labeler_exchange": [
    "清理分割交换文件",
    "Remove exchange files"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._labeler_exchange_directory": [
    "查找分割交换目录",
    "Locate the exchange directory"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._open_external_segmentation_editor": [
    "启动外部分割编辑器",
    "Launch the external editor"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._open_external_segmentation_editor.export": [
    "导出编辑所需数据",
    "Export data for editing"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._open_external_segmentation_editor.export.written": [
    "处理交换文件写入完成事件",
    "Handle completed file writes"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._append_labeler_process_output": [
    "显示外部编辑器消息",
    "Display editor messages"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_external_segmentation_editor_stdout": [
    "接收编辑器正常输出",
    "Read standard output"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_external_segmentation_editor_stderr": [
    "接收编辑器错误输出",
    "Read error output"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_external_segmentation_editor_error": [
    "处理编辑器启动或执行错误",
    "Report editor failures"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_external_segmentation_editor_finished": [
    "处理编辑器退出",
    "Handle editor exit"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._offer_labeler_import": [
    "提示导入编辑后的分割",
    "Offer to import edited labels"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_source_changed": [
    "响应分割来源变化",
    "Switch segmentation sources"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_visibility_changed": [
    "切换分割可见性",
    "Toggle segmentation visibility"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_opacity_changed": [
    "修改分割透明度",
    "Adjust segmentation opacity"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_label_selected": [
    "选中一个血管标签",
    "Select a vessel label"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_label_item_changed": [
    "应用标签属性修改",
    "Apply label property changes"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_add_segmentation_label": [
    "创建分割标签",
    "Add a segmentation label"
  ],
  "ui.editing.segmentation.SegmentationActionsMixin._on_segmentation_color_cell_activated": [
    "打开标签颜色选择器",
    "Open the label color picker"
  ],
  "ui.panels.engine_setup._prepare": [
    "准备目标设备的推理引擎",
    "Prepare an inference engine"
  ],
  "ui.panels.engine_setup._prepare.update": [
    "更新准备进度",
    "Update preparation progress"
  ],
  "ui.panels.engine_setup.EngineSetupDialog.__init__": [
    "初始化引擎设置面板",
    "Initialize the engine dialog"
  ],
  "ui.panels.engine_setup.EngineSetupDialog._reset": [
    "重置准备状态",
    "Reset preparation state"
  ],
  "ui.panels.engine_setup.EngineSetupDialog._run": [
    "开始检查或预编译引擎",
    "Check or compile the engine"
  ],
  "ui.viewer.SceneController._segmentation_category_metadata": [
    "提取分割显示类别信息",
    "Read segmentation display metadata"
  ],
  "ui.viewer.SceneController.segmentation_cache": [
    "查询分割网格缓存",
    "Access cached segmentation geometry"
  ],
  "ui.viewer.SceneController.adopt_segmentation_cache": [
    "接收预计算的分割缓存",
    "Adopt precomputed surfaces"
  ],
  "ui.viewer.SceneController.prepare_segmentation_cache": [
    "准备分割显示缓存",
    "Prepare the segmentation cache"
  ],
  "ui.viewer.SceneController._segmentation_mesh_input": [
    "整理生成分割网格的输入",
    "Assemble segmentation mesh inputs"
  ]
});
