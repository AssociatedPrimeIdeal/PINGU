Object.assign(data.purposes,{
  "algorithms.planes._build_plane": [
    "用中心点和法向构造测量切面",
    "Construct a plane from its center and normal"
  ],
  "algorithms.planes._sample_path_labels": [
    "沿路径采样血管标签",
    "Sample labels along a path"
  ],
  "algorithms.planes._label_runs": [
    "找出同一标签的连续路径段",
    "Identify consecutive path segments with one label"
  ],
  "algorithms.planes.filter_paths_by_segmentation": [
    "按分割标签筛选中心线路径",
    "Filter centerlines by segmentation labels"
  ],
  "algorithms.planes._fallback_mid_plane": [
    "为无法正常布面的路径选择中点",
    "Use a midpoint when regular placement fails"
  ],
  "algorithms.planes._effective_interval": [
    "计算扣除两端余量后的可用区间",
    "Determine the interval after endpoint margins"
  ],
  "algorithms.planes._spacing_targets": [
    "按间距生成布面位置",
    "Generate targets at fixed spacing"
  ],
  "algorithms.planes._junction_anchor_endpoint": [
    "确定靠近分叉的路径端点",
    "Identify the endpoint nearest a junction"
  ],
  "algorithms.planes._target_distances": [
    "按布面模式计算各切面的目标弧长",
    "Calculate target arc lengths for plane placement"
  ],
  "algorithms.planes.generate_planes_from_paths": [
    "沿中心线按数量或间距生成切面",
    "Place measurement planes along centerline paths"
  ],
  "algorithms.planes.plane_centerline_distance": [
    "计算切面沿中心线的位置",
    "Locate a plane along its centerline"
  ],
  "algorithms.planes.plane_centerline_distance.unavailable": [
    "记录无法确定切面距离的原因",
    "Explain why path distance is unavailable"
  ],
  "algorithms.planes.anatomy.JunctionArms.__init__": [
    "初始化血管解剖连接关系",
    "Initialize anatomical junction analysis"
  ],
  "algorithms.planes.anatomy.JunctionArms._walk": [
    "沿连接关系遍历路径",
    "Traverse connected paths"
  ],
  "algorithms.planes.anatomy.JunctionArms._adjacent": [
    "查找相邻分支",
    "Identify adjacent branches"
  ],
  "algorithms.planes.anatomy.JunctionArms.match": [
    "匹配目标血管与连接规则",
    "Match vessels to connectivity rules"
  ],
  "algorithms.planes.anatomy.JunctionArms.has_inlet": [
    "检查是否存在入口",
    "Check for a vessel inlet"
  ],
  "algorithms.planes.anatomy.JunctionArms.selection": [
    "选择满足解剖条件的路径",
    "Select an eligible anatomical path"
  ],
  "algorithms.planes.anatomy.cumulative": [
    "计算候选路径的累计长度",
    "Accumulate distance along candidate paths"
  ],
  "algorithms.planes.anatomy.candidate_key": [
    "生成候选路径排序依据",
    "Rank candidate paths"
  ],
  "algorithms.planes.anatomy.build_observed_connections": [
    "从实际分割提取血管连接关系",
    "Identify connections in the segmentation"
  ],
  "algorithms.planes.anatomy.build_observed_connections.endpoint": [
    "提取连接端点",
    "Locate connection endpoints"
  ],
  "algorithms.planes.anatomy.ranked_inlet": [
    "按条件排列血管入口",
    "Rank vessel inlets"
  ],
  "algorithms.planes.anatomy._select_medial_entry": [
    "选择中部入口",
    "Select a medial entry point"
  ],
  "algorithms.planes.anatomy._select_medial_entry.order": [
    "确定入口的排序依据",
    "Define inlet ordering"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes.__init__": [
    "初始化静脉连接分析",
    "Initialize confluence analysis"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._bridge_graph": [
    "构建分支间的桥接图",
    "Build a bridge graph between branches"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._portal_tree": [
    "整理门静脉树的连接关系",
    "Identify connections within the portal tree"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._pv_transition": [
    "定位静脉分支之间的过渡段",
    "Detect transition segments in the portal vein"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._arm": [
    "提取从汇合点伸出的分支",
    "Extract a branch leaving a confluence"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._find_inlets": [
    "查找血管入口",
    "Locate vessel inlets"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._inlet_length": [
    "计算入口段长度",
    "Measure inlet length"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._linear_neighbor": [
    "查找连续相邻路径段",
    "Find the next connected segment"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._fork_arm": [
    "提取分叉的一侧路径",
    "Extract one arm of a fork"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._recover_inlet_forks": [
    "从分支连接恢复入口分叉",
    "Recover inlet forks from connected branches"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._anchor_inlets_at_fork": [
    "将入口位置定位到分叉点",
    "Anchor inlets at a fork"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._selection": [
    "选择用于布面的解剖段",
    "Choose an anatomical segment for placement"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._can_flow": [
    "检查路径方向是否允许血流通过",
    "Check whether flow can follow a path"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._directed_pv": [
    "按血流方向排列静脉路径",
    "Orient portal venous paths by flow"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._shared_reach": [
    "识别多条路径共享的可达区间",
    "Identify shared reachable segments"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._terminal_trunk": [
    "查找末端主干",
    "Find a terminal trunk"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes._common_trunk": [
    "查找共享主干",
    "Find the common trunk"
  ],
  "algorithms.planes.anatomy.ConfluenceRoutes.resolve": [
    "确定符合解剖规则的路径",
    "Resolve the anatomical route"
  ],
  "algorithms.planes.branches.LabelBranches.__init__": [
    "初始化基于分支的定位规则",
    "Initialize branch selection rules"
  ],
  "algorithms.planes.branches.LabelBranches.rows": [
    "列出可用的候选路径",
    "List candidate paths"
  ],
  "algorithms.planes.branches.LabelBranches._interval_row": [
    "整理候选区间信息",
    "Describe a candidate interval"
  ],
  "algorithms.planes.branches.LabelBranches.identity": [
    "确定分支的唯一标识",
    "Identify a branch uniquely"
  ],
  "algorithms.planes.branches.LabelBranches.extent": [
    "计算路径覆盖的范围",
    "Measure path extent"
  ],
  "algorithms.planes.branches.LabelBranches.selection": [
    "选择符合要求的分支",
    "Select matching branches"
  ],
  "algorithms.planes.branches.LabelBranches.targets": [
    "生成分支定位目标",
    "Generate placement targets"
  ],
  "algorithms.planes.branches.LabelBranches.choose": [
    "挑选用于布面的候选路径",
    "Choose a candidate path"
  ],
  "algorithms.planes.branches.LabelBranches.volume_connections": [
    "分析体积分割中的连接",
    "Identify connections in volumetric labels"
  ],
  "algorithms.planes.branches.LabelBranches.references": [
    "查找规则引用的血管",
    "Resolve reference vessels"
  ],
  "algorithms.planes.branches.LabelBranches._rooted_reference_entries": [
    "从根节点确定参考血管入口",
    "Find reference entries from the root"
  ],
  "algorithms.planes.branches.LabelBranches._rooted_reference_entries.node": [
    "读取当前路径节点",
    "Read a path node"
  ],
  "algorithms.planes.branches.LabelBranches._proximal_intervals": [
    "提取近端候选区间",
    "Locate proximal intervals"
  ],
  "algorithms.planes.branches.LabelBranches._proximal_sources": [
    "列出近端连接来源",
    "List sources of proximal connections"
  ],
  "algorithms.planes.branches.LabelBranches._proximal_rank": [
    "对近端路径排序",
    "Rank proximal paths"
  ],
  "algorithms.planes.branches.LabelBranches.proximal_connection": [
    "定位近端连接",
    "Locate a proximal connection"
  ],
  "algorithms.planes.branches.LabelBranches._junction_options": [
    "列出可用分叉点",
    "List candidate junctions"
  ],
  "algorithms.planes.branches.LabelBranches._pattern_choices": [
    "列出符合拓扑模式的分支",
    "Match branch topology patterns"
  ],
  "algorithms.planes.branches.LabelBranches._enclosed_reference": [
    "查找被包围的参考血管",
    "Find an enclosed reference vessel"
  ],
  "algorithms.planes.branches.LabelBranches.connected_trunk": [
    "确定与参考血管相连的主干",
    "Identify the connected trunk"
  ],
  "algorithms.planes.branches.LabelBranches.connected_trunk.rank": [
    "对主干候选项排序",
    "Rank trunk candidates"
  ],
  "algorithms.planes.branches.LabelBranches.confluence_arm": [
    "提取汇合点的一侧分支",
    "Select an arm of a confluence"
  ],
  "algorithms.planes.branches.LabelBranches.confluence_route": [
    "构建经过汇合点的路线",
    "Construct a route through a confluence"
  ],
  "algorithms.planes.branches.LabelBranches._downstream_of_outlet": [
    "查找出口下游的区段",
    "Locate the segment downstream of an outlet"
  ],
  "algorithms.planes.branches.LabelBranches._flow_endpoint_choices": [
    "按血流方向选择端点",
    "Select endpoints by flow direction"
  ],
  "algorithms.planes.branches.LabelBranches._prefer_connected_outlets": [
    "优先选择连通的出口",
    "Prefer connected outlets"
  ],
  "algorithms.planes.branches.LabelBranches.flow_endpoint_fallback": [
    "用血流端点补充定位",
    "Use flow endpoints as a fallback"
  ],
  "algorithms.planes.branches.LabelBranches.resolve": [
    "按分支规则确定布面区间",
    "Resolve a branch interval for placement"
  ],
  "algorithms.planes.labels.build_label_plane_candidates": [
    "为每个血管标签建立候选路径",
    "Identify candidate paths for each vessel label"
  ],
  "algorithms.planes.labels._matched_label_plane_candidates": [
    "将布面规则与候选路径匹配",
    "Match candidates to placement rules"
  ],
  "algorithms.planes.labels._flow_direction": [
    "判断候选路径的血流方向",
    "Infer flow direction for candidate paths"
  ],
  "algorithms.planes.labels._endpoint_key": [
    "生成端点匹配标识",
    "Construct an endpoint matching key"
  ],
  "algorithms.planes.labels._select_main_paths": [
    "按标签挑选主路径",
    "Select the primary path for each label"
  ],
  "algorithms.planes.labels.generate_label_planes": [
    "按血管标签为候选中心线分配测量切面",
    "Place measurement planes by vessel label",
    "适用于已有分支路径和分割标签的情况。各条规则决定血管段、切面位置和数量。",
    "Use with branch paths and segmentation labels. Each rule specifies the segment, positions and number of planes."
  ],
  "algorithms.planes.landmarks.ConnectionGraph.__init__": [
    "初始化基于解剖标志的定位",
    "Initialize landmark connections"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.trunk_radii": [
    "估计主干沿线半径",
    "Estimate radii along the trunk"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.observed_connections": [
    "查找已有的血管连接",
    "Read vessel connections"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.connection_choices": [
    "筛选可用连接",
    "Select eligible connections"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.boundary": [
    "确定目标段边界",
    "Determine segment boundaries"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.intervals": [
    "列出候选弧长区间",
    "List candidate arc-length intervals"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.arm": [
    "定位指定分支",
    "Locate a specified branch"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.node_record": [
    "整理目标节点信息",
    "Describe a target node"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.match_confluence": [
    "匹配血管汇合位置",
    "Match a confluence"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.resolve": [
    "解析解剖标志规则",
    "Resolve an anatomical landmark"
  ],
  "algorithms.planes.landmarks.ConnectionGraph.branches": [
    "查找候选分支",
    "Find candidate branches"
  ],
  "algorithms.planes.landmarks._placement_trace": [
    "记录当前切面的定位过程",
    "Record placement decisions"
  ],
  "algorithms.planes.landmarks._route_spans": [
    "划分布面路线所跨越的路径段",
    "Divide a route into path segments"
  ],
  "algorithms.planes.landmarks._locate_route": [
    "在路线中定位目标点",
    "Locate a point along a route"
  ],
  "algorithms.planes.landmarks.generate_landmark_label_planes": [
    "按解剖标志生成指定标签的切面",
    "Place planes relative to anatomical landmarks"
  ],
  "algorithms.planes.landmarks.generate_landmark_label_planes.plane_at_target": [
    "在目标位置构建切面",
    "Construct a plane at a target"
  ],
  "algorithms.planes.landmarks.generate_landmark_label_planes.is_supported": [
    "检查目标点是否有血管区域支持",
    "Check vessel support at the target"
  ],
  "algorithms.planes.landmarks.placement_warning_codes": [
    "汇总切面定位警告",
    "Summarize placement warnings"
  ],
  "core.models.PlaneGenerationParams.to_dict": [
    "将布面参数整理为字典",
    "Export plane settings"
  ],
  "core.models.PlaneGenerationParams.from_dict": [
    "从字典恢复布面参数",
    "Restore plane settings"
  ],
  "core.models.PlaneData.display_name": [
    "取得对象在界面中的名称",
    "Read the display name"
  ],
  "core.models.PlaneData.__post_init__": [
    "检查并初始化对象字段",
    "Validate and initialize plane data"
  ],
  "core.models.PlaneData.identity_dict": [
    "提取对象的身份标识",
    "Extract identifying attributes"
  ],
  "core.pipeline.PipelineEngine._plane_group_name": [
    "读取切面所属血管组名称",
    "Read the plane group name"
  ],
  "core.pipeline.PipelineEngine._plane_data_key": [
    "生成切面数据标识",
    "Identify plane data"
  ],
  "core.pipeline.PipelineEngine._clear_plane_state": [
    "清除旧切面和测量状态",
    "Clear planes and measurements"
  ],
  "core.pipeline.PipelineEngine._save_planes_json": [
    "保存当前切面记录",
    "Save plane records"
  ],
  "core.pipeline.PipelineEngine.restore_case_plane_recovery": [
    "恢复此前保存的病例切面",
    "Recover previous case planes"
  ],
  "core.pipeline.PipelineEngine._measure_restored_planes": [
    "重新测量恢复的切面",
    "Remeasure recovered planes"
  ],
  "core.pipeline.PipelineEngine._step_import_plane_positions": [
    "按所选坐标模式将已保存的切面映射到当前病例",
    "Import saved plane geometry"
  ],
  "core.pipeline.PipelineEngine.place_manual_planes": [
    "按指定中心和法向添加手工切面",
    "Place planes by center and normal"
  ],
  "core.pipeline.PipelineEngine._install_plane_layout": [
    "将切面布局写入工作区",
    "Install the plane layout"
  ],
  "core.pipeline.PipelineEngine._step_generate_planes": [
    "按当前方案生成切面或复用已有切面位置",
    "Generate or import measurement planes"
  ],
  "core.pipeline.PipelineEngine._step_edit_planes": [
    "将切面编辑应用到工作区",
    "Apply plane edits"
  ],
  "core.plane_rules.smoothing_options": [
    "整理中心线平滑配置",
    "Prepare centerline smoothing options"
  ],
  "core.plane_rules.default_main_path": [
    "选择当前标签默认采用的主路径",
    "Select the default primary path"
  ],
  "core.plane_rules.placement_anchor": [
    "解析切面放置锚点",
    "Resolve a placement anchor"
  ],
  "core.plane_rules.legacy_arterial_patterns": [
    "兼容旧版动脉拓扑模式",
    "Interpret legacy arterial patterns"
  ],
  "core.plane_rules.placement_query": [
    "解析布面规则的路径查询",
    "Parse the placement query"
  ],
  "core.plane_rules.independent_topology_labels": [
    "找出独立处理拓扑的标签",
    "Identify independent topology labels"
  ],
  "core.plane_rules.validate_query": [
    "检查布面查询是否合法",
    "Validate a branch query"
  ],
  "core.plane_rules.supports_connection_flow_fallback": [
    "判断是否允许退回到血流端点定位",
    "Check for a flow-endpoint fallback"
  ],
  "core.plane_rules._shipped_plane_plan": [
    "取得内置切面方案",
    "Retrieve the bundled plan"
  ],
  "core.plane_rules._read_shipped_plane_plan": [
    "从文件读取内置布面方案",
    "Read the bundled plan file"
  ],
  "core.plane_rules.default_label_placements": [
    "读取标签的默认定位规则",
    "Load default placements by label"
  ],
  "core.plane_rules.default_label_plane_rules": [
    "生成默认逐血管布面配置",
    "Prepare default vessel rules"
  ],
  "core.plane_rules._validate_label_names": [
    "校验规则中的血管名称",
    "Check vessel names"
  ],
  "core.plane_rules.placement_count": [
    "计算规则要求的切面数量",
    "Count requested planes"
  ],
  "core.plane_rules._validate_placement": [
    "校验一个切面的定位条件",
    "Validate placement conditions"
  ],
  "core.plane_rules.normalized_placement": [
    "统一单条定位规则的格式",
    "Normalize one placement rule"
  ],
  "core.plane_rules.normalize_label_plane_rules": [
    "校验并规范化整套逐标签规则",
    "Validate and normalize vessel rules"
  ],
  "core.plane_rules.load_plane_rules_file": [
    "从 JSON 加载逐血管布面规则",
    "Load per-vessel placement rules from a JSON file"
  ],
  "core.plane_rules.save_plane_rules_file": [
    "将逐血管布面规则写成 JSON",
    "Save plane rules to JSON"
  ],
  "io.planes.make_manual_plane": [
    "从中心点和法向创建手工切面",
    "Define a plane using a center and a normal vector"
  ],
  "io.planes._path_cumdist": [
    "计算中心线的累计弧长",
    "Accumulate centerline distances"
  ],
  "io.planes._json_safe": [
    "整理可写入 JSON 的值",
    "Format values for JSON"
  ],
  "io.planes._generic_label_name": [
    "生成默认血管名称",
    "Create a generic vessel name"
  ],
  "io.planes._is_generic_label_name": [
    "识别通用标签名",
    "Detect a generic label name"
  ],
  "io.planes._configured_label_name": [
    "查找配置中的血管名称",
    "Read the configured vessel name"
  ],
  "io.planes._segmentation_label_name": [
    "取得分割标签名称",
    "Read the segmentation label name"
  ],
  "io.planes._plane_name_prefix": [
    "确定切面名称的前缀",
    "Choose a plane name prefix"
  ],
  "io.planes._plane_naming_label": [
    "为切面选择命名标签",
    "Choose a label for naming"
  ],
  "io.planes._next_plane_name": [
    "生成下一个可用的切面名称",
    "Generate the next plane name"
  ],
  "io.planes.plane_names": [
    "列出切面名称",
    "List plane names"
  ],
  "io.planes.named_plane_metrics": [
    "把切面名称与测量结果对应起来",
    "Match names to plane measurements"
  ],
  "io.planes.assign_plane_names": [
    "按血管和序号为切面命名",
    "Name planes by vessel and index"
  ],
  "io.planes.set_contour_plane_name": [
    "同步轮廓关联的切面名称",
    "Update the plane name on contours"
  ],
  "io.planes._majority_vote_labels_3d": [
    "按多数投票合并各时相标签",
    "Combine labels across phases by majority vote"
  ],
  "io.planes._segmentation_labels_3d": [
    "取得三维分割标签",
    "Read 3D vessel labels"
  ],
  "io.planes._group_labels_for_plane": [
    "确定切面所属血管组的标签",
    "Determine group labels for a plane"
  ],
  "io.planes._sample_label_neighborhood": [
    "在切面附近采样分割标签",
    "Sample labels around a plane"
  ],
  "io.planes._plane_source_label_value": [
    "确定切面的来源标签值",
    "Identify the source label"
  ],
  "io.planes._plane_label_name": [
    "查询切面关联的血管名称",
    "Find the associated vessel name"
  ],
  "io.planes._plane_record": [
    "生成单个切面的保存记录",
    "Create a plane record"
  ],
  "io.planes.build_plane_records": [
    "汇总所有切面的记录",
    "Collect plane records"
  ],
  "io.planes._workspace_paths": [
    "取得工作区的中心线路径",
    "Retrieve centerline paths"
  ],
  "io.planes._path_group_indices": [
    "查找路径所属分组的索引",
    "Look up path group indices"
  ],
  "io.planes._plane_path_position": [
    "确定切面在路径上的位置",
    "Locate a plane along a path"
  ],
  "io.planes._make_plane_payload": [
    "组装切面导出内容",
    "Prepare plane data for export"
  ],
  "io.planes.save_plane_positions": [
    "导出切面中心和法向等几何信息",
    "Export plane centers and normals for reuse"
  ],
  "io.planes.save_planes_json": [
    "将切面记录保存为 JSON",
    "Save planes to JSON"
  ],
  "io.planes._write_h5_string": [
    "在 H5 中写入文本",
    "Write text to H5"
  ],
  "io.planes._write_h5_json": [
    "在 H5 中写入 JSON 数据",
    "Write JSON to H5"
  ],
  "io.planes._write_h5_sequence": [
    "在 H5 中写入序列",
    "Write a sequence to H5"
  ],
  "io.planes._write_h5_value": [
    "写入单个 H5 值",
    "Write a value to H5"
  ],
  "io.planes.save_planes_h5": [
    "将切面数据保存为 H5",
    "Save planes to H5"
  ],
  "io.planes.build_pwv_payload": [
    "整理脉搏波速度导出数据",
    "Collect PWV results for export"
  ],
  "io.planes.save_pwv_h5": [
    "将 PWV 结果保存为 H5",
    "Save PWV results to H5"
  ],
  "io.planes.load_plane_position_payload": [
    "读取切面位置文件的内容",
    "Read a plane position file"
  ],
  "io.planes.load_plane_positions": [
    "从文件导入切面位置",
    "Import previously saved plane geometry"
  ],
  "io.planes._nearest_path_info": [
    "查找距离切面最近的中心线",
    "Find the nearest centerline"
  ],
  "io.planes._path_tangent": [
    "取得路径在指定点的切向量",
    "Compute the local tangent"
  ],
  "io.planes._point_at_path_fraction": [
    "按相对弧长在路径上取点",
    "Locate a point by fractional distance"
  ],
  "io.planes._coerce_plane_payload": [
    "统一导入切面记录的格式",
    "Normalize imported plane records"
  ],
  "io.planes._item_center_world": [
    "计算导入切面的世界坐标中心",
    "Calculate the world-space center"
  ],
  "io.planes._relative_target_path": [
    "查找用于相对位置映射的目标路径",
    "Match a target path for relative placement"
  ],
  "io.planes.project_planes_to_workspace": [
    "将已有切面几何映射到目标工作区",
    "Transfer saved planes to the target workspace"
  ],
  "io.planes._plane_recovery_grid": [
    "取得切面恢复使用的空间网格",
    "Determine the plane recovery grid"
  ],
  "io.planes.save_case_plane_recovery": [
    "保存当前病例可恢复的切面状态",
    "Save recoverable plane state"
  ],
  "io.planes.restore_case_plane_records": [
    "恢复已有的切面记录",
    "Restore plane records"
  ],
  "io.planes._plane_file": [
    "检查切面位置文件",
    "Identify a plane file"
  ],
  "io.planes._reference_rank": [
    "对复用文件候选项排序",
    "Rank reference files"
  ],
  "io.planes._plane_directory_parts": [
    "解析切面目录的路径组成",
    "Parse plane directory components"
  ],
  "io.planes.resolve_reuse_plane_file": [
    "为当前病例匹配唯一的切面位置文件",
    "Match the case to a unique plane file"
  ],
  "ui.app.MainWindow._build_plane_display_controls": [
    "建立切面显示控件",
    "Build plane display controls"
  ],
  "ui.app.MainWindow._sync_plane_display_controls": [
    "将切面显示设置同步到控件",
    "Synchronize plane display controls"
  ],
  "ui.app.MainWindow._plane_overlay_content": [
    "确定切面叠加显示的内容",
    "Choose plane overlay content"
  ],
  "ui.app.MainWindow._sync_plane_palette": [
    "同步切面配色",
    "Synchronize plane colors"
  ],
  "ui.app.MainWindow._on_plane_palette_selected": [
    "应用所选切面配色",
    "Apply the selected palette"
  ],
  "ui.app.MainWindow._on_shared_plane_palette_changed": [
    "更改共享切面配色",
    "Change the shared palette"
  ],
  "ui.app.MainWindow._on_plane_inner_changed": [
    "更改切面内部显示内容",
    "Change the plane interior"
  ],
  "ui.app.MainWindow._on_plane_fit_changed": [
    "切换切面与管腔的贴合方式",
    "Toggle lumen fitting"
  ],
  "ui.app.MainWindow._on_plane_mean_changed": [
    "更新切面平均值显示",
    "Update mean value display"
  ],
  "ui.app.MainWindow._on_plane_material_changed": [
    "切换切面材质",
    "Change plane material"
  ],
  "ui.app.MainWindow._on_plane_style_changed": [
    "切换切面显示样式",
    "Change plane style"
  ],
  "ui.app.MainWindow._on_plane_display_size_changed": [
    "调整切面显示尺寸",
    "Resize displayed planes"
  ],
  "ui.app.MainWindow._on_plane_selected_only_changed": [
    "切换是否只显示所选切面",
    "Toggle selected planes only"
  ],
  "ui.app.MainWindow._selected_plane_indices": [
    "读取当前选中的切面编号",
    "Identify selected planes"
  ],
  "ui.app.MainWindow._on_3d_plane_picked": [
    "处理三维视图中选中的切面",
    "Select a plane in 3D"
  ],
  "ui.app.MainWindow._group_name_for_plane": [
    "取得切面所属分组",
    "Identify the plane group"
  ],
  "ui.app.MainWindow._plane_data_key": [
    "构造切面数据标识",
    "Generate a plane data key"
  ],
  "ui.app.MainWindow._plane_widget_distance": [
    "计算切面操作手柄的距离",
    "Calculate handle distance"
  ],
  "ui.app.MainWindow._refresh_plane_edit_controls": [
    "更新切面编辑控件",
    "Refresh plane editing controls"
  ],
  "ui.app.MainWindow._position_plane_handles": [
    "定位切面的移动与旋转手柄",
    "Position plane handles"
  ],
  "ui.app.MainWindow._dispose_plane_handles": [
    "移除切面操作手柄",
    "Remove plane handles"
  ],
  "ui.app.MainWindow._persist_plane_outputs": [
    "将切面编辑结果保存到磁盘",
    "Save plane edits"
  ],
  "ui.app.MainWindow._finish_direct_plane_change": [
    "完成切面几何的直接修改",
    "Finish a direct plane change"
  ],
  "ui.app.MainWindow._on_plane_roi_changed": [
    "处理切面轮廓变化",
    "Respond to contour changes"
  ],
  "ui.app.MainWindow._install_plane_handles": [
    "安装切面交互手柄",
    "Install plane handles"
  ],
  "ui.app.MainWindow._install_plane_handles._center_cb": [
    "处理切面中心移动",
    "Update the plane center"
  ],
  "ui.app.MainWindow._install_plane_handles._end_cb": [
    "结束切面手柄操作",
    "Finish handle interaction"
  ],
  "ui.app.MainWindow._log_selected_plane_metric": [
    "显示所选切面的测量值",
    "Show selected plane measurements"
  ],
  "ui.app.MainWindow._log_selected_plane_metric.display": [
    "整理测量显示值",
    "Format displayed measurements"
  ],
  "ui.app.MainWindow._set_plane_info_text": [
    "更新切面信息文字",
    "Update plane information"
  ],
  "ui.app.MainWindow._rebuild_plane_objects": [
    "重建切面场景对象",
    "Rebuild plane objects"
  ],
  "ui.editing.landmark_editor.placement_summary": [
    "概括一条布面规则",
    "Summarize placement settings"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.__init__": [
    "初始化解剖标志编辑器",
    "Initialize landmark editing"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.add_placement": [
    "添加切面定位规则",
    "Add a placement"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.add_placement.update_random_bounds": [
    "更新随机位置允许范围",
    "Update random position limits"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog._current_query": [
    "读取当前分支查询条件",
    "Read the branch query"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.edit_query": [
    "编辑定位条件",
    "Edit the placement query"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.remove_selected": [
    "删除选中规则",
    "Remove selected placements"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.placements": [
    "取得全部定位规则",
    "List all placements"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.refresh": [
    "刷新规则列表",
    "Refresh placement rules"
  ],
  "ui.editing.landmark_editor.LandmarkPlanDialog.accept": [
    "检查并接受本次修改",
    "Validate and accept edits"
  ],
  "ui.viewer._plane_outline_points": [
    "生成切面轮廓顶点",
    "Generate plane outline points"
  ],
  "ui.viewer.SceneController._ensure_plane_overlay_renderer": [
    "准备切面叠加渲染层",
    "Prepare plane overlays"
  ],
  "ui.viewer.SceneController._move_actor_to_plane_overlay": [
    "把图元移动到切面叠加层",
    "Move geometry into the plane overlay"
  ],
  "ui.viewer.SceneController.update_plane_geometry": [
    "更新切面几何显示",
    "Update plane geometry"
  ],
  "ui.viewer.SceneController.plane_display_size": [
    "确定切面的可视尺寸",
    "Calculate displayed plane size"
  ],
  "ui.viewer.SceneController._sync_plane_highlight_visibility": [
    "同步切面高亮的可见性",
    "Synchronize highlight visibility"
  ],
  "ui.viewer.SceneController._refresh_plane_visibility": [
    "更新切面显示范围",
    "Refresh visible planes"
  ],
  "ui.viewer.SceneController.set_plane_display_settings": [
    "应用切面显示选项",
    "Set plane display options"
  ],
  "ui.viewer.SceneController.refresh_plane_materials": [
    "刷新切面材质",
    "Refresh plane materials"
  ],
  "ui.viewer.SceneController._refresh_secondary_plane_highlights": [
    "刷新其他选中切面的高亮",
    "Refresh secondary highlights"
  ],
  "ui.viewer.SceneController._plane_highlight_geometry": [
    "构建高亮切面的显示几何",
    "Build plane highlight geometry"
  ],
  "ui.viewer.SceneController.highlight_plane": [
    "突出显示指定切面",
    "Highlight a plane"
  ],
  "ui.viewer.SceneController._remove_plane_highlight": [
    "移除切面高亮",
    "Remove plane highlighting"
  ],
  "ui.viewer.SceneController.refresh_plane_labels": [
    "更新切面文字标签",
    "Update plane labels"
  ],
  "ui.viewer.SceneController.remove_all_plane_labels": [
    "移除所有切面标签",
    "Remove all plane labels"
  ],
  "ui.viewer.SceneController.find_plane_uid_at_position": [
    "查找指定位置的切面编号",
    "Find a plane by position"
  ],
  "ui.viewer.SceneController._plane_uid_at_display_position": [
    "从屏幕位置识别切面",
    "Identify a plane at screen coordinates"
  ],
  "ui.viewer.SceneController.enable_plane_picking": [
    "启用切面拾取",
    "Enable plane picking"
  ]
});
