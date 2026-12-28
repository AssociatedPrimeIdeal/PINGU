Object.assign(data.purposes,{
  "algorithms.centerline.branches.graph_edge_chains": [
    "将相邻图边串成分支",
    "Combine adjacent graph edges into branches"
  ],
  "algorithms.centerline.branches.graph_edge_chains.walk": [
    "沿边追踪一条分支",
    "Trace a chain of connected edges"
  ],
  "algorithms.centerline.branches._direction": [
    "判断分支方向和可信度",
    "Assess branch direction and confidence"
  ],
  "algorithms.centerline.branches.hierarchy_path_order": [
    "确定层级中的路径顺序",
    "Order paths in the vessel hierarchy"
  ],
  "algorithms.centerline.branches._rank": [
    "计算子图的分支层级",
    "Compute branch levels within a subgraph"
  ],
  "algorithms.centerline.branches.analyze_group_graph": [
    "分析血管组的路径、分叉与环路",
    "Identify paths, junctions and loops by vessel group"
  ],
  "algorithms.centerline.branches.build_workspace_hierarchy": [
    "汇总工作区的血管分支层级",
    "Build the workspace branch hierarchy"
  ],
  "algorithms.centerline.branches._orient_node_paths_by_flow": [
    "按血流方向调整路径顺序",
    "Orient paths along blood flow"
  ],
  "algorithms.centerline.branches._find_endpoint_forks": [
    "查找端点处的分叉",
    "Find forks at path endpoints"
  ],
  "algorithms.centerline.branches.find_path_forks": [
    "定位路径分叉点",
    "Locate bifurcations along vessel paths"
  ],
  "algorithms.centerline.branches.build_path_info": [
    "整理路径的几何和拓扑信息",
    "Collect geometry and connectivity for each vessel path"
  ],
  "algorithms.centerline.branches.segment_vessels_from_graph_and_mask": [
    "结合血管图和掩膜划分血管路径",
    "Partition vessels using the graph and segmentation"
  ],
  "algorithms.centerline.cycles._rank": [
    "计算图的环路秩",
    "Compute graph cycle rank"
  ],
  "algorithms.centerline.cycles._chains": [
    "提取可供开环的边链",
    "Identify candidate edge chains"
  ],
  "algorithms.centerline.cycles._chains.walk": [
    "沿图遍历边链",
    "Traverse an edge chain"
  ],
  "algorithms.centerline.cycles._connectivity_preserved": [
    "检查图的连通性是否保留",
    "Check graph connectivity after pruning"
  ],
  "algorithms.centerline.cycles._chain_trial_preserves_connectivity": [
    "试删边链并检查连通性",
    "Test connectivity after removing a chain"
  ],
  "algorithms.centerline.cycles._evaluate_chain": [
    "评估候选边链",
    "Evaluate a candidate chain"
  ],
  "algorithms.centerline.cycles._try_remove_chain": [
    "尝试移除指定边链",
    "Try removing an edge chain"
  ],
  "algorithms.centerline.cycles.remove_intralabel_cycles": [
    "清除同一标签内的环路",
    "Remove cycles within a label"
  ],
  "algorithms.centerline.cycles.open_redundant_cycles": [
    "断开冗余环路",
    "Open redundant loops"
  ],
  "algorithms.centerline.cycles.open_redundant_cycles.clearance": [
    "估算可用间隙",
    "Estimate clearance"
  ],
  "algorithms.centerline.cycles.open_redundant_cycles.canonical": [
    "统一环路的节点顺序",
    "Standardize cycle node order"
  ],
  "algorithms.centerline.cycles._polygon_area": [
    "计算环路多边形面积",
    "Calculate polygon area"
  ],
  "algorithms.centerline.cycles._split_polygon": [
    "拆分环路多边形",
    "Split a cycle polygon"
  ],
  "algorithms.centerline.cycles.fan_area": [
    "计算扇形三角片面积",
    "Calculate triangle fan area"
  ],
  "algorithms.centerline.cycles.resolve_loop_path_exclusions": [
    "确定哪些环路路径应排除",
    "Determine which loop paths to exclude"
  ],
  "algorithms.centerline.cycles._edge": [
    "规范化一条图边",
    "Canonicalize graph edges"
  ],
  "algorithms.centerline.cycles._cyclic_edges": [
    "识别属于环路的边",
    "Identify edges belonging to cycles"
  ],
  "algorithms.centerline.cycles.remove_lowest_flow_loop_paths": [
    "删除环路中流量最低的候选路径",
    "Remove eligible loop paths with the lowest flow"
  ],
  "algorithms.centerline.cycles.remove_lowest_flow_loop_paths.node_label": [
    "读取节点所属标签",
    "Read the label at a node"
  ],
  "algorithms.centerline.cycles.remove_lowest_flow_loop_paths.contact": [
    "检查标签间接触情况",
    "Check contact between labels"
  ],
  "algorithms.centerline.graph._sample_graph_labels": [
    "采样图节点处的分割标签",
    "Sample labels at graph nodes"
  ],
  "algorithms.centerline.graph._edge_is_in_label": [
    "判断整条边是否位于指定标签内",
    "Check whether an edge stays within a label"
  ],
  "algorithms.centerline.graph.build_graph_from_points": [
    "把相邻骨架点连接成血管图",
    "Connect adjacent skeleton points into a vessel graph",
    "用于已有骨架点和体素间距的情况。该步骤按邻域连边，完整工作流还会执行分叉简化、开环和末梢修剪。",
    "Use with skeleton points and voxel spacing. The full workflow also simplifies junctions, opens loops and prunes endpoints."
  ],
  "algorithms.centerline.graph.remove_triangle_cycles": [
    "消除局部三角环",
    "Remove local triangular cycles"
  ],
  "algorithms.centerline.graph.remove_terminal_rings": [
    "移除血管末梢的环路",
    "Remove terminal loops"
  ],
  "algorithms.centerline.graph.remove_short_terminal_branches": [
    "从血管图中修剪过短的末梢分支",
    "Prune short terminal branches from a vessel graph",
    "从端点沿节点度数为 2 的链向内追踪，反复删除边数低于阈值的末梢。阈值按边数计算，和毫米长度不同。",
    "Trace inward through degree-two nodes and repeatedly prune terminal chains below the threshold. The threshold counts edges.",
    "GraphData。若传入 records，函数会在原列表中追加被删分支。",
    "GraphData. An optional records list receives the removed branches."
  ],
  "algorithms.centerline.graph.graph_to_networkx": [
    "将血管图转换成 NetworkX 图",
    "Convert the vessel graph to a NetworkX graph"
  ],
  "algorithms.centerline.graph.graph_to_polydata": [
    "将血管图转成可渲染的线网格",
    "Create a line mesh from graph edges"
  ],
  "algorithms.centerline.graph._face_parameters": [
    "计算图边穿过体素面的参数",
    "Find edge intersections with voxel faces"
  ],
  "algorithms.centerline.graph._in_voxel_solid": [
    "判断点是否在掩膜体素内",
    "Test point inclusion in the voxel mask"
  ],
  "algorithms.centerline.graph._mask_runs": [
    "找出路径位于掩膜内的连续区段",
    "Find continuous path segments inside the mask"
  ],
  "algorithms.centerline.graph._outside_connectors": [
    "查找掩膜外的连接段",
    "Find connections outside the mask"
  ],
  "algorithms.centerline.graph.clip_graph_to_working_mask": [
    "将血管图裁剪到工作掩膜内",
    "Clip the vessel graph to the working mask"
  ],
  "algorithms.centerline.graph.clip_graph_to_masks": [
    "按多张掩膜裁剪血管图",
    "Clip graph edges to multiple masks"
  ],
  "algorithms.centerline.graph._samples": [
    "沿边生成采样点",
    "Sample points along an edge"
  ],
  "algorithms.centerline.graph._sample_labels": [
    "读取采样点的标签",
    "Read labels at sample points"
  ],
  "algorithms.centerline.graph.weighted_flow_direction": [
    "按加权流量判断血流方向",
    "Infer direction from weighted flow"
  ],
  "algorithms.centerline.junctions._rank": [
    "计算分叉子图的环路秩",
    "Compute junction cycle rank"
  ],
  "algorithms.centerline.junctions._components_preserved": [
    "检查连通分量是否保持",
    "Check whether connected components are preserved"
  ],
  "algorithms.centerline.junctions._route_label_interfaces": [
    "沿标签交界建立连接路径",
    "Route paths along label interfaces"
  ],
  "algorithms.centerline.junctions._route_label_interfaces.key": [
    "生成分叉排序键",
    "Create a junction sort key"
  ],
  "algorithms.centerline.junctions._route_label_interfaces.edge_key": [
    "统一图边的端点顺序",
    "Canonicalize edge endpoint order"
  ],
  "algorithms.centerline.junctions.simplify_junction_clusters": [
    "将相邻分叉点簇简化为分叉结构",
    "Simplify clusters of adjacent junctions"
  ],
  "algorithms.centerline.junctions.rank": [
    "计算候选分叉的秩",
    "Rank candidate junctions"
  ],
  "algorithms.centerline.junctions.simplify_remaining_junctions": [
    "简化剩余的复杂分叉",
    "Simplify the remaining junctions"
  ],
  "algorithms.centerline.junctions.simplify_remaining_junctions.metrics": [
    "计算分叉简化前后的指标",
    "Measure changes after simplification"
  ],
  "algorithms.centerline.junctions.simplify_remaining_junctions.weight": [
    "计算候选连接的权重",
    "Weight a candidate connection"
  ],
  "algorithms.centerline.junctions.simplify_remaining_junctions.validate": [
    "检查简化后的分叉是否有效",
    "Validate the simplified junction"
  ],
  "algorithms.centerline.preprocess._normalize_label_selection": [
    "统一所选血管标签的格式",
    "Normalize the vessel label selection"
  ],
  "algorithms.centerline.preprocess.filter_segmask_labels": [
    "只保留指定的分割标签",
    "Keep only selected labels"
  ],
  "algorithms.centerline.preprocess.binarize_segmask": [
    "将分割标签变成二值掩膜",
    "Convert labels to a binary mask"
  ],
  "algorithms.centerline.preprocess.sparse_temporal_foreground": [
    "提取各时相稀疏前景",
    "Extract sparse foreground across phases"
  ],
  "algorithms.centerline.preprocess.temporal_group_region": [
    "确定血管组在时间维上的区域",
    "Locate the vessel group over time"
  ],
  "algorithms.centerline.preprocess.merge_segmask_to_3d": [
    "把多时相掩膜合并为三维掩膜",
    "Merge time-resolved masks into a 3D mask"
  ],
  "algorithms.centerline.preprocess.majority_vote_labels_3d": [
    "通过多数投票生成三维标签",
    "Combine phase labels by majority vote"
  ],
  "algorithms.centerline.preprocess._majority_vote_labels_cpu": [
    "在 CPU 上合并各时相的标签",
    "Combine labels on the CPU"
  ],
  "algorithms.centerline.preprocess._label_components": [
    "给连通区域编号",
    "Label connected components"
  ],
  "algorithms.centerline.preprocess._component_counts": [
    "统计各连通区域的体素数",
    "Count voxels per component"
  ],
  "algorithms.centerline.preprocess.component_volume_threshold_mm3": [
    "计算连通域体积阈值",
    "Calculate the component volume threshold"
  ],
  "algorithms.centerline.preprocess._component_keep_mask": [
    "标出哪些连通域需要保留",
    "Identify components to retain"
  ],
  "algorithms.centerline.preprocess._filter_large_components_cuda": [
    "在 GPU 上筛选大型连通区域",
    "Filter large components on the GPU"
  ],
  "algorithms.centerline.preprocess.filter_connected_components": [
    "按设置筛除无效连通区域",
    "Filter connected components"
  ],
  "algorithms.centerline.preprocess.filter_temporal_group": [
    "按时相筛选血管组",
    "Filter a vessel group across phases"
  ],
  "algorithms.centerline.preprocess.filter_temporal_group.process": [
    "处理当前分量",
    "Process the current component"
  ],
  "algorithms.centerline.preprocess.remove_small_cc_from_binary_mask": [
    "从二值掩膜中移除小连通域",
    "Remove small components from a binary mask"
  ],
  "algorithms.centerline.preprocess.filter_labeled_components": [
    "按血管标签筛选连通域",
    "Filter components by vessel label"
  ],
  "algorithms.centerline.preprocess.filter_4d_labeled_components": [
    "按时相筛选多标签连通域",
    "Filter labeled components in each phase"
  ],
  "algorithms.centerline.preprocess._component_bbox": [
    "计算连通域的包围盒",
    "Find a component bounding box"
  ],
  "algorithms.centerline.preprocess._preprocess_single_component": [
    "预处理单个连通域",
    "Preprocess an individual component"
  ],
  "algorithms.centerline.preprocess.skeleton_morphology_enabled": [
    "检查是否需要形态学预处理",
    "Check whether morphology is enabled"
  ],
  "algorithms.centerline.preprocess.preprocess_mask_for_skeleton": [
    "在提取骨架前清理分割掩膜",
    "Clean the mask for skeleton extraction"
  ],
  "algorithms.centerline.preprocess.largest_connected_component": [
    "提取最大的连通区域",
    "Keep the largest connected component"
  ],
  "algorithms.centerline.preprocess._contact_samples": [
    "采样标签交界处的接触点",
    "Sample adjacent labels at interfaces"
  ],
  "algorithms.centerline.preprocess.label_contact_counts": [
    "统计不同标签之间的接触量",
    "Count contacts between label pairs"
  ],
  "algorithms.centerline.preprocess.cut_label_pair_contacts": [
    "切断指定标签对的接触区域",
    "Separate a specified pair of touching labels"
  ],
  "algorithms.centerline.preprocess.merge_groups_on_contacts": [
    "根据接触关系合并血管组",
    "Merge vessel groups based on contact"
  ],
  "algorithms.centerline.preprocess.merge_groups_on_contacts.root": [
    "查找合并分组的根节点",
    "Find the root of a merged group"
  ],
  "algorithms.centerline.preprocess.vote_labels_histogram_cpu": [
    "在 CPU 上统计标签投票直方图",
    "Count label votes on the CPU"
  ],
  "algorithms.centerline.preprocess._kernel": [
    "执行标签投票内核",
    "Run the label voting kernel"
  ],
  "algorithms.centerline.preprocess.vote_labels_cuda": [
    "在 GPU 上对标签投票",
    "Combine label votes on the GPU"
  ],
  "algorithms.centerline.preprocess._fraction": [
    "计算分割预处理所需的比例",
    "Calculate the preprocessing fraction"
  ],
  "algorithms.centerline.preprocess.build_segmentation_preprocess_qc": [
    "汇总分割预处理质控指标",
    "Summarize segmentation preprocessing checks"
  ],
  "algorithms.centerline.preprocess.build_segmentation_preprocess_qc.destinations": [
    "确定标签的目标分组",
    "Identify destination groups for labels"
  ],
  "algorithms.centerline.preprocess._label_support_boxes": [
    "计算每个标签覆盖的空间范围",
    "Bound the region occupied by each label"
  ],
  "algorithms.centerline.skeleton.generate_skeleton_from_mask3d": [
    "从三维掩膜中提取中心线骨架",
    "Extract a skeleton from a 3D segmentation mask"
  ],
  "algorithms.centerline.skeleton._skeletonize_mask": [
    "把二值掩膜细化为骨架",
    "Thin a mask to its skeleton"
  ],
  "algorithms.centerline.skeleton._skeleton_from_components": [
    "分别提取各连通域的骨架",
    "Skeletonize connected components separately"
  ],
  "algorithms.centerline.skeleton._merge_nearby_skeleton_points": [
    "合并距离过近的骨架点",
    "Merge nearby skeleton points"
  ],
  "algorithms.centerline.skeleton._merge_nearby_skeleton_points.find": [
    "查找待合并点的根节点",
    "Find the representative of a merged point"
  ],
  "algorithms.centerline.skeleton.generate_three_pass_special_skeleton": [
    "分三轮提取并合并特殊血管组骨架",
    "Combine three skeletonization passes for special vessel groups"
  ],
  "algorithms.centerline.skeleton.generate_three_pass_special_skeleton.thin_pass": [
    "执行一轮骨架细化",
    "Perform one thinning pass"
  ],
  "algorithms.centerline.skeleton.generate_three_pass_special_skeleton.merge": [
    "合并各轮得到的骨架",
    "Merge the skeletons from successive passes"
  ],
  "algorithms.centerline.skeleton.generate_three_pass_special_skeleton.worker": [
    "处理当前骨架任务",
    "Process a skeletonization task"
  ],
  "algorithms.centerline.skeleton.medial_coordinate": [
    "定位掩膜中部坐标",
    "Locate a medial coordinate"
  ],
  "algorithms.centerline.skeleton._mask_route": [
    "在掩膜内查找连接路径",
    "Find a route within the mask"
  ],
  "algorithms.centerline.skeleton._ba_distances": [
    "计算与基底动脉相关的距离",
    "Calculate distances from the basilar artery"
  ],
  "algorithms.centerline.skeleton._stitch_separate_pca": [
    "连接分离的大脑后动脉骨架",
    "Join separate posterior cerebral artery skeletons"
  ],
  "algorithms.centerline.skeleton.split_posterior_skeleton": [
    "拆分后循环血管骨架",
    "Separate posterior circulation branches"
  ],
  "algorithms.geometry.prepare_skeleton_geometry": [
    "准备提取骨架的网格、标签和间距",
    "Prepare the grid and labels for skeletonization"
  ],
  "algorithms.geometry.labels_on_flow_grid": [
    "将标签映射到速度场网格",
    "Map labels onto the velocity grid"
  ],
  "core.geometry_edit._array_memo": [
    "复用快照中的数组",
    "Reuse arrays in snapshots"
  ],
  "core.geometry_edit.geometry_snapshot": [
    "保存几何编辑前的状态",
    "Capture geometry before editing"
  ],
  "core.geometry_edit.restore_geometry_snapshot": [
    "从快照还原几何状态",
    "Restore a geometry snapshot"
  ],
  "core.geometry_edit._manual": [
    "检查手工切面",
    "Identify manual planes"
  ],
  "core.geometry_edit._slot": [
    "查找对应的几何位置",
    "Locate a geometry slot"
  ],
  "core.geometry_edit._geometry_key": [
    "生成几何对象的查找键",
    "Identify a geometry object"
  ],
  "core.geometry_edit._associate_manual_plane": [
    "将手工切面关联到目标路径",
    "Associate a manual plane with a path"
  ],
  "core.geometry_edit.prepare_geometry_edit": [
    "准备几何编辑所需的数据",
    "Prepare geometry for editing"
  ],
  "core.geometry_edit.publish_geometry_edit": [
    "更新工作区的几何编辑结果",
    "Update workspace geometry"
  ],
  "core.geometry_edit.persist_geometry_edit": [
    "保存几何编辑结果",
    "Save geometry changes"
  ],
  "core.models.validate_graph_connectivity": [
    "校验骨架点的连通邻域",
    "Validate skeleton connectivity"
  ],
  "core.models.validate_cycle_cleanup_parameters": [
    "校验环路清理参数",
    "Check cycle removal settings"
  ],
  "core.models.validate_junction_cluster_parameters": [
    "校验分叉点簇简化参数",
    "Validate junction simplification settings"
  ],
  "core.models.validate_loop_path_cleanup": [
    "校验环路路径筛选配置",
    "Check loop path removal settings"
  ],
  "core.models.SkeletonParams.to_dict": [
    "将骨架与分组设置整理为字典",
    "Export skeleton settings"
  ],
  "core.models.SkeletonParams.from_dict": [
    "从字典恢复骨架与分组设置",
    "Restore skeleton settings"
  ],
  "core.models.SkeletonParams.params_for_group": [
    "取得指定血管组使用的参数",
    "Read vessel-specific parameters"
  ],
  "core.pipeline.PipelineEngine._clear_graph_state": [
    "清除血管图和关联结果",
    "Clear vessel graph results"
  ],
  "core.pipeline.PipelineEngine._independent_topology_labels": [
    "找出需单独处理拓扑的标签",
    "Identify independent topology labels"
  ],
  "core.pipeline.PipelineEngine._whole_group_topology_labels": [
    "找出按整组处理拓扑的标签",
    "Identify whole-group topology labels"
  ],
  "core.pipeline.PipelineEngine._plane_topology_changed": [
    "检测切面所依赖的血管拓扑变化",
    "Detect changes to plane topology"
  ],
  "core.pipeline.PipelineEngine._step_generate_skeleton": [
    "从当前分割提取各血管组的中心线骨架",
    "Extract skeletons by vessel group"
  ],
  "core.pipeline.PipelineEngine._step_edit_skeleton": [
    "应用骨架编辑结果",
    "Apply skeleton edits"
  ],
  "core.pipeline.PipelineEngine._step_generate_graph": [
    "把骨架连接成血管图，并按分组设置清理分叉和环路",
    "Connect skeleton points and clean the vessel graph by group",
    "已有分割和骨架时，建议通过 `run_step(ws, StepId.GENERATE_GRAPH, log=print)` 运行。重建前请先保存需要保留的切面与测量。",
    "With segmentation and skeleton available, call `run_step(ws, StepId.GENERATE_GRAPH, log=print)`. Save planes and measurements you need before rebuilding."
  ],
  "core.pipeline.PipelineEngine._step_edit_graph": [
    "应用血管图编辑结果",
    "Apply graph edits"
  ],
  "ui.app.MainWindow._start_skeleton_interactive_edit": [
    "进入骨架交互编辑",
    "Start interactive skeleton editing"
  ],
  "ui.app.MainWindow._start_graph_interactive_edit": [
    "进入血管图交互编辑",
    "Start interactive graph editing"
  ],
  "ui.editing.editors.SkeletonEditor.__init__": [
    "初始化骨架编辑器",
    "Initialize skeleton editing"
  ],
  "ui.editing.editors.SkeletonEditor.remove_points_by_index": [
    "删除指定编号的骨架点",
    "Remove points by index"
  ],
  "ui.editing.editors.SkeletonEditor.append_points": [
    "加入新的骨架点",
    "Append skeleton points"
  ],
  "ui.editing.editors.SkeletonEditor.replace_points": [
    "更新骨架点集合",
    "Replace skeleton points"
  ],
  "ui.editing.editors.GraphEditor.__init__": [
    "初始化血管图编辑器",
    "Initialize graph editing"
  ],
  "ui.editing.editors.GraphEditor.remove_edges_by_index": [
    "按编号删除图边",
    "Remove edges by index"
  ],
  "ui.editing.editors.GraphEditor.append_edges": [
    "加入新的连接边",
    "Append edges"
  ],
  "ui.editing.editors.GraphEditor.remove_nodes_by_index": [
    "删除指定节点",
    "Remove selected nodes"
  ],
  "ui.editing.editors.PlaneEditor.__init__": [
    "初始化切面编辑器",
    "Initialize plane editing"
  ],
  "ui.editing.editors.PlaneEditor.add_plane": [
    "添加测量切面",
    "Add a plane"
  ],
  "ui.editing.editors.PlaneEditor.remove_planes_by_index": [
    "删除指定切面",
    "Remove planes by index"
  ],
  "ui.editing.editors.PlaneEditor.update_plane": [
    "修改现有切面",
    "Update a plane"
  ],
  "ui.editing.editors.PlaneEditor.replace_planes": [
    "替换切面集合",
    "Replace the plane collection"
  ],
  "ui.editing.geometry_editing.GeometryDraft.__init__": [
    "初始化几何编辑状态",
    "Initialize a geometry draft"
  ],
  "ui.editing.geometry_editing.GeometryDraft.changed": [
    "检查几何是否变化",
    "Detect geometry changes"
  ],
  "ui.editing.geometry_editing.GeometryDraft.state": [
    "取得当前编辑状态",
    "Read draft state"
  ],
  "ui.editing.geometry_editing.GeometryDraft.restore": [
    "恢复几何状态",
    "Restore geometry"
  ],
  "ui.editing.geometry_editing.GeometryDraft.record": [
    "记录一次编辑",
    "Record an edit"
  ],
  "ui.editing.geometry_editing.GeometryDraft.undo": [
    "撤销几何修改",
    "Undo a geometry edit"
  ],
  "ui.editing.geometry_editing.GeometryDraft.redo": [
    "重做几何修改",
    "Redo a geometry edit"
  ],
  "ui.editing.geometry_editing.GeometryDraft.clear_selection": [
    "取消当前选择",
    "Clear the selection"
  ],
  "ui.editing.geometry_editing.GeometryDraft.select": [
    "选中点或边",
    "Select points or edges"
  ],
  "ui.editing.geometry_editing.GeometryDraft.select_branch": [
    "选中整条分支",
    "Select a branch"
  ],
  "ui.editing.geometry_editing.GeometryDraft.connect": [
    "连接选中节点",
    "Connect selected nodes"
  ],
  "ui.editing.geometry_editing.GeometryDraft.delete_selection": [
    "删除选中几何",
    "Delete the selection"
  ],
  "ui.editing.geometry_editing.GeometryDraft.begin_gesture": [
    "开始拖动",
    "Start dragging"
  ],
  "ui.editing.geometry_editing.GeometryDraft.move_selection": [
    "移动所选点",
    "Move the selection"
  ],
  "ui.editing.geometry_editing.GeometryDraft.finish_gesture": [
    "结束本次手势",
    "Finish the gesture"
  ],
  "ui.editing.geometry_editing.GeometryDraft.cancel_gesture": [
    "取消当前手势",
    "Cancel the gesture"
  ],
  "ui.editing.geometry_editing._GeometryCommand.__init__": [
    "初始化编辑历史",
    "Initialize a geometry command"
  ],
  "ui.editing.geometry_editing._GeometryCommand.undo": [
    "撤销上一步",
    "Undo the command"
  ],
  "ui.editing.geometry_editing._GeometryCommand.redo": [
    "重做上一步",
    "Redo the command"
  ],
  "ui.editing.geometry_editing._GeometryEvents.__init__": [
    "初始化几何交互处理器",
    "Initialize edit event handling"
  ],
  "ui.editing.geometry_editing._GeometryEvents.cancel": [
    "取消当前操作",
    "Cancel the operation"
  ],
  "ui.editing.geometry_editing._GeometryEvents.eventFilter": [
    "处理几何编辑事件",
    "Process editing events"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_bindings": [
    "读取编辑按键映射",
    "Read key bindings"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_modifier": [
    "解析编辑修饰键",
    "Resolve modifier keys"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._edit_geometry_shortcuts": [
    "修改几何编辑快捷键",
    "Edit keyboard shortcuts"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._edit_geometry_shortcuts.reset": [
    "恢复默认快捷键",
    "Reset shortcuts"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._edit_geometry_shortcuts.save": [
    "保存快捷键",
    "Save shortcuts"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._build_geometry_edit_menu": [
    "创建几何编辑菜单",
    "Build the geometry menu"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._edit_history_action": [
    "创建历史操作按钮",
    "Create a history action"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._update_geometry_edit_actions": [
    "更新编辑命令可用性",
    "Update editing controls"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._build_geometry_toolbar": [
    "创建编辑工具栏",
    "Build the toolbar"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_connect_toggled": [
    "切换节点连接模式",
    "Toggle connection mode"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_history": [
    "取得几何编辑历史",
    "Read edit history"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._cancel_geometry_action": [
    "取消进行中的编辑动作",
    "Cancel the current edit"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._remove_geometry_actor": [
    "移除几何显示对象",
    "Remove displayed geometry"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_mesh": [
    "建立编辑用网格",
    "Build an editing mesh"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._render_geometry_draft": [
    "显示几何草稿",
    "Render the draft"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._render_geometry_selection": [
    "突出显示选中几何",
    "Highlight the selection"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_screen_points": [
    "把几何点投影到屏幕",
    "Project points onto the screen"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_visible": [
    "检查几何是否可见",
    "Check visibility"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_hit": [
    "查找指针位置的几何对象",
    "Identify geometry under the pointer"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_unproject": [
    "把指针位置映射到三维空间",
    "Unproject a point into 3D"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_hover": [
    "处理几何悬停",
    "Highlight on hover"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_box_select": [
    "框选几何点",
    "Select points in a rectangle"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._connect_geometry_node": [
    "连接指定节点",
    "Connect graph nodes"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_connection_preview": [
    "预览节点间连线",
    "Preview the connection"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._delete_geometry_selection": [
    "删除当前选中的几何元素",
    "Delete selected geometry"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._geometry_context_menu": [
    "显示几何右键菜单",
    "Show the context menu"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._select_geometry_branch": [
    "选择整条血管分支",
    "Select a vessel branch"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._move_geometry_to_cursor": [
    "将选中几何移至光标位置",
    "Move geometry to the cursor"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._enter_interactive_edit": [
    "进入交互编辑",
    "Start interactive editing"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._close_geometry_edit": [
    "关闭几何编辑器",
    "Close the editor"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._exit_interactive_edit": [
    "退出交互编辑",
    "Exit interactive editing"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._persist_geometry_commit": [
    "保存已确认的几何修改",
    "Save committed geometry"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._restore_geometry_commit": [
    "还原已提交的几何状态",
    "Restore committed geometry"
  ],
  "ui.editing.geometry_editing.GeometryEditingMixin._force_exit_edit": [
    "强制退出几何编辑",
    "Force editing to end"
  ]
});
