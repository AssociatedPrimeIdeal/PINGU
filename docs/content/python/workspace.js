handbook.python({
  "topic": "workspace",
  "examples": [
    [
      "build_workspace",
      "按配置初始化工作区",
      "Workspace，尚未载入病例",
      "Empty configured workspace"
    ],
    [
      "save_workspace_file",
      "保存工作区",
      "保存路径",
      "Saved path"
    ],
    [
      "load_workspace_file",
      "读取工作区",
      "Workspace",
      "Restored workspace"
    ],
    [
      "launch_gui",
      "启动交互窗口",
      "启动 Qt 应用，关闭主窗口后退出。",
      "Launch the Qt application and exit when the main window closes."
    ]
  ],
  "step": null,
  "functions": {
    "save_workspace_file": {
      "name": "save_workspace_file",
      "module": "pingu.io.workspace",
      "public": false,
      "code": "from pingu.io.workspace import save_workspace_file\n\nsaved = save_workspace_file(\"workspace_copy.pingu\", ws)",
      "signature": "save_workspace_file(path, workspace)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ],
        [
          "workspace",
          "Workspace",
          null,
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ]
      ],
      "needs": [
        "ws"
      ]
    },
    "load_workspace_file": {
      "name": "load_workspace_file",
      "module": "pingu.io.workspace",
      "public": false,
      "code": "from pingu.io.workspace import load_workspace_file\n\nws = load_workspace_file(\"workspace.pingu\")",
      "signature": "load_workspace_file(path)",
      "params": [
        [
          "path",
          "str",
          null,
          "文件路径",
          "File path"
        ]
      ],
      "needs": []
    }
  }
});
