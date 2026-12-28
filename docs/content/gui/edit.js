handbook.gui({
  "topic": [
    "edit",
    2,
    "切面与轮廓编辑",
    "Plane and contour editing",
    [
      "placement"
    ],
    [
      "手工放置切面、移动、旋转和改测量方向",
      "Edit contour：逐期描画、跟踪和提交 ROI"
    ],
    "切面由中心和非零法向确定。平移或旋转改变采样位置及速度投影。Freehand 修改轮廓，Spline 从锚点构造平滑曲线，Livewire 沿图像边界寻径。All phases 复制同一轮廓，Track phases 利用幅度图像跟踪形变，并保留手工标记期。",
    "A center and nonzero normal define a plane. Translation and rotation change its sampling location and projected velocity. Freehand edits the boundary, Spline interpolates anchors and Livewire follows image edges. All phases copies a polygon. Track phases uses magnitude images to follow deformation and preserves manual phases.",
    "先在目标期修正轮廓，逐期查看 ROI 是否漏出血管或碰到邻近结构，最后点 Apply 提交切面草稿。Flip normal 会反转有符号流量的正向。",
    "Edit at the intended phase and review the ROI throughout the cycle for leakage or adjacent anatomy. Click Apply to commit the plane draft. Flip normal reverses the positive direction of signed flow."
  ],
  "settings": {
    "entry": [
      "Browser → 右击切面 → Edit Plane · 展开 Adjust plane 调整几何，收起后编辑轮廓。",
      "Browser → Right-click a plane → Edit Plane · Expand Adjust plane for geometry and collapse it for contour editing."
    ],
    "options": [
      [
        "+ Add plane / Normal offset",
        "After previous plane / 15 mm",
        "沿选中切面的法向平移并沿用其朝向。未选中时用最后一张，尚无切面时从光标处开始。",
        "Offset along the selected plane’s normal and keep its orientation. With no selection, use the last plane. With no planes, start at the cursor."
      ],
      [
        "At cursor / On selected path",
        "—",
        "前者在光标处新建自由切面，初始法向为 FH。后者把光标投影到选中中心线，用该点切线作为法向。",
        "Create a free plane at the cursor with an initial FH normal, or project the cursor onto the selected path and use its tangent as the normal."
      ],
      [
        "At coordinates… → Coordinates",
        "Local (mm)",
        "输入 LR、AP、FH 三个坐标。`Local (mm)` 相对图像原点，`World (mm)` 包含原点偏移。点 `Preview` 后可继续调整。",
        "Enter LR, AP and FH coordinates. `Local (mm)` uses the image origin. `World (mm)` includes the origin offset. Click `Preview` to adjust the draft."
      ],
      [
        "Center LR / AP / FH (mm) · Normal LR / AP / FH",
        "—",
        "中心用局部毫米坐标，非零法向会归一化。拖动青色手柄平移，在二维参考切片拖动橙色端点旋转。",
        "Enter the local center in mm and a nonzero normal, which is normalized on apply. Drag cyan handles to translate or orange tips on the 2D reference slices to rotate."
      ],
      [
        "Locked to path / Snap to centerline",
        "Off when editing",
        "仅关联路径的切面可用。锁定后按路径弧长（mm）移动中心，沿路径新建时默认锁定。`Snap to centerline` 将中心投影回路径并锁定。",
        "Available for path-linked planes. Lock to move the center by arc length in mm. New path-linked planes start locked. `Snap to centerline` projects the center onto the path and locks it."
      ],
      [
        "Flip normal / Reverse Positive Flow Direction",
        "—",
        "`Flip normal` 反转草稿的几何法向。右键菜单的 `Reverse Positive Flow Direction` 保留切面几何，反转正向流量定义并重算。",
        "`Flip normal` reverses the draft’s geometric normal. The context action `Reverse Positive Flow Direction` keeps the geometry, reverses the forward-flow convention and recalculates."
      ],
      [
        "Edit contour → Contour tools",
        "Freehand",
        "`Freehand` 拖动画线，`Spline` 在锚点间插值，`Livewire` 沿图像边缘寻径。后两种单击添加锚点，点回首点闭合。",
        "Drag to draw with `Freehand`. `Spline` interpolates anchors and `Livewire` follows image edges. For both, click to add anchors and click the first one to close."
      ],
      [
        "Current phase / All phases",
        "All phases",
        "`Current phase` 只修改当前时相，缺失时相可能复用该轮廓。`All phases` 将同一轮廓复制到该切面的所有时相。",
        "`Current phase` edits one phase. Missing phases may reuse its contour. `All phases` copies the same contour to every phase of this plane."
      ],
      [
        "Track phases",
        "—",
        "从闭合的参考轮廓出发，利用逐时相幅度图跟踪形变，保留单独手工编辑的时相。至少需要两个时相。",
        "Track a closed reference contour through the magnitude images while preserving individually edited phases. Requires at least two phases."
      ],
      [
        "Undo / Redo / Reset contour / Reset draft",
        "—",
        "撤销或重做编辑。`Reset contour` 清除选定时相范围内的轮廓修改，`Reset draft` 恢复本次编辑开始时的切面。",
        "Undo or redo edits. `Reset contour` removes contour edits in the selected phase scope. `Reset draft` restores the plane as it was when editing began."
      ]
    ],
    "result": [
      "Apply 提交草稿并更新该切面的测量，Cancel / Esc 放弃草稿。中心和法向对整个心动周期生效，时相范围只控制轮廓修改。",
      "Apply commits the draft and updates that plane’s measurements. Cancel / Esc discards it. The center and normal apply to the entire cycle. Phase scope affects contour edits only."
    ],
    "groups": {
      "0": [
        "中心与法向",
        "Center and orientation"
      ],
      "6": [
        "轮廓与时相",
        "Contours and phases"
      ]
    },
    "configs": [
      "planes"
    ],
    "image": "walk/manual-adjust",
    "links": [
      "flow"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1,
        2
      ],
      "title": [
        "手动添加切面",
        "Add a plane manually"
      ],
      "usage": [
        "选中目标路径，把光标移到目标位置，选择 `On selected path`。切面中心投影到路径上，法向取该处切线。",
        "Select the path, move the cursor to the desired location and choose `On selected path`. The center projects onto the path and its local tangent defines the plane normal."
      ],
      "path": "Planes & Measurements → + Add plane"
    },
    {
      "options": [
        3,
        4
      ],
      "title": [
        "调整中心与朝向",
        "Adjust center and orientation"
      ],
      "usage": [
        "对已关联路径的切面，展开 `Adjust plane`，点 `Snap to centerline` 后沿弧长移动。中心和法向的改动作用于整个心动周期。",
        "For a linked plane, expand `Adjust plane`, choose `Snap to centerline` and move along the path by arc length. Center and normal changes apply to the whole cardiac cycle."
      ],
      "path": "Measurements → Adjust plane"
    },
    {
      "options": [
        5
      ],
      "title": [
        "切换流量正方向",
        "Change the positive flow direction"
      ],
      "usage": [
        "右击切面，选择 `Reverse Positive Flow Direction` 可保留几何并重算流量。`Flip normal` 会反转草稿的法向。",
        "Right-click the plane and select `Reverse Positive Flow Direction` to recalculate flow with the geometry unchanged. `Flip normal` reverses the draft plane normal."
      ],
      "path": "Browser → Reverse Positive Flow Direction"
    },
    {
      "options": [
        6,
        7,
        8
      ],
      "title": [
        "编辑逐期轮廓",
        "Edit contours by phase"
      ],
      "usage": [
        "收起 `Adjust plane`，选 `Current phase` 修改当前轮廓。要跟踪运动，先闭合参考轮廓再点 `Track phases`。默认的 `All phases` 会将同一轮廓复制到所有时相。",
        "Collapse `Adjust plane` and select `Current phase` for a single edit. To track motion, close the reference contour and choose `Track phases`. The default `All phases` copies one contour to every phase."
      ],
      "path": "Measurements → Edit contour"
    },
    {
      "options": [
        9
      ],
      "title": [
        "撤销或提交修改",
        "Undo or commit edits"
      ],
      "usage": [
        "按 `Esc` 退出并放弃修改。若要回到编辑起点继续调整，点 `Reset draft`。确认后点 `Apply` 更新测量。",
        "Press `Esc` to leave without saving. Choose `Reset draft` to start over in the editor, then `Apply` to commit the draft and update measurements."
      ],
      "path": "Measurements → Edit contour"
    }
  ],
  "figures": {
    "edit/0": [
      [
        "walk/add-menu",
        290,
        187,
        [
          [
            4,
            34,
            282,
            65,
            "在光标或所选路径上添加",
            "Add at cursor or selected path"
          ],
          [
            4,
            97,
            282,
            30,
            "按坐标添加",
            "Add at coordinates"
          ],
          [
            6,
            131,
            278,
            51,
            "设置法向偏移",
            "Set normal offset"
          ]
        ]
      ]
    ],
    "edit/3": [
      [
        "walk/manual-adjust",
        1712,
        972,
        [
          [
            1287,
            274,
            397,
            134,
            "调整中心和法向",
            "Adjust center and normal"
          ],
          [
            512,
            395,
            53,
            52,
            "拖动切面中心",
            "Drag the center"
          ],
          [
            1287,
            155,
            203,
            52,
            "应用修改",
            "Apply the edit"
          ]
        ]
      ]
    ],
    "edit/5": [
      [
        "gui/pmenu",
        304,
        316,
        [
          [
            4,
            96,
            296,
            34,
            "反转正流方向",
            "Reverse positive flow"
          ]
        ]
      ]
    ],
    "edit/6": [
      [
        "gui/roi",
        455,
        270,
        [
          [
            1,
            1,
            102,
            38,
            "进入轮廓编辑",
            "Open contour editing"
          ],
          [
            1,
            84,
            453,
            67,
            "选择应用时相",
            "Choose phase scope"
          ],
          [
            75,
            196,
            303,
            33,
            "选择画笔工具",
            "Choose drawing tool"
          ],
          [
            270,
            231,
            108,
            38,
            "跟踪其他时相",
            "Track across phases"
          ]
        ]
      ]
    ],
    "edit/9": [
      [
        "gui/roi",
        455,
        270,
        [
          [
            1,
            41,
            123,
            41,
            "撤销或重做",
            "Undo or redo"
          ],
          [
            75,
            231,
            116,
            38,
            "重置轮廓",
            "Reset contour"
          ]
        ]
      ],
      [
        "walk/manual-adjust",
        1712,
        972,
        [
          [
            1286,
            156,
            399,
            53,
            "提交或丢弃切面修改",
            "Apply or discard plane changes"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Edit Plane",
    "summary": [
      "调整切面中心、法向和逐期测量轮廓。",
      "Edit a plane’s center, normal and phase-specific contours."
    ],
    "path": "Browser → Right-click a plane → Edit Plane",
    "output": [
      "点 Apply 提交修改并更新该切面的测量。",
      "Apply commits the edits and updates measurements on the selected plane."
    ],
    "params": [
      [
        "新建切面与法向偏移",
        "action / float",
        ""
      ],
      [
        "在光标或选中路径上新建",
        "action",
        ""
      ],
      [
        "手动输入坐标系",
        "enum",
        "manual_plane_coordinates"
      ],
      [
        "切面中心与法向",
        "float / float",
        "manual_planes"
      ],
      [
        "锁定路径与吸附中心线",
        "bool / action",
        ""
      ],
      [
        "翻转法向或反转流量正向",
        "action",
        ""
      ],
      [
        "轮廓工具",
        "enum",
        ""
      ],
      [
        "轮廓作用时相",
        "enum",
        ""
      ],
      [
        "跨时相跟踪",
        "action",
        ""
      ],
      [
        "撤销、重做与重置",
        "action",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "轮廓传播与逐期复核",
        "Contour propagation and review"
      ],
      "body": [
        "先在基准期沿血管边缘修正轮廓，再决定把同一多边形复制到其他期，还是用幅度信息跟踪运动。两种操作在搏动或位移明显的血管上会得到不同的逐期面积。复核面积变化时，先回到异常期的切片，检查轮廓是否包含邻近血管。",
        "Correct a reference-phase boundary before choosing between copying a polygon to other phases and tracking motion in magnitude images. These operations can give different phase areas in a moving or pulsating vessel. When area changes abruptly, inspect the original phase and check for inclusion of an adjacent vessel."
      ]
    }
  ]
});
