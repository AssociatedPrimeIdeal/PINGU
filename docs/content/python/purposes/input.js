Object.assign(data.purposes,{
  "algorithms.data._is_h5_path": [
    "判断路径是否指向 H5 文件",
    "Identify H5 file paths"
  ],
  "algorithms.data._directory_input_cases": [
    "从目录收集可用病例",
    "List cases in an input directory"
  ],
  "algorithms.data.resolve_input_case": [
    "将输入解析为一个病例",
    "Resolve one input into a case for loading"
  ],
  "algorithms.data.collect_input_cases": [
    "收集多个路径下可分析的病例",
    "Collect available cases from input paths"
  ],
  "algorithms.data.collect_input_cases.append": [
    "将检出的病例加入列表",
    "Append a discovered case"
  ],
  "algorithms.data.load_input_data": [
    "读取输入并统一图像、速度和标定格式",
    "Load and normalize an input case"
  ],
  "algorithms.data.h5_index._canonical_h5_key": [
    "统一 H5 键名以便匹配",
    "Normalize H5 keys for matching"
  ],
  "algorithms.data.h5_index._h5_member_name_map": [
    "建立组内数据名称索引",
    "Index members of an H5 group"
  ],
  "algorithms.data.h5_index._h5_attr_name_map": [
    "建立 H5 属性名称索引",
    "Index H5 attributes"
  ],
  "algorithms.data.h5_index._find_h5_dataset": [
    "按候选名称查找数据集",
    "Find a dataset by its possible names"
  ],
  "algorithms.data.h5_index._find_h5_dataset_from_scopes": [
    "跨多个组查找数据集",
    "Find a dataset across groups"
  ],
  "algorithms.data.h5_index._case_segmentation_dataset": [
    "查找属于当前采集的内嵌分割",
    "Locate the embedded segmentation for an acquisition"
  ],
  "algorithms.data.h5_index._find_h5_attr": [
    "查找 H5 属性",
    "Look up an H5 attribute"
  ],
  "algorithms.data.h5_index._read_h5_value": [
    "从数据集或属性读取数值",
    "Read a dataset or attribute value"
  ],
  "algorithms.data.h5_index._stored_patient_grid": [
    "读取文件中保存的患者坐标网格",
    "Read the stored patient grid"
  ],
  "algorithms.data.h5_index._read_h5_value_from_scopes": [
    "跨多个组读取 H5 数值",
    "Read an H5 value across groups"
  ],
  "algorithms.data.h5_index._decode_h5_string": [
    "解码 H5 文本",
    "Decode H5 text"
  ],
  "algorithms.data.h5_index._coerce_h5_text_array": [
    "将 H5 字段转换为文本数组",
    "Convert a field to a text array"
  ],
  "algorithms.data.h5_index._coerce_h5_scalar_float": [
    "将 H5 字段转换为浮点标量",
    "Read a floating-point scalar"
  ],
  "algorithms.data.h5_index._coerce_h5_numeric_array": [
    "将 H5 字段转换为数值数组",
    "Read a numeric array"
  ],
  "algorithms.data.h5_index._coerce_h5_triplet": [
    "读取三轴参数并统一格式",
    "Normalize three-axis parameters"
  ],
  "algorithms.data.h5_index._h5_group_source_name": [
    "生成采集组的来源名称",
    "Name an acquisition group"
  ],
  "algorithms.data.h5_index._is_h5_data_group_candidate": [
    "判断组内是否有可加载的影像",
    "Check whether a group contains loadable images"
  ],
  "algorithms.data.h5_index._h5_group_depth": [
    "计算组在 H5 树中的层数",
    "Calculate the depth of an H5 group"
  ],
  "algorithms.data.h5_index._discover_h5_data_group_names": [
    "列出含有影像的 H5 采集组",
    "Find acquisition groups containing images"
  ],
  "algorithms.data.h5_index._discover_h5_data_group_names._visit": [
    "检查遍历到的 H5 节点",
    "Inspect each H5 node"
  ],
  "algorithms.data.h5_index._resolve_h5_data_group": [
    "选择要加载的 H5 采集组",
    "Select the acquisition group to load"
  ],
  "algorithms.data.h5_index._h5_group_embedded_features": [
    "检查内嵌分割和校正等可用数据",
    "Check for embedded segmentation and correction data"
  ],
  "algorithms.data.h5_index._h5_group_embedded_features._cache_method": [
    "读取缓存使用的算法",
    "Identify the algorithm used for a cached result"
  ],
  "algorithms.data.h5_index._h5_input_preview": [
    "提取 H5 采集预览信息",
    "Extract acquisition preview information"
  ],
  "algorithms.data.h5_index.summarize_h5_preview": [
    "将采集预览整理成易读文本",
    "Format an H5 preview for display"
  ],
  "algorithms.data.h5_index.inspect_h5_input_case": [
    "检查单个 H5 病例的数据和标定",
    "Check the data and calibration of a single H5 acquisition"
  ],
  "algorithms.data.h5_index.discover_h5_input_cases": [
    "发现 H5 文件中的可分析病例",
    "Find all supported acquisitions in an H5 file"
  ],
  "algorithms.data.h5_loader.read_compressed_dataset": [
    "解压并读取 H5 数据集",
    "Read a compressed H5 dataset"
  ],
  "algorithms.data.h5_loader.read_compressed_dataset.decode": [
    "解码压缩数据块",
    "Decode a compressed block"
  ],
  "algorithms.data.h5_loader.read_compressed_dataset.decode_batch": [
    "批量解码数据块",
    "Decode blocks in batches"
  ],
  "algorithms.data.h5_loader._load_legacy_dual_venc_h5": [
    "读取旧版双 VENC 复数 H5",
    "Load legacy dual-VENC complex data"
  ],
  "algorithms.data.h5_loader._load_legacy_dual_venc_h5.drain_progress": [
    "收集各工作线程的进度",
    "Collect progress from worker threads"
  ],
  "algorithms.data.h5_loader._load_legacy_dual_venc_h5.correct_encoding": [
    "校正当前编码的背景相位",
    "Correct the current encoding"
  ],
  "algorithms.data.h5_loader.load_h5_data": [
    "读取指定采集组的影像与速度场",
    "Load images and velocities from a selected H5 group"
  ],
  "algorithms.data.normalization._axis_pair": [
    "识别解剖轴及其相反方向",
    "Match opposite anatomical directions"
  ],
  "algorithms.data.normalization._need_flip": [
    "判断坐标轴是否需要翻转",
    "Determine whether to flip an axis"
  ],
  "algorithms.data.normalization._permute_spatial": [
    "重新排列图像空间轴",
    "Permute image axes"
  ],
  "algorithms.data.normalization._flip_axes": [
    "翻转指定的空间轴",
    "Reverse selected spatial axes"
  ],
  "algorithms.data.normalization.reorient": [
    "统一空间方向和速度分量顺序",
    "Reorient images and velocity components"
  ],
  "algorithms.data.normalization._reorient_spatial_only": [
    "仅调整图像的空间轴",
    "Reorient spatial axes only"
  ],
  "algorithms.data.normalization._reorient_component_abs": [
    "重排无方向符号的分量",
    "Reorder unsigned components"
  ],
  "algorithms.data.normalization._reorient_component_signed": [
    "按解剖方向重排分量并调整正负号",
    "Reorder components and correct their signs"
  ],
  "algorithms.data.normalization._reorient_real_valued_fields": [
    "统一实数影像、速度及派生量的方向",
    "Align real-valued images, velocities and derived fields"
  ],
  "algorithms.data.normalization.normalize_input_parameters": [
    "校验输入标定参数",
    "Validate calibration parameters"
  ],
  "algorithms.data.normalization.apply_input_parameters": [
    "将校准参数应用到病例",
    "Apply calibration to a case"
  ],
  "algorithms.data.normalization._flow_looks_like_phase_radians": [
    "判断速度字段是否可能以弧度表示",
    "Check whether flow data may be phase in radians"
  ],
  "algorithms.data.normalization._normalize_real_img_layout": [
    "统一实数图像的维度顺序",
    "Standardize real-valued image dimensions"
  ],
  "algorithms.data.normalization._ensure_flow_mag_time": [
    "使幅度和速度的时相维相匹配",
    "Match magnitude and velocity phase counts"
  ],
  "algorithms.data.normalization._ensure_optional_time_volume": [
    "整理可选体数据的时间维",
    "Normalize the time dimension of optional volumes"
  ],
  "algorithms.data.normalization._ensure_optional_sigma_time": [
    "整理可选速度离散度的时间维",
    "Align velocity dispersion across phases"
  ],
  "algorithms.data.normalization.normalize_loaded_case": [
    "将已读取的病例统一为分析格式",
    "Normalize a loaded case for analysis"
  ],
  "algorithms.data.velocity._venc3": [
    "将 VENC 整理为三个方向的数值",
    "Expand VENC to three components"
  ],
  "algorithms.data.velocity._setting": [
    "读取速度重建选项",
    "Read a bounded processing setting"
  ],
  "algorithms.data.velocity._rows": [
    "划分分块计算范围",
    "Partition pointwise operations into blocks"
  ],
  "algorithms.data.velocity._rows.apply": [
    "对当前数据块执行速度运算",
    "Process one block and check for cancellation"
  ],
  "algorithms.data.velocity.wrapped_phase_from_flow": [
    "把速度换算为包裹相位",
    "Convert velocity to wrapped phase"
  ],
  "algorithms.data.velocity.wrapped_phase_from_flow.block": [
    "逐块换算包裹相位",
    "Convert one velocity block to phase"
  ],
  "algorithms.data.velocity.synthetic_complex_from_mag_flow": [
    "用幅度和速度构造复数表示",
    "Construct complex signals from magnitude and velocity"
  ],
  "algorithms.data.velocity.synthetic_complex_from_mag_flow.block": [
    "逐块构造复数表示",
    "Construct a block of complex signals"
  ],
  "algorithms.data.velocity.apply_complex_correction": [
    "将背景相位校正应用到复数数据",
    "Apply phase correction to complex data"
  ],
  "algorithms.data.velocity.apply_complex_correction.block": [
    "逐块应用复数校正",
    "Correct a block of complex data"
  ],
  "algorithms.data.velocity.phase_from_complex_encodings": [
    "从复数编码提取各方向相位",
    "Extract phase from complex encodings"
  ],
  "algorithms.data.velocity.phase_from_complex_encodings.block": [
    "逐块提取编码相位",
    "Extract phase from one block"
  ],
  "algorithms.data.velocity.velocity_from_complex": [
    "将复数编码换算为速度",
    "Convert complex encodings to velocity"
  ],
  "algorithms.data.velocity.velocity_from_complex.block": [
    "逐块计算速度",
    "Calculate velocities for one block"
  ],
  "algorithms.data.velocity._cuda": [
    "在 CUDA 上计算速度",
    "Calculate velocity on the GPU"
  ],
  "algorithms.data.velocity._coerce_venc_array": [
    "统一速度编码数组格式",
    "Normalize VENC array dimensions"
  ],
  "algorithms.data.velocity._split_dual_venc_triplets": [
    "分离低、高 VENC 的三轴编码值",
    "Separate low and high VENC triplets"
  ],
  "algorithms.data.velocity._coerce_dual_venc_mode": [
    "校验双 VENC 选择模式",
    "Validate the dual-VENC mode"
  ],
  "algorithms.data.velocity._dual_venc_triplet_ratio": [
    "计算各轴高低 VENC 之比",
    "Compute high-to-low VENC ratios"
  ],
  "algorithms.data.velocity._odv_grid": [
    "构建 ODV 候选速度网格",
    "Build the optimal dual-VENC candidate grid"
  ],
  "algorithms.data.velocity._dual_venc_correct_alias": [
    "根据高 VENC 校正低 VENC 的混叠",
    "Use high VENC to correct low-VENC aliasing"
  ],
  "algorithms.data.velocity._fusion_blocks": [
    "划分双编码融合的数据块",
    "Partition dual-VENC fusion into blocks"
  ],
  "algorithms.data.velocity.reconstruct_dual_venc_cuda": [
    "在 CUDA 上重建双 VENC 速度",
    "Reconstruct dual-VENC velocities on the GPU"
  ],
  "algorithms.data.velocity._temporal_difference": [
    "计算相邻时相的差值",
    "Calculate differences between adjacent phases"
  ],
  "algorithms.data.velocity._dual_alias_shift_unique_values": [
    "列出解混叠时采用的速度偏移",
    "List distinct velocity offsets used in unwrapping"
  ],
  "algorithms.data.velocity._reconstruct_dual_venc": [
    "融合高低 VENC 得到速度场",
    "Combine low- and high-VENC velocity data"
  ],
  "case_types.LoaderCapabilities.to_dict": [
    "将数据加载器支持的功能整理为字典",
    "Export loader capabilities"
  ],
  "case_types.LoaderCapabilities.from_dict": [
    "从字典恢复数据加载器支持的功能",
    "Restore loader capabilities"
  ],
  "case_types.LoadedCase.grid": [
    "读取病例的空间网格",
    "Read the image grid"
  ],
  "case_types.InputState.to_dict": [
    "将输入状态整理为字典",
    "Export input settings"
  ],
  "case_types.InputState.from_dict": [
    "从字典恢复输入状态",
    "Restore input settings"
  ],
  "core.case_data.load_case": [
    "将指定病例载入工作区",
    "Load a case into the workspace"
  ],
  "io.grid.axis_direction": [
    "确定解剖轴的正方向",
    "Determine the positive axis direction"
  ],
  "io.grid.GridSpec.__post_init__": [
    "初始化并检查网格几何",
    "Validate grid geometry"
  ],
  "io.grid.GridSpec.axis_aligned": [
    "构建与坐标轴对齐的空间网格",
    "Construct an axis-aligned grid"
  ],
  "io.grid.GridSpec.spacing": [
    "取得各轴体素间距",
    "Read voxel spacing"
  ],
  "io.grid.GridSpec.origin": [
    "读取网格原点坐标",
    "Read the grid origin"
  ],
  "io.grid.GridSpec.direction": [
    "读取网格的方向矩阵",
    "Read the orientation matrix"
  ],
  "io.grid.GridSpec.index_to_world": [
    "将体素索引转换到世界坐标",
    "Convert indices to world coordinates"
  ],
  "io.grid.GridSpec.world_to_index": [
    "把世界坐标转换为体素索引",
    "Convert world coordinates to indices"
  ],
  "io.grid.GridSpec.world_to_local": [
    "把世界坐标转换为局部毫米坐标",
    "Convert world coordinates to local millimeters"
  ],
  "io.grid.GridSpec.local_to_world": [
    "把局部毫米坐标转换为世界坐标",
    "Convert local millimeters to world coordinates"
  ],
  "io.grid.GridSpec.transform_from": [
    "计算两个网格之间的坐标变换",
    "Transform between grids"
  ],
  "io.grid.GridSpec.matches": [
    "检查两个网格的空间几何是否一致",
    "Compare grid geometry"
  ],
  "io.grid.GridSpec.with_spacing": [
    "生成更换体素间距后的网格",
    "Change grid spacing"
  ],
  "io.grid.GridSpec.reoriented": [
    "按新轴方向重排网格",
    "Reorient the grid"
  ],
  "io.grid.GridSpec.canonical_origin": [
    "计算标准坐标系下的原点",
    "Calculate the canonical origin"
  ],
  "io.grid.native_grid": [
    "取得病例的原始采集网格",
    "Retrieve the native acquisition grid"
  ],
  "io.grid.workspace_grid": [
    "读取工作区的空间网格",
    "Read the workspace grid"
  ],
  "ui.app.MainWindow._sync_input_tools": [
    "同步输入相关的工具",
    "Synchronize input tools"
  ],
  "ui.panels.inputs.H5CaseSelectDialog.__init__": [
    "初始化病例选择窗口",
    "Initialize case selection"
  ],
  "ui.panels.inputs.H5CaseSelectDialog._build_ui": [
    "创建病例预览界面",
    "Build the case preview"
  ],
  "ui.panels.inputs.H5CaseSelectDialog._populate_cases": [
    "填入发现的病例",
    "List discovered cases"
  ],
  "ui.panels.inputs.H5CaseSelectDialog._populate_cases.format_venc": [
    "格式化 VENC 显示值",
    "Format VENC"
  ],
  "ui.panels.inputs.H5CaseSelectDialog._on_case_changed": [
    "更新选中病例的预览",
    "Update the selected preview"
  ],
  "ui.panels.inputs.H5CaseSelectDialog.selected_case": [
    "取得当前选择的病例",
    "Read case selection"
  ],
  "ui.panels.inputs.H5CaseSelectDialog.accept": [
    "确认病例选择",
    "Confirm selection"
  ],
  "ui.panels.inputs.DualVencSelectDialog.__init__": [
    "初始化速度编码选择器",
    "Initialize VENC selection"
  ],
  "ui.panels.inputs.DualVencSelectDialog.selected_mode": [
    "获取所选 VENC 模式",
    "Read the selected encoding"
  ],
  "ui.panels.inputs.InputActionsMixin._load_selected_input_case": [
    "载入选中的采集数据",
    "Load the selected acquisition"
  ],
  "ui.panels.inputs.InputActionsMixin._load_selected_input_case.load": [
    "执行加载任务",
    "Run the loading task"
  ],
  "ui.panels.inputs.InputActionsMixin._install_loaded_workspace": [
    "安装已加载的工作区",
    "Install the loaded workspace"
  ],
  "ui.panels.inputs.InputActionsMixin._current_input_signature": [
    "记录当前输入的来源与配置",
    "Identify the current input"
  ],
  "ui.panels.inputs.InputActionsMixin._reload_input_case": [
    "重新载入当前病例",
    "Reload the current case"
  ],
  "ui.panels.inputs.InputActionsMixin._input_drop_path": [
    "提取拖放的输入路径",
    "Extract the dropped path"
  ],
  "ui.panels.inputs.InputActionsMixin.dragEnterEvent": [
    "检查能否接受拖入的文件",
    "Validate dragged input"
  ],
  "ui.panels.inputs.InputActionsMixin.dragMoveEvent": [
    "处理文件在窗口内的拖动",
    "Handle file dragging"
  ],
  "ui.panels.inputs.InputActionsMixin.dropEvent": [
    "接收拖放的影像数据",
    "Accept dropped images"
  ],
  "ui.panels.inputs.InputActionsMixin._on_load_h5": [
    "打开 H5 选择窗口",
    "Open the H5 file picker"
  ],
  "ui.panels.inputs.InputActionsMixin._load_h5_path": [
    "从指定路径读取 H5",
    "Load an H5 file"
  ],
  "ui.panels.inputs.InputTripletEditor.__init__": [
    "初始化输入标定信息区",
    "Initialize calibration fields"
  ],
  "ui.panels.inputs.InputTripletEditor.set_values": [
    "填入输入标定值",
    "Populate calibration values"
  ],
  "ui.panels.inputs.InputTripletEditor.setText": [
    "更新输入文字",
    "Set input text"
  ],
  "ui.panels.inputs.InputTripletEditor.text": [
    "读取输入文字",
    "Read input text"
  ],
  "ui.panels.inputs.input_mapping_html": [
    "生成通道映射说明",
    "Describe channel mapping"
  ],
  "ui.panels.inputs.source_channel_help": [
    "解释源速度通道",
    "Explain source velocity channels"
  ]
});
