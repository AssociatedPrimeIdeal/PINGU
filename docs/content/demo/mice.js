data.mice = [
  {
    "title": [
      "二维切片",
      "2D slices"
    ],
    "rows": [
      [
        "左键单击或拖动",
        "Left click or drag",
        "在普通浏览状态把十字光标移到血管，另两幅切片同步定位。",
        "In browse mode, place the crosshair on a vessel. The other two views follow the position."
      ],
      [
        "滚轮 / Ctrl + 滚轮",
        "Wheel / Ctrl + wheel",
        "滚轮逐层浏览。按 Ctrl 滚动，以指针为中心缩放。",
        "Scroll to step through slices. Hold Ctrl to zoom about the pointer."
      ],
      [
        "右键单击 / 右键拖动",
        "Right click / right drag",
        "单击以光标为中心缩小一级；上下拖动连续缩放。",
        "Click once to zoom out at the cursor. Drag vertically for continuous zoom."
      ],
      [
        "中键拖动 / Shift + 左拖",
        "Middle drag / Shift + left drag",
        "中键拖动调整窗宽、窗位。按 Shift 左拖平移切片。",
        "Drag with the middle button to adjust window and level. Hold Shift and left-drag to pan."
      ],
      [
        "双击 / R",
        "Double click / R",
        "双击切片可放大单视图或恢复布局。R 恢复切片缩放和显示范围。",
        "Double-click a slice to maximize or restore it. Press R to reset slice zoom and display range."
      ]
    ]
  },
  {
    "title": [
      "三维视图",
      "3D scene"
    ],
    "rows": [
      [
        "左键单击",
        "Left click",
        "点切面打开对应的截面和测量。点路径查看路径信息。Ctrl + 单击切面切换多选。",
        "Click a plane to inspect its section and measurements, or a path to inspect its details. Ctrl-click toggles a plane in a multiple selection."
      ],
      [
        "左键拖动 / 中键拖动",
        "Left drag / middle drag",
        "从没有编辑手柄的位置左拖旋转相机，中拖平移视野。",
        "Drag away from editing handles to rotate the camera. Middle-drag to pan."
      ],
      [
        "滚轮 / 右键拖动",
        "Wheel / right drag",
        "滚轮缩放，右键上下拖动也能调整观察距离。",
        "Scroll to zoom, or drag vertically with the right button to adjust camera distance."
      ],
      [
        "右键单击",
        "Right click",
        "点切面打开对象菜单。点连续色条可改颜色上下限。点方位标可选图标和朝向。",
        "Right-click a plane for object actions, a continuous colorbar for limits, or the orientation marker for icon and orientation settings."
      ]
    ]
  },
  {
    "title": [
      "对象列表与时间轴",
      "Browser and timeline"
    ],
    "rows": [
      [
        "左键 / 眼睛图标",
        "Left click / eye icon",
        "点名称选中对象，右栏显示详情。点眼睛只切换可见性。",
        "Click a name to inspect an object in the right panel. Click the eye to toggle visibility."
      ],
      [
        "Ctrl / Shift + 单击",
        "Ctrl / Shift + click",
        "在对象树中分别增减少数对象或选择连续区间。多选两切面计算压差时记住先后顺序。",
        "In the tree, Ctrl-click toggles individual items and Shift-click selects a range. Keep track of selection order for a two-plane pressure difference."
      ],
      [
        "右键单击",
        "Right click",
        "在对象行打开该对象可用的重命名、外观或几何操作。右键详情区可复制结果。",
        "Right-click an object row for its available appearance, naming or geometry actions. Right-click the details panel to copy values."
      ],
      [
        "拖动滑块 / ← →",
        "Drag the slider / ← →",
        "回看片段时拖动时间轴或用左右键逐期检查。点播放键连播，再点一次暂停。",
        "Scrub the timeline or use the arrow keys to step through acquired phases. Click Play to start and Pause to stop."
      ]
    ]
  },
  {
    "title": [
      "运行与编辑",
      "Actions and editing"
    ],
    "rows": [
      [
        "左键主按钮 / 旁边的箭头",
        "Stage button / adjacent arrow",
        "主按钮执行本阶段。箭头先打开计划，查看 Run、Reuse 和 Skip，以及原因。",
        "Click the main button to execute the stage. Click its arrow first to inspect the plan and reasons for Run, Reuse and Skip."
      ],
      [
        "右键动作 / Shift + F10",
        "Right click / Shift + F10",
        "在支持设置的动作上右击，或聚焦后按 Shift+F10。Save 只保存设置，Save and run 保存后执行。",
        "Open settings on a configurable action with a right click or Shift+F10. Save applies settings. Save and run also executes the action."
      ],
      [
        "拖青色中心 / 橙色手柄",
        "Drag the cyan center / orange handle",
        "点 Edit plane 后，拖中心平移切面，拖下方正交切片中的橙色端点旋转。在右栏点 Apply 提交或 Cancel 放弃。",
        "After Edit plane, drag the center to translate. Drag an orange endpoint in a lower orthogonal view to rotate. Commit with Apply or discard with Cancel."
      ],
      [
        "Freehand / Spline / Livewire",
        "Freehand / Spline / Livewire",
        "点 Edit contour 后在测量切片上操作。Freehand 左拖描边，后两者左击添加锚点、双击结束。提交前逐期检查 ROI。",
        "After Edit contour, work in the measurement cut. Left-drag a Freehand stroke. For Spline or Livewire, click anchors and double-click to finish. Check the ROI across phases before committing."
      ]
    ]
  }
];
