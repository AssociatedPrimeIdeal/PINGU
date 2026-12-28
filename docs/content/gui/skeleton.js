handbook.gui({
  "topic": [
    "skeleton",
    2,
    "骨架与血管图",
    "Skeleton and vessel graph",
    [
      "segment"
    ],
    [
      "骨架、图和中心线怎样检查与修改",
      "骨架与图 · skeleton.json"
    ],
    "时间维上的标签投票与分组为每组构造拓扑掩膜。按设置处理连通分量与形态学，在 1 mm 各向同性网格上提取骨架。图按 6 或 26 邻域连接骨架点，再处理分叉簇、小环和短末梢，提取可排序的血管路径。",
    "Temporal label voting and anatomical grouping produce a topology mask for each group. Component filtering and optional morphology precede skeleton extraction on a 1 mm isotropic grid. A graph connects samples using 6- or 26-neighborhood adjacency, simplifies junction clusters, cleans loops and terminal branches, and extracts ordered paths.",
    "Flow C 沿路径比较速度与路径方向的一致性，按期计算以保留一致的反向流。短分支缺失时先查原标签，再看最小分量体积、连接方式、Flow C 门限与末端边数。手工改图后重新检查关联切面。",
    "Flow C evaluates alignment between velocity and path direction phase by phase, allowing coherent flow reversal. For a missing branch, first inspect the labels, then component volume, connectivity, the Flow C threshold and terminal-edge count. Recheck associated planes after graph edits."
  ],
  "settings": {
    "entry": [
      "Centerline & Planes → Actions → Step parameters → Generate Skeleton / Generate Graph",
      "Centerline & Planes → Actions → Step parameters → Generate Skeleton / Generate Graph"
    ],
    "options": [
      [
        "Skeleton spacing (mm) / 3D segmentation surface",
        "1 mm / Image resolution",
        "骨架网格固定为各向同性 1 mm。表面可用原始图像分辨率或 `1 mm` 网格，仅影响三维显示。",
        "Skeleton extraction uses a fixed isotropic 1 mm grid. The surface uses the image grid or the `1 mm` grid for 3D display only."
      ],
      [
        "Remove small components / Component filter",
        "On / absolute",
        "骨架提取前筛选连通域。`absolute` 按体积，`relative` 按最大连通域的比例，`hybrid` 取两者较高的阈值，`largest` 只保留最大连通域。",
        "Filter components before extraction. `absolute` uses volume, `relative` a fraction of the largest component, `hybrid` the higher threshold and `largest` only the largest component."
      ],
      [
        "Minimum volume (mm³) / Relative minimum ratio",
        "200 mm³ / 0.1",
        "删除低于阈值的连通域。相对阈值默认是最大连通域体积的 10%。",
        "Remove components below the active threshold. The relative threshold defaults to 10% of the largest component volume."
      ],
      [
        "Closing / Opening",
        "Off / Off",
        "闭运算填补小间隙，开运算去除细小突起或细桥。两者都启用时先闭后开。",
        "Closing fills small gaps. Opening removes thin protrusions or bridges. Closing runs first when both are enabled."
      ],
      [
        "Gaussian smoothing / Gaussian σ (vox)",
        "Off / 0.5 vox",
        "对骨架提取用的掩膜做高斯平滑。σ 越大，参与平滑的范围越宽。",
        "Smooth the mask used for skeleton extraction. A larger σ spreads the filter over more voxels."
      ],
      [
        "Skeleton graph connectivity",
        "26",
        "`6` 仅连接共用一个面的相邻体素。`26` 同时连接共棱或共顶点的体素。",
        "`6` connects face neighbors only. `26` also connects edge and corner neighbors."
      ],
      [
        "Simplify compact junction clusters",
        "On",
        "简化分叉附近的冗余连接。`Minimum cluster cycle rank` 默认要求至少 2 个独立环，`Optional cluster extent per axis` 为 0 时不限各轴跨度。",
        "Simplify redundant connections around junctions. `Minimum cluster cycle rank` requires 2 independent cycles by default. An `Optional cluster extent per axis` of 0 removes the axis limits."
      ],
      [
        "Flow C threshold (delete paths below)",
        "0.25",
        "按各时相流速与路径方向的一致性评分，严格低于阈值的有标签路径进入候选删除范围。`0` 关闭此项筛除。",
        "Score alignment of velocity and path direction across phases. Labeled paths scoring strictly below the threshold are candidates for removal. `0` disables this filter."
      ],
      [
        "Protect components and label coverage",
        "On",
        "限制 Flow C 筛除，保持剩余连通域内部连通并保留标签覆盖。末梢或整个冗余连通域仍可能被删除。",
        "Constrain Flow C pruning to preserve connectivity within surviving components and retain label coverage. Terminal arms or entire redundant components may still be removed."
      ],
      [
        "Minimum terminal edge count",
        "10",
        "按图的边数反复修剪末梢。默认删除 1–9 条边的末梢，保留 10 条边及以上的末梢。`0` 或 `1` 关闭修剪。",
        "Prune terminal arms repeatedly by edge count. The default removes arms of 1–9 edges and retains those with at least 10. `0` or `1` disables pruning."
      ],
      [
        "Edit skeleton / Edit graph",
        "—",
        "前者编辑骨架点，后者编辑节点和边。`Connect`（`C`）连接两节点，选边按 `Del` 断开。`Done` 更新中心线，`Cancel` 放弃本次编辑。",
        "Edit skeleton points or graph nodes and edges. Use `Connect` (`C`) to join two nodes, or select an edge and press `Del` to disconnect it. `Done` updates centerlines. `Cancel` discards the session."
      ]
    ],
    "result": [
      "Browser 中按血管组生成 Skeleton、Graph 和 Paths。`graph_hierarchy.json` 记录路径层级。编辑后运行 Place planes 更新切面。",
      "Browser lists Skeleton, Graph and Paths by vessel group. `graph_hierarchy.json` records the path hierarchy. Run Place planes after edits to update the planes."
    ],
    "groups": {
      "0": [
        "骨架提取",
        "Skeleton extraction"
      ],
      "5": [
        "图构建与筛选",
        "Graph construction and filtering"
      ]
    },
    "configs": [
      "skeleton",
      "labels"
    ],
    "image": "aorta-graph-settings",
    "links": [
      "placement",
      "smooth"
    ]
  },
  "sections": [
    {
      "options": [
        0
      ],
      "title": [
        "核对骨架网格",
        "Check the skeleton grid"
      ],
      "usage": [
        "骨架固定在 1 mm 各向同性网格上提取，`3D segmentation surface` 只改变三维显示。",
        "The skeleton uses a fixed 1 mm isotropic grid. `3D segmentation surface` changes only the 3D view."
      ],
      "path": "Centerline & Planes → Generate Skeleton"
    },
    {
      "options": [
        1,
        2,
        3,
        4
      ],
      "title": [
        "清理骨架提取用的掩膜",
        "Clean the mask for skeleton extraction"
      ],
      "usage": [
        "用 `Component filter` 按连通域体积筛选，检查最小目标分支是否仍在。需要填补小间隙时再启用 `Closing`。",
        "Use `Component filter` to filter by component volume and verify that the smallest target branches remain. Enable `Closing` to fill small gaps if needed."
      ],
      "path": "Centerline & Planes → Generate Skeleton"
    },
    {
      "options": [
        5,
        6
      ],
      "title": [
        "设置分叉连接",
        "Set junction connectivity"
      ],
      "usage": [
        "将 `Skeleton graph connectivity` 设为 `26` 可连接共棱或共顶点的体素，设为 `6` 则只连接共面的体素。",
        "Set `Skeleton graph connectivity` to `26` for face, edge and corner neighbors or to `6` for face neighbors alone."
      ],
      "path": "Centerline & Planes → Generate Graph"
    },
    {
      "options": [
        7,
        8,
        9
      ],
      "title": [
        "检查被删的末梢",
        "Check pruned branches"
      ],
      "usage": [
        "检查 `Flow C threshold` 和 `Minimum terminal edge count`。默认修剪少于 10 条边的末梢，可将后者设为 `0` 后重新生成血管图对照。",
        "Check `Flow C threshold` and `Minimum terminal edge count`. The latter removes terminal branches with fewer than 10 edges by default. Set it to `0` and regenerate the graph to compare."
      ],
      "path": "Centerline & Planes → Generate Graph"
    },
    {
      "options": [
        10
      ],
      "title": [
        "手动修正连接",
        "Correct graph connections"
      ],
      "usage": [
        "在 `Edit graph` 中选中两个节点，按 `C` 连接，点 `Done` 更新中心线，再运行 `Place planes`。",
        "Select both nodes in `Edit graph`, press `C`, choose `Done` to update centerlines, then run `Place planes`."
      ],
      "path": "Centerline & Planes → Edit graph"
    }
  ],
  "figures": {
    "skeleton/0": [
      [
        "gui/sk1",
        630,
        445,
        [
          [
            8,
            53,
            614,
            39,
            "核对骨架网格间距",
            "Check skeleton spacing"
          ],
          [
            8,
            94,
            614,
            33,
            "选择三维显示网格",
            "Select the surface grid"
          ]
        ]
      ]
    ],
    "skeleton/1": [
      [
        "gui/sk0",
        630,
        220,
        [
          [
            8,
            51,
            614,
            22,
            "启用小分量清理",
            "Remove small components"
          ]
        ]
      ],
      [
        "gui/sk1",
        630,
        445,
        [
          [
            8,
            129,
            614,
            33,
            "选择过滤方式",
            "Choose component filter"
          ],
          [
            8,
            164,
            614,
            80,
            "设置绝对和相对阈值",
            "Set absolute and relative cutoffs"
          ],
          [
            8,
            246,
            614,
            42,
            "选择闭运算或开运算",
            "Set closing or opening"
          ],
          [
            8,
            294,
            614,
            63,
            "设置高斯平滑",
            "Configure smoothing"
          ]
        ]
      ]
    ],
    "skeleton/5": [
      [
        "gui/graph1",
        750,
        317,
        [
          [
            8,
            53,
            734,
            33,
            "选择骨架邻域",
            "Choose graph connectivity"
          ],
          [
            8,
            86,
            734,
            22,
            "简化紧凑分叉",
            "Simplify junctions"
          ],
          [
            8,
            112,
            734,
            79,
            "限制范围与环路秩",
            "Set extent and cycle rank"
          ]
        ]
      ]
    ],
    "skeleton/7": [
      [
        "gui/graph0",
        750,
        221,
        [
          [
            8,
            53,
            734,
            39,
            "设置 Flow C 阈值",
            "Set the Flow C cutoff"
          ],
          [
            8,
            92,
            734,
            22,
            "保护连通性和标签覆盖",
            "Protect connectivity and label coverage"
          ]
        ]
      ],
      [
        "gui/graph1",
        750,
        317,
        [
          [
            8,
            193,
            734,
            38,
            "按末梢边数修剪",
            "Prune by terminal edge count"
          ]
        ]
      ]
    ],
    "skeleton/10": [
      [
        "walk/planes",
        1712,
        972,
        [
          [
            487,
            83,
            132,
            42,
            "编辑骨架点",
            "Edit skeleton"
          ],
          [
            619,
            83,
            116,
            42,
            "编辑图连接",
            "Edit graph"
          ],
          [
            28,
            343,
            214,
            73,
            "检查图层可见性",
            "Check layer visibility"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Generate Skeleton / Generate Graph",
    "summary": [
      "从血管分割提取骨架，构建血管图和中心线路径。",
      "Extract the vessel skeleton, then build the graph and centerline paths."
    ],
    "path": "Centerline & Planes → Actions → Step parameters → Generate Skeleton / Generate Graph",
    "output": [
      "骨架、血管图和中心线路径。路径层级写入 `graph_hierarchy.json`。",
      "Skeleton, graph and centerline paths. Path hierarchy is saved in `graph_hierarchy.json`."
    ],
    "params": [
      [
        "骨架间距与分割表面分辨率",
        "float / enum",
        ""
      ],
      [
        "小分量清理与筛选方式",
        "bool / enum",
        "remove_small_cc, cc_filter_mode"
      ],
      [
        "最小体积与相对阈值",
        "float / float",
        "min_cc_volume, cc_rel_min_ratio"
      ],
      [
        "闭运算与开运算",
        "bool / bool",
        ""
      ],
      [
        "高斯平滑与标准差",
        "bool / float",
        ""
      ],
      [
        "骨架邻接方式",
        "int",
        "graph_connectivity"
      ],
      [
        "简化分叉节点簇",
        "bool",
        "junction_cluster_enabled"
      ],
      [
        "路径流向一致性阈值",
        "float",
        "cycle_flow_threshold"
      ],
      [
        "保护连通性和标签覆盖",
        "bool",
        "cycle_preserve_connectivity"
      ],
      [
        "末梢最小边数",
        "int",
        "min_edge_points"
      ],
      [
        "编辑骨架与血管图",
        "action",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    graph_connectivity=26,\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "三维细化与图连接",
        "Thinning and graph connectivity"
      ],
      "body": [
        "Lee 三维细化把二值管腔逐步缩到骨架。PINGU 再构建邻接图，把骨架上分叉点之间的样本排序成路径。流向筛选沿路径投影速度，评估血流是否支持该连接。发现分叉消失时，依次对照原分割、骨架与清理后的图，确定分支在哪一步丢失。",
        "Lee’s 3D thinning reduces a binary lumen to a skeleton. PINGU then builds a neighborhood graph and orders the samples between junctions into paths. Its flow-based cleanup projects measured velocities along each candidate connection. If a branch disappears, compare the labeled lumen, skeleton and cleaned graph in sequence to identify the responsible step."
      ]
    }
  ]
});
