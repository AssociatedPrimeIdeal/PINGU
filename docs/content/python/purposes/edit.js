Object.assign(data.purposes,{
  "algorithms.geometry._build_branch_grid": [
    "生成单个血管分支的网格",
    "Build a grid for one vessel branch"
  ],
  "algorithms.geometry._slice_branch_region": [
    "提取分支在切面上的区域",
    "Intersect a branch with the plane"
  ],
  "algorithms.geometry.extract_plane_cross_section": [
    "按切面位置与法向提取血管横截面",
    "Extract the vessel region intersected by a measurement plane"
  ],
  "algorithms.planes.contour.automatic_lumen_contours": [
    "自动提取管腔截面轮廓",
    "Extract lumen contours automatically"
  ],
  "algorithms.planes.contour.automatic_lumen_contours.sample": [
    "在轮廓附近采样",
    "Sample around the contour"
  ],
  "algorithms.planes.contour._frame_count": [
    "取得可用的时相数",
    "Count available phases"
  ],
  "algorithms.planes.contour._frame_at": [
    "提取指定时相的轮廓",
    "Read one phase of a contour"
  ],
  "algorithms.planes.contour._contour_polygon": [
    "将轮廓转换为多边形",
    "Convert a contour into a polygon"
  ],
  "algorithms.planes.contour._refine_lumen_image": [
    "细化管腔截面图像",
    "Refine the lumen image"
  ],
  "algorithms.planes.contour.roi_pixel_metadata": [
    "整理 ROI 像素与空间坐标信息",
    "Describe ROI pixels and spatial coordinates"
  ],
  "algorithms.planes.contour.resolve_roi_frame": [
    "取得目标时相的 ROI 轮廓",
    "Retrieve the ROI contour for a requested phase"
  ],
  "algorithms.planes.contour.resolve_roi_frame.observed": [
    "读取已有轮廓",
    "Read an existing contour"
  ],
  "algorithms.planes.contour.resolve_roi_frame.save": [
    "保存解析后的轮廓",
    "Save the resolved contour"
  ],
  "algorithms.planes.contour.resolve_roi_frame.neighbor": [
    "查找邻近时相的轮廓",
    "Locate a neighboring contour"
  ],
  "algorithms.planes.contour.interpolate_plane_regions": [
    "在已知切面区域间插值",
    "Interpolate between known plane regions"
  ],
  "core.plane_state.unit_plane_direction": [
    "把切面方向归一化为单位向量",
    "Normalize plane orientation"
  ],
  "core.plane_state.ensure_plane_identity": [
    "为切面补齐唯一标识",
    "Assign a unique plane identifier"
  ],
  "core.plane_state.requires_manual_contour": [
    "判断是否需要手工轮廓",
    "Check whether a manual contour is needed"
  ],
  "core.plane_state.has_manual_contour": [
    "检查切面是否已有手工轮廓",
    "Check for a manual contour"
  ],
  "core.plane_state.plane_signature": [
    "记录用于识别切面变化的几何参数",
    "Identify changes to plane geometry"
  ],
  "core.plane_state.workspace_signature": [
    "记录影响测量的工作区参数",
    "Identify measurement-related workspace changes"
  ],
  "core.plane_state.workspace_signature.token": [
    "生成测量状态标识",
    "Generate a measurement token"
  ],
  "core.plane_state.stamp_metric": [
    "标记测量对应的切面版本",
    "Record the plane version measured"
  ],
  "core.plane_state.metric_validity": [
    "判断已有测量是否仍然有效",
    "Validate existing measurements"
  ],
  "core.plane_state.selected_metric": [
    "取得当前选定的指标",
    "Retrieve the selected metric"
  ],
  "core.plane_state.metric_family": [
    "查找指标所属类别",
    "Identify the metric family"
  ],
  "core.plane_state.invalidate_metric_families": [
    "使受影响的指标类别失效",
    "Invalidate affected metric families"
  ],
  "core.plane_state.stale_metric_families": [
    "列出需要重算的指标类别",
    "List stale metric families"
  ],
  "core.plane_state.current_plane_metrics": [
    "取得当前仍然有效的切面测量",
    "Retrieve valid plane measurements"
  ],
  "core.plane_state.retained_plane_layout": [
    "保留现有切面布局",
    "Retain the plane layout"
  ],
  "core.plane_state.refresh_plane_consistency": [
    "更新切面间的流量一致性",
    "Update interplane flow consistency"
  ],
  "core.plane_state.invalidate_planes": [
    "标记指定切面的结果需要重算",
    "Invalidate affected planes"
  ],
  "core.plane_state.remove_planes": [
    "从工作区移除指定切面",
    "Remove selected planes"
  ],
  "core.plane_state.mutation_snapshot": [
    "记录编辑前的切面状态",
    "Capture plane state before editing"
  ],
  "ui.editing.contours.track_roi_operations": [
    "按时相传播 ROI 操作",
    "Propagate ROI edits across phases"
  ],
  "ui.editing.contours.track_phase_contours": [
    "沿时间跟踪切面轮廓",
    "Track contours over time"
  ],
  "ui.editing.contours.track_phase_contours.image": [
    "取得用于追踪的图像",
    "Retrieve the tracking image"
  ],
  "ui.editing.contours._match_displacement": [
    "通过图像匹配估算位移",
    "Estimate displacement by image matching"
  ],
  "ui.editing.contours._masked_match_template": [
    "在掩膜内匹配图像模板",
    "Match a template inside a mask"
  ],
  "ui.editing.contours._trace_near_prediction": [
    "在预测位置附近追踪边界",
    "Trace near the prediction"
  ],
  "ui.editing.contours._clean_points": [
    "清理轮廓点",
    "Clean contour points"
  ],
  "ui.editing.contours._resample": [
    "重新采样轮廓",
    "Resample the contour"
  ],
  "ui.editing.contours.rounded_display_boundary": [
    "生成圆滑的显示边界",
    "Round the displayed boundary"
  ],
  "ui.editing.contours.spline_contour": [
    "用样条曲线连接轮廓点",
    "Fit a spline through contour points"
  ],
  "ui.editing.contours.finish_anchored_contour": [
    "完成锚点轮廓",
    "Complete an anchored contour"
  ],
  "ui.editing.contours.Livewire.__init__": [
    "初始化智能边界追踪器",
    "Initialize live-wire tracing"
  ],
  "ui.editing.contours.Livewire.pixel": [
    "换算图像像素位置",
    "Convert to pixel coordinates"
  ],
  "ui.editing.contours.Livewire.set_anchor": [
    "设置边界追踪锚点",
    "Set a tracing anchor"
  ],
  "ui.editing.contours.Livewire.path_to": [
    "查找锚点到目标点的路径",
    "Trace from the anchor to a target"
  ],
  "ui.editing.contours._smooth": [
    "平滑轮廓",
    "Smooth the contour"
  ],
  "ui.editing.contours.polygon_area": [
    "计算轮廓面积",
    "Calculate contour area"
  ],
  "ui.editing.contours._self_intersects": [
    "判断轮廓是否自交",
    "Detect self-intersections"
  ],
  "ui.editing.contours._nearest_boundary_point": [
    "查找最近的边界点",
    "Find the nearest boundary point"
  ],
  "ui.editing.contours._stroke_intersections": [
    "查找笔划与轮廓的交点",
    "Locate stroke intersections"
  ],
  "ui.editing.contours._trim_stroke": [
    "裁掉多余笔划",
    "Trim excess stroke segments"
  ],
  "ui.editing.contours._arc": [
    "提取两点之间的轮廓弧段",
    "Extract a contour arc"
  ],
  "ui.editing.contours._smooth_junctions": [
    "平滑新旧轮廓连接处",
    "Smooth the joins"
  ],
  "ui.editing.contours.new_contour_from_stroke": [
    "由绘制笔划生成新轮廓",
    "Create a contour from a stroke"
  ],
  "ui.editing.contours.replace_contour_segment": [
    "用笔划替换一段轮廓",
    "Replace a contour segment"
  ],
  "ui.editing.contours._replace_between_joins": [
    "替换两个交点之间的边界",
    "Replace the boundary between joins"
  ],
  "ui.editing.plane_editing._basis": [
    "计算切面的局部坐标基底",
    "Calculate a local plane basis"
  ],
  "ui.editing.plane_editing.transport_plane_basis": [
    "转移切面方向并维持局部坐标连续",
    "Transport a plane basis along a path"
  ],
  "ui.editing.plane_editing._PlaneCommand.__init__": [
    "初始化可撤销的切面操作",
    "Initialize an undoable plane edit"
  ],
  "ui.editing.plane_editing._PlaneCommand.redo": [
    "重新应用切面修改",
    "Reapply the plane edit"
  ],
  "ui.editing.plane_editing._PlaneCommand.undo": [
    "还原切面修改",
    "Undo the plane edit"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._begin_roi_transaction": [
    "开始记录一次 ROI 编辑",
    "Start an ROI transaction"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._finish_roi_transaction": [
    "结束并记录 ROI 编辑",
    "Finish the ROI transaction"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._initialize_plane_transactions": [
    "初始化切面操作历史",
    "Initialize edit history"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_display_metric": [
    "取得当前显示的切面指标",
    "Read the displayed metric"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._queue_draft_plane_flow": [
    "排队计算草稿切面的流量",
    "Queue a draft flow estimate"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._calculate_draft_plane_flow": [
    "预估切面草稿的流量",
    "Estimate flow through the draft plane"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._draft_needs_auto_contour": [
    "检查是否需要自动生成轮廓",
    "Check whether an automatic contour is needed"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._record_plane_roi_draft": [
    "记录当前切面轮廓草稿",
    "Record an ROI draft"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_roi_preview_changed": [
    "更新轮廓预览",
    "Update the contour preview"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._toggle_plane_contour_tool": [
    "切换切面轮廓工具",
    "Toggle the contour tool"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._build_plane_transaction_controls": [
    "建立切面编辑控制区",
    "Build plane editing controls"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._sync_plane_numeric_controls": [
    "同步切面位置与角度数值",
    "Synchronize numeric controls"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._start_plane_session": [
    "开始编辑当前切面",
    "Start a plane editing session"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._add_plane_at_coordinates": [
    "在指定坐标添加切面",
    "Add a plane by coordinates"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._add_plane_at_coordinates.change_frame": [
    "切换预览时相",
    "Change the preview phase"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._add_plane_at_coordinates.preview": [
    "预览待添加的切面",
    "Preview a new plane"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._open_3d_path_context_menu": [
    "显示三维路径菜单",
    "Open the 3D path menu"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._selected_pwv_indices": [
    "读取选中的 PWV 项目",
    "Identify selected PWV entries"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._add_path_pwv_actions": [
    "添加路径波速分析操作",
    "Add PWV actions to the path menu"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._compute_path_pwv": [
    "计算所选路径的 PWV",
    "Estimate PWV along the path"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._generate_planes_on_path": [
    "沿指定路径放置切面",
    "Place planes along a path"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._ask_path_plane_layout": [
    "选择路径布面方案",
    "Select a path placement plan"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._ask_path_plane_layout.distance_field": [
    "建立距离输入控件",
    "Create a distance control"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._ask_path_plane_layout.update_layout": [
    "更新布面设置",
    "Update placement settings"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._ask_path_plane_layout.toggle_advanced": [
    "展开或收起高级选项",
    "Toggle advanced options"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._add_manual_plane": [
    "添加手工测量切面",
    "Add a manual plane"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._next_plane_offset": [
    "计算下一张切面的偏移",
    "Calculate the next plane offset"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._activate_plane_drag_widgets": [
    "启用切面拖动手柄",
    "Activate drag handles"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._toggle_plane_geometry": [
    "切换切面几何编辑",
    "Toggle geometric editing"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._step_plane_from_2d": [
    "从二维视图沿路径移动切面",
    "Step along the path in 2D"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._begin_plane_2d_translation": [
    "开始在二维视图平移切面",
    "Start plane translation in 2D"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._move_plane_from_2d": [
    "按二维视图中的拖动移动切面",
    "Translate the plane from a 2D view"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._finish_plane_2d_translation": [
    "确认二维平移结果",
    "Finish translation"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._begin_plane_2d_rotation": [
    "开始在二维视图旋转切面",
    "Start plane rotation in 2D"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._rotate_plane_from_2d": [
    "根据二维手势旋转切面",
    "Rotate the plane from a 2D view"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._finish_plane_2d_rotation": [
    "确认二维旋转结果",
    "Finish rotation"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._cancel_plane_2d_gesture": [
    "取消二维切面操作",
    "Cancel the 2D gesture"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._snap_plane_to_path": [
    "让切面吸附到中心线",
    "Snap the plane to its centerline"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._reset_plane_draft": [
    "重置切面草稿",
    "Reset the draft"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._clear_plane_drag_widgets": [
    "移除切面拖动控件",
    "Clear drag handles"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._toggle_selected_plane_edit": [
    "切换所选切面的编辑状态",
    "Toggle selected plane editing"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._begin_plane_gesture": [
    "开始切面手势",
    "Begin a plane gesture"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._end_plane_gesture": [
    "结束切面手势",
    "End a plane gesture"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_axes": [
    "计算切面坐标轴",
    "Calculate plane axes"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._apply_plane_geometry": [
    "应用更新后的切面几何",
    "Apply plane geometry"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._update_plane_from_drag": [
    "按拖动位置更新切面",
    "Update the plane while dragging"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._preview_plane_geometry": [
    "预览切面位置和方向",
    "Preview plane geometry"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._apply_plane_numeric_controls": [
    "按数值输入修改切面几何",
    "Apply numeric plane settings"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_path_lock_changed": [
    "处理路径锁定开关变化",
    "Handle changes to path locking"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._move_plane_to_distance": [
    "将切面移至指定弧长",
    "Move to a specified arc length"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._flip_plane_normal": [
    "翻转切面法向",
    "Reverse the plane normal"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._finalize_plane_drag": [
    "完成切面拖动",
    "Finish dragging"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._cancel_plane_edit": [
    "取消当前切面编辑",
    "Cancel plane edits"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._restore_plane_snapshot": [
    "还原切面快照",
    "Restore a plane snapshot"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._update_plane_browser_name": [
    "更新对象树中的切面名称",
    "Update the plane name in the browser"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._sync_plane_scene": [
    "同步切面在三维场景中的显示",
    "Synchronize the plane with the scene"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._undo_plane_change": [
    "撤销切面修改",
    "Undo a plane change"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._redo_plane_change": [
    "重做切面修改",
    "Redo a plane change"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._change_plane_history": [
    "切换切面编辑历史",
    "Navigate plane edit history"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._commit_plane_edits_for_metrics": [
    "在测量前提交切面草稿",
    "Commit edits before measurement"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._schedule_plane_calculation": [
    "安排切面测量任务",
    "Schedule plane measurement"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._track_plane_roi": [
    "跨时相跟踪切面 ROI",
    "Track the ROI across phases"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._tracked_plane_roi_ready": [
    "接收跟踪后的轮廓",
    "Receive tracked contours"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_measurement_failed": [
    "处理切面测量错误",
    "Report measurement errors"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._plane_result_ready": [
    "接收新的切面测量结果",
    "Receive measurement results"
  ],
  "ui.editing.plane_editing.PlaneEditingMixin._recompute_dragged_plane_metrics": [
    "重算拖动后的切面指标",
    "Remeasure the moved plane"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.__init__": [
    "初始化切面交互手柄",
    "Initialize plane drag handles"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles._start": [
    "开始切面交互",
    "Start plane interaction"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles._end": [
    "结束切面交互",
    "End plane interaction"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.enable": [
    "启用或停用交互",
    "Enable or disable interaction"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.set_mode": [
    "选择切面交互模式",
    "Select interaction mode"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.update": [
    "更新交互手柄",
    "Update the handles"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.dispatch": [
    "转发交互事件",
    "Dispatch interaction events"
  ],
  "ui.editing.plane_interaction.PlaneDragHandles.close": [
    "关闭手柄",
    "Close the handles"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter.__init__": [
    "初始化切面拾取处理器",
    "Initialize plane picking"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter._blocked": [
    "检查拾取是否受限",
    "Check whether picking is blocked"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter._vtk_position": [
    "取得指针的 VTK 坐标",
    "Read VTK coordinates"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter._reserved": [
    "检查当前手势是否已分配",
    "Check for reserved gestures"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter.eventFilter": [
    "过滤视图交互事件",
    "Filter viewer events"
  ],
  "ui.editing.plane_interaction.PlanePickingFilter._click": [
    "响应单击",
    "Handle a click"
  ],
  "ui.editing.plane_interaction.pick_plane_or_path": [
    "判断点中切面还是路径",
    "Pick a plane or path"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._sync_plane_selection_order": [
    "同步切面选中顺序",
    "Synchronize plane selection order"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._pressure_pair_indices": [
    "取得压差计算的有序切面对",
    "Read the ordered pressure plane pair"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._select_view_plane": [
    "在视图中选中切面",
    "Select a plane in the viewer"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._open_3d_plane_context_menu": [
    "打开三维切面菜单",
    "Open the 3D plane menu"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._show_plane_context_menu": [
    "显示切面操作菜单",
    "Show the plane context menu"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._rename_plane": [
    "重命名切面",
    "Rename a plane"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._reverse_plane_forward": [
    "反转切面流量的正方向",
    "Reverse the positive flow direction"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._edit_context_plane": [
    "编辑菜单指向的切面",
    "Edit the target plane"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._toggle_context_plane_visibility": [
    "切换目标切面的可见性",
    "Toggle target plane visibility"
  ],
  "ui.editing.plane_interaction.PlaneSelectionMixin._set_context_plane_opacity": [
    "设置目标切面的透明度",
    "Set target plane opacity"
  ],
  "ui.editing.plane_tasks.calculate_plane": [
    "计算一个切面的测量结果",
    "Measure one plane"
  ],
  "ui.editing.plane_tasks._PlaneWorker.__init__": [
    "初始化单个切面任务",
    "Initialize a plane task"
  ],
  "ui.editing.plane_tasks._PlaneWorker.run": [
    "执行切面任务",
    "Run a plane task"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.__init__": [
    "初始化切面后台调度器",
    "Initialize the plane job queue"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue._release_executor": [
    "释放后台执行器",
    "Release the executor"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.is_running": [
    "检查测量是否进行中",
    "Check measurement status"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.is_tracking": [
    "检查轮廓跟踪是否进行中",
    "Check tracking status"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.submit": [
    "提交切面计算任务",
    "Submit a plane job"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue._start": [
    "启动等待中的任务",
    "Start a queued job"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue._deliver": [
    "向界面交付完成的结果",
    "Deliver completed results"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue._failed": [
    "报告切面计算错误",
    "Report calculation errors"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue._finished": [
    "结束当前切面任务",
    "Finish the current job"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.cancel": [
    "取消待处理任务",
    "Cancel pending work"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.cancel_plane": [
    "取消指定切面的计算",
    "Cancel a specific plane job"
  ],
  "ui.editing.plane_tasks.PlaneCalculationQueue.close": [
    "关闭切面任务管理器",
    "Close the plane job queue"
  ]
});
