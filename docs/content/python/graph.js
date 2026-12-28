data.pythonGuide = {
  "stages": [
    [
      "掩膜与骨架",
      "Masks and skeletons",
      [
        "algorithms.centerline.preprocess.majority_vote_labels_3d",
        "algorithms.geometry.prepare_skeleton_geometry",
        "algorithms.centerline.preprocess.filter_connected_components",
        "algorithms.centerline.preprocess.preprocess_mask_for_skeleton",
        "algorithms.centerline.preprocess.cut_label_pair_contacts",
        "algorithms.centerline.skeleton.generate_skeleton_from_mask3d",
        "algorithms.centerline.skeleton.generate_three_pass_special_skeleton",
        "algorithms.centerline.skeleton.split_posterior_skeleton"
      ]
    ],
    [
      "建图与分叉简化",
      "Graph and junctions",
      [
        "algorithms.centerline.graph.build_graph_from_points",
        "algorithms.centerline.graph.remove_triangle_cycles",
        "algorithms.centerline.junctions.simplify_junction_clusters",
        "algorithms.centerline.graph.clip_graph_to_working_mask"
      ]
    ],
    [
      "环路清理与末梢修剪",
      "Loop cleanup and terminal pruning",
      [
        "algorithms.centerline.graph.remove_terminal_rings",
        "algorithms.centerline.cycles.open_redundant_cycles",
        "algorithms.centerline.cycles.remove_intralabel_cycles",
        "algorithms.centerline.cycles.resolve_loop_path_exclusions",
        "algorithms.centerline.cycles.remove_lowest_flow_loop_paths",
        "algorithms.centerline.graph.remove_short_terminal_branches"
      ]
    ],
    [
      "分支、方向与层级",
      "Branches and hierarchy",
      [
        "algorithms.centerline.branches.graph_edge_chains",
        "algorithms.centerline.graph.weighted_flow_direction",
        "algorithms.centerline.branches.segment_vessels_from_graph_and_mask",
        "algorithms.centerline.branches.find_path_forks",
        "algorithms.centerline.branches.build_path_info",
        "algorithms.centerline.branches.analyze_group_graph",
        "algorithms.centerline.branches.build_workspace_hierarchy",
        "algorithms.centerline.branches.hierarchy_path_order"
      ]
    ]
  ],
  "notes": {
    "algorithms.geometry.prepare_skeleton_geometry": [
      "将当前分割准备到骨架分析网格。",
      "Prepare the segmentation on the skeleton analysis grid.",
      "标签、间距和几何信息",
      "Labels, spacing and geometry metadata"
    ],
    "algorithms.centerline.preprocess.majority_vote_labels_3d": [
      "将多期血管标签归并到三维网格，供后续骨架和标签查询使用。",
      "Combine labels across phases on a 3D grid for skeleton extraction and label lookup.",
      "三维标签图",
      "3D label map"
    ],
    "algorithms.centerline.preprocess.preprocess_mask_for_skeleton": [
      "按当前分组参数过滤连通分量，再执行开启的形态学操作。",
      "Filter components using group settings and apply the enabled morphology steps.",
      "处理后的掩膜，return_details=True 时另附中间结果",
      "Processed mask, plus intermediate results when return_details=True"
    ],
    "algorithms.centerline.preprocess.filter_connected_components": [
      "用绝对体积、相对体积、混合规则或最大连通分量筛选掩膜。",
      "Filter a mask by absolute or relative volume, both cutoffs or the largest component.",
      "二值掩膜",
      "Binary mask"
    ],
    "algorithms.centerline.preprocess.filter_labeled_components": [
      "分别清理各标签的三维连通分量。",
      "Filter 3D connected components separately for each label.",
      "保留原编号的三维标签图",
      "3D labels with original IDs"
    ],
    "algorithms.centerline.preprocess.filter_4d_labeled_components": [
      "按标签清理跨时相的连通分量。",
      "Filter time-resolved components independently per label.",
      "清理后的四维标签图",
      "Filtered 4D labels"
    ],
    "algorithms.centerline.preprocess.cut_label_pair_contacts": [
      "切断指定标签对之间的接触，避免骨架跨越不需要的连接。",
      "Break contacts for the specified label pairs before skeletonization.",
      "更新后的掩膜",
      "Updated mask"
    ],
    "algorithms.centerline.skeleton.generate_three_pass_special_skeleton": [
      "分次处理特殊血管和其余血管，再合并相近的骨架点。",
      "Skeletonize special labels in separate passes and merge nearby points.",
      "点坐标和骨架掩膜",
      "Coordinates and skeleton mask"
    ],
    "algorithms.centerline.skeleton.split_posterior_skeleton": [
      "按后循环标签和血管组条件处理基底动脉与大脑后动脉连接。",
      "Handle basilar and posterior cerebral artery connections when the group and label conditions match.",
      "分离后的骨架与记录，条件不满足时可返回 None",
      "Split skeleton and records, or None when inapplicable"
    ],
    "algorithms.centerline.graph.remove_triangle_cycles": [
      "收缩三角环。build_graph_from_points 内已经调用此函数。",
      "Contract triangular cycles. The build_graph_from_points function already performs this step.",
      "GraphData，可选 records 接收处理记录",
      "GraphData and optional in-place records"
    ],
    "algorithms.centerline.junctions.simplify_junction_clusters": [
      "整理紧凑分叉处的标签接口，再按局部连接和流向信息简化剩余分叉。",
      "Route label interfaces and simplify remaining junctions using local connectivity and flow information.",
      "图和分叉清理报告",
      "Graph and junction report"
    ],
    "algorithms.centerline.graph.clip_graph_to_working_mask": [
      "沿工作掩膜边界裁剪图边，记录边界节点供后续清理使用。",
      "Clip edges against the working mask and record boundary nodes for later filtering.",
      "裁剪后的图和报告",
      "Clipped graph and report"
    ],
    "algorithms.centerline.graph.remove_terminal_rings": [
      "删除只通过一个节点附着在主图上的末梢环。流程在末梢修剪前后各调用一次。",
      "Remove rings with a single attachment to the remaining graph. The pipeline runs this before and after pruning.",
      "更新后的图和逐环记录",
      "Updated graph and ring records"
    ],
    "algorithms.centerline.cycles.open_redundant_cycles": [
      "根据管腔支持区域判断是否打开冗余环路。",
      "Use the lumen support mask to identify redundant cycles to open.",
      "更新后的图和开环报告",
      "Updated graph and cycle-opening report"
    ],
    "algorithms.centerline.cycles.remove_intralabel_cycles": [
      "根据 Flow C 阈值筛选环路候选路径，并按设置检查连通性和标签覆盖。需要对应网格上的速度和标签。",
      "Screen candidate paths by Flow C and apply connectivity and label coverage checks. Supply matching velocity and labels.",
      "清理后的图和逐路径筛选报告",
      "Filtered graph and path decisions"
    ],
    "algorithms.centerline.cycles.resolve_loop_path_exclusions": [
      "将配置中排除的血管名称转换成正整数标签。",
      "Translate excluded vessel names to positive label IDs.",
      "标签编号集合",
      "Set of label IDs"
    ],
    "algorithms.centerline.cycles.remove_lowest_flow_loop_paths": [
      "在 Flow C 筛选后检查剩余环路。仅在 loop_path_cleanup_enabled 开启时执行，按组应用排除标签和保护选项。",
      "Check remaining loops after Flow C when loop_path_cleanup_enabled is set. Group-specific exclusions and contact controls apply.",
      "图和环路保留或删除记录",
      "Graph and loop-path report"
    ],
    "algorithms.centerline.graph.remove_short_terminal_branches": [
      "从端点沿度为 2 的节点向内遍历，反复删除边数低于阈值的末梢。阈值单位为边数。",
      "Walk from each endpoint through degree-two nodes and repeat pruning until no terminal chain falls below the edge-count threshold.",
      "GraphData。若传入 records，函数会在原列表中追加被删分支。",
      "GraphData. An optional records list receives the removed branches."
    ],
    "algorithms.centerline.branches.graph_edge_chains": [
      "将血管图拆成节点链，供分支和末梢环识别使用。",
      "Split the graph into node chains for branch and terminal ring analysis.",
      "节点编号链列表",
      "List of node-index chains"
    ],
    "algorithms.centerline.branches.segment_vessels_from_graph_and_mask": [
      "把图路径映射回管腔掩膜，生成分支标签和中心线路径。",
      "Map graph paths to the lumen mask to recover branch labels and centerlines.",
      "分支标签、点路径、节点路径、路径信息、分叉记录",
      "Branch labels, point paths, node paths, path metadata and forks"
    ],
    "algorithms.centerline.branches.analyze_group_graph": [
      "逐连通子图分析流向、入口和分支层级。",
      "Analyze flow direction, inlets and branch order by connected subgroup.",
      "组级层次报告",
      "Group hierarchy report"
    ],
    "algorithms.centerline.branches.build_workspace_hierarchy": [
      "汇总当前工作区各血管组的路径和分叉层级。",
      "Collect path and junction hierarchy across vessel groups in the workspace.",
      "graph_hierarchy 字典",
      "Graph hierarchy dictionary"
    ],
    "algorithms.centerline.branches.hierarchy_path_order": [
      "把层级报告转换为路径的显示顺序。",
      "Order path indices from the hierarchy report.",
      "路径索引列表",
      "Ordered path indices"
    ],
    "algorithms.centerline.graph.weighted_flow_direction": [
      "沿路径采样时序速度场，估计流向及其一致性。",
      "Sample the time-resolved velocity field along a path to estimate flow direction and consistency.",
      "流向判定记录",
      "Flow direction record"
    ],
    "algorithms.centerline.graph.graph_to_polydata": [
      "将点坐标和边索引转换为可视化线网格。",
      "Build a line mesh from coordinates and edge indices.",
      "PolyData",
      "PolyData"
    ],
    "core.plane_rules.normalize_label_plane_rules": [
      "校验并规范化逐标签布面规则。",
      "Validate and normalize the plane plan for each label.",
      "规范化规则字典",
      "Normalized rules by label"
    ],
    "core.plane_rules.save_plane_rules_file": [
      "将逐血管布面规则写入配置文件。",
      "Write the vessel-specific plane plan to a configuration file.",
      "写入的规则文件路径",
      "Saved rule file path"
    ],
    "core.plane_rules.independent_topology_labels": [
      "从布面规则中取得需要独立拓扑处理的标签。",
      "Identify labels that require independent topology processing.",
      "标签编号集合",
      "Set of label IDs"
    ],
    "algorithms.planes.landmarks.generate_landmark_label_planes": [
      "根据解剖连接、锚点和位置规则生成切面。",
      "Generate planes using anatomical connections, anchors and placement rules.",
      "",
      ""
    ],
    "algorithms.planes.filter_paths_by_segmentation": [
      "沿中心线检查标签支持，按分割限制路径。",
      "Inspect label support along each centerline and constrain the path to the segmentation.",
      "过滤后的路径和逐路径记录",
      "Filtered paths and per-path records"
    ],
    "algorithms.planes.plane_centerline_distance": [
      "估计两个切面之间沿局部管腔骨架的距离。",
      "Estimate the distance between two planes along the local lumen skeleton.",
      "距离、时相和测量状态字典",
      "Distance, phase and status dictionary"
    ],
    "algorithms.planes.branches.LabelBranches.resolve": [
      "在当前标签的候选分支中按规则解析目标路径。",
      "Resolve the target branch from the label-specific candidate paths.",
      "",
      ""
    ],
    "algorithms.planes.landmarks.ConnectionGraph.resolve": [
      "根据连接图和规则解析目标血管的布面位置。",
      "Resolve placement targets from vessel connections and rules.",
      "",
      ""
    ],
    "algorithms.planes.anatomy.build_observed_connections": [
      "根据路径端点及候选区间建立实际观察到的血管连接。",
      "Build observed vessel connections from path endpoints and candidate intervals.",
      "",
      ""
    ],
    "algorithms.planes.landmarks.placement_warning_codes": [
      "提取当前切面位置记录的警告代码。",
      "Extract warning codes from a placement record.",
      "",
      ""
    ]
  },
  "terms": {
    "graph": [
      "血管图，包含 points 和 edges",
      "Vessel graph containing points and edges"
    ],
    "points": [
      "三维点坐标",
      "3D point coordinates"
    ],
    "mask_3d": [
      "与骨架分析网格对应的三维掩膜",
      "3D mask on the skeleton analysis grid"
    ],
    "mask3d": [
      "与骨架分析网格对应的三维掩膜",
      "3D mask on the skeleton analysis grid"
    ],
    "working": [
      "与骨架分析网格对应的三维掩膜",
      "3D mask on the skeleton analysis grid"
    ],
    "support_mask": [
      "与骨架分析网格对应的三维掩膜",
      "3D mask on the skeleton analysis grid"
    ],
    "spacing": [
      "对应网格的三轴间距（mm）",
      "Spacing of the corresponding grid in mm"
    ],
    "working_spacing": [
      "对应网格的三轴间距（mm）",
      "Spacing of the corresponding grid in mm"
    ],
    "resolution": [
      "对应网格的三轴间距（mm）",
      "Spacing of the corresponding grid in mm"
    ],
    "origin": [
      "对应网格的三维原点（mm）",
      "Grid origin in mm"
    ],
    "segmentation_labels": [
      "与图坐标对应的三维整型标签",
      "3D integer labels aligned with the graph"
    ],
    "label_mask_3d": [
      "与图坐标对应的三维整型标签",
      "3D integer labels aligned with the graph"
    ],
    "flow": [
      "速度场 (X,Y,Z,T,3)，单位 cm/s",
      "Velocity field (X,Y,Z,T,3) in cm/s"
    ],
    "flow_xyzt3": [
      "速度场 (X,Y,Z,T,3)，单位 cm/s",
      "Velocity field (X,Y,Z,T,3) in cm/s"
    ],
    "flow_spacing": [
      "速度数据的原始网格间距（mm）",
      "Native velocity grid spacing in mm"
    ],
    "flow_origin": [
      "速度数据网格的原点（mm）",
      "Velocity grid origin in mm"
    ],
    "temporal_mask": [
      "对应速度场的逐时相掩膜",
      "Phase-resolved mask on the velocity grid"
    ],
    "native_labels": [
      "原始图像网格上的分割标签",
      "Labels on the original grid"
    ],
    "records": [
      "可传入空列表接收删除记录",
      "Optional list populated with removal records"
    ],
    "min_edge_points": [
      "保留末梢路径所需的最少边数",
      "Minimum edge count to keep a terminal branch"
    ],
    "min_edge_count": [
      "显式给定时覆盖 min_edge_points",
      "Overrides min_edge_points when supplied"
    ],
    "flow_threshold": [
      "候选路径筛选阈值，使用所在步骤的评分定义",
      "Threshold for the current path scoring rule"
    ],
    "boundary_nodes": [
      "裁剪阶段产生的边界节点索引",
      "Indices of nodes created by clipping"
    ],
    "preserve_connectivity": [
      "保护原连通性和标签覆盖",
      "Protect connectivity and label coverage"
    ],
    "excluded_labels": [
      "排除的血管标签编号",
      "Excluded label IDs"
    ],
    "preserve_label_contacts": [
      "保护标签之间的接触",
      "Preserve inter-label contacts"
    ],
    "max_extent_voxels": [
      "各轴允许的最大体素跨度，0 表示不限",
      "Maximum axis extent in voxels, 0 disables the limit"
    ],
    "min_cycle_rank": [
      "候选簇最小环路秩",
      "Minimum cycle rank for a candidate cluster"
    ],
    "enabled": [
      "是否执行本步骤",
      "Enable this step"
    ],
    "ws": [
      "当前工作区",
      "Current workspace"
    ],
    "workspace": [
      "当前工作区",
      "Current workspace"
    ],
    "return_details": [
      "附带返回处理细节",
      "Include processing details"
    ],
    "post_morphology": [
      "形态学操作完成后的回调",
      "Callback after morphology"
    ],
    "min_volume_mm3": [
      "保留分量的最小体积（mm³）",
      "Component cutoff in mm³"
    ],
    "rel_min_ratio": [
      "相对于最大分量的体积比例",
      "Volume ratio relative to the largest component"
    ],
    "label_map": [
      "血管名称与整数标签的映射",
      "Vessel names mapped to integer labels"
    ],
    "node_paths": [
      "由节点索引组成的路径或链",
      "Chains of node indices"
    ],
    "node_chains": [
      "由节点索引组成的路径或链",
      "Chains of node indices"
    ],
    "edges": [
      "图的边索引对",
      "Graph edge index pairs"
    ]
  },
  "scripts": {
    "remove_short_terminal_branches": "records = []\npruned = remove_short_terminal_branches(graph, min_edge_points=10, records=records)\nprint(len(pruned.edges), len(records))",
    "remove_terminal_rings": "cleaned, removed = remove_terminal_rings(graph)\nprint(len(removed))",
    "simplify_junction_clusters": "cleaned, report = simplify_junction_clusters(\n    graph, segmentation_labels, spacing, min_cycle_rank=2,\n    flow=flow, flow_spacing=flow_spacing,\n)",
    "clip_graph_to_working_mask": "clipped, report = clip_graph_to_working_mask(graph, working, working_spacing)\nboundary_nodes = report.get(\"boundary_nodes\", [])",
    "open_redundant_cycles": "opened, report = open_redundant_cycles(graph, support_mask, spacing)",
    "remove_intralabel_cycles": "cleaned, report = remove_intralabel_cycles(\n    graph, segmentation_labels, spacing, flow=flow,\n    temporal_mask=temporal_mask, flow_spacing=flow_spacing,\n    flow_threshold=0.25, preserve_connectivity=True,\n)",
    "remove_lowest_flow_loop_paths": "cleaned, report = remove_lowest_flow_loop_paths(\n    graph, segmentation_labels, spacing, flow=flow,\n    native_labels=native_labels, temporal_mask=temporal_mask,\n    flow_spacing=flow_spacing, excluded_labels=excluded_labels,\n)",
    "preprocess_mask_for_skeleton": "processed, details = preprocess_mask_for_skeleton(\n    mask_3d, resolution=resolution, return_details=True,\n)"
  }
};
