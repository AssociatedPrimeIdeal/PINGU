Object.assign(data.purposes,{
  "algorithms.geometry.retain_native_measurement_masks": [
    "保留原始网格上的测量掩膜",
    "Retain measurement masks on the native grid"
  ],
  "algorithms.geometry.migrate_measurement_results": [
    "将测量结果迁移到当前几何",
    "Transfer measurements to the current geometry"
  ],
  "algorithms.geometry.grid_shape": [
    "计算目标网格尺寸",
    "Compute target grid dimensions"
  ],
  "algorithms.geometry.field_on_geometry_grid": [
    "将场数据映射到几何网格",
    "Map a field onto the geometry grid"
  ],
  "algorithms.geometry.pack_geometry_arrays": [
    "打包工作区几何数组",
    "Pack geometry arrays"
  ],
  "algorithms.geometry.restore_geometry_arrays": [
    "恢复工作区几何数组",
    "Restore geometry arrays"
  ],
  "algorithms.geometry._cpu_frame": [
    "在 CPU 上重采样单帧",
    "Resample a frame on the CPU"
  ],
  "algorithms.geometry._cupy_frame": [
    "用 CuPy 重采样单帧",
    "Resample a frame using CuPy"
  ],
  "algorithms.geometry._make_triton_kernel": [
    "构建 Triton 插值内核",
    "Build the Triton interpolation kernel"
  ],
  "algorithms.geometry._make_triton_kernel.sample": [
    "执行单点插值",
    "Interpolate a sample point"
  ],
  "algorithms.geometry._triton_frame": [
    "用 Triton 重采样单帧",
    "Resample a frame using Triton"
  ],
  "algorithms.geometry._extract_surface": [
    "提取掩膜的边界表面",
    "Extract the mask surface"
  ],
  "algorithms.geometry.build_multilabel_surface": [
    "生成多标签血管表面",
    "Create surfaces for multiple labels"
  ],
  "algorithms.geometry.build_multilabel_surface_t": [
    "生成指定时相的多标签表面",
    "Build a multilabel vessel surface for one cardiac phase"
  ],
  "algorithms.geometry.build_binary_surface_t": [
    "生成指定时相的二值表面",
    "Build a binary surface at one phase"
  ],
  "algorithms.geometry.build_surface_from_mask3d": [
    "由三维掩膜生成表面",
    "Extract a surface mesh from a 3D binary mask"
  ],
  "algorithms.geometry.build_cell_mask_surface": [
    "根据网格单元掩膜生成表面",
    "Build a surface from a cell mask"
  ],
  "algorithms.geometry.sample_volume_on_existing_surface": [
    "在已有表面上采样体数据",
    "Sample a volume on an existing surface"
  ],
  "algorithms.geometry.sample_volume_on_surface": [
    "生成表面并采样体数据",
    "Build a surface and sample volume data"
  ],
  "algorithms.geometry._select_connected_region": [
    "选择目标连通区域",
    "Select a connected region"
  ],
  "algorithms.geometry.create_uniform_field_grid": [
    "创建带场数据的均匀网格",
    "Build a uniform grid with field data"
  ],
  "algorithms.geometry.create_vector_volume_from_flow": [
    "把流速数组转换为向量体数据",
    "Create a vector volume from flow data"
  ],
  "algorithms.geometry.create_uniform_grid": [
    "创建均匀空间网格",
    "Create a uniform spatial grid"
  ],
  "algorithms.geometry.create_uniform_vector": [
    "创建均匀向量网格",
    "Create a uniform vector grid"
  ],
  "core.display_units.pressure_gradient_display": [
    "将压力梯度换算为显示单位",
    "Convert pressure gradients to display units"
  ],
  "core.display_units.pressure_gradient_display_limits": [
    "换算压力梯度色标上下限",
    "Convert pressure gradient limits"
  ],
  "core.display_units.pressure_gradient_legend_mapper": [
    "生成压力梯度图例的数值映射",
    "Map pressure gradient legend values"
  ],
  "core.models.Workspace.display_unique_labels": [
    "列出当前显示的标签",
    "List displayed labels"
  ],
  "ui.app.MainWindow._apply_render_settings_to_scene_objects": [
    "把渲染配置应用到场景对象",
    "Apply rendering settings to scene objects"
  ],
  "ui.app.MainWindow._on_content_render_requested": [
    "响应图层渲染请求",
    "Request layer rendering"
  ],
  "ui.app.MainWindow._refresh_content_render_controls": [
    "刷新图层渲染控件",
    "Refresh rendering controls"
  ],
  "ui.app.MainWindow._on_content_render_settings": [
    "处理渲染参数变化",
    "Apply rendering settings"
  ],
  "ui.app.MainWindow._on_content_render_position": [
    "调整渲染内容的位置",
    "Change content position"
  ],
  "ui.app.MainWindow._render_category_objects": [
    "查找指定渲染类别的对象",
    "List objects by rendering category"
  ],
  "ui.app.MainWindow._sync_render_category_visibility_controls": [
    "同步分类可见性开关",
    "Synchronize category visibility controls"
  ],
  "ui.app.MainWindow._set_render_category_visibility": [
    "显示或隐藏一类对象",
    "Toggle category visibility"
  ],
  "ui.app.MainWindow._selected_render_object": [
    "取得选中的渲染对象",
    "Retrieve the selected scene object"
  ],
  "ui.app.MainWindow._render_object_range": [
    "查询所选对象的数值范围",
    "Read the object’s value range"
  ],
  "ui.app.MainWindow._refresh_render_range_control": [
    "更新显示范围控件",
    "Refresh display range controls"
  ],
  "ui.app.MainWindow._on_render_range_changed": [
    "应用新的显示范围",
    "Apply new display limits"
  ],
  "ui.app.MainWindow._reset_selected_render_range": [
    "恢复所选对象默认显示范围",
    "Restore default display limits"
  ],
  "ui.app.MainWindow._rendering_kwargs": [
    "整理当前渲染参数",
    "Collect rendering options"
  ],
  "ui.app.MainWindow._display_edit_points": [
    "显示待编辑的点",
    "Show editable points"
  ],
  "ui.app.MainWindow._display_to_edit_point": [
    "把显示坐标换成编辑坐标",
    "Convert display points to edit coordinates"
  ],
  "ui.display.colorbars.PercentControl.__init__": [
    "初始化色标数值控件",
    "Initialize a percentage control"
  ],
  "ui.display.colorbars.PercentControl._changed": [
    "通知色标数值变化",
    "Notify listeners of changes"
  ],
  "ui.display.colorbars.PercentControl.setRange": [
    "设置数值范围",
    "Set the allowed range"
  ],
  "ui.display.colorbars.PercentControl.setValue": [
    "设置当前数值",
    "Set the control value"
  ],
  "ui.display.colorbars.PercentControl.value": [
    "读取当前数值",
    "Read the control value"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog.__init__": [
    "初始化色标设置窗口",
    "Initialize the color bar dialog"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._populate": [
    "填入色标选项",
    "Load color bar options"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._preview": [
    "预览色标效果",
    "Preview color bar settings"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._changed": [
    "应用预览设置变化",
    "Update the preview"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._preset": [
    "选择色标预设",
    "Choose a preset"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._orientation": [
    "设置色标方向",
    "Set orientation"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog._reset": [
    "恢复默认色标",
    "Restore color bar defaults"
  ],
  "ui.display.colorbars.ColorbarLayoutDialog.reject": [
    "取消色标编辑",
    "Cancel color bar edits"
  ],
  "ui.display.colorbars.edit_color_limits": [
    "编辑颜色映射上下限",
    "Edit color limits"
  ],
  "ui.display.colorbars.edit_color_limits.apply": [
    "应用颜色范围",
    "Apply color limits"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._ensure_scalar_bar_interaction": [
    "启用色标交互",
    "Enable color bar interaction"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._ensure_scalar_bar_interaction.BarFilter.__init__": [
    "初始化色标事件处理器",
    "Initialize event handling"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._ensure_scalar_bar_interaction.BarFilter.eventFilter": [
    "处理色标鼠标操作",
    "Process color bar events"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._scalar_bar_object_at": [
    "查找指针下的色标对象",
    "Find the color bar under the pointer"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._show_scalar_bar_menu": [
    "显示色标右键菜单",
    "Show the color bar menu"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._set_scalar_bar_clim": [
    "设置色标范围",
    "Set color bar limits"
  ],
  "ui.display.colorbars.ScalarBarControlsMixin._edit_scalar_bar_clim": [
    "打开色标上下限编辑器",
    "Edit color bar limits"
  ],
  "ui.display.content_rendering.ContentRenderControls.__init__": [
    "初始化内容渲染控件",
    "Initialize rendering controls"
  ],
  "ui.display.content_rendering.ContentRenderControls.set_object": [
    "设置目标渲染对象",
    "Set the target object"
  ],
  "ui.display.content_rendering.ContentRenderControls._sync_enabled": [
    "同步控件启用状态",
    "Synchronize control availability"
  ],
  "ui.display.content_rendering.ContentRenderControls._activate_planes": [
    "启用切片平面",
    "Enable slice planes"
  ],
  "ui.display.content_rendering.ContentRenderControls._show_all_planes": [
    "显示所有切片平面",
    "Show all slice planes"
  ],
  "ui.display.content_rendering.ContentRenderControls._axis_toggled": [
    "切换切片轴",
    "Toggle a slice axis"
  ],
  "ui.display.content_rendering.ContentRenderControls._changed": [
    "通知渲染设置变化",
    "Signal a settings change"
  ],
  "ui.display.content_rendering.ContentRenderControls._position_changed": [
    "通知切片位置变化",
    "Signal a slice position change"
  ],
  "ui.display.content_rendering.ContentRenderControls.set_positions": [
    "设置各轴切片位置",
    "Set slice positions"
  ],
  "ui.display.content_rendering.content_data_key": [
    "生成渲染内容的数据标识",
    "Identify rendered content"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._initialize_content_rendering": [
    "初始化内容渲染",
    "Initialize content rendering"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._ensure_content_source": [
    "准备当前图层的源数据",
    "Prepare layer data"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.is_content_render": [
    "判断对象是否为内容渲染图层",
    "Check the rendering type"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.content_render_settings": [
    "取得当前图层渲染配置",
    "Read layer settings"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.add_content_render": [
    "添加内容渲染图层",
    "Add a rendered layer"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.update_content_render": [
    "更新内容渲染结果",
    "Update a rendered layer"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._content_slice_dataset": [
    "准备显示切片的数据集",
    "Prepare slice data"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._build_content_volume": [
    "构建用于体渲染的数据",
    "Construct a volume for rendering"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._build_content_volume.build": [
    "为当前内容创建体数据",
    "Build the current volume"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.select_content_render": [
    "选择渲染图层",
    "Select a rendered layer"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._clear_content_widgets": [
    "清除内容交互控件",
    "Remove interaction controls"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._content_geometry": [
    "查询当前图层的几何信息",
    "Read layer geometry"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._sync_content_widgets": [
    "同步内容交互控件",
    "Synchronize interaction controls"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._content_interaction_state": [
    "读取图层交互状态",
    "Read interaction state"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._dispatch_content_widget_event": [
    "分发图层控件事件",
    "Dispatch widget events"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._position_content_widgets": [
    "定位图层操作手柄",
    "Position handles"
  ],
  "ui.display.content_rendering.ContentRenderingMixin._on_content_axis_drag": [
    "响应沿坐标轴拖动",
    "Drag along a coordinate axis"
  ],
  "ui.display.content_rendering.ContentRenderingMixin.set_content_axis_position": [
    "设置指定轴的切片位置",
    "Set the position on an axis"
  ],
  "ui.display.display_settings.display_defaults": [
    "获取初始显示选项",
    "Read initial display settings"
  ],
  "ui.display.display_settings.merge_display": [
    "合并当前与默认显示设置",
    "Merge display settings"
  ],
  "ui.display.display_settings.saved_display_defaults": [
    "读取保存的显示默认值",
    "Read saved display defaults"
  ],
  "ui.display.display_settings.shared_image_cmap": [
    "获取共享图像色图",
    "Identify the shared colormap"
  ],
  "ui.display.display_settings.view_display": [
    "确定视图的显示配置",
    "Resolve view settings"
  ],
  "ui.display.display_settings.DisplaySettingsPanel.__init__": [
    "初始化显示设置面板",
    "Initialize the display panel"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._heading": [
    "创建设置分组标题",
    "Create a section heading"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._field": [
    "生成一项显示控件",
    "Create a setting control"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._build_fields": [
    "创建各项显示设置",
    "Build display controls"
  ],
  "ui.display.display_settings.DisplaySettingsPanel.set_state": [
    "载入显示状态",
    "Load display state"
  ],
  "ui.display.display_settings.DisplaySettingsPanel.set_layout_locked": [
    "锁定或解锁布局",
    "Lock or unlock the layout"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._sync": [
    "同步显示设置",
    "Synchronize settings"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._sync_flow_rows": [
    "更新血流显示相关控件",
    "Update flow display controls"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._write": [
    "写入当前显示选项",
    "Write display options"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._changed": [
    "响应显示选项变化",
    "Handle settings changes"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._pick_color": [
    "选择显示颜色",
    "Choose a display color"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._pick_label_color": [
    "选择分割标签颜色",
    "Choose a label color"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._reset": [
    "恢复默认显示设置",
    "Restore default settings"
  ],
  "ui.display.display_settings.DisplaySettingsPanel._save": [
    "保存当前显示设置",
    "Save display preferences"
  ],
  "ui.display.gpu_sampling._sampling_kernel": [
    "准备 GPU 采样内核",
    "Prepare the GPU sampling kernel"
  ],
  "ui.display.gpu_sampling.CudaSliceSampler.__init__": [
    "初始化 GPU 体数据采样器",
    "Initialize GPU sampling"
  ],
  "ui.display.gpu_sampling.CudaSliceSampler.clear": [
    "清空设备端缓存",
    "Clear device data"
  ],
  "ui.display.gpu_sampling.CudaSliceSampler._device_volume": [
    "把体数据准备到 GPU",
    "Prepare volume data on the GPU"
  ],
  "ui.display.gpu_sampling.CudaSliceSampler.sample": [
    "在指定位置采样体数据",
    "Sample the volume at specified positions"
  ],
  "ui.display.label_colors.default_label_color": [
    "获取标签默认颜色",
    "Choose a default label color"
  ],
  "ui.display.label_colors.label_color": [
    "查询标签当前颜色",
    "Read the current label color"
  ],
  "ui.display.orientation_marker._material_choices": [
    "列出方向标记材质",
    "List marker materials"
  ],
  "ui.display.orientation_marker._glb_surface": [
    "读取 GLB 模型表面",
    "Read a GLB surface"
  ],
  "ui.display.orientation_marker.read_marker_asset": [
    "载入方向标记资源",
    "Load marker geometry"
  ],
  "ui.display.orientation_marker._asset_parts": [
    "拆分方向标记模型",
    "Separate model parts"
  ],
  "ui.display.orientation_marker._heart_only": [
    "提取心脏模型部分",
    "Extract the heart model"
  ],
  "ui.display.orientation_marker._felt_finish": [
    "设置毛毡材质效果",
    "Apply a felt finish"
  ],
  "ui.display.orientation_marker._apply_marker_finish": [
    "应用方向标记材质",
    "Style the orientation marker"
  ],
  "ui.display.orientation_marker.anatomical_marker": [
    "生成解剖方向标记",
    "Create an anatomical marker"
  ],
  "ui.display.orientation_marker.screen_directions": [
    "确定屏幕中的解剖方向",
    "Identify screen directions"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.__init__": [
    "初始化视角方向标记",
    "Initialize the orientation marker"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._update_labels": [
    "刷新方向文字",
    "Refresh direction labels"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._custom_path": [
    "查找自定义标记文件",
    "Locate a custom marker"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._asset_path": [
    "定位标记资源",
    "Locate a marker asset"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._saved_material": [
    "读取已保存的材质",
    "Read the saved material"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.set_material": [
    "切换模型材质",
    "Change marker material"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.set_asset": [
    "更换方向标记模型",
    "Replace the marker model"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._apply_size": [
    "应用标记尺寸",
    "Apply marker size"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.set_size": [
    "设置标记大小",
    "Set marker size"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.import_asset": [
    "导入方向标记模型",
    "Import a marker model"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._choose_asset": [
    "选择方向标记资源",
    "Select a marker model"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._export_asset": [
    "导出模型资源",
    "Export the marker"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.set_axis_direction": [
    "修改坐标轴朝向",
    "Change axis direction"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.context_menu": [
    "创建方向标记菜单",
    "Build the marker menu"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._show_context_menu": [
    "显示标记右键菜单",
    "Show the marker menu"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker._camera_direction": [
    "读取相机观察方向",
    "Read camera direction"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.snap_next": [
    "切换到下一个标准视角",
    "Snap to the next standard view"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.dispatch": [
    "分发方向标记操作",
    "Dispatch marker actions"
  ],
  "ui.display.orientation_marker.AnatomicalOrientationMarker.close": [
    "关闭方向标记控件",
    "Close the marker"
  ],
  "ui.display.plane_materials._paint": [
    "绘制切面材质",
    "Draw the plane material"
  ],
  "ui.display.plane_materials._compact_disc": [
    "创建紧凑的圆盘切面",
    "Build a compact disc"
  ],
  "ui.display.plane_materials._mask_vote": [
    "按掩膜投票选择区域",
    "Vote across mask samples"
  ],
  "ui.display.plane_materials._compact_diameter": [
    "估计紧凑切面的直径",
    "Estimate disc diameter"
  ],
  "ui.display.plane_materials.CompactPlaneSizing.__init__": [
    "初始化切面材质缓存",
    "Initialize plane sizing"
  ],
  "ui.display.plane_materials.CompactPlaneSizing.clear": [
    "清空切面材质缓存",
    "Clear sizing data"
  ],
  "ui.display.plane_materials.CompactPlaneSizing.diameter": [
    "确定切面显示直径",
    "Calculate display diameter"
  ],
  "ui.display.plane_materials.material_overlay": [
    "构建切面材质叠加层",
    "Build the material overlay"
  ],
  "ui.display.plane_materials._smooth_lumen_surface": [
    "平滑管腔显示表面",
    "Smooth the displayed lumen surface"
  ],
  "ui.display.plane_materials._sample_overlay": [
    "采样切面叠加内容",
    "Sample the overlay"
  ],
  "ui.display.plane_materials.plane_material": [
    "生成切面材质",
    "Generate the plane material"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._sync_slice_sources": [
    "同步切片源数据",
    "Synchronize slice sources"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._cached": [
    "复用切片计算结果",
    "Reuse slice data"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._resample_basis": [
    "构建重采样所用坐标基底",
    "Construct a resampling basis"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._resample_basis._build_grid": [
    "建立切片采样网格",
    "Build the slice grid"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_geometry": [
    "求切面正交视图的几何关系",
    "Calculate orthogonal plane geometry"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._selected_plane_contours": [
    "获取选中切面的轮廓",
    "Read selected plane contours"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._build_selected_plane_contours": [
    "生成所选切面的轮廓数据",
    "Build selected plane contours"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._build_selected_plane_contours.replacement": [
    "查找替代显示数据",
    "Find replacement image data"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._auto_image_levels": [
    "估计自动窗宽窗位",
    "Estimate display limits"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._cached_image_levels": [
    "复用图像灰度范围",
    "Reuse cached image limits"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._cached_array_value": [
    "读取数组缓存值",
    "Read a cached array"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._scalar_fallback_range": [
    "确定标量显示的备用范围",
    "Choose fallback scalar limits"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._array_cache_token": [
    "生成数组的缓存标识",
    "Identify an array for caching"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices": [
    "提取与切面关联的正交切片",
    "Extract orthogonal plane slices"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices._build": [
    "构建正交切片",
    "Build an orthogonal slice"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices.content_token": [
    "识别当前切片内容",
    "Identify slice content"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices.content_token.digest": [
    "计算图层数据的内容标识",
    "Calculate a content digest"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices.build_overlays": [
    "构建切片叠加图层",
    "Build slice overlays"
  ],
  "ui.display.plane_slices.PlaneSliceMixin._plane_orthogonal_slices.build_overlays.sample_overlay": [
    "对叠加图层采样",
    "Sample the overlay"
  ],
  "ui.display.remote_plotter._prepare_rgb_frame": [
    "将渲染结果整理为 RGB 图像",
    "Convert rendered frames to RGB"
  ],
  "ui.display.remote_plotter._changed_frame_region": [
    "查找画面发生变化的区域",
    "Locate changed pixels"
  ],
  "ui.display.remote_plotter.RemotePlotter.__init__": [
    "初始化远程渲染窗口",
    "Initialize remote rendering"
  ],
  "ui.display.remote_plotter.RemotePlotter.__getattr__": [
    "转发绘图器属性访问",
    "Forward plotter attributes"
  ],
  "ui.display.remote_plotter.RemotePlotter.iren": [
    "取得底层交互器",
    "Access the underlying interactor"
  ],
  "ui.display.remote_plotter.RemotePlotter.interactor": [
    "读取场景交互对象",
    "Retrieve the scene interactor"
  ],
  "ui.display.remote_plotter.RemotePlotter._on_render_complete": [
    "接收渲染完成事件",
    "Handle render completion"
  ],
  "ui.display.remote_plotter.RemotePlotter.request_frame": [
    "请求一帧新画面",
    "Request another frame"
  ],
  "ui.display.remote_plotter.RemotePlotter.render": [
    "触发场景渲染",
    "Render the scene"
  ],
  "ui.display.remote_plotter.RemotePlotter._capture_frame": [
    "截取渲染画面",
    "Capture a frame"
  ],
  "ui.display.remote_plotter.RemotePlotter.paintEvent": [
    "把最近一帧绘制到窗口",
    "Paint the latest frame"
  ],
  "ui.display.remote_plotter.RemotePlotter.showEvent": [
    "响应窗口显示",
    "Handle window display"
  ],
  "ui.display.remote_plotter.RemotePlotter.resizeEvent": [
    "响应窗口尺寸变化",
    "Handle window resizing"
  ],
  "ui.display.remote_plotter.RemotePlotter._render_size": [
    "计算实际渲染分辨率",
    "Calculate rendering resolution"
  ],
  "ui.display.remote_plotter.RemotePlotter._set_interaction_resolution": [
    "调整交互时的渲染分辨率",
    "Adjust resolution during interaction"
  ],
  "ui.display.remote_plotter.RemotePlotter._resize_render_window": [
    "调整底层渲染窗口大小",
    "Resize the render window"
  ],
  "ui.display.remote_plotter.RemotePlotter._vtk_position": [
    "转换为 VTK 坐标",
    "Convert coordinates for VTK"
  ],
  "ui.display.remote_plotter.RemotePlotter._modifier_state": [
    "读取键盘修饰键状态",
    "Read modifier keys"
  ],
  "ui.display.remote_plotter.RemotePlotter._set_mouse_event": [
    "设置鼠标事件参数",
    "Set mouse event parameters"
  ],
  "ui.display.remote_plotter.RemotePlotter._mouse_payload": [
    "打包鼠标事件信息",
    "Pack mouse input"
  ],
  "ui.display.remote_plotter.RemotePlotter._set_mouse_payload": [
    "恢复鼠标事件参数",
    "Restore mouse event parameters"
  ],
  "ui.display.remote_plotter.RemotePlotter.mousePressEvent": [
    "转发鼠标按下事件",
    "Forward mouse press"
  ],
  "ui.display.remote_plotter.RemotePlotter.mouseMoveEvent": [
    "收集鼠标移动事件",
    "Collect pointer movements"
  ],
  "ui.display.remote_plotter.RemotePlotter._flush_mouse_move": [
    "发送待处理的鼠标移动",
    "Send pending mouse movements"
  ],
  "ui.display.remote_plotter.RemotePlotter.mouseReleaseEvent": [
    "转发鼠标松开事件",
    "Forward mouse release"
  ],
  "ui.display.remote_plotter.RemotePlotter.wheelEvent": [
    "转发滚轮操作",
    "Forward wheel events"
  ],
  "ui.display.remote_plotter.RemotePlotter._key_symbol": [
    "解析键盘按键名称",
    "Identify the key symbol"
  ],
  "ui.display.remote_plotter.RemotePlotter._set_key_event": [
    "准备键盘事件",
    "Prepare a keyboard event"
  ],
  "ui.display.remote_plotter.RemotePlotter.keyPressEvent": [
    "转发按键按下",
    "Forward key press"
  ],
  "ui.display.remote_plotter.RemotePlotter.keyReleaseEvent": [
    "转发按键松开",
    "Forward key release"
  ],
  "ui.display.remote_plotter.RemotePlotter.shutdown": [
    "释放远程绘图资源",
    "Release rendering resources"
  ],
  "ui.display.remote_plotter.RemotePlotter.closeEvent": [
    "处理绘图窗口关闭",
    "Handle window closure"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin._initialize_interaction_rendering": [
    "初始化交互渲染状态",
    "Initialize interactive rendering"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin._ensure_interaction_rendering": [
    "准备交互渲染环境",
    "Prepare interactive rendering"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin._streamline_interaction_preview": [
    "生成流线交互预览",
    "Preview streamlines during interaction"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin._apply_interaction_mapper_quality": [
    "调整交互期间的网格绘制质量",
    "Adjust rendering quality during interaction"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin.set_interaction_preview": [
    "切换快速交互预览",
    "Toggle interactive preview"
  ],
  "ui.display.scene_layers.InteractionRenderingMixin._close_interaction_rendering": [
    "结束交互渲染",
    "End interactive rendering"
  ],
  "ui.display.scene_layers.SceneLayersMixin._initialize_scene_layers": [
    "初始化场景分层",
    "Initialize scene layers"
  ],
  "ui.display.scene_layers.SceneLayersMixin._ensure_scene_layers": [
    "准备场景图层",
    "Prepare scene layers"
  ],
  "ui.display.scene_layers.SceneLayersMixin._update_scene_clipping_range": [
    "调整相机裁剪范围",
    "Update camera clipping limits"
  ],
  "ui.display.scene_layers.SceneLayersMixin.set_selected_layers": [
    "设置选中对象所在的图层",
    "Set selected layers"
  ],
  "ui.display.scene_layers.SceneLayersMixin._selection_on_top": [
    "检查是否将所选对象置顶",
    "Check selection priority"
  ],
  "ui.display.scene_layers.SceneLayersMixin._place_selected_prop": [
    "移动选中图元到目标层",
    "Place selected geometry"
  ],
  "ui.display.scene_layers.SceneLayersMixin._place_selected_object": [
    "安排选中对象的绘制顺序",
    "Set selection draw order"
  ],
  "ui.display.scene_layers.SceneLayersMixin._place_selected_highlights": [
    "调整选中高亮的层次",
    "Position selection highlights"
  ],
  "ui.display.scene_layers.SceneLayersMixin._forget_front_prop": [
    "解除前景图元记录",
    "Unregister a foreground object"
  ],
  "ui.display.scene_layers.SceneLayersMixin._clear_scene_layers": [
    "清空场景图层",
    "Clear scene layers"
  ],
  "ui.display.scene_layers.SceneLayersMixin._clear_hud_scalar_bars": [
    "移除前景色标",
    "Remove foreground color bars"
  ],
  "ui.display.scene_layers.SceneLayersMixin._place_hud_scalar_bar": [
    "在前景层放置色标",
    "Place a foreground color bar"
  ],
  "ui.display.scene_layers.SceneLayersMixin._visible_scene_bounds": [
    "求当前可见场景的空间范围",
    "Compute bounds of visible objects"
  ],
  "ui.display.slice_view.anatomical_direction_label": [
    "生成解剖方向文字",
    "Format anatomical direction labels"
  ],
  "ui.display.slice_view.plane_orientation_labels": [
    "确定切面视图各侧的方向标签",
    "Determine plane orientation labels"
  ],
  "ui.display.slice_view.plane_orientation_labels.ends": [
    "获取轴的两端方向",
    "Identify axis endpoints"
  ],
  "ui.display.slice_view.anatomical_plane_title": [
    "生成切片的解剖方位标题",
    "Name the anatomical view"
  ],
  "ui.display.slice_view.anatomical_plane_title.axis": [
    "确定解剖轴",
    "Identify the anatomical axis"
  ],
  "ui.display.slice_view.make_colormap": [
    "构建切片色图",
    "Create a slice colormap"
  ],
  "ui.display.slice_view.make_label_overlay": [
    "生成分割标签叠加层",
    "Build a label overlay"
  ],
  "ui.display.slice_view.SliceImageItem.paint": [
    "绘制标签叠加层",
    "Draw the overlay"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.__init__": [
    "初始化切片线段绘制",
    "Initialize streamline segments"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.set_segments": [
    "设置可见线段",
    "Set line segments"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.getData": [
    "读取线段数据",
    "Read segment data"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.clear": [
    "清除线段",
    "Clear segments"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.boundingRect": [
    "计算绘制区域的外接矩形",
    "Calculate drawing bounds"
  ],
  "ui.display.slice_view.ColoredStreamlineItem.paint": [
    "绘制切片线段",
    "Draw streamline segments"
  ],
  "ui.display.slice_view.SliceViewBox.__init__": [
    "初始化切片交互区域",
    "Initialize slice interaction"
  ],
  "ui.display.slice_view.SliceViewBox.set_geometry": [
    "设置切片几何",
    "Set slice geometry"
  ],
  "ui.display.slice_view.SliceViewBox._voxel_at": [
    "从鼠标位置查询体素",
    "Find the voxel under the pointer"
  ],
  "ui.display.slice_view.SliceViewBox.contour_point": [
    "将点击位置换算为轮廓点",
    "Convert clicks to contour points"
  ],
  "ui.display.slice_view.SliceViewBox.mouseClickEvent": [
    "处理切片单击",
    "Process slice clicks"
  ],
  "ui.display.slice_view.SliceViewBox._rotation_hit": [
    "检查是否点中旋转手柄",
    "Detect rotation handle hits"
  ],
  "ui.display.slice_view.SliceViewBox.plane_center_hit": [
    "判断是否点中切面中心",
    "Detect plane center hits"
  ],
  "ui.display.slice_view.SliceViewBox.cancel_plane_gesture": [
    "取消当前切面手势",
    "Cancel the gesture"
  ],
  "ui.display.slice_view.SliceViewBox.mouseDragEvent": [
    "处理切片拖动",
    "Handle dragging"
  ],
  "ui.display.slice_view.SliceViewBox.wheelEvent": [
    "处理切片滚轮操作",
    "Scroll through slices"
  ],
  "ui.display.slice_view.SliceViewBox.mouseDoubleClickEvent": [
    "处理切片双击",
    "Handle double-clicks"
  ],
  "ui.display.slice_view.SliceView.__init__": [
    "初始化切片查看器",
    "Initialize the slice viewer"
  ],
  "ui.display.slice_view.SliceView._build_ui": [
    "建立切片视图布局",
    "Build the slice view"
  ],
  "ui.display.slice_view.SliceView.set_plane_translation": [
    "设置切面平移交互",
    "Enable plane translation"
  ],
  "ui.display.slice_view.SliceView.set_plane_drag_center": [
    "设置切面中心拖动",
    "Set the drag center"
  ],
  "ui.display.slice_view.SliceView.set_plane_rotation": [
    "设置切面旋转交互",
    "Configure plane rotation"
  ],
  "ui.display.slice_view.SliceView.set_plane_intersection": [
    "设置切面相交线",
    "Set plane intersections"
  ],
  "ui.display.slice_view.SliceView.set_streamlines": [
    "显示切片流线",
    "Display slice streamlines"
  ],
  "ui.display.slice_view.SliceView.set_streamlines.colors": [
    "确定流线颜色",
    "Determine streamline colors"
  ],
  "ui.display.slice_view.SliceView.set_segmentation_boundaries": [
    "设置分割边界",
    "Set segmentation boundaries"
  ],
  "ui.display.slice_view.SliceView.set_contours": [
    "显示切面轮廓",
    "Show plane contours"
  ],
  "ui.display.slice_view.SliceView.eventFilter": [
    "过滤切片交互事件",
    "Filter interaction events"
  ],
  "ui.display.slice_view.SliceView.set_contour_editing": [
    "切换轮廓编辑模式",
    "Toggle contour editing"
  ],
  "ui.display.slice_view.SliceView.contour_image": [
    "取得用于轮廓编辑的图像",
    "Retrieve the editing image"
  ],
  "ui.display.slice_view.SliceView.set_contour_anchors": [
    "更新轮廓锚点",
    "Update contour anchors"
  ],
  "ui.display.slice_view.SliceView.set_contour_draft": [
    "显示正在编辑的轮廓",
    "Preview a contour draft"
  ],
  "ui.display.slice_view.SliceView.clear_contour_draft": [
    "清除轮廓草稿",
    "Discard the contour draft"
  ],
  "ui.display.slice_view.SliceView.clear_contours": [
    "清除所有轮廓",
    "Remove all contours"
  ],
  "ui.display.slice_view.SliceView.set_default_view_fraction": [
    "设置默认视野比例",
    "Set the default view fraction"
  ],
  "ui.display.slice_view.SliceView.set_orientation_labels": [
    "设置解剖方向标签",
    "Set orientation labels"
  ],
  "ui.display.slice_view.SliceView._update_orientation_positions": [
    "更新方向标记位置",
    "Position orientation markers"
  ],
  "ui.display.slice_view.SliceView.reset_view": [
    "恢复初始视野",
    "Reset the view"
  ],
  "ui.display.slice_view.SliceView._scene_mouse_moved": [
    "响应场景中的鼠标移动",
    "Track pointer movement"
  ],
  "ui.display.slice_view.SliceView.set_colormap": [
    "设置切片色图",
    "Set the slice colormap"
  ],
  "ui.display.slice_view.SliceView.set_slice": [
    "切换当前切片",
    "Change the current slice"
  ],
  "ui.display.slice_view.SliceView._slice_rect": [
    "查询切片显示矩形",
    "Read slice display bounds"
  ],
  "ui.display.slice_view.SliceView._set_overlay_image": [
    "设置叠加图像",
    "Set the overlay image"
  ],
  "ui.display.slice_view.SliceView.set_overlay": [
    "设置叠加内容",
    "Set overlay content"
  ],
  "ui.display.slice_view.SliceView.set_noise_overlay": [
    "设置噪声叠加层",
    "Set the noise overlay"
  ],
  "ui.display.slice_view.SliceView.update_image": [
    "刷新切片画面",
    "Refresh the image"
  ],
  "ui.display.slice_view.SliceView.update_cursor": [
    "移动切片光标",
    "Move the slice cursor"
  ],
  "ui.display.slice_view.SliceView.set_title": [
    "更新切片标题",
    "Update the slice title"
  ],
  "ui.display.slice_view.SliceView.clear": [
    "清空切片视图",
    "Clear the slice view"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._initialize_display_settings": [
    "初始化查看器显示设置",
    "Initialize display settings"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin.display_state": [
    "读取当前显示状态",
    "Read display state"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin.open_display_settings": [
    "打开显示设置",
    "Open display settings"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._sync_display_panel": [
    "更新显示面板",
    "Synchronize the display panel"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin.apply_display_settings": [
    "应用显示参数",
    "Apply display settings"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._sync_display_legacy_controls": [
    "同步原有显示控件",
    "Synchronize legacy controls"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._on_segmentation_display_toggled": [
    "切换分割显示",
    "Toggle segmentation visibility"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._remember_manual_image_levels": [
    "记住手动设置的窗宽窗位",
    "Remember manual image levels"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._slice_colormap": [
    "读取切片色图",
    "Read the slice colormap"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._set_slice_image_style": [
    "设置切片图像样式",
    "Style slice images"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._show_slice_colorbar_menu": [
    "显示切片色标菜单",
    "Show the color bar menu"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._edit_slice_color_limits": [
    "编辑切片色标范围",
    "Edit slice color limits"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._image_display_range": [
    "计算图像显示范围",
    "Calculate image display limits"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._image_display_range.build": [
    "构建图像显示范围",
    "Build the display range"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._streamline_clim": [
    "确定流线速度色标",
    "Determine streamline speed limits"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._streamline_clim.build": [
    "构建速度色标",
    "Build speed limits"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._planar_curve_values": [
    "提取平面曲线数值",
    "Read planar curve values"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._style_slice": [
    "设置切片样式",
    "Style the slice"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._style_colorbar_axis": [
    "设置色标坐标轴外观",
    "Style the color bar axis"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._sync_velocity_colorbars": [
    "同步速度色标",
    "Synchronize velocity color bars"
  ],
  "ui.display.viewer_display.OrthoDisplayMixin._link_slice_range": [
    "联动多个切片的显示范围",
    "Link display limits across slices"
  ],
  "ui.ortho_viewer.ContourPhaseScope.__init__": [
    "创建轮廓修改的时相范围选项",
    "Initialize contour edit scope"
  ],
  "ui.ortho_viewer.ContourPhaseScope.setChecked": [
    "设置修改应用于当前时相还是全部时相",
    "Choose the current phase or all phases"
  ],
  "ui.ortho_viewer.ContourPhaseScope.isChecked": [
    "检查是否将轮廓修改应用于所有时相",
    "Check whether all phases are selected"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.__init__": [
    "初始化多视图布局",
    "Initialize the multi-view layout"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.order": [
    "读取当前切片顺序",
    "Read slice order"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.set_order": [
    "设置切片排列顺序",
    "Set slice order"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.set_pinned_first": [
    "调整固定视图的排列优先级",
    "Prioritize pinned views"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.set_plane_review": [
    "设置切面复核布局",
    "Configure plane review"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.plane_review": [
    "读取切面复核状态",
    "Read review state"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.set_maximized": [
    "放大或恢复单个视图",
    "Maximize or restore a view"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer._layout_views": [
    "重新排布多个切片视图",
    "Arrange slice views"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.eventFilter": [
    "处理视图事件",
    "Process view events"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.dragEnterEvent": [
    "检查能否接收拖入的视图",
    "Validate a dragged view"
  ],
  "ui.ortho_viewer.ReorderableSliceContainer.dropEvent": [
    "接收拖放并更新布局",
    "Reorder dropped views"
  ],
  "ui.ortho_viewer.OrthoViewer.__init__": [
    "初始化正交切片查看器",
    "Initialize the orthogonal viewer"
  ],
  "ui.ortho_viewer.OrthoViewer._build_ui": [
    "创建正交视图控件",
    "Build orthogonal view controls"
  ],
  "ui.ortho_viewer.OrthoViewer.set_plane_rotation_enabled": [
    "切换切面旋转交互",
    "Enable plane rotation"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_view_bases": [
    "计算切面视图的坐标基底",
    "Calculate plane view bases"
  ],
  "ui.ortho_viewer.OrthoViewer._ensure_plane_edit_reference": [
    "准备切面编辑参考系",
    "Prepare the editing reference frame"
  ],
  "ui.ortho_viewer.OrthoViewer._update_plane_reference_guides": [
    "刷新切面参考线",
    "Update reference guides"
  ],
  "ui.ortho_viewer.OrthoViewer._on_slice_order_changed": [
    "处理切片布局顺序变化",
    "Handle slice order changes"
  ],
  "ui.ortho_viewer.OrthoViewer._save_slice_order": [
    "保存切片布局偏好",
    "Save the preferred slice order"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_plane_view_order": [
    "同步切面视图顺序",
    "Synchronize plane view order"
  ],
  "ui.ortho_viewer.OrthoViewer.set_plane_review": [
    "切换切面复核模式",
    "Toggle plane review"
  ],
  "ui.ortho_viewer.OrthoViewer.set_playback_active": [
    "切换时相播放状态",
    "Set playback state"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_voxel": [
    "确定切面所在的体素",
    "Identify the plane voxel"
  ],
  "ui.ortho_viewer.OrthoViewer._on_slice_cursor_requested": [
    "按切片点击位置更新光标",
    "Move the cursor to a selected slice point"
  ],
  "ui.ortho_viewer.OrthoViewer._on_slice_hovered": [
    "响应在切片上的悬停",
    "Handle pointer movement over a slice"
  ],
  "ui.ortho_viewer.OrthoViewer._view_slice_direction": [
    "取得切片显示方向",
    "Read slice direction"
  ],
  "ui.ortho_viewer.OrthoViewer._view_slice_offset": [
    "获取切片偏移",
    "Read slice offset"
  ],
  "ui.ortho_viewer.OrthoViewer._on_slice_step_requested": [
    "切换到相邻切片",
    "Step through slices"
  ],
  "ui.ortho_viewer.OrthoViewer._set_cursor": [
    "定位联动光标",
    "Position the linked cursor"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_intersection_for_slice": [
    "计算切面与切片的交线",
    "Intersect a plane with a slice"
  ],
  "ui.ortho_viewer.OrthoViewer.update_slider_ranges": [
    "更新切片滑块范围",
    "Update slider limits"
  ],
  "ui.ortho_viewer.OrthoViewer._get_volume_shape": [
    "取得体积数据的尺寸",
    "Read volume dimensions"
  ],
  "ui.ortho_viewer.OrthoViewer._update_labels": [
    "更新视图方位标签",
    "Refresh orientation labels"
  ],
  "ui.ortho_viewer.OrthoViewer._on_slider_changed": [
    "按滑块数值切换切片",
    "Change slices using the slider"
  ],
  "ui.ortho_viewer.OrthoViewer._apply_pending_cursor": [
    "应用待处理的光标移动",
    "Apply pending cursor movement"
  ],
  "ui.ortho_viewer.OrthoViewer._on_content_changed": [
    "响应切片显示内容变化",
    "Change slice content"
  ],
  "ui.ortho_viewer.OrthoViewer._stop_plane_roi_editor": [
    "停止切面轮廓编辑",
    "Stop contour editing"
  ],
  "ui.ortho_viewer.OrthoViewer._draw_on_selected_plane": [
    "在所选切面上勾画轮廓",
    "Draw on the selected plane"
  ],
  "ui.ortho_viewer.OrthoViewer._toggle_plane_roi_editor": [
    "切换切面 ROI 编辑工具",
    "Toggle the ROI editor"
  ],
  "ui.ortho_viewer.OrthoViewer._unified_plane_session": [
    "取得联动切面编辑状态",
    "Access the shared plane editing session"
  ],
  "ui.ortho_viewer.OrthoViewer._record_roi_draft": [
    "记录 ROI 草稿",
    "Record the ROI draft"
  ],
  "ui.ortho_viewer.OrthoViewer._contour_basis_points": [
    "取得轮廓坐标基点",
    "Calculate contour basis points"
  ],
  "ui.ortho_viewer.OrthoViewer._prewarm_contour_support_mesh": [
    "预先构建轮廓编辑所需网格",
    "Prepare a support mesh for editing"
  ],
  "ui.ortho_viewer.OrthoViewer._contour_spacing": [
    "计算轮廓的采样间距",
    "Calculate contour spacing"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_roi_edit_phase": [
    "同步轮廓编辑时相",
    "Synchronize the editing phase"
  ],
  "ui.ortho_viewer.OrthoViewer._contour_tool_changed": [
    "切换轮廓勾画工具",
    "Switch contour tools"
  ],
  "ui.ortho_viewer.OrthoViewer._show_contour_message": [
    "显示轮廓操作提示",
    "Show editing guidance"
  ],
  "ui.ortho_viewer.OrthoViewer._discard_anchored_contour": [
    "放弃当前锚点轮廓",
    "Discard an anchored contour"
  ],
  "ui.ortho_viewer.OrthoViewer._nearest_contour_anchor": [
    "查找离光标最近的锚点",
    "Find the nearest anchor"
  ],
  "ui.ortho_viewer.OrthoViewer._livewire_polyline": [
    "沿图像边缘生成智能轮廓线",
    "Trace a live-wire contour"
  ],
  "ui.ortho_viewer.OrthoViewer._render_contour_anchors": [
    "显示轮廓锚点",
    "Display contour anchors"
  ],
  "ui.ortho_viewer.OrthoViewer._on_contour_point_clicked": [
    "添加或选中轮廓点",
    "Add or select a contour point"
  ],
  "ui.ortho_viewer.OrthoViewer._on_livewire_cursor": [
    "更新智能边界追踪预览",
    "Update the live-wire preview"
  ],
  "ui.ortho_viewer.OrthoViewer._on_spline_anchor_dragged": [
    "移动样条锚点",
    "Move a spline anchor"
  ],
  "ui.ortho_viewer.OrthoViewer._undo_contour_anchor": [
    "撤销最近的锚点",
    "Undo the last anchor"
  ],
  "ui.ortho_viewer.OrthoViewer._finish_anchored_contour": [
    "完成锚点轮廓",
    "Complete the anchored contour"
  ],
  "ui.ortho_viewer.OrthoViewer._on_contour_stroke_started": [
    "开始绘制一笔轮廓",
    "Start a contour stroke"
  ],
  "ui.ortho_viewer.OrthoViewer._on_contour_stroke_moved": [
    "更新轮廓笔划",
    "Update the stroke"
  ],
  "ui.ortho_viewer.OrthoViewer._on_contour_stroke_finished": [
    "完成当前笔划",
    "Finish the stroke"
  ],
  "ui.ortho_viewer.OrthoViewer._request_track_plane_roi": [
    "请求跨时相跟踪轮廓",
    "Request ROI tracking across phases"
  ],
  "ui.ortho_viewer.OrthoViewer._current_edit_boundary": [
    "取得正在编辑的轮廓边界",
    "Read the current boundary"
  ],
  "ui.ortho_viewer.OrthoViewer._build_contour_edit": [
    "构造一次轮廓编辑操作",
    "Create a contour edit"
  ],
  "ui.ortho_viewer.OrthoViewer._commit_contour": [
    "提交轮廓修改",
    "Commit contour changes"
  ],
  "ui.ortho_viewer.OrthoViewer._scoped_contour_operations": [
    "确定修改涉及的时相范围",
    "Determine the phases affected by edits"
  ],
  "ui.ortho_viewer.OrthoViewer._on_roi_scope_changed": [
    "更改 ROI 编辑范围",
    "Change ROI edit scope"
  ],
  "ui.ortho_viewer.OrthoViewer._notify_plane_roi_change": [
    "通知切面 ROI 已变化",
    "Signal an ROI change"
  ],
  "ui.ortho_viewer.OrthoViewer._apply_plane_roi": [
    "应用切面 ROI 修改",
    "Apply the edited ROI"
  ],
  "ui.ortho_viewer.OrthoViewer._cancel_plane_roi": [
    "取消切面 ROI 修改",
    "Cancel ROI edits"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_plane_roi_history": [
    "同步切面轮廓操作历史",
    "Synchronize ROI history"
  ],
  "ui.ortho_viewer.OrthoViewer._snapshot_plane_roi": [
    "保存当前轮廓快照",
    "Capture an ROI snapshot"
  ],
  "ui.ortho_viewer.OrthoViewer._restore_plane_roi": [
    "恢复轮廓快照",
    "Restore the ROI snapshot"
  ],
  "ui.ortho_viewer.OrthoViewer._undo_plane_roi": [
    "撤销轮廓更改",
    "Undo ROI changes"
  ],
  "ui.ortho_viewer.OrthoViewer._redo_plane_roi": [
    "重做轮廓更改",
    "Redo ROI changes"
  ],
  "ui.ortho_viewer.OrthoViewer._reset_plane_roi": [
    "重置切面 ROI",
    "Reset the ROI"
  ],
  "ui.ortho_viewer.OrthoViewer._on_overlay_opacity_changed": [
    "更新叠加层透明度",
    "Update overlay opacity"
  ],
  "ui.ortho_viewer.OrthoViewer._on_noise_overlay_toggled": [
    "显示或隐藏噪声区域",
    "Toggle the noise overlay"
  ],
  "ui.ortho_viewer.OrthoViewer._on_noise_overlay_opacity_changed": [
    "更改噪声覆盖层透明度",
    "Change noise opacity"
  ],
  "ui.ortho_viewer.OrthoViewer._apply_noise_overlay_opacity": [
    "将噪声透明度应用到视图",
    "Apply noise opacity"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_overlay_opacity_control": [
    "同步叠加层透明度控件",
    "Synchronize opacity controls"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_noise_overlay_control": [
    "同步噪声显示控件",
    "Synchronize noise controls"
  ],
  "ui.ortho_viewer.OrthoViewer._on_streamline_display_changed": [
    "切换切片流线显示方式",
    "Change streamline display mode"
  ],
  "ui.ortho_viewer.OrthoViewer._on_streamline_opacity_changed": [
    "修改流线透明度",
    "Set streamline opacity"
  ],
  "ui.ortho_viewer.OrthoViewer._sync_streamline_controls": [
    "同步流线显示控件",
    "Synchronize streamline controls"
  ],
  "ui.ortho_viewer.OrthoViewer._projection_streamline_mesh": [
    "生成投影流线网格",
    "Project streamline geometry"
  ],
  "ui.ortho_viewer.OrthoViewer._projection_mesh_ready": [
    "接收计算好的投影网格",
    "Receive projected streamlines"
  ],
  "ui.ortho_viewer.OrthoViewer._update_slice_streamlines": [
    "更新切片内的流线",
    "Refresh slice streamlines"
  ],
  "ui.ortho_viewer.OrthoViewer._get_noise_region_3d": [
    "提取三维噪声区域",
    "Extract the 3D noise region"
  ],
  "ui.ortho_viewer.OrthoViewer._noise_region_overlay": [
    "生成噪声区域叠加层",
    "Generate a noise overlay"
  ],
  "ui.ortho_viewer.OrthoViewer._noise_region_overlay.build": [
    "构建当前噪声覆盖图",
    "Build the current overlay"
  ],
  "ui.ortho_viewer.OrthoViewer._available_content_keys": [
    "列出切片可显示内容",
    "List available slice content"
  ],
  "ui.ortho_viewer.OrthoViewer._refresh_content_choices": [
    "刷新显示内容选项",
    "Refresh content choices"
  ],
  "ui.ortho_viewer.OrthoViewer._reset_views": [
    "恢复各视图的初始状态",
    "Reset the views"
  ],
  "ui.ortho_viewer.OrthoViewer._toggle_maximized_view": [
    "放大或还原当前视图",
    "Toggle maximized view"
  ],
  "ui.ortho_viewer.OrthoViewer.set_selected_plane": [
    "设置当前切面",
    "Set the selected plane"
  ],
  "ui.ortho_viewer.OrthoViewer.focus_new_plane": [
    "将视图聚焦到新切面",
    "Focus on the new plane"
  ],
  "ui.ortho_viewer.OrthoViewer._move_to_plane_center": [
    "把光标移动到切面中心",
    "Move to the plane center"
  ],
  "ui.ortho_viewer.OrthoViewer._get_resolution": [
    "获取图像空间分辨率",
    "Read spatial resolution"
  ],
  "ui.ortho_viewer.OrthoViewer._get_scalar_slice": [
    "提取所选标量切片",
    "Extract a scalar slice"
  ],
  "ui.ortho_viewer.OrthoViewer._display_labels_source": [
    "确定显示标签的数据来源",
    "Select the label source"
  ],
  "ui.ortho_viewer.OrthoViewer._display_labels_for_frame": [
    "提取当前时相的显示标签",
    "Retrieve labels for one phase"
  ],
  "ui.ortho_viewer.OrthoViewer._get_mask_3d": [
    "获取三维掩膜",
    "Read the 3D mask"
  ],
  "ui.ortho_viewer.OrthoViewer._label_color": [
    "读取标签颜色",
    "Look up a label color"
  ],
  "ui.ortho_viewer.OrthoViewer._filtered_display_labels": [
    "筛选显示中的分割标签",
    "Filter displayed labels"
  ],
  "ui.ortho_viewer.OrthoViewer._label_overlay": [
    "生成彩色标签叠加层",
    "Generate the label overlay"
  ],
  "ui.ortho_viewer.OrthoViewer._label_overlay.build": [
    "构建标签覆盖图",
    "Build the label image"
  ],
  "ui.ortho_viewer.OrthoViewer._update_value_label": [
    "更新当前体素数值",
    "Update the voxel readout"
  ],
  "ui.ortho_viewer.OrthoViewer._update_plane_metric_label": [
    "刷新切面指标文字",
    "Refresh plane measurements"
  ],
  "ui.ortho_viewer.OrthoViewer._on_colorbar_levels_changed": [
    "响应色标范围变化",
    "Handle changes to color limits"
  ],
  "ui.ortho_viewer.OrthoViewer._adjust_window_level": [
    "调整灰度窗宽窗位",
    "Adjust window width and level"
  ],
  "ui.ortho_viewer.OrthoViewer._set_colorbar": [
    "设置当前色标",
    "Set the color bar"
  ],
  "ui.ortho_viewer.OrthoViewer.refresh": [
    "刷新正交查看器",
    "Refresh the orthogonal viewer"
  ],
  "ui.ortho_viewer.OrthoViewer._refresh_views": [
    "重绘所有切片视图",
    "Redraw all slices"
  ],
  "ui.ortho_viewer.OrthoViewer._refresh_views.levels_for": [
    "取得当前内容的显示范围",
    "Read display limits"
  ],
  "ui.ortho_viewer.OrthoViewer.refresh_plane_contours": [
    "更新切面轮廓",
    "Update plane contours"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_axes": [
    "取得切面坐标轴",
    "Read plane axes"
  ],
  "ui.ortho_viewer.OrthoViewer._canonical_plane_axes": [
    "规范化切面坐标轴",
    "Standardize plane axes"
  ],
  "ui.ortho_viewer.OrthoViewer._analysis_segmentation_inputs": [
    "准备分析用分割数据",
    "Prepare analysis labels"
  ],
  "ui.ortho_viewer.OrthoViewer._display_plane_region": [
    "取得用于显示的切面区域",
    "Retrieve the displayed plane region"
  ],
  "ui.ortho_viewer.OrthoViewer._effective_plane_region": [
    "确定实际生效的切面区域",
    "Determine the effective plane region"
  ],
  "ui.ortho_viewer.OrthoViewer._effective_plane_region.build": [
    "构建当前切面区域",
    "Build the plane region"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_region_coordinates": [
    "把切面区域换算成空间坐标",
    "Compute spatial coordinates of the region"
  ],
  "ui.ortho_viewer.OrthoViewer._region_surface": [
    "生成区域表面",
    "Generate the region surface"
  ],
  "ui.ortho_viewer.OrthoViewer._plane_region_boundary_contours": [
    "提取切面区域的边界轮廓",
    "Extract boundary contours"
  ],
  "ui.ortho_viewer.OrthoViewer._smooth_plane_display_mask": [
    "平滑显示用切面掩膜",
    "Smooth the displayed plane mask"
  ],
  "ui.ortho_viewer.OrthoViewer._sample_smooth_region_mask": [
    "采样平滑后的区域掩膜",
    "Sample the smoothed mask"
  ],
  "ui.ortho_viewer.OrthoViewer.open_plane_display_settings": [
    "打开切面显示设置",
    "Open plane display settings"
  ],
  "ui.ortho_viewer.OrthoViewer.reset_state": [
    "重置正交查看器状态",
    "Reset the orthogonal viewer"
  ],
  "ui.panels.browser._ContextStackItem.hasHeightForWidth": [
    "检查高度是否随宽度变化",
    "Check height dependence on width"
  ],
  "ui.panels.browser._ContextStackItem.heightForWidth": [
    "计算给定宽度所需的高度",
    "Calculate the required height"
  ],
  "ui.panels.browser._ContextStackItem.minimumHeightForWidth": [
    "计算最小显示高度",
    "Calculate minimum height"
  ],
  "ui.panels.browser.ContextStack.add_to": [
    "把对象加入布局",
    "Add a layout item"
  ],
  "ui.panels.browser.ContextStack.sizeHint": [
    "估算理想显示尺寸",
    "Estimate preferred size"
  ],
  "ui.panels.browser.ContextStack.minimumSizeHint": [
    "估算最小显示尺寸",
    "Estimate minimum size"
  ],
  "ui.panels.browser.ContextStack.heightForWidth": [
    "按可用宽度调整高度",
    "Fit height to width"
  ],
  "ui.panels.browser.BrowserDelegate.__init__": [
    "初始化对象树绘制器",
    "Initialize tree row drawing"
  ],
  "ui.panels.browser.BrowserDelegate._icon": [
    "取得对象图标",
    "Choose an object icon"
  ],
  "ui.panels.browser.BrowserDelegate.paint": [
    "绘制对象树行",
    "Draw a tree row"
  ],
  "ui.panels.browser.BrowserDelegate.sizeHint": [
    "计算行高和宽度",
    "Calculate row dimensions"
  ],
  "ui.panels.browser.BrowserDelegate.editorEvent": [
    "处理行内编辑事件",
    "Process inline edits"
  ],
  "ui.panels.browser.BrowserTree.__init__": [
    "初始化对象树",
    "Initialize the object tree"
  ],
  "ui.panels.browser.BrowserTree.set_active_group": [
    "选择当前血管组",
    "Set the active vessel group"
  ],
  "ui.panels.browser.BrowserTree.mousePressEvent": [
    "处理树节点按下",
    "Process mouse press"
  ],
  "ui.panels.browser.BrowserTree.mouseReleaseEvent": [
    "处理树节点松开",
    "Process mouse release"
  ],
  "ui.panels.browser.BrowserTree.mouseDoubleClickEvent": [
    "处理树节点双击",
    "Process double-clicks"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_view_key": [
    "取得当前对象树视图标识",
    "Identify the browser view"
  ],
  "ui.panels.browser.BrowserStateMixin._capture_browser_view": [
    "记录对象树展开和选择状态",
    "Capture selection and expansion state"
  ],
  "ui.panels.browser.BrowserStateMixin._restore_browser_view": [
    "恢复对象树浏览位置",
    "Restore the browser view"
  ],
  "ui.panels.browser.BrowserStateMixin._compact_browser_types": [
    "列出紧凑布局显示的对象类型",
    "List compact object types"
  ],
  "ui.panels.browser.BrowserStateMixin._build_browser": [
    "构建对象浏览面板",
    "Build the object browser"
  ],
  "ui.panels.browser.BrowserStateMixin._on_focus_group_changed": [
    "响应焦点血管组切换",
    "Change the focused vessel group"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_group_name": [
    "取得浏览面板组名",
    "Read the group name"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_type_name": [
    "取得对象类型名称",
    "Read the object type name"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_type_sort_key": [
    "确定各类对象的显示顺序",
    "Sort object types"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_path_index_for_object": [
    "读取对象关联的路径编号",
    "Identify the linked path"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_plane_group_name": [
    "取得切面分组名",
    "Name a plane group"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_plane_path_key": [
    "确定切面与路径的对应标识",
    "Match planes to paths"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_path_label": [
    "生成路径显示名称",
    "Label a path"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_subgroup_nodes": [
    "建立子组节点",
    "Create subgroup nodes"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_apply_path_hierarchy": [
    "按血管层级排列路径",
    "Arrange paths by vessel hierarchy"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_apply_path_hierarchy.move": [
    "移动树节点",
    "Move a tree node"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_make_checkable": [
    "为节点添加可见性复选框",
    "Enable visibility checkboxes"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_add_leaf": [
    "添加对象叶节点",
    "Add an object leaf"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_add_path_node": [
    "创建路径节点",
    "Add a path node"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_sort_path_children": [
    "对路径的子节点排序",
    "Sort child paths"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_sort_path_children.sort_key": [
    "生成子节点排序依据",
    "Rank child nodes"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_sort_path_nodes": [
    "对路径节点排序",
    "Order path nodes"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_sort_path_nodes.sort_key": [
    "生成路径排序依据",
    "Rank path nodes"
  ],
  "ui.panels.browser.BrowserStateMixin._iter_browser_leaf_items": [
    "遍历树中所有叶节点",
    "Iterate over leaf items"
  ],
  "ui.panels.browser.BrowserStateMixin._browser_check_state_for_item": [
    "取得对象当前勾选状态",
    "Read item check state"
  ],
  "ui.panels.browser.BrowserStateMixin._sync_browser_parent_states": [
    "同步父节点的勾选状态",
    "Synchronize parent checkboxes"
  ],
  "ui.panels.browser.BrowserStateMixin._set_browser_item_visibility": [
    "切换树节点关联对象的可见性",
    "Toggle object visibility"
  ],
  "ui.panels.browser.BrowserStateMixin._find_browser_item_by_uid": [
    "按唯一编号查找对象树节点",
    "Find an item by ID"
  ],
  "ui.panels.browser.BrowserStateMixin._find_browser_item_by_uid._search": [
    "在节点下递归查找",
    "Search child nodes"
  ],
  "ui.panels.browser.BrowserStateMixin._collect_browser_uids": [
    "收集节点关联的对象编号",
    "Collect object identifiers"
  ],
  "ui.panels.browser.BrowserStateMixin._refresh_browser": [
    "刷新对象浏览面板",
    "Refresh the object tree"
  ],
  "ui.panels.browser.BrowserStateMixin._refresh_browser.ensure_group": [
    "查找或建立分组节点",
    "Find or create a group"
  ],
  "ui.panels.browser.BrowserStateMixin._refresh_browser.ensure_type": [
    "查找或建立类型节点",
    "Find or create a type node"
  ],
  "ui.panels.browser._parse_plane_index": [
    "从对象标识提取切面序号",
    "Parse a plane index"
  ],
  "ui.panels.browser._parse_path_index": [
    "从对象标识提取路径编号",
    "Parse a path index"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.__init__": [
    "初始化切面联动控制器",
    "Initialize linked plane controls"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.set_geometry": [
    "指定切面空间几何",
    "Set plane geometry"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.set_center": [
    "移动切面中心",
    "Move the center"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls._clipped_endpoints": [
    "将参考线端点限制在显示区内",
    "Clip endpoints to the view"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls._draw_link": [
    "绘制切面联动线",
    "Draw a linking line"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.refresh": [
    "刷新切面控制图",
    "Refresh plane controls"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.set_reference_guides": [
    "设置参考引导线",
    "Set reference guides"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls._refresh_guides": [
    "重绘参考引导线",
    "Refresh the guides"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.hit_test": [
    "判断光标命中哪条引导线",
    "Detect guide hits"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls._set_hover": [
    "指定悬停目标",
    "Set the hover target"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.hover": [
    "更新鼠标悬停反馈",
    "Update hover feedback"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.start_angle": [
    "开始记录旋转角度",
    "Begin angle measurement"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.show_angle": [
    "显示当前旋转角度",
    "Display the angle"
  ],
  "ui.panels.plane_slice_controls.PlaneSliceControls.finish_angle": [
    "完成角度调整",
    "Finish rotation"
  ],
  "ui.theme.theme_colors": [
    "取得界面主题配色",
    "Read theme colors"
  ],
  "ui.theme.readable_color": [
    "根据背景选取可读的文字颜色",
    "Choose a contrasting color"
  ],
  "ui.theme.interface_accent": [
    "取得界面强调色",
    "Read the accent color"
  ],
  "ui.theme.workflow_status_colors": [
    "确定各流程状态的颜色",
    "Assign workflow status colors"
  ],
  "ui.theme.semantic_button": [
    "按操作类型设置按钮外观",
    "Style buttons by action"
  ],
  "ui.theme.SemanticButtonBox.__init__": [
    "初始化确认对话框",
    "Initialize a confirmation dialog"
  ],
  "ui.theme.SemanticButtonBox.addButton": [
    "添加操作按钮",
    "Add an action button"
  ],
  "ui.theme.SemanticButtonBox._style_actions": [
    "调整操作按钮样式",
    "Style action buttons"
  ],
  "ui.theme.semantic_question": [
    "显示操作确认对话框",
    "Show a confirmation prompt"
  ],
  "ui.theme.configure_high_dpi": [
    "配置高分辨率屏幕缩放",
    "Configure high-DPI scaling"
  ],
  "ui.theme.application_font_family": [
    "选择应用程序字体",
    "Select the application font"
  ],
  "ui.theme.apply_application_theme": [
    "应用当前界面主题",
    "Apply the interface theme"
  ],
  "ui.theme.interface_icon": [
    "取得指定操作的界面图标",
    "Retrieve an interface icon"
  ],
  "ui.theme.interface_icon.line": [
    "绘制图标线条",
    "Draw an icon stroke"
  ],
  "ui.theme.standard_icon": [
    "获取系统标准图标",
    "Retrieve a standard icon"
  ],
  "ui.viewer._display_signs": [
    "确定显示轴的正负方向",
    "Determine display axis signs"
  ],
  "ui.viewer._path_polydata": [
    "将中心线转成显示网格",
    "Convert a path to line geometry"
  ],
  "ui.viewer.SceneController.__init__": [
    "初始化三维场景控制器",
    "Initialize the 3D scene"
  ],
  "ui.viewer.SceneController.request_render": [
    "请求更新三维画面",
    "Request a redraw"
  ],
  "ui.viewer.SceneController.flush_render": [
    "执行待处理的渲染请求",
    "Flush pending updates"
  ],
  "ui.viewer.SceneController.cancel_pending_render": [
    "取消尚未执行的渲染",
    "Cancel pending rendering"
  ],
  "ui.viewer.SceneController.render_batch": [
    "合并多次场景更新后再渲染",
    "Batch scene updates"
  ],
  "ui.viewer.SceneController._is_volume_object": [
    "判断是否为体渲染对象",
    "Identify a volume object"
  ],
  "ui.viewer.SceneController._foreground_volume_range": [
    "估计体数据前景强度范围",
    "Estimate the foreground intensity range"
  ],
  "ui.viewer.SceneController._volume_mapper_name": [
    "查询当前体绘制映射器",
    "Identify the volume mapper"
  ],
  "ui.viewer.SceneController._volume_scalar_range": [
    "取得体数据的标量范围",
    "Read volume scalar limits"
  ],
  "ui.viewer.SceneController._set_volume_opacity": [
    "设置体渲染透明度",
    "Set volume opacity"
  ],
  "ui.viewer.SceneController.initialize": [
    "准备三维绘图环境",
    "Initialize the plotter"
  ],
  "ui.viewer.SceneController._visible_volume_object": [
    "查找可见的体渲染对象",
    "Find the visible volume"
  ],
  "ui.viewer.SceneController._ensure_native_qt_mouse_bridge": [
    "连接原生 Qt 鼠标事件",
    "Connect native Qt mouse events"
  ],
  "ui.viewer.SceneController._ensure_native_qt_mouse_bridge._MouseBridge.eventFilter": [
    "过滤视图交互事件",
    "Filter view events"
  ],
  "ui.viewer.SceneController._event_position": [
    "读取鼠标事件位置",
    "Read pointer position"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction": [
    "启用三维图像窗宽窗位交互",
    "Enable window and level adjustments"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_press": [
    "处理鼠标按下",
    "Handle mouse press"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_move": [
    "处理鼠标移动",
    "Handle pointer movement"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_release": [
    "处理鼠标松开",
    "Handle mouse release"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_native_left_press": [
    "处理原生左键按下",
    "Process native left press"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_native_left_release": [
    "处理原生左键松开",
    "Process native left release"
  ],
  "ui.viewer.SceneController._ensure_volume_window_level_interaction._on_user_event": [
    "响应用户交互",
    "Process user input"
  ],
  "ui.viewer.SceneController._dispatch_volume_window_level_event": [
    "分发窗宽窗位调整事件",
    "Dispatch window and level events"
  ],
  "ui.viewer.SceneController._apply_volume_window_level": [
    "调整体图像窗宽窗位",
    "Adjust volume window and level"
  ],
  "ui.viewer.SceneController.reset_volume_window_level": [
    "恢复体图像的默认窗宽窗位",
    "Restore default window and level"
  ],
  "ui.viewer.SceneController._add_orientation_axes": [
    "添加三维方向坐标轴",
    "Add orientation axes"
  ],
  "ui.viewer.SceneController.reset_display_axis_directions": [
    "恢复显示轴初始方向",
    "Reset display directions"
  ],
  "ui.viewer.SceneController.set_display_axis_directions": [
    "指定显示轴方向",
    "Set display directions"
  ],
  "ui.viewer.SceneController.display_axis_directions": [
    "取得当前显示轴方向",
    "Read axis directions"
  ],
  "ui.viewer.SceneController._current_scene_center": [
    "计算当前场景中心",
    "Find the current scene center"
  ],
  "ui.viewer.SceneController._ensure_display_center": [
    "准备显示参考中心",
    "Prepare the display center"
  ],
  "ui.viewer.SceneController._workspace_scene_center": [
    "计算工作区的三维中心",
    "Calculate the workspace center"
  ],
  "ui.viewer.SceneController.world_to_display_points": [
    "将一批世界坐标转换为显示坐标",
    "Map world points to display coordinates"
  ],
  "ui.viewer.SceneController.display_to_world_points": [
    "将一批显示坐标转换为世界坐标",
    "Convert display points to world coordinates"
  ],
  "ui.viewer.SceneController.world_to_display_point": [
    "把世界坐标点映射到显示空间",
    "Map a world point to display space"
  ],
  "ui.viewer.SceneController.display_to_world_point": [
    "把显示位置映射回世界坐标",
    "Map a display point to world space"
  ],
  "ui.viewer.SceneController.world_to_display_vector": [
    "转换世界空间方向向量",
    "Transform a world vector for display"
  ],
  "ui.viewer.SceneController.display_to_world_vector": [
    "还原显示空间方向向量",
    "Restore a vector to world space"
  ],
  "ui.viewer.SceneController._transform_display_dataset": [
    "按显示方向变换三维数据",
    "Transform a dataset for display"
  ],
  "ui.viewer.SceneController.reset_scene": [
    "清空并重置场景",
    "Reset the scene"
  ],
  "ui.viewer.SceneController.reset_display_reference": [
    "重置显示参考坐标系",
    "Reset display coordinates"
  ],
  "ui.viewer.SceneController.invalidate_cache": [
    "使渲染缓存失效",
    "Invalidate rendering caches"
  ],
  "ui.viewer.SceneController.toggle_axes": [
    "切换坐标轴显示",
    "Toggle axes"
  ],
  "ui.viewer.SceneController.reset_camera": [
    "恢复默认相机视角",
    "Reset the camera"
  ],
  "ui.viewer.SceneController.save_camera": [
    "记录相机位置和方向",
    "Save camera position and orientation"
  ],
  "ui.viewer.SceneController.restore_camera": [
    "恢复先前保存的视角",
    "Restore the camera"
  ],
  "ui.viewer.SceneController.set_playback_active": [
    "切换时相播放状态",
    "Set playback state"
  ],
  "ui.viewer.SceneController.sync_from_workspace": [
    "用工作区内容更新三维场景",
    "Synchronize the scene with the workspace"
  ],
  "ui.viewer.SceneController.remove_object": [
    "从场景移除指定对象",
    "Remove a scene object"
  ],
  "ui.viewer.SceneController.render_all": [
    "绘制全部可见对象",
    "Render all visible objects"
  ],
  "ui.viewer.SceneController.update_time": [
    "切换三维场景时相",
    "Change the displayed phase"
  ],
  "ui.viewer.SceneController.rebuild_dynamic": [
    "重新构建动态对象",
    "Rebuild dynamic objects"
  ],
  "ui.viewer.SceneController._update_dynamic_object": [
    "更新一个动态对象",
    "Update one dynamic object"
  ],
  "ui.viewer.SceneController.readd_object": [
    "将对象重新加入场景",
    "Restore an object to the scene"
  ],
  "ui.viewer.SceneController.apply_object_properties": [
    "将对象属性应用到图元",
    "Apply object properties"
  ],
  "ui.viewer.SceneController._update_group": [
    "更新血管组显示",
    "Refresh a vessel group"
  ],
  "ui.viewer.SceneController.focus_group": [
    "把视图焦点移到一个血管组",
    "Focus on a vessel group"
  ],
  "ui.viewer.SceneController._refresh_group_surfaces": [
    "更新分组血管表面",
    "Refresh group surfaces"
  ],
  "ui.viewer.SceneController._object_visible_in_view": [
    "检查对象在当前视角是否可见",
    "Check object visibility"
  ],
  "ui.viewer.SceneController._refresh_disc_selection": [
    "更新圆盘切面的选中状态",
    "Update disc selection"
  ],
  "ui.viewer.SceneController.highlight_path": [
    "突出显示指定血管路径",
    "Highlight a vessel path"
  ],
  "ui.viewer.SceneController.show_forks_for_path": [
    "显示指定路径的分叉点",
    "Show forks along a path"
  ],
  "ui.viewer.SceneController._remove_path_highlight": [
    "移除路径高亮",
    "Remove path highlighting"
  ],
  "ui.viewer.SceneController._clear_fork_and_context_actors": [
    "清除分叉和辅助几何图元",
    "Clear forks and auxiliary geometry"
  ],
  "ui.viewer.SceneController._promote_overlay_actor": [
    "将叠加图元移到前景",
    "Bring an overlay forward"
  ],
  "ui.viewer.SceneController._detach_actor": [
    "解除图元与对象的关联",
    "Detach a rendering object"
  ],
  "ui.viewer.SceneController._remove_actor": [
    "从场景删除图元",
    "Remove rendered geometry"
  ],
  "ui.viewer.SceneController._render_object": [
    "渲染指定对象",
    "Render a selected object"
  ],
  "ui.viewer.SceneController._apply_basic_properties_only": [
    "仅更新基础显示属性",
    "Update basic appearance only"
  ],
  "ui.viewer.SceneController._set_actor_appearance": [
    "调整图元外观",
    "Set actor appearance"
  ],
  "ui.viewer.SceneController._mesh_kwargs": [
    "整理网格绘制参数",
    "Prepare mesh options"
  ],
  "ui.viewer.SceneController._resolved_object_clim": [
    "确定对象的实际色标范围",
    "Resolve display limits"
  ],
  "ui.viewer.SceneController.layer_control_range": [
    "取得图层控件允许的数值范围",
    "Find the layer control range"
  ],
  "ui.viewer.SceneController._prepared_display": [
    "读取准备好的显示数据",
    "Retrieve prepared display data"
  ],
  "ui.viewer.SceneController._prepared_geometry": [
    "读取预先计算的几何网格",
    "Retrieve prepared geometry"
  ],
  "ui.viewer.SceneController._cycle_key": [
    "生成当前渲染周期的缓存标识",
    "Identify cached cycle data"
  ],
  "ui.viewer.SceneController._uses_render_cycle": [
    "判断当前对象是否按周期预计算",
    "Check for cycle-based rendering"
  ],
  "ui.viewer.SceneController.unprepared_visible_layers": [
    "列出尚未准备的可见图层",
    "List unprepared visible layers"
  ],
  "ui.viewer.SceneController.prepare_render_cycles": [
    "准备多时相渲染缓存",
    "Prepare time-resolved rendering"
  ],
  "ui.viewer.SceneController.prepare_render_cycles.prepare": [
    "准备当前图层",
    "Prepare the current layer"
  ],
  "ui.viewer.SceneController._display_dataset": [
    "取得显示数据集",
    "Retrieve display data"
  ],
  "ui.viewer.SceneController._prepare_cycle_categories": [
    "确定需要预计算的图层类别",
    "Select layers for precomputation"
  ],
  "ui.viewer.SceneController._scalar_bar_args_for_object": [
    "生成指定对象的色标参数",
    "Prepare object color bar settings"
  ],
  "ui.viewer.SceneController._object_can_drive_scalar_bar": [
    "检查对象能否控制共享色标",
    "Check shared color bar eligibility"
  ],
  "ui.viewer.SceneController._clear_shared_scalar_bar": [
    "清除共享色标",
    "Clear the shared color bar"
  ],
  "ui.viewer.SceneController.select_scalar_bar_object": [
    "选择控制共享色标的对象",
    "Choose the controlling object"
  ],
  "ui.viewer.SceneController._select_scalar_bar_object": [
    "选取当前色标对应的对象",
    "Select the color bar source"
  ],
  "ui.viewer.SceneController._refresh_shared_scalar_bar": [
    "刷新共享色标",
    "Refresh the shared color bar"
  ],
  "ui.viewer.SceneController._voxel_centered_grid": [
    "建立以体素中心为采样点的网格",
    "Create a voxel-centered grid"
  ],
  "ui.viewer.SceneController._build_dataset": [
    "构建场景数据集",
    "Build the scene dataset"
  ],
  "ui.viewer.SceneController._build_dataset.build_magnitude": [
    "生成幅度图体数据",
    "Create a magnitude volume"
  ],
  "ui.viewer.SceneController._build_dataset._build_pcmra": [
    "构建 PC-MRA 体数据",
    "Build PC-MRA data"
  ],
  "ui.viewer.SceneController._build_dataset.group_surface": [
    "构建血管组表面",
    "Create a vessel group surface"
  ],
  "ui.viewer.SceneController._cached": [
    "复用已构建的网格",
    "Reuse a mesh"
  ],
  "ui.viewer.SceneController._representative_phase": [
    "选择代表时相",
    "Select a representative phase"
  ],
  "ui.viewer.SceneController.apply_flow_display_settings": [
    "应用血流显示设置",
    "Apply flow display settings"
  ],
  "ui.viewer.SceneController._ensure_shared_click_picking": [
    "准备共享的点击拾取功能",
    "Configure shared click handling"
  ],
  "ui.viewer.SceneController.enable_path_picking": [
    "启用血管路径拾取",
    "Enable path picking"
  ]
});
