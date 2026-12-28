handbook.gui({
  "topic": [
    "placement",
    2,
    "切面布置与复用",
    "Plane placement and reuse",
    [
      "smooth"
    ],
    [
      "自动布面、自定义规则和复用其他病例的坐标",
      "中心线与切面 · planes.json",
      "自定义布面规则字段"
    ],
    "按标签方案先解析解剖连接或血管路径，再沿有效区间按距离或比例定位，取局部中心线切向作为法向。也可按路径等距或固定间距布面。目标标签或参考连接缺失时，查看逐血管的省略原因。",
    "By-label placement resolves an anatomical connection or branch first, then locates each plane by distance or fraction along its eligible interval. The local path tangent sets the normal. Uniform and fixed-spacing layouts are also available. Review per-vessel omission reasons when a label or reference connection is absent.",
    "选择 World 要求两次采集共享配准坐标系；Local 使用局部物理坐标；Relative centerline 要求匹配路径。导入坐标后在目标病例重新确定 ROI 和测量值。",
    "World coordinates require a common registered frame, Local uses local physical coordinates, and Relative centerline requires corresponding paths. Re-evaluate the contour and measurements on the target case."
  ],
  "settings": {
    "entry": [
      "Centerline & Planes → 右击 Place planes → Basic → Placement method。Save and run 替换当前切面。",
      "Centerline & Planes → Right-click Place planes → Basic → Placement method. Save and run replaces the current planes."
    ],
    "options": [
      [
        "Placement method",
        "By label",
        "`By label` 按血管标签执行独立规则。`Uniform`、`Fixed step` 和 `From junction` 对各路径使用同一套参数。`From coordinate file` 复用坐标。",
        "`By label` applies separate rules to each vessel label. `Uniform`, `Fixed step` and `From junction` share settings across paths. `From coordinate file` reuses saved positions."
      ],
      [
        "Plan file",
        "plane_plans/default.json",
        "`Load standard` 恢复标准方案，`Load…` 读取自定义 JSON，`Save…` 导出当前规则。缺少的标签默认停用。命令行用 `--plane-config` 读取同一文件。",
        "`Load standard` restores the supplied plan. `Load…` reads custom JSON and `Save…` exports the rules. Omitted labels are disabled. The CLI reads the same file with `--plane-config`."
      ],
      [
        "Vessel / Planes / Placement",
        "Per label",
        "在 `By label` 表格点 `Edit…` 或双击 `Placement`。`Enable measurements for…` 控制该血管是否布面。连接方案的 `Planes` 由规则决定，如标准 AAO 取 30%、50%、70%。",
        "In `By label`, click `Edit…` or double-click `Placement`. `Enable measurements for…` toggles that vessel. Connection rules determine `Planes`. The standard AAO rule uses 30%, 50% and 70%."
      ],
      [
        "Add placement / Remove selected",
        "—",
        "每行定义一个定位规则，可叠加多行。新增行从 `Label branch` 的 50% 处开始。`Remove selected` 删除所选规则。",
        "Each row defines a placement rule. Add rows to combine rules. A new row starts at 50% of `Label branch`. `Remove selected` deletes the selected rules."
      ],
      [
        "Anchor / Graph query…",
        "Per rule",
        "以标签分支、血管连接、流入或流出分支为锚点。部分血管提供专用连接。`Graph query…` 用 JSON 编辑该行的路径筛选条件。",
        "Anchor to a label branch, a vessel connection, a flow entry or a flow exit. Some vessels offer dedicated connections. `Graph query…` edits the row’s path selection criteria in JSON."
      ],
      [
        "Paths",
        "Per rule",
        "可要求唯一分支、选主分支或逐条布面。其余选项按足头方向跨度、沿足头方向的分支长度或最下方端点筛选。",
        "Require a unique branch, choose the dominant branch or use each eligible branch. Other choices select by foot–head span, length along the foot–head axis or the most inferior endpoint."
      ],
      [
        "Scope / Endpoint",
        "Per rule",
        "`Each component` 对各连通域分别选择，`Whole label` 在整个标签内选择。`Endpoint` 可限定末端，或按患者前、左、右、上、下方筛选候选端点。",
        "`Each component` applies the rule independently to each connected component. `Whole label` applies it across the entire label. Use `Endpoint` to require a terminal point or to select the most anterior, leftmost, rightmost, superior or inferior candidate in patient coordinates."
      ],
      [
        "Fallback",
        "Per connection",
        "连接缺失时，`No fallback` 跳过该位置。支持回退的规则可选 `Use label flow endpoint`，改用标签的流入或流出端。",
        "If a connection is missing, `No fallback` skips the position. Where supported, `Use label flow endpoint` substitutes the label’s flow entry or exit."
      ],
      [
        "Position → Distance (mm)",
        "5 mm (new rule)",
        "`Offset inside label` 从锚点向标签内偏移。`After flow-oriented start` 从流入端向内量，`Before flow-oriented end` 从流出端反向量。单次偏移超过区间长度时取中点。",
        "`Offset inside label` measures inward from the anchor. `After flow-oriented start` measures from the inlet and `Before flow-oriented end` back from the outlet. A single offset longer than the interval uses its midpoint."
      ],
      [
        "Position → Fixed spacing",
        "2 planes / 5 mm (new rule)",
        "`Planes` 指定每条匹配路径的数量，`Distance (mm)` 指定间距。第一张距锚点一个间距，超出区间的位置跳过。",
        "`Planes` sets the count per matched path and `Distance (mm)` the interval. The first plane is one interval from the anchor. Positions beyond the interval are skipped."
      ],
      [
        "Position → Position (%)",
        "50% / 10–90% (new rule)",
        "`Fractions` 接受逗号分隔的百分数。`Random` 取两个界限，每次布面重新抽取一个位置。可从分支起点或按流向确定的起端、末端计量。",
        "`Fractions` accepts comma-separated percentages. `Random` takes two bounds and draws a new position on each run. Measure from the branch start or from the flow-oriented start or end."
      ],
      [
        "Advanced → Filters and smoothing",
        "Inherit",
        "`Inherit` 沿用共享设置。逐标签可覆盖 `Branch support`、视野边界记录和路径平滑参数，其他标签不受影响。",
        "`Inherit` uses shared settings. Override `Branch support`, field-of-view contact recording or path smoothing for this label only."
      ],
      [
        "Show layout controls → Layout / Flow roots",
        "Connections / path plan",
        "右击标签表展开布局列。改用普通布局后，`Inflow roots` 取所有入口，`Outflow roots` 取所有出口。`Planes` 设 `0` 停用该标签，`-1` 放置所有可容纳切面。",
        "Right-click the label table to show layout columns. For other layouts, `Inflow roots` uses all entries and `Outflow roots` all exits. Set `Planes` to `0` to disable a label or `-1` for all positions that fit."
      ],
      [
        "Plane count (-1 = all)",
        "3",
        "全局模式按路径计数，接受正整数或 `-1`。`Uniform` 和 `Evenly spaced (legacy)` 在可用区间内等分，单张取中点，`-1` 按毫米间距铺满。",
        "Set a positive count per path or `-1` in global modes. `Uniform` and `Evenly spaced (legacy)` span the usable interval. One plane uses its midpoint and `-1` fills it at the specified mm spacing."
      ],
      [
        "Start distance (mm) / End distance (mm)",
        "0 mm / 0 mm",
        "分别从路径起点和终点向内预留距离，限定允许布面的区间。`Fixed spacing (legacy)` 从区间起点按 `Spacing (mm)` 递增。",
        "Reserve a margin at each end of the path to define the usable interval. `Fixed spacing (legacy)` advances from its start by `Spacing (mm)`."
      ],
      [
        "Fixed step → Anchor / Direction",
        "Center / Both sides",
        "以 `Start`、`Center`、`End` 或 `Junction` 定位。可向起点、终点或两侧布面。两侧对称时，奇数张包含锚点，偶数张从两侧半个间距处开始。",
        "Anchor at `Start`, `Center`, `End` or `Junction`. Place toward the start, toward the end or on both sides. Symmetric odd counts include the anchor. Even counts start half a step to either side."
      ],
      [
        "Fixed step → Spacing / Spacing ratio / Spacing (mm)",
        "Fraction of path / 0.25 / 5 mm",
        "`Fraction of path` 用路径长度乘以比例得到间距，`Distance (mm)` 使用固定毫米间距。逐标签改动数量时，2 张重置为 1/3，其他数量重置为 0.3。",
        "`Fraction of path` multiplies path length by the ratio. `Distance (mm)` uses fixed mm spacing. Changing a label’s count resets its ratio to 1/3 for 2 planes or 0.3 otherwise."
      ],
      [
        "From junction → Junction offset (mm) / Spacing (mm)",
        "5 mm / 5 mm",
        "从分叉所在的路径端点向内偏移得到第一张，后续按毫米间距递进。未匹配到分叉时默认以路径终点为参考。",
        "Offset the first plane inward from the path end at the junction, then advance by the mm spacing. If no junction matches, the default reference is the path end."
      ],
      [
        "Segmentation filter",
        "On",
        "全局模式按所属血管标签限制可用路径及切面。关闭后不按标签裁剪路径。",
        "In global modes, restrict paths and sections to their vessel labels. Turning this off skips label-based path trimming."
      ],
      [
        "Record FOV boundary contact / FOV contact fraction",
        "On / 0.25",
        "当切面 ROI 与视野边界的接触长度达到外周长的 25% 时记录证据。达到阈值本身不会删除切面。",
        "Record contact when the field-of-view boundary touches at least 25% of the outer ROI perimeter. Reaching this threshold alone does not remove a plane."
      ],
      [
        "From coordinate file → Plane positions file",
        "—",
        "选择 `plane_positions.json` 复用中心和法向。坐标导入忽略原有轮廓与测量值，在目标病例重算。",
        "Choose `plane_positions.json` to reuse centers and normals. Coordinate import discards source contours and measurements and recalculates on the target case."
      ],
      [
        "Coordinates",
        "World (mm)",
        "`World (mm)` 保持已配准的世界坐标。`Local (mm)` 保持相对各自图像原点的毫米坐标。两者均不会自动配准。",
        "`World (mm)` keeps positions in a shared registered frame. `Local (mm)` keeps mm offsets from each image origin. Neither performs registration."
      ],
      [
        "Coordinates → Relative centerline",
        "—",
        "按血管组及路径序号匹配，在目标中心线上按相对弧长定位，用局部切线重建法向。需要目标中心线，路径顺序不同可能错配。",
        "Match by vessel group and path order. Map the arc-length fraction onto the target centerline and derive the normal from its tangent. Target paths are required and reordered paths may mismatch."
      ],
      [
        "Coordinates → Restore saved results (same case)",
        "—",
        "仅限同一病例的 `planes.json`。恢复切面和已保存的轮廓并重算测量。命令行 `--plane-import-mode` 仅支持前三种坐标映射。",
        "Use this case’s `planes.json` to restore planes and saved contours, then recompute measurements. CLI `--plane-import-mode` supports only the three coordinate mappings above."
      ],
      [
        "Generate Planes…",
        "3 / Even spacing",
        "右击三维路径可单独追加切面。`Advanced Parameters` 默认两端各留 10%。`Even spacing` 等分剩余区间，`Fixed spacing` 从起始边距按指定间距排列。",
        "Right-click a 3D path to append planes. `Advanced Parameters` reserves 10% at each end by default. `Even spacing` spans the remainder. `Fixed spacing` steps from the start margin."
      ]
    ],
    "result": [
      "`plane_qc.json` 记录实际数量和跳过原因。按标签布面需要标签映射或数字标签规则。自动布面后运行 Planes & Measurements → Basic metrics，坐标导入和同病例恢复会自动重算。",
      "`plane_qc.json` records actual counts and skipped positions. By-label placement requires a label map or numeric label rules. Run Planes & Measurements → Basic metrics after automatic placement. Coordinate imports and same-case restores recalculate automatically."
    ],
    "groups": {
      "0": [
        "布面方案",
        "Placement plan"
      ],
      "2": [
        "按标签定位",
        "Label-specific rules"
      ],
      "8": [
        "位置与覆盖",
        "Position and coverage"
      ],
      "13": [
        "全局布局与筛选",
        "Global layout and filtering"
      ],
      "20": [
        "坐标导入与复用",
        "Geometry import and reuse"
      ],
      "24": [
        "单路径追加",
        "Add planes to one path"
      ]
    },
    "configs": [
      "planes"
    ],
    "image": "walk/planes",
    "links": [
      "flow",
      "edit"
    ]
  },
  "sections": [
    {
      "options": [
        0,
        1
      ],
      "title": [
        "选择布面方式",
        "Choose a placement method"
      ],
      "usage": [
        "为不同血管分别设定规则时用 `By label`。统一布面或导入坐标时，在 `Placement method` 中切换。",
        "Use `By label` for vessel-specific rules. Change `Placement method` to apply a shared layout or import coordinates."
      ],
      "path": ""
    },
    {
      "options": [
        2,
        3
      ],
      "title": [
        "设置逐血管规则",
        "Set vessel rules"
      ],
      "usage": [
        "在血管表中双击 `Placement`。每条规则可以独立指定分支和位置。",
        "Double-click `Placement` in the vessel table. Each rule targets a branch and a position."
      ],
      "path": "Place planes → By label → Placement"
    },
    {
      "options": [
        4,
        5,
        6,
        7
      ],
      "title": [
        "选择锚点和分支",
        "Choose anchors and branches"
      ],
      "usage": [
        "先定位血管连接或端点，再选择主分支或全部匹配分支。",
        "Locate a junction or endpoint, then select the main branch or all matching branches."
      ],
      "path": "Place planes → By label → Placement"
    },
    {
      "options": [
        8,
        9,
        10
      ],
      "title": [
        "沿分支指定切面位置",
        "Position planes along a branch"
      ],
      "usage": [
        "标准 AAO 规则从所选分支最靠足侧的端点起，按弧长的 30%、50%、70% 布面。要修改这些比例，在 `Fractions` 中输入用逗号分隔的百分数。",
        "The standard AAO rule places planes at 30%, 50% and 70% of the selected branch’s arc length from its most inferior endpoint. Edit the comma-separated percentages in `Fractions` to change the positions."
      ],
      "path": "Place planes → By label → Placement → Position"
    },
    {
      "options": [
        12,
        11
      ],
      "title": [
        "调整单条血管的布局与平滑",
        "Override layout and smoothing"
      ],
      "usage": [
        "在标签表中右击，选择 `Show layout controls`。单条血管可使用独立的布局和平滑设置。",
        "Right-click the label table and choose `Show layout controls`. A vessel can use its own layout and smoothing settings."
      ],
      "path": "Place planes → By label"
    },
    {
      "options": [
        13,
        14
      ],
      "title": [
        "设置切面数和端点留距",
        "Set counts and margins"
      ],
      "usage": [
        "选择 `Uniform`，在两端留出的区间内均匀布置切面。",
        "Choose `Uniform` to distribute planes between the two margins."
      ],
      "path": "Place planes → Uniform"
    },
    {
      "options": [
        15,
        16,
        17
      ],
      "title": [
        "按步长或分叉布面",
        "Use a step or junction"
      ],
      "usage": [
        "等间距布面选 `Fixed step`。要从分叉处向血管内偏移，选 `From junction`。",
        "Select `Fixed step` for regular spacing or `From junction` to start at an offset from a junction."
      ],
      "path": "Place planes → Fixed step / From junction"
    },
    {
      "options": [
        18,
        19
      ],
      "title": [
        "按标签筛选与检查视野边界",
        "Check labels and FOV limits"
      ],
      "usage": [
        "可按血管标签限制布面范围，也可以记录切面是否接触视野边缘。",
        "Restrict placement by vessel label or record where a plane touches the image boundary."
      ],
      "path": "Place planes → Advanced"
    },
    {
      "options": [
        20,
        21,
        22
      ],
      "title": [
        "导入切面坐标",
        "Import plane positions"
      ],
      "usage": [
        "导入后，在目标病例重新计算测量值。",
        "Recalculate measurements in the target case after import."
      ],
      "path": "Place planes → From coordinate file"
    },
    {
      "options": [
        23
      ],
      "title": [
        "恢复切面和轮廓",
        "Restore planes and contours"
      ],
      "usage": [
        "在原病例中选择 `Restore saved results (same case)`，打开 `planes.json`。",
        "In the original case, choose `Restore saved results (same case)` and open `planes.json`."
      ],
      "path": "Place planes → From coordinate file → Coordinates"
    },
    {
      "options": [
        24
      ],
      "title": [
        "在单条路径上追加切面",
        "Add planes to one path"
      ],
      "usage": [
        "在三维视图中右击目标路径，选择 `Generate Planes…`，可保留已有切面。",
        "Right-click the path in 3D and choose `Generate Planes…` to keep the existing planes."
      ],
      "path": "3D → Generate Planes…"
    }
  ],
  "figures": {
    "placement/0": [
      [
        "gui/plane0",
        800,
        461,
        [
          [
            8,
            53,
            784,
            33,
            "选择布面方式",
            "Choose placement method"
          ],
          [
            8,
            88,
            784,
            41,
            "载入布面规则",
            "Load a plan"
          ]
        ]
      ]
    ],
    "placement/2": [
      [
        "gui/plane0",
        800,
        461,
        [
          [
            20,
            132,
            189,
            70,
            "核对血管和切面数",
            "Check vessel and count"
          ],
          [
            209,
            164,
            71,
            38,
            "编辑此血管的方案",
            "Edit the vessel plan"
          ]
        ]
      ],
      [
        "gui/land",
        1090,
        324,
        [
          [
            9,
            167,
            118,
            41,
            "增加一条规则",
            "Add placement"
          ],
          [
            129,
            167,
            129,
            41,
            "删除选中行",
            "Remove selected"
          ]
        ]
      ]
    ],
    "placement/4": [
      [
        "gui/land",
        1090,
        324,
        [
          [
            35,
            69,
            191,
            33,
            "选择锚点",
            "Choose an anchor"
          ],
          [
            223,
            69,
            238,
            33,
            "选择分支",
            "Select paths"
          ],
          [
            260,
            167,
            113,
            41,
            "编辑连接查询",
            "Edit graph query"
          ]
        ]
      ]
    ],
    "placement/8": [
      [
        "gui/land",
        1090,
        324,
        [
          [
            458,
            69,
            250,
            33,
            "选择位置计算方式",
            "Set position mode"
          ],
          [
            705,
            69,
            374,
            33,
            "输入沿程百分比",
            "Enter positions in percent"
          ]
        ]
      ]
    ],
    "placement/12": [
      [
        "gui/layout",
        1070,
        510,
        [
          [
            337,
            167,
            200,
            33,
            "检查流入端",
            "Check flow roots"
          ],
          [
            534,
            167,
            162,
            33,
            "选择布局",
            "Select layout"
          ]
        ]
      ],
      [
        "gui/landadv",
        900,
        680,
        [
          [
            9,
            342,
            109,
            41,
            "展开血管专属设置",
            "Open vessel settings"
          ],
          [
            8,
            486,
            884,
            33,
            "覆盖共用平滑方式",
            "Override smoothing method"
          ]
        ]
      ]
    ],
    "placement/13": [
      [
        "gui/fixed0",
        800,
        453,
        [
          [
            8,
            88,
            784,
            39,
            "指定切面数",
            "Set plane count"
          ],
          [
            8,
            275,
            784,
            80,
            "在两端预留距离",
            "Leave margins at both ends"
          ]
        ]
      ]
    ],
    "placement/15": [
      [
        "gui/fixed0",
        800,
        453,
        [
          [
            8,
            129,
            784,
            68,
            "选择锚点和方向",
            "Choose anchor and direction"
          ],
          [
            8,
            199,
            784,
            74,
            "按路径比例设置间距",
            "Set fractional spacing"
          ]
        ]
      ],
      [
        "gui/junction0",
        800,
        389,
        [
          [
            8,
            129,
            784,
            39,
            "设置切面间距",
            "Set plane spacing"
          ],
          [
            8,
            170,
            784,
            39,
            "设置分叉偏移",
            "Set junction offset"
          ]
        ]
      ]
    ],
    "placement/18": [
      [
        "gui/fixed1",
        800,
        513,
        [
          [
            8,
            51,
            784,
            22,
            "按分割过滤",
            "Filter by segmentation"
          ],
          [
            8,
            77,
            784,
            63,
            "标记视野边界接触",
            "Record FOV boundary contact"
          ]
        ]
      ]
    ],
    "placement/20": [
      [
        "gui/file0",
        630,
        253,
        [
          [
            8,
            19,
            614,
            33,
            "选择坐标文件模式",
            "Choose coordinate file"
          ],
          [
            8,
            54,
            614,
            41,
            "打开 JSON 文件",
            "Choose a JSON file"
          ],
          [
            8,
            97,
            614,
            33,
            "指定坐标系",
            "Choose coordinates"
          ]
        ]
      ]
    ],
    "placement/23": [
      [
        "gui/restore0",
        630,
        253,
        [
          [
            8,
            54,
            614,
            41,
            "选同一次检查的结果",
            "Select results from the same scan"
          ],
          [
            8,
            97,
            614,
            33,
            "选择恢复已存结果",
            "Restore saved results"
          ]
        ]
      ]
    ],
    "placement/24": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            86,
            126,
            92,
            42,
            "切换到路径列表",
            "Open the Paths tab"
          ],
          [
            23,
            441,
            215,
            86,
            "定位目标路径并右击",
            "Locate and right-click the path"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Place planes",
    "summary": [
      "按血管标签或路径规则布置切面，也可导入已有切面坐标。",
      "Place planes by vessel label or path rule, or import saved coordinates."
    ],
    "path": "Centerline & Planes → Actions → Step parameters → Generate Planes → Basic → Placement method",
    "output": [
      "`plane_positions.json` 保存切面中心和法向，`plane_qc.json` 记录布面数量和跳过原因。",
      "`plane_positions.json` stores plane centers and normals. `plane_qc.json` records plane counts and reasons for skipped placements."
    ],
    "params": [
      [
        "布面方式",
        "enum",
        "plane_mode"
      ],
      [
        "布面方案文件",
        "path",
        "plane_config"
      ],
      [
        "逐血管布面规则",
        "enum / int / action",
        "plane_label_rules"
      ],
      [
        "添加或删除规则",
        "action",
        ""
      ],
      [
        "锚点与路径查询",
        "enum / action",
        ""
      ],
      [
        "分支选择",
        "enum",
        ""
      ],
      [
        "选择范围与端点",
        "enum / enum",
        ""
      ],
      [
        "备用定位方式",
        "enum",
        ""
      ],
      [
        "距锚点的距离",
        "float",
        ""
      ],
      [
        "固定间距与切面数",
        "float / int",
        ""
      ],
      [
        "相对位置",
        "float / str",
        ""
      ],
      [
        "标签筛选与平滑覆盖项",
        "enum / action",
        ""
      ],
      [
        "布局与流入流出根节点",
        "enum / enum",
        ""
      ],
      [
        "每条路径的切面数",
        "int",
        "plane_count"
      ],
      [
        "起点与终点预留距离",
        "float / float",
        "start_dist, end_dist"
      ],
      [
        "固定步长的锚点与方向",
        "enum / enum",
        "plane_anchor, plane_direction"
      ],
      [
        "间距方式、比例与距离",
        "enum / float / float",
        "plane_spacing_mode, plane_spacing_ratio, cross_section_dist"
      ],
      [
        "分叉偏移与间距",
        "float / float",
        "plane_offset_mm, cross_section_dist"
      ],
      [
        "按分割筛选",
        "bool",
        "segmentation_filter"
      ],
      [
        "记录视野边界接触与比例阈值",
        "bool / float",
        "fov_boundary_filter, fov_boundary_max_fraction"
      ],
      [
        "切面坐标文件",
        "path",
        "reuse_planes"
      ],
      [
        "坐标系",
        "enum",
        "plane_import_mode"
      ],
      [
        "中心线相对坐标",
        "enum",
        "plane_import_mode"
      ],
      [
        "恢复同一病例的切面和轮廓",
        "action",
        ""
      ],
      [
        "在选中路径追加切面",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    plane_mode=\"by_label\",\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "中心坐标与法向",
        "Center coordinates and normals"
      ],
      "body": [
        "路径上指定的弧长或相对位置给出中心点，局部切向给出单位法向。对弯曲主动脉，同样的两切面直线距离可对应不同沿程间距。复核时先看两面是否位于目标分支，再检查法向与局部血管轴及轮廓的关系。",
        "Arc length or a relative path position supplies the plane center. The local tangent supplies the unit normal. In a curved aorta, a straight-line separation and the corresponding along-vessel distance can differ. Check the branch first, then inspect the relationship between the normal, local vessel axis and contour."
      ]
    }
  ]
});
