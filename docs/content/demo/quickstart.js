data.quickstart = [
  {
    "GUI": [
      [
        "启动并打开数据",
        "\u003cp>\u003cstrong>Windows 便携版\u003c/strong>　在解压后的文件夹中双击企鹅图标 \u003cstrong>PINGU.exe\u003c/strong>。\u003c/p>\u003cp>\u003cstrong>Python 版\u003c/strong>　在终端激活安装了 PINGU 的环境，运行 \u003ccode>pingu-gui\u003c/code>。\u003c/p>\u003cp>将 \u003ccode>demo_data.h5\u003c/code> 拖入 PINGU 窗口，或点击启动页中央的 \u003cstrong>Open H5…\u003c/strong> 选择文件。\u003c/p>\u003cp>\u003cimg alt=\"启动页中央的 Open H5\" data-walk=\"welcome.png\"/>\u003c/p>"
      ],
      [
        "自动分析",
        "\u003cp>在 \u003cstrong>Preprocessing\u003c/strong> 页，点击左上方蓝色的 \u003cstrong>Analyze case\u003c/strong>。\u003c/p>\u003cp>PINGU 会分割血管、提取中心线、放置切面并计算流量。完成后自动进入 \u003cstrong>Planes &amp; Measurements\u003c/strong>。\u003c/p>\u003cp>\u003cimg alt=\"预处理工具栏左侧的 Analyze case\" data-walk=\"loaded.png\"/>\u003c/p>"
      ],
      [
        "选择切面",
        "\u003cp>在左侧 \u003cstrong>Browser → Planes\u003c/strong> 里展开 \u003cstrong>Aorta &amp; branches → Paths\u003c/strong>，再展开 AAO 分组和路径，点击升主动脉的第一个切面 \u003cstrong>AAO 1\u003c/strong>。\u003c/p>\u003cp>三维视图会高亮对应切面。左侧切片显示管腔轮廓，右侧显示测量结果。\u003c/p>\u003cp>\u003cimg alt=\"左侧选择 AAO 1，中间定位切面，右侧查看测量\" data-walk=\"curve.png\"/>\u003c/p>"
      ],
      [
        "查看流量曲线",
        "\u003cp>在右侧 \u003cstrong>Measurements\u003c/strong> 面板中，将 \u003cstrong>Display\u003c/strong> 设为 \u003cstrong>Plane Curve\u003c/strong>，\u003cstrong>Metric\u003c/strong> 设为 \u003cstrong>Flowrate (mL/s)\u003c/strong>。向下滚动面板查看曲线。\u003c/p>\u003cp>把底部时间轴拖到 \u003cstrong>23/30\u003c/strong>。第 23 期的瞬时流量为 \u003cstrong>334.2 mL/s\u003c/strong>。\u003cstrong>Signed net flow\u003c/strong> 显示每搏净血量，本例为 \u003cstrong>71.28 mL/搏\u003c/strong>。\u003c/p>\u003cp>\u003cimg alt=\"右侧的流量曲线和底部时间轴\" data-walk=\"wave.png\"/>\u003c/p>"
      ],
      [
        "血流可视化",
        "\u003cp>在 \u003cstrong>Planes &amp; Measurements\u003c/strong> 页，流线显示当前时相的速度场，路径线追踪粒子随时间的运动。在左侧选中流线或路径线，右侧 \u003cstrong>Appearance\u003c/strong> 显示相应的外观设置。\u003c/p>\u003ch4>流线\u003c/h4>\u003cp>选 \u003cstrong>Actions → Generate Streamlines\u003c/strong>，在左侧选中 \u003cstrong>Global → streamlines\u003c/strong>。点底部的 \u003cstrong>▶\u003c/strong> 播放，或拖动时间轴。\u003c/p>\u003cp>\u003cimg alt=\"在上方 Actions 菜单中生成流线\" data-walk=\"make-stream.png\"/>\u003c/p>\u003cp>默认在血管分割区域内布点，沿各轴的间距均为该轴体素间距的 3 倍。流线管径为最小体素边长的 0.18 倍。右下角的 Jet 色条表示流速，单位为 m/s。\u003c/p>\u003ch4>路径线\u003c/h4>\u003cp>隐藏 \u003cstrong>Global → streamlines\u003c/strong>。右击 \u003cstrong>AAO 1\u003c/strong>，选 \u003cstrong>Generate Pathlines for This Plane\u003c/strong>。显示 \u003cstrong>AAO 1\u003c/strong>，选中其下的 \u003cstrong>pathline 0\u003c/strong>，点 \u003cstrong>▶\u003c/strong> 播放。\u003c/p>\u003cp>\u003cimg alt=\"隐藏流线，右击 AAO 1 生成路径线\" data-walk=\"make-path.png\"/>\u003c/p>\u003cp>默认在切面的分割区域内按 0.8 mm 间距布点，每个时相释放一批粒子。显示 10% 的起点，天蓝色球形粒子后保留 100 ms 的渐细尾迹。\u003c/p>"
      ],
      [
        "复核结果",
        "\u003cp>选择 \u003cstrong>Review &amp; Export → View QC Report\u003c/strong>。在 \u003cstrong>Overview\u003c/strong> 中选中 \u003cstrong>AAO 1\u003c/strong>，对照流量曲线和管腔轮廓。\u003c/p>\u003cp>\u003cimg alt=\"Review &amp; Export 菜单中的 View QC Report\" data-walk=\"quality.png\"/>\u003c/p>\u003cp>点 \u003cstrong>Open in 3D\u003c/strong>，检查切面在升主动脉上的位置。\u003c/p>\u003cp>\u003cimg alt=\"报告中的 AAO 1 和三维定位入口\" data-walk=\"report.png\"/>\u003c/p>\u003cp>本例的 \u003cstrong>13 个切面\u003c/strong> 各有 30 个时相，\u003cstrong>390 个采样全部有效\u003c/strong>。若有缺项，可在主窗口打开 \u003cstrong>Review &amp; Export → Quick QC\u003c/strong>，点击切面或时相直接定位。\u003c/p>"
      ],
      [
        "保存工作区",
        "\u003cp>如有未提交的编辑，先点 \u003cstrong>Apply\u003c/strong>。选择 \u003cstrong>File → Save Workspace\u003c/strong> 或按 \u003cstrong>Ctrl+S\u003c/strong>，首次保存时可选择位置。默认设置下，本例建议保存到系统“文档”目录中的 \u003ccode>PINGU\\Results\\demo_data\\workspace.pingu\u003c/code>。\u003c/p>\u003cp>\u003cimg alt=\"File 菜单中的 Save Workspace\" data-walk=\"file-menu.png\"/>\u003c/p>\u003cp>\u003cstrong>工作区内保存\u003c/strong>　当前采集的幅度图、速度数据、分割、中心线、切面、轮廓、测量结果、参数和当前时相。\u003c/p>\u003cp>\u003cstrong>另行保留\u003c/strong>　重新载入数据或重跑联合模型时需要原始 H5。报告、视频和单独导出的逐像素数据各自保存。\u003c/p>\u003cp>按 \u003cstrong>Ctrl+O\u003c/strong> 打开工作区继续分析。再次按 \u003cstrong>Ctrl+S\u003c/strong> 写回原文件，按 \u003cstrong>Ctrl+Shift+S\u003c/strong> 另存。实际路径可在 \u003cstrong>Log\u003c/strong> 中查看 \u003cstrong>Workspace saved\u003c/strong> 记录。\u003c/p>"
      ],
      [
        "导出结果",
        "\u003cp>打开顶部 \u003cstrong>Review &amp; Export\u003c/strong> 菜单，选择导出内容和保存位置。\u003c/p>\u003cp>\u003cimg alt=\"主窗口顶部的 Review &amp; Export 菜单\" data-walk=\"review.png\"/>\u003c/p>\u003ctable>\n\u003cthead>\n\u003ctr>\n\u003cth>菜单项\u003c/th>\n\u003cth>导出范围\u003c/th>\n\u003c/tr>\n\u003c/thead>\n\u003ctbody>\n\u003ctr>\n\u003ctd>Analysis Report (HTML)…\u003c/td>\n\u003ctd>另存一份分析报告\u003c/td>\n\u003c/tr>\n\u003ctr>\n\u003ctd>Plane Measurements (JSON)…\u003c/td>\n\u003ctd>所有当前有效的切面测量值\u003c/td>\n\u003c/tr>\n\u003ctr>\n\u003ctd>Plane Coordinates (JSON)…\u003c/td>\n\u003ctd>所选切面的坐标，未选中时导出全部\u003c/td>\n\u003c/tr>\n\u003c/tbody>\n\u003c/table>\u003cp>点 \u003cstrong>Open results folder\u003c/strong> 查看 \u003ccode>plane_metrics.json\u003c/code>。打开过 \u003cstrong>View QC Report\u003c/strong> 后，同一目录中还会有 \u003ccode>analysis_report.html\u003c/code>。\u003cstrong>Settings → Results Folder…\u003c/strong> 可更改后续新打开病例的结果根目录。\u003ca href=\"#doc/user-outputs\">输出文件\u003c/a>\u003c/p>"
      ]
    ],
    "Manual": [
      [
        "添加切面",
        "\u003cp>选中 \u003cstrong>AAO 1\u003c/strong>，打开左上角的 \u003cstrong>+ Add plane\u003c/strong> 菜单，选择 \u003cstrong>After previous plane\u003c/strong>。新切面默认沿法向偏移 15 mm。\u003c/p>\u003cp>\u003cimg alt=\"左上角的添加切面菜单\" data-walk=\"add-menu.png\"/>\u003c/p>"
      ],
      [
        "调整切面",
        "\u003cp>展开右侧 \u003cstrong>Adjust plane\u003c/strong>。在切片上拖动青色手柄移动中心，拖动橙色端点旋转切面。也可在右侧直接输入中心坐标和法向分量。\u003c/p>\u003cp>\u003cimg alt=\"右侧展开 Adjust plane\" data-walk=\"manual-draft.png\"/>\u003c/p>\u003cp>\u003cimg alt=\"切片手柄和右侧的切面调整区域\" data-walk=\"manual-adjust.png\"/>\u003c/p>"
      ],
      [
        "提交修改",
        "\u003cp>点击右侧 \u003cstrong>Apply\u003c/strong>，在左侧选中 \u003cstrong>AAO 4\u003c/strong> 查看新切面的流量曲线。本例此时共有 14 个切面。按 \u003cstrong>Ctrl+S\u003c/strong> 保存修改。\u003c/p>\u003cp>\u003cimg alt=\"左侧新增的 AAO 4 和右侧测量结果\" data-walk=\"manual-result.png\"/>\u003c/p>"
      ]
    ],
    "CLI": [
      [
        "运行示例",
        "\u003cp>在 \u003ccode>demo_data.h5\u003c/code> 所在目录运行以下命令。\u003ccode>--no-cache-write\u003c/code> 可保持输入文件不变。\u003c/p>\u003cpre>\u003ccode class=\"language-bash\">pingu-run run demo_data.h5 --no-cache-write --output-dir results\n\u003c/code>\u003c/pre>"
      ],
      [
        "查看输出",
        "\u003cp>打开 \u003ccode>results/demo_data/analysis_report.html\u003c/code>。在 \u003cstrong>Overview\u003c/strong> 中选中 \u003cstrong>AAO 1\u003c/strong>，查看流量曲线。\u003c/p>\u003cp>同目录下的 \u003ccode>plane_metrics.json\u003c/code> 保存测量值，\u003ccode>plane_positions.json\u003c/code> 保存切面坐标。\u003ca href=\"#doc/user-cli\">命令行用法\u003c/a>\u003c/p>"
      ]
    ]
  },
  {
    "GUI": [
      [
        "Open the demo",
        "\u003cp>\u003cstrong>Windows\u003c/strong>　In the extracted portable folder, double-click \u003cstrong>PINGU.exe\u003c/strong> (penguin icon).\u003c/p>\u003cp>\u003cstrong>Python\u003c/strong>　In a terminal with the PINGU environment activated, run \u003ccode>pingu-gui\u003c/code>.\u003c/p>\u003cp>Drag \u003ccode>demo_data.h5\u003c/code> into the PINGU window, or click \u003cstrong>Open H5…\u003c/strong> in the center of the start screen.\u003c/p>\u003cp>\u003cimg alt=\"Open H5 on the start screen\" data-walk=\"welcome.png\"/>\u003c/p>"
      ],
      [
        "Analyze the case",
        "\u003cp>In \u003cstrong>Preprocessing\u003c/strong>, click the blue \u003cstrong>Analyze case\u003c/strong> button on the upper left.\u003c/p>\u003cp>PINGU segments the vessels, extracts centerlines, places planes and measures flow. The results open in \u003cstrong>Planes &amp; Measurements\u003c/strong>.\u003c/p>\u003cp>\u003cimg alt=\"Analyze case on the Preprocessing toolbar\" data-walk=\"loaded.png\"/>\u003c/p>"
      ],
      [
        "Select a plane",
        "\u003cp>On the left, expand \u003cstrong>Browser → Planes → Aorta &amp; branches → Paths\u003c/strong>. Expand the AAO group and its path, then click \u003cstrong>AAO 1\u003c/strong>, the first plane in the ascending aorta.\u003c/p>\u003cp>The same plane appears in the 3D view. The slices show its contour and the right panel shows its measurements.\u003c/p>\u003cp>\u003cimg alt=\"AAO 1 in the browser, 3D view and measurement panel\" data-walk=\"curve.png\"/>\u003c/p>"
      ],
      [
        "Read the flow rate curve",
        "\u003cp>In \u003cstrong>Measurements\u003c/strong> on the right, choose \u003cstrong>Plane Curve\u003c/strong> under \u003cstrong>Display\u003c/strong> and \u003cstrong>Flowrate (mL/s)\u003c/strong> under \u003cstrong>Metric\u003c/strong>. Scroll down in the panel to see the curve.\u003c/p>\u003cp>Move the bottom timeline to \u003cstrong>23/30\u003c/strong>. In this example, the instantaneous flow rate at phase 23 is \u003cstrong>334.2 mL/s\u003c/strong>. \u003cstrong>Signed net flow\u003c/strong> is the net volume over the full cycle, \u003cstrong>71.28 mL/beat\u003c/strong>.\u003c/p>\u003cp>\u003cimg alt=\"Flow rate curve and timeline for AAO 1\" data-walk=\"wave.png\"/>\u003c/p>"
      ],
      [
        "Blood flow visualization",
        "\u003cp>In \u003cstrong>Planes &amp; Measurements\u003c/strong>, streamlines show the velocity field at one phase. Pathlines follow particles over time. Select a flow layer in the Browser to see its \u003cstrong>Appearance\u003c/strong> controls.\u003c/p>\u003ch4>Streamlines\u003c/h4>\u003cp>Choose \u003cstrong>Actions → Generate Streamlines\u003c/strong>. Select \u003cstrong>Global → streamlines\u003c/strong> in the Browser. Press \u003cstrong>▶\u003c/strong> at the bottom or drag the timeline.\u003c/p>\u003cp>\u003cimg alt=\"Actions and Generate Streamlines on the toolbar\" data-walk=\"make-stream.png\"/>\u003c/p>\u003cp>By default, seeds are placed inside segmented vessels at intervals of 3 voxels along each axis. The tube diameter is 0.18 times the smallest voxel spacing. The Jet color bar at the lower right shows speed in m/s.\u003c/p>\u003ch4>Pathlines\u003c/h4>\u003cp>Hide \u003cstrong>Global → streamlines\u003c/strong>. Right-click \u003cstrong>AAO 1\u003c/strong> and choose \u003cstrong>Generate Pathlines for This Plane\u003c/strong>. Show \u003cstrong>AAO 1\u003c/strong>, select \u003cstrong>pathline 0\u003c/strong> under it and press \u003cstrong>▶\u003c/strong>.\u003c/p>\u003cp>\u003cimg alt=\"Hide streamlines and right-click AAO 1 to generate pathlines\" data-walk=\"make-path.png\"/>\u003c/p>\u003cp>By default, PINGU releases particles at every phase from a 0.8 mm grid inside the segmented area of the plane. It shows particles from 10% of the seed locations as sky-blue spheres with tapered trails lasting 100 ms.\u003c/p>"
      ],
      [
        "Review the report",
        "\u003cp>Choose \u003cstrong>Review &amp; Export → View QC Report\u003c/strong>. In \u003cstrong>Overview\u003c/strong>, select \u003cstrong>AAO 1\u003c/strong> to compare the flow rate curve with the vessel contour.\u003c/p>\u003cp>\u003cimg alt=\"View QC Report in the Review &amp; Export menu\" data-walk=\"quality.png\"/>\u003c/p>\u003cp>Click \u003cstrong>Open in 3D\u003c/strong> to check the plane’s position in the ascending aorta.\u003c/p>\u003cp>\u003cimg alt=\"Locate AAO 1 in the report\" data-walk=\"report.png\"/>\u003c/p>\u003cp>To locate a missing sample without leaving the main window, choose \u003cstrong>Review &amp; Export → Quick QC\u003c/strong> and click the plane or phase. In this example, each of the \u003cstrong>13 planes\u003c/strong> has 30 phases. \u003cstrong>All 390 samples are valid.\u003c/strong>\u003c/p>"
      ],
      [
        "Save the workspace",
        "\u003cp>Finish any active edits with \u003cstrong>Apply\u003c/strong>. Choose \u003cstrong>File → Save Workspace\u003c/strong> or press \u003cstrong>Ctrl+S\u003c/strong>. Choose the location the first time. The suggested path for this demo is \u003ccode>Documents/PINGU/Results/demo_data/workspace.pingu\u003c/code>.\u003c/p>\u003cp>\u003cimg alt=\"Save Workspace in the File menu\" data-walk=\"file-menu.png\"/>\u003c/p>\u003cp>\u003cstrong>Saved in the workspace\u003c/strong> · The current scan’s magnitude and velocity data, segmentation, centerlines, planes, contours, measurements, settings and current phase.\u003c/p>\u003cp>\u003cstrong>Separate files\u003c/strong> · Keep the original H5 to reload the scan or rerun the joint model. Reports, videos and separately exported pixel data stay in their own files.\u003c/p>\u003cp>Use \u003cstrong>Ctrl+O\u003c/strong> to reopen the workspace. \u003cstrong>Ctrl+S\u003c/strong> updates the same file. \u003cstrong>Ctrl+Shift+S\u003c/strong> saves a copy. Check \u003cstrong>Workspace saved\u003c/strong> in the log for the actual path.\u003c/p>"
      ],
      [
        "Export results",
        "\u003cp>Open \u003cstrong>Review &amp; Export\u003c/strong> on the top menu bar. Choose the output and its destination.\u003c/p>\u003cp>\u003cimg alt=\"Review and Export menu\" data-walk=\"review.png\"/>\u003c/p>\u003ctable>\n\u003cthead>\n\u003ctr>\n\u003cth>Command\u003c/th>\n\u003cth>What it saves\u003c/th>\n\u003c/tr>\n\u003c/thead>\n\u003ctbody>\n\u003ctr>\n\u003ctd>Analysis Report (HTML)…\u003c/td>\n\u003ctd>A copy of the report\u003c/td>\n\u003c/tr>\n\u003ctr>\n\u003ctd>Plane Measurements (JSON)…\u003c/td>\n\u003ctd>All current plane measurements\u003c/td>\n\u003c/tr>\n\u003ctr>\n\u003ctd>Plane Coordinates (JSON)…\u003c/td>\n\u003ctd>Coordinates for selected planes, or all planes when none are selected\u003c/td>\n\u003c/tr>\n\u003c/tbody>\n\u003c/table>\u003cp>Choose \u003cstrong>Open results folder\u003c/strong> to find \u003ccode>plane_metrics.json\u003c/code>. After you open \u003cstrong>View QC Report\u003c/strong>, the folder also contains \u003ccode>analysis_report.html\u003c/code>. \u003cstrong>Settings → Results Folder…\u003c/strong> changes the root folder for newly opened cases. \u003ca href=\"#doc/user-outputs\">Output files\u003c/a>\u003c/p>"
      ]
    ],
    "Manual": [
      [
        "Add a plane",
        "\u003cp>Select \u003cstrong>AAO 1\u003c/strong>. Open \u003cstrong>+ Add plane\u003c/strong> on the upper left and choose \u003cstrong>After previous plane\u003c/strong>. The new plane starts 15 mm along the normal by default.\u003c/p>\u003cp>\u003cimg alt=\"After previous plane on the Add plane menu\" data-walk=\"add-menu.png\"/>\u003c/p>"
      ],
      [
        "Adjust the plane",
        "\u003cp>Open \u003cstrong>Adjust plane\u003c/strong> on the right. In the slices, drag the cyan handle to move the center or the orange tips to rotate the plane. You can also enter the center and normal numerically.\u003c/p>\u003cp>\u003cimg alt=\"Expand Adjust plane on the right\" data-walk=\"manual-draft.png\"/>\u003c/p>\u003cp>\u003cimg alt=\"Adjust plane and the center and normal fields\" data-walk=\"manual-adjust.png\"/>\u003c/p>"
      ],
      [
        "Apply the edit",
        "\u003cp>Click \u003cstrong>Apply\u003c/strong> on the right. Select \u003cstrong>AAO 4\u003c/strong> in the left panel to review its curve. The demo now has 14 planes. Press \u003cstrong>Ctrl+S\u003c/strong> to keep the change.\u003c/p>\u003cp>\u003cimg alt=\"The added plane AAO 4 and its measurement\" data-walk=\"manual-result.png\"/>\u003c/p>"
      ]
    ],
    "CLI": [
      [
        "Run the demo",
        "\u003cp>Run this command in the folder containing \u003ccode>demo_data.h5\u003c/code>. The \u003ccode>--no-cache-write\u003c/code> option leaves the input file unchanged.\u003c/p>\u003cpre>\u003ccode class=\"language-bash\">pingu-run run demo_data.h5 --no-cache-write --output-dir results\n\u003c/code>\u003c/pre>"
      ],
      [
        "Open the output",
        "\u003cp>Open \u003ccode>results/demo_data/analysis_report.html\u003c/code>. In \u003cstrong>Overview\u003c/strong>, choose \u003cstrong>AAO 1\u003c/strong> to inspect the flow rate curve.\u003c/p>\u003cp>The same folder contains \u003ccode>plane_metrics.json\u003c/code> for measurements and \u003ccode>plane_positions.json\u003c/code> for coordinates. \u003ca href=\"#doc/user-cli\">CLI commands\u003c/a>\u003c/p>"
      ]
    ]
  }
];
