handbook.gui({
  "topic": [
    "workspace",
    0,
    "工作区与执行计划",
    "Workspace and execution plan",
    [
      "input"
    ],
    [
      "工作区通用按钮与任务状态",
      "批处理与基本测量 · batch.json"
    ],
    "三个阶段按钮按依赖顺序运行。每项依据输入可用性、已有结果及上游改变被标为 Run、Reuse 或 Skip。检查箭头里的原因，再决定是否重跑。",
    "The three stage buttons run work in dependency order. Inputs, existing outputs and upstream changes determine whether each item is Run, Reuse or Skip. Read the reason in the plan before rerunning.",
    "编辑草稿先提交或取消。修改几何会使相关切面测量过期。Prepare Case 分别复用有效分割和校正场；要替换现有背景校正，请显式选 Regenerate BGC…。",
    "Commit or cancel an edit draft first. Geometry changes can make plane measurements stale. Prepare Case reuses valid segmentation and correction independently. Explicitly choose Regenerate BGC… to replace a valid correction."
  ],
  "settings": {
    "entry": [
      "File → Save Workspace / Open Workspace… · 运行计划位于各阶段主按钮的下拉菜单。",
      "File → Save Workspace / Open Workspace… · Stage plans are available from each stage’s drop-down menu."
    ],
    "options": [
      [
        "Save Workspace",
        "workspace.pingu",
        "`Ctrl+S` 首次默认保存到病例结果目录。之后更新当前工作区文件。",
        "`Ctrl+S` initially suggests the case results folder. Subsequent saves update the current workspace file."
      ],
      [
        "Save Workspace As…",
        "—",
        "`Ctrl+Shift+S` 另选 `.pingu` 路径。后续保存使用新路径。",
        "`Ctrl+Shift+S` selects another `.pingu` path. Subsequent saves use the new path."
      ],
      [
        "Open Workspace…",
        "—",
        "`Ctrl+O` 恢复 `.pingu` 中的病例数据、分割、切面、轮廓、测量和已缓存轨迹。",
        "`Ctrl+O` restores case data, segmentation, planes, contours, measurements and cached trajectories from `.pingu`."
      ],
      [
        "Clear Workspace",
        "—",
        "清空当前病例和撤销历史，丢弃未保存的更改。磁盘上的工作区与导出文件保留。",
        "Clear the loaded case and undo history, discarding unsaved edits. Saved workspaces and exports remain on disk."
      ],
      [
        "Run",
        "Checked",
        "当前阶段需要执行的项目。取消勾选可从本阶段的运行计划中移除。",
        "Steps due to run in this stage. Clear a checkbox to omit that step from the stage plan."
      ],
      [
        "Reuse",
        "Unchecked",
        "沿用当前结果。可勾选的项目允许单独重算。已具备分割和校正时，`Segment & BGC` 锁定为复用。",
        "Keep current results. Check an available row to recompute it. `Segment & BGC` stays locked to reuse when both outputs exist."
      ],
      [
        "Skip",
        "Disabled",
        "当前输入不适用、缺少前置结果或功能已关闭。括号内显示具体原因。",
        "The step is inapplicable, missing a prerequisite or disabled. The reason appears in parentheses."
      ],
      [
        "Rerun Stage",
        "—",
        "忽略手动勾选，重跑本阶段适用步骤。仍保留有效分割和背景场。",
        "Ignore manual selections and rerun eligible stage steps. Valid segmentation and background correction are retained."
      ],
      [
        "Settings…",
        "—",
        "`Save` 保存参数，`Save and run` 随即执行阶段计划，`Restore defaults` 将编辑框恢复到配置默认值。",
        "`Save` stores settings. `Save and run` also executes the stage plan. `Restore defaults` resets the fields to configured defaults."
      ],
      [
        "Analyze case",
        "—",
        "适用于尚无几何结果的新病例。按默认计划完成预处理、中心线、切面和基础测量。自选预处理步骤由 `Prepare Case` 执行。",
        "For new cases without geometry, run default preprocessing, centerlines, planes and basic measurements. `Prepare Case` runs the selected preprocessing steps."
      ]
    ],
    "result": [
      "`.pingu` 保存当前分析状态。报告和视频作为独立文件保留。重新载入输入或重新拟合背景场时仍需访问原始数据。",
      "The `.pingu` file stores the current analysis state. Reports and videos remain separate. Reloading input or refitting background correction requires the original data."
    ],
    "groups": {
      "0": [
        "文件",
        "File"
      ],
      "4": [
        "执行计划",
        "Execution plan"
      ]
    },
    "configs": [
      "batch"
    ],
    "image": "walk/plan",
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
        "保存并恢复工作区",
        "Save and reopen a workspace"
      ],
      "usage": [
        "按 Ctrl+S 保存 .pingu 文件，下次用 Ctrl+O 打开即可恢复切面、轮廓和测量。",
        "Press Ctrl+S to save a .pingu workspace, then Ctrl+O to restore its planes, contours and measurements."
      ],
      "path": "File → Save Workspace / Open Workspace…"
    },
    {
      "options": [
        9
      ],
      "title": [
        "选择分析范围",
        "Choose how far to run"
      ],
      "usage": [
        "新病例用 Analyze case 按默认计划完成基础测量，只执行自选预处理步骤时用 Prepare Case。",
        "For a new case, Analyze case runs through basic measurements. Prepare Case runs the preprocessing steps you select."
      ],
      "path": "Preprocessing → Analyze case"
    },
    {
      "options": [
        4,
        5,
        6
      ],
      "title": [
        "检查阶段计划",
        "Review the stage plan"
      ],
      "usage": [
        "展开阶段主按钮旁的菜单，Run 表示执行，Reuse 表示复用，Skip 旁标明跳过原因。",
        "Open the stage menu to see which steps will run or reuse results and why any step is marked Skip."
      ],
      "path": "Preprocessing → Prepare Case ▾"
    },
    {
      "options": [
        8,
        7
      ],
      "title": [
        "修改设置并重跑阶段",
        "Change settings and rerun a stage"
      ],
      "usage": [
        "在 Settings… 中选 Save and run 执行当前计划，Rerun Stage 会忽略手动勾选。",
        "Choose Save and run in Settings… to execute the current plan. Rerun Stage ignores manual selections."
      ],
      "path": "Preprocessing → Prepare Case ▾ → Settings…"
    },
    {
      "options": [
        3
      ],
      "title": [
        "清空当前工作区",
        "Clear the current workspace"
      ],
      "usage": [
        "清空前先保存尚未提交的工作，磁盘上的工作区和导出文件都会保留。",
        "Save your work before clearing the case. Saved workspaces and exported files remain on disk."
      ],
      "path": "File → Clear Workspace"
    }
  ],
  "figures": {
    "workspace/0": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            159,
            258,
            33,
            "打开工作区",
            "Open a workspace"
          ],
          [
            4,
            189,
            258,
            33,
            "保存当前工作区",
            "Save the workspace"
          ],
          [
            4,
            219,
            258,
            33,
            "另存副本",
            "Save a copy"
          ]
        ]
      ]
    ],
    "workspace/9": [
      [
        "walk/loaded",
        1712,
        972,
        [
          [
            258,
            74,
            151,
            53,
            "自动分析当前病例",
            "Analyze the current case"
          ]
        ]
      ]
    ],
    "workspace/4": [
      [
        "walk/plan",
        525,
        254,
        [
          [
            3,
            4,
            516,
            32,
            "运行本阶段",
            "Run the step"
          ],
          [
            3,
            35,
            516,
            66,
            "跳过不适用的步骤",
            "Skip inapplicable steps"
          ]
        ]
      ]
    ],
    "workspace/8": [
      [
        "walk/plan",
        525,
        254,
        [
          [
            5,
            187,
            515,
            32,
            "重跑阶段",
            "Rerun this stage"
          ],
          [
            5,
            217,
            515,
            33,
            "打开阶段设置",
            "Open settings"
          ]
        ]
      ]
    ],
    "workspace/3": [
      [
        "walk/file-menu",
        267,
        346,
        [
          [
            4,
            279,
            258,
            33,
            "清空当前工作区",
            "Clear workspace"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "Save Workspace",
    "summary": [
      "保存当前病例的分析进度，或打开已有工作区继续分析。",
      "Save progress on the current case or reopen a saved workspace."
    ],
    "path": "File → Save Workspace",
    "output": [
      "首次保存时，建议路径为系统文档目录下的 `PINGU/Results/\u003ccase>/workspace.pingu`，其中 case 为病例目录名。",
      "On first save, the suggested path under Documents is `PINGU/Results/\u003ccase>/workspace.pingu`, where case is the name of the case folder."
    ],
    "params": [
      [
        "保存工作区",
        "action",
        ""
      ],
      [
        "工作区另存为",
        "action",
        ""
      ],
      [
        "打开工作区",
        "action",
        ""
      ],
      [
        "清空工作区",
        "action",
        ""
      ],
      [
        "运行",
        "bool",
        ""
      ],
      [
        "复用",
        "bool",
        ""
      ],
      [
        "跳过",
        "display",
        ""
      ],
      [
        "重新运行阶段",
        "action",
        ""
      ],
      [
        "阶段设置",
        "action",
        ""
      ],
      [
        "自动分析",
        "action",
        ""
      ]
    ]
  },
  "methods": [
    {
      "title": [
        "结果复用与重算范围",
        "Reuse and invalidation"
      ],
      "body": [
        "工作区串联输入、分割、几何和分期测量。改动切面中心或法向后，该面原有的 ROI 与测量要按新几何复核。重跑前打开阶段计划，找出依赖发生变化的步骤，然后在测量面板核对结果是否已更新。",
        "The workspace connects inputs, segmentation, geometry and phase-resolved measurements. Moving a plane center or changing its normal changes where its ROI and velocity are sampled. Inspect the stage plan for affected dependencies and check that the measurements update for that plane."
      ]
    }
  ]
});
