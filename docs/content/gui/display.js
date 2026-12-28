handbook.gui({
  "topic": [
    "display",
    4,
    "切片与三维显示",
    "Slices and 3D display",
    [
      "input"
    ],
    [
      "Browser、时间轴、2D 和 3D 显示按钮",
      "窗口外观 · ui.json",
      "渲染样式 · render_style.json",
      "色条 · colorbar.json"
    ],
    "Content 选择用于当前切片的标量。选中切面后 Through-plane Flow 显示 v·n。3D Render 可把同一数据源作为体、最大强度投影或正交切片显示。Browser 的可见性、色图、窗宽窗位和色条分别作用于所选对象。",
    "Content selects the scalar sampled on the current slice. With a plane selected, Through-plane Flow displays v·n. 3D Render can show a volume, maximum-intensity projection or orthogonal cuts of the same source. Browser visibility, colormap, window/level and colorbar controls belong to the selected object.",
    "比较不同期相时可固定颜色范围；标签用离散色表，连续物理量用有单位的色条。切面材质、轮廓外框或管径的显示变化不会改变解剖 ROI。",
    "Fix the color range for comparisons across phases. Labels use a categorical palette and continuous fields use a legend with units. Plane materials, marker outlines and rendered tube diameter do not change the measured ROI."
  ],
  "settings": {
    "entry": [
      "Content / Display / 3D Render · Browser → Appearance",
      "Content / Display / 3D Render · Browser → Appearance"
    ],
    "options": [
      [
        "Content",
        "Magnitude",
        "`Magnitude` 显示幅度，`PC-MRA` 显示相位对比血管造影图，`Speed (cm/s)` 显示速率。`Flow LR (cm/s)`、`Flow AP (cm/s)` 和 `Flow FH (cm/s)` 显示有符号的速度分量。选中切面后，`Through-plane Flow (cm/s)` 显示法向速度。",
        "Choose `Magnitude` for signal magnitude, `PC-MRA` for the phase-contrast angiogram or `Speed (cm/s)` for speed. The signed velocity components are `Flow LR (cm/s)`, `Flow AP (cm/s)` and `Flow FH (cm/s)`. With a plane selected, `Through-plane Flow (cm/s)` shows velocity along its normal."
      ],
      [
        "Display → Image → Range",
        "Auto per slice",
        "`Auto per slice` 逐层调整显示范围，`Auto current phase` 使用当前时相的范围，`Lock across phases` 固定全周期范围，`Manual` 用于手动指定上下限。",
        "`Auto per slice` scales each slice independently. `Auto current phase` uses the range of the current phase. `Lock across phases` keeps one range for the full cycle. Choose `Manual` to enter the lower and upper limits."
      ],
      [
        "Colormap / Interpolation",
        "Content default / Nearest",
        "色图按数据源保存。`Nearest` 取最近体素，`Linear` 在相邻体素间插值。",
        "Colormaps are remembered per content source. `Nearest` samples the closest voxel. `Linear` interpolates between neighbors."
      ],
      [
        "Seg / Noise mask",
        "On / Off",
        "`Seg` 叠加分割，在 `Display → Overlays` 选填充、边界或两者并指定标签。`Noise mask` 标出 PC-MRA 渲染掩膜剔除的区域。",
        "`Seg` overlays the segmentation. In `Display → Overlays` choose fill, boundary or both and specify labels. `Noise mask` highlights areas excluded from PC-MRA rendering."
      ],
      [
        "3D Render → Render",
        "Volume",
        "`Volume` 合成体绘制，`Maximum intensity` 显示最大强度投影，`Orthogonal planes` 按 LR、AP、FH 分别开关和移动切片。",
        "`Volume` composites a volume. `Maximum intensity` projects peak intensity. `Orthogonal planes` lets you show and position LR, AP and FH slices independently."
      ],
      [
        "Cutoff / Volume shading",
        "0.05 / Off",
        "低于归一化阈值的体素透明。`Volume shading` 为体绘制添加光照。",
        "Voxels below the normalized cutoff become transparent. `Volume shading` adds lighting to the volume."
      ],
      [
        "Planes / Paths / Traces",
        "—",
        "分别切换全部切面、中心线路径和粒子路径线。Browser 中的眼睛图标控制单个对象。",
        "Toggle all planes, centerline paths or particle pathlines. Use the eye beside a Browser item to toggle one object."
      ],
      [
        "Browser → … → Focus active group / Selection on top",
        "On / Off",
        "聚焦时只显示当前血管组的切面并淡化其他血管。`Selection on top` 将所选图层置于前景。",
        "Focusing shows planes for the active group and dims other vessels. `Selection on top` brings the selected layer to the foreground."
      ],
      [
        "Appearance → Color / Colormap / Show colorbar",
        "Per layer",
        "`Color` 设置纯色，`Colormap` 将标量映射为颜色。`Show colorbar` 开关色条，`Layout…` 调整色条位置、大小和字号。",
        "Use `Color` for a solid layer and `Colormap` for scalar values. Toggle `Show colorbar` and use `Layout…` to set its position, dimensions and font sizes."
      ],
      [
        "Size / Fit lumen / Size from mean mask",
        "24 mm / Off / On (review)",
        "默认圆环可按全周期平均掩膜确定稳定大小。`Fit lumen` 随管腔调整。手动改 `Size` 会关闭两项自动调整并统一外框大小。",
        "The default ring uses the mean mask for a stable size across phases. `Fit lumen` follows the lumen. Editing `Size` sets a fixed outline for all planes and disables both automatic options."
      ],
      [
        "Show inner contour / Only selected plane",
        "Off / Off",
        "前者在切面外框内显示轮廓，后者仅显示选中切面。按 `Ctrl` 单击可多选。",
        "Show the contour inside the plane outline or restrict the view to selected planes. `Ctrl`-click to select several."
      ],
      [
        "Icon / Material / Size",
        "Penguin / Matte / 100%",
        "右击三维方向标记切换图标、内置材质和 50%–200% 缩放。`Import mesh...` 加载自定义模型。`Reset directions` 恢复显示方向 `RL / AP / FH`。",
        "Right-click the 3D orientation marker to change its icon, built-in finish or scale (50–200%). `Import mesh...` loads a custom model. `Reset directions` restores `RL / AP / FH` for display."
      ]
    ],
    "result": [
      "滚轮切换切片，底部时间轴切换时相。图层可见性、颜色、外框和方向标记只影响显示，不改变测量 ROI、原始数据或速度通道。",
      "Scroll to change slice and use the bottom timeline to change phase. Layer visibility, colors, outlines and orientation markers leave the measurement ROI, source data and velocity channels unchanged."
    ],
    "groups": {
      "0": [
        "切片与体渲染",
        "Slices and volume rendering"
      ],
      "6": [
        "对象与外观",
        "Objects and appearance"
      ]
    },
    "configs": [
      "ui",
      "render_style",
      "colorbar"
    ],
    "image": "walk/loaded",
    "links": [
      "flow",
      "stream"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1,
        2,
        3
      ],
      "title": [
        "调整切片显示",
        "Adjust slice display"
      ],
      "usage": [
        "在 Content 选择要查看的数据，将 Display → Image → Range 设为 Lock across phases。",
        "Select the data in Content and set Display → Image → Range to Lock across phases."
      ],
      "path": "Content / Display → Image"
    },
    {
      "options": [
        4,
        5
      ],
      "title": [
        "切换三维渲染方式",
        "Change the 3D rendering mode"
      ],
      "usage": [
        "在 3D Render → Render 中选 Orthogonal planes，分别显示或移动 LR、AP、FH 三个方向的切片。",
        "Choose Orthogonal planes under 3D Render → Render to show and move the LR, AP and FH slices independently."
      ],
      "path": "3D Render"
    },
    {
      "options": [
        6,
        7,
        8
      ],
      "title": [
        "突出目标血管和图层",
        "Highlight a vessel or layer"
      ],
      "usage": [
        "在 Browser 中打开 Focus active group 淡化其他血管，需要时再打开 Selection on top 将所选图层置于前景。",
        "Enable Focus active group in Browser to dim other vessels and turn on Selection on top to bring the selected layer forward."
      ],
      "path": "Browser → Appearance"
    },
    {
      "options": [
        9,
        10
      ],
      "title": [
        "核对切面轮廓",
        "Inspect the plane contour"
      ],
      "usage": [
        "打开 Show inner contour 查看外框内的真实轮廓，修改 Size 只会改变外框大小。",
        "Enable Show inner contour to see the measurement contour inside the frame, whose size you can adjust independently with Size."
      ],
      "path": "Measurements"
    },
    {
      "options": [
        11
      ],
      "title": [
        "调整方向标记",
        "Customize the orientation marker"
      ],
      "usage": [
        "右击方向标记，用 Icon 切换图标，再用 Material 和 Size 调整材质与大小。",
        "Right-click the orientation marker to change Icon, then adjust Material and Size."
      ],
      "path": "Icon / Material / Size"
    }
  ],
  "figures": {
    "display/0": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            264,
            127,
            388,
            42,
            "选择切片内容",
            "Choose slice content"
          ],
          [
            265,
            165,
            268,
            30,
            "切换分割及噪声掩膜",
            "Toggle masks"
          ]
        ]
      ],
      [
        "gui/disp0",
        500,
        350,
        [
          [
            8,
            124,
            484,
            33,
            "设定显示范围",
            "Set image range"
          ],
          [
            8,
            89,
            484,
            33,
            "切换色图",
            "Choose colormap"
          ],
          [
            8,
            235,
            484,
            33,
            "选择切片插值",
            "Select interpolation"
          ]
        ]
      ]
    ],
    "display/4": [
      [
        "gui/volume",
        440,
        360,
        [
          [
            8,
            24,
            424,
            33,
            "选择三维渲染方式",
            "Choose rendering mode"
          ],
          [
            8,
            233,
            424,
            39,
            "设置透明阈值",
            "Set cutoff"
          ],
          [
            7,
            274,
            426,
            22,
            "启用体绘制光照",
            "Enable volume shading"
          ]
        ]
      ]
    ],
    "display/6": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            5,
            122,
            247,
            46,
            "切换对象列表",
            "Switch object lists"
          ],
          [
            25,
            201,
            218,
            32,
            "选择目标图层",
            "Select a layer"
          ],
          [
            1292,
            136,
            385,
            159,
            "调颜色和透明度",
            "Adjust color and opacity"
          ]
        ]
      ]
    ],
    "display/9": [
      [
        "walk/wave",
        1712,
        972,
        [
          [
            1309,
            766,
            366,
            44,
            "设定切面尺寸",
            "Set plane size"
          ],
          [
            1311,
            806,
            355,
            28,
            "显示轮廓或使用平均掩膜",
            "Show contour or use mean mask"
          ],
          [
            1311,
            867,
            310,
            32,
            "仅显示当前切面",
            "Show selected plane only"
          ]
        ]
      ]
    ],
    "display/11": [
      [
        "gui/icon",
        148,
        224,
        [
          [
            4,
            4,
            140,
            34,
            "更换方向图标",
            "Choose the icon"
          ],
          [
            4,
            34,
            140,
            34,
            "选择材质",
            "Choose material"
          ],
          [
            4,
            64,
            140,
            34,
            "调整大小",
            "Adjust size"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Content / Display / 3D Render",
    "summary": [
      "选择切片内容、图层和三维显示方式。",
      "Choose slice content, visible layers and 3D rendering."
    ],
    "path": "Content / Display / 3D Render · Browser → Appearance",
    "output": [
      "更新切片和三维视图，保留原始数据与测量轮廓。",
      "Updates the slice and 3D views while preserving input data and measurement contours."
    ],
    "params": [
      [
        "图像内容",
        "enum",
        ""
      ],
      [
        "显示范围",
        "enum",
        ""
      ],
      [
        "色图与插值",
        "enum / enum",
        ""
      ],
      [
        "分割与噪声掩膜",
        "bool / bool",
        ""
      ],
      [
        "三维渲染方式",
        "enum",
        ""
      ],
      [
        "透明阈值与光照",
        "float / bool",
        ""
      ],
      [
        "切面、路径与轨迹可见性",
        "bool × 3",
        ""
      ],
      [
        "聚焦血管组与选中项置顶",
        "bool / bool",
        ""
      ],
      [
        "颜色、色图与色条",
        "str / enum / bool",
        ""
      ],
      [
        "外框尺寸、管腔适配与平均掩膜",
        "float / bool / bool",
        ""
      ],
      [
        "内部轮廓与仅显示选中切面",
        "bool / bool",
        ""
      ],
      [
        "方向图标、材质与缩放",
        "enum / enum / int",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "窗宽与窗位",
        "Window width and level"
      ],
      "body": [
        "窗宽 WW 与窗位 WL 给出灰阶区间的宽度和中心。缩小 WW 能突出该范围内较小的信号差，但也会使更多像素达到黑或白。比较同层调窗时固定层号和心动期，比较相邻层时固定窗宽窗位。",
        "Window width (WW) gives the width of the grayscale interval and window level (WL) its midpoint. Narrowing WW makes small differences inside that range more visible and clips more pixels to black or white. Hold slice and phase fixed to compare windowing. Hold WW and WL fixed to compare slices."
      ],
      "formula": "low = WL − WW/2     ·     high = WL + WW/2"
    }
  ]
});
