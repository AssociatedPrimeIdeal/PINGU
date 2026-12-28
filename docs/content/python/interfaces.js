handbook.python({
  "topic": "interfaces",
  "examples": [
    [
      "run_batch",
      "批量分析病例",
      "结果列表和最后一个输出目录",
      "Result rows and last output directory"
    ],
    [
      "run_case",
      "分析单个病例",
      "病例结果字典。报告生成后可从 analysis_report_file 读取报告路径。",
      "Case summary dictionary. After report generation, analysis_report_file gives the path to the report."
    ],
    [
      "PINGUConfig.from_config_dir",
      "读取 JSON 并覆盖参数",
      "PINGUConfig 实例",
      "Configured PINGUConfig"
    ],
    [
      "PINGUConfig",
      "查询构造参数与默认值",
      "PINGUConfig 实例",
      "PINGUConfig instance"
    ],
    [
      "build_workspace",
      "初始化工作区",
      "Workspace",
      "Workspace"
    ],
    [
      "launch_gui",
      "启动窗口",
      "启动 Qt 应用，关闭主窗口后退出。",
      "Launch the Qt application and exit when the main window closes."
    ]
  ],
  "step": null,
  "functions": {
    "run_case": {
      "name": "run_case",
      "module": "pingu",
      "public": true,
      "code": "from pingu import run_case, PINGUConfig\n\ncfg = PINGUConfig.from_config_dir(\n    output_dir=\"./results\",\n    background_phase_write_cache=False, write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)\nprint(summary.get(\"analysis_report_file\"))",
      "signature": "run_case(input_path, output_dir=None, config=None, workspace=None, *, on_complete=None)",
      "params": [
        [
          "input_path",
          "Union[str, InputCase]",
          null,
          "输入路径或已解析的病例",
          "Input path or resolved case"
        ],
        [
          "output_dir",
          "Optional[str]",
          "None",
          "单例输出目录。省略时在配置的根目录下创建病例子目录。",
          "Case output directory. By default a case folder is created under the configured root."
        ],
        [
          "config",
          "PINGUConfig",
          "None",
          "PINGUConfig 实例",
          "PINGUConfig settings"
        ],
        [
          "workspace",
          "Optional[Workspace]",
          "None",
          "已初始化的工作区",
          "Initialized PINGU workspace"
        ],
        [
          "on_complete",
          "Callable",
          "None",
          "单例处理完成时的回调",
          "Callback after processing a case"
        ]
      ],
      "needs": []
    },
    "build_workspace": {
      "name": "build_workspace",
      "module": "pingu",
      "public": true,
      "code": "from pingu import build_workspace, PINGUConfig\n\ncfg = PINGUConfig.from_config_dir(\n    output_dir=\"./results\",\n    background_phase_write_cache=False, write_segmentation_cache=False,\n)\nws = build_workspace(cfg)\nprint(ws.plane_gen_params.plane_mode)",
      "signature": "build_workspace(config=None)",
      "params": [
        [
          "config",
          "PINGUConfig",
          "None",
          "PINGUConfig 实例",
          "PINGUConfig settings"
        ]
      ],
      "needs": []
    },
    "launch_gui": {
      "name": "launch_gui",
      "module": "pingu",
      "public": true,
      "code": "from pingu import launch_gui\n\nlaunch_gui()",
      "signature": "launch_gui(config_dir=None)",
      "params": [
        [
          "config_dir",
          "str",
          "None",
          "配置目录",
          "Folder containing JSON settings"
        ]
      ],
      "needs": []
    },
    "run_batch": {
      "name": "run_batch",
      "module": "pingu",
      "public": true,
      "code": "from pingu import run_batch, PINGUConfig\n\ncfg = PINGUConfig.from_config_dir(\n    inputs=[\"demo_data.h5\"],\n    output_dir=\"./results\",\n    background_phase_write_cache=False, write_segmentation_cache=False,\n)\nrows, last_dir = run_batch(cfg)\nfor row in rows:\n    print(row.get(\"file\"), row.get(\"error\"))",
      "signature": "run_batch(config)",
      "params": [
        [
          "config",
          "PINGUConfig",
          null,
          "PINGUConfig 实例",
          "PINGUConfig settings"
        ]
      ],
      "needs": []
    },
    "PINGUConfig.from_config_dir": {
      "name": "PINGUConfig.from_config_dir",
      "module": "pingu",
      "public": true,
      "code": "from pingu import PINGUConfig\n\ncfg = PINGUConfig.from_config_dir(output_dir=\"./results\", plane_mode=\"by_label\")",
      "signature": "PINGUConfig.from_config_dir(config_dir=None, **overrides)",
      "params": [
        [
          "config_dir",
          "Optional[str]",
          "None",
          "配置目录",
          "Folder containing JSON settings"
        ],
        [
          "**overrides",
          "dict",
          "{}",
          "替换 JSON 中的同名配置项",
          "Overrides for loaded configuration fields"
        ]
      ],
      "needs": []
    },
    "PINGUConfig": {
      "name": "PINGUConfig",
      "module": "pingu",
      "public": true,
      "code": "from pingu import PINGUConfig\n\ncfg = PINGUConfig(output_dir=\"./results\", plane_mode=\"by_label\")",
      "signature": "PINGUConfig(**fields)",
      "params": [
        [
          "inputs",
          "Sequence[str]",
          "[]",
          "传给 run_batch() 的 H5、含分组的 H5 或 DICOM 采集目录列表。",
          "Discover H5 files, H5 group cases or DICOM acquisition directories. Supply this list to run_batch()."
        ],
        [
          "config_dir",
          "Optional[str]",
          "None",
          "配置目录。通过 from_config_dir() 加载其中的 JSON，再使用显式参数覆盖。",
          "Directory of JSON modules. Use from_config_dir() to apply the bundle before overrides."
        ],
        [
          "output_dir",
          "str",
          "'./results'",
          "各病例结果目录的上级目录。相对路径从当前工作目录解析。",
          "Root directory for per-case results. Relative paths resolve from the current working directory."
        ],
        [
          "skip_derived",
          "bool",
          "False",
          "跳过 WSS、TKE、压力、涡旋和黏性耗散。单独请求的 PWV 仍会计算，除非同时跳过切面测量。",
          "Skip WSS, TKE, pressure, vortex analysis and viscous dissipation. A separate PWV request remains active unless plane measurements are also skipped."
        ],
        [
          "skip_wss",
          "bool",
          "False",
          "跳过壁面剪切应力（WSS）的计算、汇总和导出。",
          "Skip wall shear stress (WSS) calculations, summaries and exports."
        ],
        [
          "skip_tke",
          "bool",
          "False",
          "跳过湍流动能（TKE）的计算、汇总和导出。",
          "Skip turbulent kinetic energy (TKE) calculations, summaries and exports."
        ],
        [
          "skip_pressure_gradient",
          "bool",
          "False",
          "跳过压力梯度计算、相对压力重建和沿中心线的压降输出。",
          "Skip pressure gradient calculations, relative pressure reconstruction and centerline pressure drop outputs."
        ],
        [
          "skip_plane_metrics",
          "bool",
          "False",
          "跳过切面测量、相应的 JSON 和 H5 导出以及依赖切面测量的 PWV 分析。",
          "Skip plane measurements, their JSON and H5 exports and the PWV analysis that depends on them."
        ],
        [
          "use_multithread",
          "bool",
          "True",
          "自动并行计算切面指标。程序根据切面数、时相数、CPU、内存和进程数上限安排任务，较小的任务可串行完成。",
          "Schedule plane measurements using the plane and phase counts, CPU and memory availability and the worker limit. Small jobs may run serially."
        ],
        [
          "reuse_planes",
          "str",
          "''",
          "从单个 JSON 或按病例匹配的目录导入切面中心和法向。匹配不唯一时拒绝导入。轮廓和测量值由目标病例重新计算。",
          "Import plane centers and normals from a JSON file or a directory matched by case. Ambiguous matches are rejected. PINGU recomputes contours and measurements on the target case."
        ],
        [
          "plane_import_mode",
          "str",
          "'world'",
          "按世界坐标（world）、局部坐标（local）或中心线相对位置（path_relative）映射导入的切面。前两者的单位均为 mm。",
          "Map imported planes using world or local coordinates in mm, or relative position along the centerline (path_relative)."
        ],
        [
          "export_planes",
          "str",
          "''",
          "指定切面位置 JSON 的导出路径。保存中心、法向和映射信息，不含轮廓或测量值。多病例请指定目录。",
          "Export plane centers, normals and mapping metadata to JSON. Contours and measurements are excluded. For multiple cases, specify a directory."
        ],
        [
          "background_phase_correction",
          "bool",
          "False",
          "对幅度与速度输入启用传统背景相位校正。复数 H5 由联合模型自动补齐缺失的结果。",
          "Enable conventional background phase correction for magnitude and velocity inputs. The joint model automatically supplies missing results for complex H5 inputs."
        ],
        [
          "background_phase_method",
          "str",
          "'wrls_arto'",
          "对幅度与速度输入选择传统背景相位校正方法，可选 wrls_arto 或 msac。",
          "Choose wrls_arto or msac for conventional background phase correction of magnitude and velocity inputs."
        ],
        [
          "background_phase_corr_fit_order",
          "int",
          "3",
          "WRLS + ARTO 或 MSAC 拟合背景相位时使用的多项式阶数。",
          "Polynomial order for the background phase fit with WRLS + ARTO or MSAC."
        ],
        [
          "background_phase_threshold",
          "float",
          "0.2",
          "以 VENC 的比例设定 MSAC 残差阈值，用于判断静止组织内点。",
          "MSAC residual threshold as a fraction of VENC for identifying stationary tissue inliers."
        ],
        [
          "background_phase_wrls_lambda",
          "float",
          "5.0",
          "WRLS + ARTO 拟合中多项式系数的 L1 正则化强度。",
          "Strength of the L1 penalty on polynomial coefficients in WRLS + ARTO."
        ],
        [
          "background_phase_wrls_magnitude_threshold",
          "float",
          "0.1",
          "WRLS + ARTO 逐层筛选参考幅度，阈值为该层参考幅度峰值的指定比例。",
          "For WRLS + ARTO, set the reference magnitude threshold as a fraction of the peak in each slice."
        ],
        [
          "background_phase_wrls_mid_fov_fraction",
          "float",
          "0.5",
          "初始化拟合时，Y 轴取中央区域，X 轴保留全长。此项设置 Y 轴保留比例。",
          "Fraction of the central Y extent used to initialize the WRLS fit. The full X extent is retained."
        ],
        [
          "background_phase_wrls_mid_slice_fraction",
          "float",
          "0.65",
          "初始化时沿层方向保留的中央范围比例。",
          "Central fraction of the slice stack used to initialize the WRLS fit."
        ],
        [
          "background_phase_wrls_arto_iterations",
          "int",
          "4",
          "排除离群样本并重新拟合的次数。",
          "Number of outlier rejection and refitting rounds after the initial WRLS fit."
        ],
        [
          "background_phase_wrls_tau",
          "float",
          "3.0",
          "相对于中央高斯标准差的离群排除宽度。",
          "Half-width of the acceptance interval in standard deviations of the central Gaussian."
        ],
        [
          "background_phase_wrls_delta",
          "float",
          "2.0",
          "设定 ARTO 两侧高斯分量的初始位置，并限制其与中央分量的最小间距。",
          "Set the initial positions of the two outer Gaussian components in ARTO and constrain their minimum separation from the central component."
        ],
        [
          "background_phase_wrls_central_probability",
          "float",
          "0.5",
          "ARTO 模型中代表静止组织的中央高斯分量的最低先验概率。",
          "Minimum prior probability of the central Gaussian component representing stationary tissue in ARTO."
        ],
        [
          "background_phase_wrls_fista_iterations",
          "int",
          "5000",
          "每次 WRLS 拟合时 FISTA 求解器的最大迭代次数。",
          "Maximum number of FISTA iterations per WRLS fit."
        ],
        [
          "background_phase_wrls_gmm_iterations",
          "int",
          "1000",
          "每次 ARTO 中拟合高斯混合模型的 EM 最大迭代数。",
          "Maximum number of EM iterations for the Gaussian mixture model in each ARTO pass."
        ],
        [
          "dual_venc_ratio1",
          "float",
          "0.0",
          "旧版兼容参数。双 VENC 重建忽略该值，非零时发出警告。",
          "Legacy option. Dual-VENC reconstruction ignores this value and issues a warning if it is nonzero."
        ],
        [
          "dual_venc_ratio2",
          "float",
          "0.0",
          "旧版兼容参数。双 VENC 重建忽略该值，非零时发出警告。",
          "Legacy option. Dual-VENC reconstruction ignores this value and issues a warning if it is nonzero."
        ],
        [
          "force_recompute_corr",
          "bool",
          "False",
          "忽略可复用的背景校正缓存，重新拟合。",
          "Ignore the cached background phase correction field and recompute it."
        ],
        [
          "background_phase_write_cache",
          "bool",
          "True",
          "允许把新计算的背景相位校正场写回输入 H5。设为 False 可关闭此项写回。",
          "Allow newly computed background phase correction fields to be stored in the input H5. Set to False to disable this write-back."
        ],
        [
          "dicom_backend",
          "str",
          "'dicom2h5'",
          "兼容选项。DICOM 目录统一由 Dicom2H5 转换，再按 H5 载入。",
          "Compatibility option. PINGU converts DICOM directories with Dicom2H5 before loading the H5 data."
        ],
        [
          "dicom_h5_dir",
          "str",
          "''",
          "DICOM 转换文件的保存目录。默认使用输出目录下的 _dicom_h5，已有 H5 文件不会被覆盖。",
          "Directory for converted DICOM data. The default is _dicom_h5 under the output directory. Existing H5 files are preserved."
        ],
        [
          "ignore_embedded_segmentation",
          "bool",
          "False",
          "忽略文件自带分割，以便显式导入或重算掩膜。",
          "Ignore embedded segmentation for this run to import or regenerate the mask."
        ],
        [
          "phase_unwrap_enabled",
          "bool",
          "False",
          "兼容开关。批处理由 phase_unwrap_method 控制。选 none 时通常不解缠，若同时启用 correction_all 则使用 lap4D。",
          "Legacy switch. Batch processing follows phase_unwrap_method. Choosing none disables unwrapping unless correction_all is enabled, in which case PINGU uses lap4D."
        ],
        [
          "phase_unwrap_method",
          "str",
          "'none'",
          "选择 none、gc3D、lap4D、nprs、pudip 或 gust。双 VENC 的解缠对象由 dv_target 决定。",
          "Choose none, gc3D, lap4D, nprs, pudip or gust. For dual-VENC data, dv_target specifies which encoding to unwrap."
        ],
        [
          "phase_unwrap_mask",
          "str",
          "'auto'",
          "auto 对传统方法使用全体积（none），对 PUDIP 和 GUST 使用 pcmra_std。segmask 需要已有分割，pcmra_std 和 pcmra_mean 仅用于学习型方法。",
          "With auto, conventional methods use the whole volume (none) and PUDIP and GUST use pcmra_std. The segmask option requires a segmentation. Only learning-based methods accept pcmra_std and pcmra_mean."
        ],
        [
          "correction_all",
          "bool",
          "False",
          "执行背景相位校正、适用时的相位解缠和双 VENC 重建、噪声筛选及 PC-MRA 生成。复数 H5 优先使用联合模型。此组合默认采用 lap4D 解缠。",
          "Apply background phase correction, phase unwrapping and dual-VENC reconstruction where applicable, then screen for noise and generate PC-MRA. Complex H5 inputs use the joint model first. This option defaults to lap4D for unwrapping."
        ],
        [
          "generate_pcmra",
          "bool",
          "False",
          "完成所选校正后，用幅度和当前速度场生成 PC-MRA。",
          "Generate PC-MRA from the magnitude images and current velocity field after the selected corrections."
        ],
        [
          "noise_removal",
          "bool",
          "True",
          "控制 PC-MRA 显示掩膜。保留原始幅度和速度，切面测量的噪声筛选单独设置。",
          "Control the PC-MRA display mask. The original magnitude and velocity data are preserved. Noise screening for plane measurements is configured separately."
        ],
        [
          "noise_removal_method",
          "str",
          "'magnitude_local_velocity'",
          "magnitude_local_velocity 结合局部幅度与 VENC 归一化速率。magnitude_temporal 结合幅度与速率的时间标准差。",
          "For the PC-MRA mask, magnitude_local_velocity uses local magnitude and VENC-normalized speed. The magnitude_temporal method uses magnitude and the temporal standard deviation of speed."
        ],
        [
          "noise_magnitude_fraction",
          "float",
          "0.025",
          "幅度下限为时间平均幅度全图最大值的指定比例（0–1）。只有高于下限的体素通过这一步筛选。",
          "Set the magnitude threshold as a fraction (0–1) of the global maximum of the time-averaged magnitude. Only voxels above this threshold pass this step."
        ],
        [
          "noise_velocity_std_max",
          "float",
          "0.8",
          "仅用于 magnitude_temporal。速率时间标准差的上限为全图最大标准差的指定比例。速率未经 VENC 归一化。设为 0 可关闭此条件。",
          "For magnitude_temporal, cap the temporal standard deviation of speed at this fraction of its global maximum. Speed is unscaled by VENC. Set to 0 to disable this test."
        ],
        [
          "noise_local_magnitude_ratio",
          "float",
          "0.75",
          "时间平均幅度不超过局部高斯加权平均幅度的指定比例（0–1）时，该体素进入局部剔除判断。",
          "Flag a voxel for local screening if its time-averaged magnitude is at or below this fraction (0–1) of the local Gaussian-weighted mean."
        ],
        [
          "noise_local_sigma_mm",
          "float",
          "2.0",
          "生成局部参考幅度的高斯核标准差（mm），越大则参考区域越宽。",
          "Standard deviation of the Gaussian kernel in mm. Larger values widen the neighborhood used to estimate the local reference magnitude."
        ],
        [
          "noise_velocity_gate_enabled",
          "bool",
          "True",
          "启用后，局部低幅度体素还须满足速度条件才会被剔除，即归一化速率的指定百分位数严格大于阈值。",
          "When enabled, a low-magnitude voxel is rejected locally only if the selected percentile of VENC-normalized speed strictly exceeds the threshold."
        ],
        [
          "noise_velocity_percentile",
          "float",
          "90.0",
          "VENC 归一化速率在各心动时相上的百分位数（0–100）。例如，90 表示第 90 百分位数。",
          "Temporal percentile of VENC-normalized speed (0–100). For example, 90 selects the 90th percentile."
        ],
        [
          "noise_velocity_threshold",
          "float",
          "0.1",
          "局部判定使用的无量纲速度门限；所选速度百分位严格超过该值才满足速度条件。",
          "Dimensionless threshold for local rejection. The selected percentile of normalized speed must be strictly greater than this value."
        ],
        [
          "phase_unwrap_device",
          "str",
          "'auto'",
          "选择相位解缠设备。auto 在支持的步骤优先使用可用 GPU，部分计算仍可在 CPU 上执行。",
          "Select the device for phase unwrapping. With auto, supported steps use a GPU when available. Some operations may still run on the CPU."
        ],
        [
          "phase_unwrap_tfc",
          "bool",
          "True",
          "对支持全场校正的解缠方法，根据掩膜内的加权平均相位，校正连续有效时相之间的全场 2π 整数倍偏移。",
          "For methods that support total field correction, use the mask-weighted mean phase to correct global offsets of integer multiples of 2π across consecutive valid phases."
        ],
        [
          "phase_unwrap_lap4d_ts",
          "float",
          "2.0",
          "4D 拉普拉斯解缠中的时间权重，调节时间维相对于空间维的贡献。",
          "Temporal-axis scaling in the lap4D Laplacian operator. Controls the balance of temporal and spatial constraints."
        ],
        [
          "phase_unwrap_nprs_upsampling_factor",
          "int",
          "2",
          "NPRS 内部上采样倍率，越大所用计算网格越密。",
          "Spatial Fourier upsampling factor used only by NPRS. Larger factors increase memory and resampling cost."
        ],
        [
          "phase_unwrap_nprs_pi_unwrap",
          "bool",
          "True",
          "在 NPRS 中启用 π 解缠选项。",
          "Enable the additional pi-unwrapping pass of NPRS."
        ],
        [
          "phase_unwrap_nprs_auto_crop",
          "bool",
          "True",
          "NPRS 按各时相的掩膜包围框加边界裁剪计算区域，解缠后将结果放回原始网格。",
          "For each phase, crop to the mask bounding box plus a margin before NPRS unwrapping, then place the result back on the original grid."
        ],
        [
          "plane_mode",
          "str",
          "'by_label'",
          "按血管标签的规则布置切面（by_label），或按路径长度、数量、间距及锚点布置。",
          "Place planes using vessel-specific rules (by_label) or a path-based layout defined by length, count, spacing or anchor position."
        ],
        [
          "plane_config",
          "str",
          "''",
          "指定逐标签切面方案 JSON。此文件可与 GUI 共用，未列出的标签不生成切面。",
          "Supply a complete per-label plane plan in JSON. The GUI accepts the same file. Labels omitted from the plan receive no planes."
        ],
        [
          "plane_label_rules",
          "Optional[Dict[str, Any]]",
          "None",
          "直接指定完整的逐标签切面规则，优先于 plane_config 文件。未列出的标签不生成切面。",
          "Supply the complete set of per-label rules directly. These override the plane_config file. Labels omitted from the rules receive no planes."
        ],
        [
          "plane_count",
          "int",
          "3",
          "指定每条路径的切面数量。支持该设置的模式可用 -1 填满所有可用位置。by_label 的数量由各标签规则决定。",
          "Set the number of planes per path. In supported modes, -1 uses every available position. In by_label mode, each label rule sets its own count."
        ],
        [
          "cross_section_dist",
          "float",
          "5.0",
          "相邻切面沿路径的距离（mm）。",
          "Distance in mm along the path between consecutive planes."
        ],
        [
          "start_dist",
          "float",
          "5.0",
          "从路径起点裁去的长度（mm）。直接创建 PINGUConfig 时默认为 5.0，随附配置为 0.0。在 fixed_step 模式下，5.0 按 0.0 处理。",
          "Length in mm trimmed from the start of the path. PINGUConfig defaults to 5.0 and the bundled configuration sets 0.0. In fixed_step mode, 5.0 is treated as 0.0."
        ],
        [
          "end_dist",
          "float",
          "0.0",
          "从路径末端裁去的距离（mm）。",
          "Length in mm trimmed from the end of the path."
        ],
        [
          "plane_anchor",
          "str",
          "'center'",
          "放置切面的起算位置，可选路径起点、中点、终点或分叉。",
          "Anchor for plane placement along a path. Choose the start, center, end or a junction."
        ],
        [
          "plane_offset_mm",
          "float",
          "5.0",
          "在 anchored_offset 模式下，从参考分叉沿目标路径到首个切面的距离（mm）。",
          "Distance in mm from the reference junction to the first plane along the selected path in anchored_offset mode."
        ],
        [
          "plane_direction",
          "str",
          "'both'",
          "从锚点朝路径起点、终点或两侧放置。",
          "Place planes from the anchor toward the start, toward the end or in both directions."
        ],
        [
          "plane_spacing_mode",
          "str",
          "'fraction'",
          "间隔按实际距离或可用路径长度的比例表示。",
          "Specify spacing in mm or as a fraction of usable path length."
        ],
        [
          "plane_spacing_ratio",
          "float",
          "0.25",
          "相邻位置间隔占可用路径长度的比例。",
          "Spacing between adjacent planes as a fraction of usable path length."
        ],
        [
          "segmentation_filter",
          "bool",
          "True",
          "仅保留中心线位置与目标分割标签相符的候选切面。",
          "Keep candidate planes where the centerline position is supported by a compatible segmentation label."
        ],
        [
          "fov_boundary_filter",
          "bool",
          "True",
          "记录管腔轮廓与采集视野边界的接触情况。",
          "Record FOV contact evidence for generated planes."
        ],
        [
          "fov_boundary_max_fraction",
          "float",
          "0.25",
          "当视野边缘接触长度占 ROI 外周长的比例达到阈值时，记录接触情况。仍按可见 ROI 测量。",
          "Flag contact with the field-of-view boundary when the contact length reaches this fraction of the outer ROI perimeter. Measurements still use the visible ROI."
        ],
        [
          "path_smoothing_method",
          "str",
          "'radius_adaptive'",
          "选择半径自适应二次拟合、Savitzky–Golay 平滑或不平滑。",
          "Choose a radius-adaptive quadratic fit, Savitzky–Golay smoothing or no smoothing."
        ],
        [
          "path_smoothing_radius_factor",
          "float",
          "2.0",
          "平滑半窗口用局部管腔半径的倍数表示。",
          "Set the smoothing half-window in units of the local lumen radius."
        ],
        [
          "path_smoothing_max_displacement_ratio",
          "float",
          "0.15",
          "拟合点允许移动的最大距离占局部半径的比例。",
          "Maximum displacement of a fitted point as a fraction of the local lumen radius."
        ],
        [
          "path_smoothing_sample_step_mm",
          "float",
          "0.5",
          "拟合前中心线按弧长重新采样的间距（mm）。",
          "Arc-length interval in mm for resampling the centerline before fitting."
        ],
        [
          "path_smoothing_radius_sigma_mm",
          "float",
          "3.0",
          "沿路径平滑局部半径的高斯标准差（mm）。",
          "Standard deviation in mm for Gaussian smoothing of the radius along the centerline."
        ],
        [
          "path_smoothing_backend",
          "str",
          "'auto'",
          "选择中心线局部拟合的计算设备。auto 自动选择，gpu 请求 GPU 加速，无法使用时回退到 CPU。",
          "Choose a device for local centerline fitting. Use auto for automatic selection or gpu to request GPU acceleration with CPU fallback."
        ],
        [
          "use_center_plane",
          "Optional[bool]",
          "None",
          "兼容参数。True 按数量放置一个切面，False 仅在 plane_mode 为空时选择 distance。建议直接指定 plane_mode。",
          "Legacy setting. True places one plane in count mode. False selects distance only if plane_mode is empty. Prefer an explicit plane_mode."
        ],
        [
          "remove_small_cc",
          "bool",
          "True",
          "骨架提取前，按各血管组的体积规则筛选连通分量。",
          "Filter connected components by volume within each vessel group before skeletonization."
        ],
        [
          "special_merge_radius_mm",
          "float",
          "1.5",
          "特殊接触标签在骨架合并时使用的物理邻域半径（mm）。",
          "Maximum physical distance for merging nearby special-branch skeleton points in native-grid compatibility mode."
        ],
        [
          "special_contact_labels",
          "Sequence[str]",
          "['BCT', 'LCarotid', 'LSA', 'HA', 'SMA', 'LRA', 'RRA']",
          "使用特殊接触处理的解剖标签名单。",
          "Anatomical labels processed in separate skeleton passes and protected from direct cross-branch graph edges. Resolve IDs through labels.label_map."
        ],
        [
          "min_cc_volume",
          "float",
          "200.0",
          "绝对体积筛选使用的最小连通分量体积（mm³）。",
          "Minimum connected component volume in mm³ for absolute volume filtering."
        ],
        [
          "cc_filter_mode",
          "str",
          "'absolute'",
          "选择绝对体积、相对体积、两者组合或只保留最大连通分量。",
          "Filter by absolute volume, relative volume or both, or retain only the largest connected component."
        ],
        [
          "cc_rel_min_ratio",
          "float",
          "0.1",
          "相对或混合筛选时，连通分量体积与最大分量体积之比的下限。",
          "Minimum volume as a fraction of the largest component in relative or hybrid filtering."
        ],
        [
          "min_edge_points",
          "int",
          "10",
          "保留末端分支所需的最少边数。默认保留 10 条边及以上的分支，剪除含 1–9 条边的候选末梢。",
          "Minimum number of graph edges required to retain a terminal branch. By default, eligible branches with 1–9 edges are pruned and those with 10 or more are retained."
        ],
        [
          "graph_connectivity",
          "int",
          "26",
          "6 邻域仅连接共享面的体素，26 邻域还包括共享边或顶点的体素。",
          "A 6-neighbor graph connects voxels that share a face. A 26-neighbor graph also connects voxels that share an edge or a corner."
        ],
        [
          "cycle_flow_threshold",
          "float",
          "0.25",
          "候选路径的 Flow C 一致性阈值（0–1）。仅当 Flow C 严格低于阈值时才可删除。设为 0 可关闭本轮筛选。",
          "Flow C threshold (0–1) for candidate paths. Only paths with Flow C strictly below the threshold are eligible for removal. Set to 0 to disable this pass."
        ],
        [
          "cycle_preserve_connectivity",
          "bool",
          "True",
          "清理环路时保持剩余节点之间的连通性，并保留正标签的覆盖范围。",
          "Preserve connectivity among the remaining nodes and coverage of positive labels during cycle removal."
        ],
        [
          "junction_cluster_enabled",
          "bool",
          "True",
          "收缩三角环后、按血流筛选前，简化符合条件的紧密分叉簇。",
          "Simplify eligible compact junction clusters after triangle contraction and before flow-based filtering."
        ],
        [
          "junction_cluster_max_extent_voxels",
          "float",
          "0.0",
          "可简化簇沿各轴允许的最大跨度（体素），0 取消此上限。",
          "Maximum extent of a junction cluster along each axis in voxels. Set to 0 to remove the limit."
        ],
        [
          "junction_cluster_min_cycle_rank",
          "int",
          "2",
          "简化分叉簇所需的最小独立环数。连通簇的独立环数为边数减去顶点数再加 1。",
          "Minimum number of independent cycles required to simplify a junction cluster. For a connected cluster this is the number of edges minus the number of vertices plus 1."
        ],
        [
          "seed_ratio",
          "float",
          "0.1",
          "随机按比例布点时，流线起点数占有效体素数的比例。规则网格布点使用间距。",
          "Fraction of eligible voxels to seed in random ratio mode. Uniform grid seeding uses spacing instead."
        ],
        [
          "max_steps",
          "int",
          "200",
          "单条轨迹允许的最大积分步数。",
          "Maximum integration steps for each instantaneous streamline."
        ],
        [
          "min_seeds",
          "int",
          "50",
          "按比例播种时的最低请求数，受可用区域限制。",
          "Minimum desired seed count per valid plane, limited by available support."
        ],
        [
          "pathline_seed_ratio",
          "float",
          "0.2",
          "随机比例播种时申请的种子占有效体素的比例。",
          "Support fraction used only by ratio seeding."
        ],
        [
          "pathline_max_steps",
          "int",
          "200",
          "单条轨迹允许的最大积分步数。",
          "Maximum temporal integration steps per pathline."
        ],
        [
          "pathline_min_seeds",
          "int",
          "50",
          "按比例播种时的最低请求数，受可用区域限制。",
          "Minimum desired seed count in ratio mode."
        ],
        [
          "pathline_seed_mode",
          "str",
          "'fixed'",
          "随机布点时，fixed 使用 pathline_max_seeds，ratio 使用 pathline_seed_ratio 和 pathline_min_seeds。",
          "For random seeding, fixed uses pathline_max_seeds. The ratio mode uses pathline_seed_ratio and pathline_min_seeds."
        ],
        [
          "pathline_max_seeds",
          "int",
          "250",
          "固定数量模式下请求的种子数，实际数量由支持域决定。",
          "Maximum desired seeds per plane in fixed mode. Support limits the actual count."
        ],
        [
          "pathline_terminal_speed",
          "float",
          "0.0",
          "路径线积分的终止速率（m/s）。内部积分器将该值换算为 mm/s。",
          "Speed threshold in m/s for terminating pathline integration. The integrator converts the threshold to mm/s."
        ],
        [
          "pathline_rng_seed",
          "int",
          "0",
          "随机采样种子；相同值便于复现相同的起点。",
          "Random seed for reproducible pathline seed placement."
        ],
        [
          "pathline_tube_radius",
          "float",
          "0.25",
          "路径线管半径（mm）。",
          "Rendered pathline tube radius in mm."
        ],
        [
          "terminal_speed",
          "float",
          "0.01",
          "流线积分的终止速率（m/s）。输入速度从 cm/s 换算为 m/s 后参与计算。",
          "Speed threshold in m/s for terminating streamline integration. Input velocities are converted from cm/s to m/s."
        ],
        [
          "rng_seed",
          "int",
          "0",
          "随机采样种子；相同值便于复现相同的起点。",
          "Random seed for reproducible seed subsampling."
        ],
        [
          "tube_radius",
          "float",
          "0.05",
          "按物理半径绘制流线管时的半径（mm）。体素缩放模式使用 Tube diameter，以最小体素间距为单位。两项均只影响显示。",
          "Streamline tube radius in mm for physical sizing. Voxel-scaled tubes use Tube diameter in units of the smallest voxel spacing. Both settings affect appearance only."
        ],
        [
          "pathline_color",
          "Optional[str]",
          "None",
          "固定颜色模式的显示颜色。",
          "Uniform color used when color_mode=uniform."
        ],
        [
          "plane_pathline_color",
          "Optional[str]",
          "None",
          "路径线统一颜色的兼容别名，建议用 pathline_color。仅影响显示。",
          "Compatibility alias for the uniform pathline color. Prefer pathline_color. Affects GUI display only."
        ],
        [
          "pathline_color_mode",
          "str",
          "'uniform'",
          "按切面、血管组、速率、粒子年龄、追踪总时长或方向着色，也可统一颜色。仅影响显示。",
          "Color by plane, vessel group, speed, particle age, total tracking time or direction, or use a uniform color. This affects display only."
        ],
        [
          "pathline_temporal_cache_mb",
          "float",
          "512.0",
          "路径线时序速度场的缓存上限（MiB）。增大缓存可加快反复切换时相时的显示。",
          "Cache limit in MiB for pathline velocity grids over time. A larger cache can speed up repeated phase changes."
        ],
        [
          "pressure_method",
          "str",
          "'ppe'",
          "选择相对压力重建方法，可选 ppe、ste 或实验性 wls。兼容别名 least_squares 对应 ppe。",
          "Choose ppe, ste or experimental wls for relative pressure reconstruction. The legacy alias least_squares selects ppe."
        ],
        [
          "autoseg",
          "bool",
          "False",
          "对兼容的复数 H5 请求 v1 模型分割。DICOM 或仅含幅度和速度的 H5 需要已有的分割掩膜。",
          "Request segmentation with the v1 model for compatible complex H5 inputs. DICOM and magnitude/velocity H5 inputs require an existing mask."
        ],
        [
          "autoseg_device",
          "str",
          "'auto'",
          "选择 auto、cpu 或 GPU 编号（如 cuda:0,2）。CPU 推理需要 PyTorch。TensorRT 需要兼容的 GPU。",
          "Select auto, cpu or GPU IDs such as cuda:0,2. CPU inference requires PyTorch. TensorRT requires a compatible GPU."
        ],
        [
          "force_recompute_seg",
          "bool",
          "False",
          "跳过标为 pingu_source=auto_segmentation 的模型分割缓存。原始掩膜和导入掩膜仍可使用。",
          "Bypass model-generated masks tagged pingu_source=auto_segmentation. Original and imported masks remain eligible."
        ],
        [
          "write_segmentation_cache",
          "bool",
          "True",
          "控制自动分割结果是否写回输入 H5。新预测的掩膜还会单独保存为结果文件。",
          "Control whether automatic segmentations are cached in the input H5. Newly predicted masks are also saved in a separate result file."
        ],
        [
          "segmentation_only",
          "bool",
          "False",
          "加载或生成分割后输出质控和病例报告，跳过几何生成、测量和视频。",
          "After loading or generating a segmentation, write QC and case reports. Skip geometry, measurements and videos."
        ],
        [
          "requested_metrics",
          "Sequence[str]",
          "[]",
          "可选 pwv、wss、tke、pg、vortex、dissipation。空列表对应基础测量。",
          "Optional families are pwv, wss, tke, pg, vortex and dissipation. Empty requests basic plane metrics."
        ],
        [
          "requested_videos",
          "Sequence[str]",
          "[]",
          "选择 plane、wss、tke、pg 或 streamlines。用 requested_metrics 单独请求所需指标。pg 同时导出压力梯度与相对压力视图。",
          "Choose plane, wss, tke, pg or streamlines. Specify the required metrics separately in requested_metrics. The pg option exports both pressure gradient and relative pressure views."
        ],
        [
          "fps",
          "int",
          "12",
          "导出视频每秒编码的帧数。",
          "Number of frames encoded per second of playback."
        ],
        [
          "plane_rotation_frames",
          "int",
          "180",
          "切面旋转视频使用的帧数。",
          "Number of camera-rotation frames in the plane video."
        ],
        [
          "make_plane_video",
          "bool",
          "False",
          "兼容开关。在 run_case() 或 run_batch() 中，通过 requested_videos 请求 plane 视频。",
          "Legacy switch. In run_case() or run_batch(), include plane in requested_videos to request this video."
        ],
        [
          "make_wss_video",
          "bool",
          "False",
          "兼容开关。在 run_case() 或 run_batch() 中，通过 requested_videos 请求 wss 视频。",
          "Legacy switch. In run_case() or run_batch(), include wss in requested_videos to request this video."
        ],
        [
          "make_pressure_gradient_video",
          "bool",
          "False",
          "兼容开关。在 run_case() 或 run_batch() 中，通过 requested_videos 请求 pg 视频。",
          "Legacy switch. In run_case() or run_batch(), include pg in requested_videos to request this video."
        ],
        [
          "make_streamlines_video",
          "bool",
          "False",
          "兼容开关。在 run_case() 或 run_batch() 中，通过 requested_videos 请求 streamlines 视频。",
          "Legacy switch. In run_case() or run_batch(), include streamlines in requested_videos to request this video."
        ],
        [
          "make_tke_video",
          "bool",
          "False",
          "兼容开关。在 run_case() 或 run_batch() 中，通过 requested_videos 请求 tke 视频。",
          "Legacy switch. In run_case() or run_batch(), include tke in requested_videos to request this video."
        ],
        [
          "camera_view",
          "str",
          "'right'",
          "设定视频起始观察方向。",
          "Initial camera direction, such as right. Controls exported viewing orientation."
        ],
        [
          "camera_distance_scale",
          "float",
          "1.5",
          "相机与场景距离的缩放系数。值越大，画面中的血管越小。",
          "Scale the camera distance. Larger values make the vessels appear smaller."
        ],
        [
          "rotate_dynamic_video",
          "bool",
          "True",
          "导出动态视频时绕场景旋转相机。",
          "Rotate the camera during dynamic metric videos. False retains a fixed view."
        ],
        [
          "dynamic_rotation_frames",
          "int",
          "180",
          "动态视频旋转一圈使用的帧数。",
          "Number of frames per full camera rotation in a dynamic video."
        ],
        [
          "dynamic_rotation_elevation_deg",
          "Optional[float]",
          "10.0",
          "动态旋转时的相机仰角（度）。None 使用渲染器的默认值。",
          "Camera elevation in degrees during rotation. None uses the renderer default."
        ],
        [
          "dynamic_time_repeat",
          "int",
          "3",
          "动态视频中每个心动时相连续显示的帧数。帧率固定时，数值越大，心动周期播放越慢。",
          "Number of consecutive video frames per cardiac phase. At a fixed frame rate, a larger value slows playback of the cardiac cycle."
        ],
        [
          "add_plane_idx",
          "bool",
          "True",
          "在切面视频标注切面编号。",
          "Show plane numbers in the plane video."
        ],
        [
          "add_path_idx",
          "bool",
          "False",
          "在切面视频标注对应路径编号。",
          "Annotate the owning path index in plane-video labels."
        ],
        [
          "plane_video_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "切面视频中骨架、标签和各血管组的显示样式。",
          "Display settings for the skeleton, labels and vessel groups in plane videos."
        ],
        [
          "window_size",
          "Tuple[int, int]",
          "(1600, 1200)",
          "导出视频画面的宽、高（像素）。",
          "Render canvas [width,height] in pixels. Larger dimensions increase rendering and encoding cost."
        ],
        [
          "render_background_color",
          "str",
          "'#1d2025'",
          "三维视图与视频的背景色，可用颜色名或十六进制 RGB。",
          "Shared GUI/video background. Accepts a VTK color name or hexadecimal RGB. Text contrast follows the background."
        ],
        [
          "shared_colorbar_show",
          "bool",
          "True",
          "控制 GUI 和导出视频的色条总开关。各指标仍可单独关闭色条。",
          "Control color bar visibility in the GUI and exported videos. Individual metrics can still hide their color bars."
        ],
        [
          "shared_colorbar_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "wss_clim",
          "Tuple[float, float]",
          "(0.0, 10.0)",
          "颜色映射的下限和上限，单位与对应物理量一致。None 自动确定范围。仅影响显示。",
          "Set the lower and upper color limits in the units of the displayed quantity. None selects the range automatically. These limits affect display only."
        ],
        [
          "wss_show_scalar_bar",
          "bool",
          "True",
          "是否在该物理量的图层旁显示色条。",
          "Show the color bar for this quantity."
        ],
        [
          "wss_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "tke_clim",
          "Tuple[float, float]",
          "(0.0, 100.0)",
          "颜色映射的下限和上限，单位与对应物理量一致。None 自动确定范围。仅影响显示。",
          "Set the lower and upper color limits in the units of the displayed quantity. None selects the range automatically. These limits affect display only."
        ],
        [
          "tke_show_scalar_bar",
          "bool",
          "True",
          "是否在该物理量的图层旁显示色条。",
          "Show the color bar for this quantity."
        ],
        [
          "tke_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "pressure_gradient_clim",
          "Optional[Tuple[float, float]]",
          "None",
          "颜色映射的下限和上限，单位与对应物理量一致。None 自动确定范围。仅影响显示。",
          "Set the lower and upper color limits in the units of the displayed quantity. None selects the range automatically. These limits affect display only."
        ],
        [
          "pressure_gradient_show_scalar_bar",
          "bool",
          "True",
          "是否在该物理量的图层旁显示色条。",
          "Show the color bar for this quantity."
        ],
        [
          "pressure_gradient_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "relative_pressure_clim",
          "Optional[Tuple[float, float]]",
          "None",
          "相对压力的显示范围（Pa）。None 自动选择对称范围。",
          "Relative pressure display limits in Pa. None selects an automatic symmetric range."
        ],
        [
          "relative_pressure_show_scalar_bar",
          "bool",
          "True",
          "是否在该物理量的图层旁显示色条。",
          "Show the color bar for this quantity."
        ],
        [
          "relative_pressure_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "streamline_clim",
          "Optional[Tuple[float, float]]",
          "None",
          "颜色映射的下限和上限，单位与对应物理量一致。None 自动确定范围。仅影响显示。",
          "Set the lower and upper color limits in the units of the displayed quantity. None selects the range automatically. These limits affect display only."
        ],
        [
          "streamline_show_scalar_bar",
          "bool",
          "True",
          "是否在该物理量的图层旁显示色条。",
          "Show the color bar for this quantity."
        ],
        [
          "streamline_bar_cfg",
          "Dict[str, Any]",
          "dict(…)",
          "设置色条的位置、尺寸和文字样式。",
          "Set the position, size and text style of the color bar."
        ],
        [
          "phase_unwrap_backend_params",
          "Dict[str, Any]",
          "{}",
          "按后端名称组织的解缠参数字典。PUDIP-Flow 和 GUST-Flow 分别使用各自支持的选项。",
          "Dictionary of unwrapping settings grouped by backend. Use the options supported by PUDIP-Flow or GUST-Flow for the selected method."
        ],
        [
          "manual_planes",
          "Sequence[Sequence[float]]",
          "()",
          "每项给出三个切面中心坐标（mm），可追加三个法向分量。手动位置优先于自动布面。",
          "Supply three center coordinates in mm or six values including a normal. This layout takes precedence over automatic placement."
        ],
        [
          "manual_plane_coordinates",
          "str",
          "'local'",
          "指定手动切面中心的坐标系。local 使用局部坐标，world 使用标准世界坐标，单位均为 mm。",
          "Interpret manual plane centers in local coordinates (local) or canonical world coordinates (world), both in mm."
        ],
        [
          "dual_venc_mode",
          "Optional[str]",
          "None",
          "双 VENC 输入可选低 VENC（lv）、高 VENC（hv）或联合重建（dv）。None 沿用输入指定的模式，未指定时采用 dv。",
          "Select low VENC (lv), high VENC (hv) or combined reconstruction (dv). None preserves the input selection and defaults to dv if no mode was specified."
        ],
        [
          "plane_metric_worker_limit",
          "int",
          "0",
          "切面测量的进程数上限。设为 0 时，根据预计工作量、可用 CPU 和内存自动选择。",
          "Limit the number of worker processes for plane measurements. Set to 0 to select automatically based on workload, available CPUs and memory."
        ],
        [
          "joint_inference_engine",
          "str",
          "'tensorrt-fp16'",
          "选择联合推理引擎。默认为 tensorrt-fp16，也可选 tensorrt-fp32 或 pytorch。首次使用时自动构建缺失的 TensorRT 引擎。",
          "Choose tensorrt-fp16 (default), tensorrt-fp32 or pytorch for joint inference. Missing TensorRT engines are built on first use."
        ],
        [
          "spatial_gradient",
          "Optional[dict]",
          "None",
          "覆盖压力、涡旋、耗散和梯度法 WSS 共用的 derived.spatial_gradient，可选 masked_fd、local_wls、gauss 或 adaptive。",
          "Override derived.spatial_gradient for pressure, vortex analysis, dissipation and gradient-based WSS. Choose masked_fd, local_wls, gauss or adaptive."
        ],
        [
          "joint_input_buffer",
          "str",
          "'double'",
          "双 VENC 联合推理默认使用 double，为两组输入分别保留 GPU 缓冲区。选择 single 可共享缓冲区以降低显存占用。",
          "Dual-VENC inference uses separate GPU input buffers by default (double). Choose single to share a buffer and reduce GPU memory use."
        ],
        [
          "dual_venc_method",
          "str",
          "'sdv'",
          "SDV 选择最接近高 VENC 测量值的低 VENC 候选速度。ODV 选择两种编码的联合相位误差最小的候选速度。",
          "SDV selects the low-VENC candidate closest to the high-VENC measurement. ODV minimizes the combined phase error across both encodings."
        ],
        [
          "dual_venc_temporal_difference",
          "bool",
          "False",
          "双 VENC 重建后，用空间邻域中位数复核相邻时相间的速度突变，分两轮修正解缠圈数。默认关闭，适用于完整心动周期。",
          "After dual-VENC reconstruction, use the spatial neighborhood median to check abrupt changes between phases and correct wrap counts in two passes. This option is off by default and assumes a full cardiac cycle."
        ]
      ],
      "needs": []
    }
  }
});
