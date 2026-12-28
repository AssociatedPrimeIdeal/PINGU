handbook.gui({
  "topic": [
    "wss",
    3,
    "壁面剪切应力（WSS）",
    "Wall shear stress (WSS)",
    [
      "segment",
      "bgc"
    ],
    [
      "Advanced Metrics：按需选择物理量",
      "流体常数 · fluid.json",
      "壁面剪切应力 · wss.json"
    ],
    "沿血管壁的向内法线，在 h、2h、3h 处取速度。默认假设壁面速度为零，用二次最小二乘拟合估算近壁切向速度梯度，乘以动力黏度得到壁面剪切应力（Pa）。",
    "Sample velocity at h, 2h and 3h along the inward wall normal. The default quadratic least-squares fit assumes zero velocity at the wall. Multiply the tangential velocity gradient by dynamic viscosity to obtain WSS in Pa.",
    "先核对动力黏度的单位（mPa·s）、血管壁的完整性和采样距离。沿法线向内的采样点必须位于有效管腔内。数据缺失不能解释为壁面剪切应力低。",
    "Check dynamic viscosity in mPa·s, wall continuity and sampling distance. Samples along the inward normal must lie inside the valid lumen. Missing data do not indicate low wall shear stress."
  ],
  "settings": {
    "entry": [
      "右击 Advanced metrics → Basic → Calculate → WSS · 详细设置见 Advanced → WSS",
      "Right-click Advanced metrics → Basic → Calculate → WSS · Settings under Advanced → WSS"
    ],
    "options": [
      [
        "Fluid → Viscosity (mPa·s)",
        "4 mPa·s",
        "动力黏度。相同速度梯度下，WSS 与黏度成正比。",
        "Dynamic viscosity. For a fixed velocity gradient, WSS scales linearly with viscosity."
      ],
      [
        "1. Wall / Iterations",
        "Laplacian / 15",
        "`Laplacian` 平滑掩膜等值面，`SDF + Taubin` 从有符号距离场重建壁面再做 Taubin 平滑。迭代次数设为 `0` 关闭网格平滑。",
        "`Laplacian` smooths the mask isosurface. `SDF + Taubin` reconstructs the wall from a signed distance field and applies Taubin smoothing. `0` disables mesh smoothing."
      ],
      [
        "2. Normal / Gaussian σ (vox)",
        "Mask gradient / 1 voxel",
        "`Mask gradient` 从高斯平滑后的掩膜取向内法线，σ 以最小体素间距为单位。`Mesh` 使用网格顶点法线。",
        "`Mask gradient` derives inward normals from a smoothed mask, with σ in units of the smallest voxel spacing. `Mesh` uses vertex normals."
      ],
      [
        "3. Distance",
        "Directional voxel",
        "`Directional voxel` 按法线方向的体素间距设步长，`Diameter / 6` 取沿法线的管腔深度除以 6，`Fixed` 使用固定毫米值。",
        "`Directional voxel` uses the voxel spacing along the normal. `Diameter / 6` divides lumen depth along that normal by six. `Fixed` uses a distance in mm."
      ],
      [
        "Distance factor / Fixed distance (mm)",
        "1 / 1 mm",
        "前两种距离模式乘以 `Distance factor`。`Fixed` 只读取 `Fixed distance (mm)`。",
        "`Distance factor` multiplies the first two step sizes. `Fixed` reads only `Fixed distance (mm)`."
      ],
      [
        "Limit depth by diameter",
        "On",
        "按采样点数和局部管腔深度缩短步长，防止采样点越过对侧壁。关闭后仍会剔除越界剖面。",
        "Shortens steps for the probe count and available lumen depth to keep samples inside the opposite wall. Out-of-lumen profiles remain invalid when disabled."
      ],
      [
        "4. Interpolation",
        "Trilinear",
        "`Trilinear` 用三线性插值，`Masked linear` 只用腔内样本并归一化权重，`Cubic` 用三次插值。",
        "`Trilinear` uses linear interpolation in three dimensions. `Masked linear` renormalizes weights over lumen samples. `Cubic` uses third-order interpolation."
      ],
      [
        "5. Derivative",
        "Three-point quadratic LS",
        "`Two-point quadratic` 用两个腔内点拟合二次曲线，`Three-point quadratic LS` 用三点做二次最小二乘，`Quintic spline` 用五点估计壁面导数。`Spatial gradient` 直接采样速度梯度张量。",
        "`Two-point quadratic` fits two lumen samples. `Three-point quadratic LS` fits a quadratic to three by least squares. `Quintic spline` uses five samples. `Spatial gradient` samples the velocity gradient tensor directly."
      ],
      [
        "3–4. Wall gradient",
        "Normalized linear",
        "仅在 `Spatial gradient` 下替代距离和插值设置。`Nearest` 取最近有效张量，`Normalized linear` 对有效邻点做归一化线性插值，`Local extrapolation` 局部拟合后外推至壁面。",
        "Replaces distance and interpolation for `Spatial gradient`. `Nearest` takes the closest valid tensor, `Normalized linear` rescales valid interpolation weights, and `Local extrapolation` fits nearby tensors and extrapolates to the wall."
      ],
      [
        "6. Projection",
        "Tangential derivative",
        "只读。剖面法取壁面速度导数的切向分量，梯度法显示 `Symmetric tensor`，从对称张量求切向应力。",
        "Read-only. Profiles use the tangential component of the wall derivative. Gradient mode shows `Symmetric tensor` and projects the symmetric tensor onto the wall tangent."
      ]
    ],
    "result": [
      "Content → WSS (Pa) 显示壁面分布。Plane Curve → WSS Mean (Pa) 对切面与壁面交线上的有效点取均值，缺少有效点的时相留空。",
      "Content → WSS (Pa) displays the wall map. Plane Curve → WSS Mean (Pa) averages valid samples along the wall intersection and leaves phases without valid points blank."
    ],
    "configs": [
      "wss",
      "fluid",
      "derived"
    ],
    "image": "aorta-advanced",
    "links": [
      "flow",
      "quality"
    ]
  },
  "sections": [
    {
      "options": [
        1,
        2
      ],
      "title": [
        "重建壁面与法线",
        "Reconstruct the wall and normals"
      ],
      "usage": [
        "在 `Wall` 中选择壁面重建方法，调整 `Iterations`。设为 `0` 可关闭网格平滑。`Normal` 单独控制法线估计。",
        "Choose a method under `Wall` and adjust `Iterations`. Set it to `0` to disable mesh smoothing. `Normal` controls how normals are estimated."
      ],
      "path": ""
    },
    {
      "options": [
        7,
        8
      ],
      "title": [
        "选择壁面导数算法",
        "Choose a wall derivative method"
      ],
      "usage": [
        "`Three-point quadratic LS` 沿法线取三个腔内点拟合。选择 `Spatial gradient` 后改为采样梯度张量，用 `Wall gradient` 设置插值或外推方式。",
        "`Three-point quadratic LS` fits three intraluminal samples along the normal. `Spatial gradient` samples the gradient tensor instead. Set interpolation or extrapolation under `Wall gradient`."
      ],
      "path": ""
    },
    {
      "options": [
        3,
        4,
        5,
        6
      ],
      "title": [
        "限制剖面采样深度",
        "Limit profile sampling depth"
      ],
      "usage": [
        "启用 `Limit depth by diameter`，程序会按局部管腔深度缩短采样步长。要直接指定毫米步长，在 `Distance` 中选 `Fixed`。",
        "Enable `Limit depth by diameter` to shorten the step according to local lumen depth. To specify the step in millimeters, choose `Fixed` under `Distance`."
      ],
      "path": ""
    },
    {
      "options": [
        0,
        9
      ],
      "title": [
        "核对黏度和切向应力",
        "Check viscosity and tangential stress"
      ],
      "usage": [
        "速度梯度相同时，WSS 与 `Viscosity` 成正比。`Projection` 显示当前算法使用的切向投影方式，由程序自动设置。",
        "At a fixed velocity gradient, WSS scales linearly with `Viscosity`. The read-only `Projection` shows the tangential projection used by the selected method."
      ],
      "path": ""
    }
  ],
  "figures": {
    "wss/1": [
      [
        "gui/adv2",
        750,
        531,
        [
          [
            8,
            88,
            734,
            74,
            "选择壁面重建方式和迭代次数",
            "Choose wall reconstruction and iterations"
          ],
          [
            8,
            164,
            734,
            74,
            "设置法线和高斯尺度",
            "Set normals and Gaussian scale"
          ]
        ]
      ]
    ],
    "wss/7": [
      [
        "gui/adv2",
        750,
        531,
        [
          [
            8,
            375,
            734,
            33,
            "选择壁面导数算法",
            "Select the wall derivative"
          ],
          [
            8,
            410,
            734,
            22,
            "核对投影方式",
            "Check projection"
          ]
        ]
      ],
      [
        "gui/wgrad2",
        750,
        431,
        [
          [
            8,
            240,
            734,
            33,
            "选择壁面梯度采样",
            "Choose wall gradient sampling"
          ],
          [
            8,
            275,
            734,
            33,
            "使用空间梯度",
            "Use spatial gradient"
          ]
        ]
      ]
    ],
    "wss/3": [
      [
        "gui/adv2",
        750,
        531,
        [
          [
            8,
            240,
            734,
            74,
            "设置采样距离",
            "Set sampling distance"
          ],
          [
            8,
            314,
            734,
            22,
            "用管径限制深度",
            "Limit depth by diameter"
          ],
          [
            8,
            340,
            734,
            33,
            "选择插值方式",
            "Choose interpolation"
          ]
        ]
      ]
    ],
    "wss/0": [
      [
        "gui/adv1",
        750,
        261,
        [
          [
            8,
            88,
            734,
            39,
            "核对动力黏度",
            "Check dynamic viscosity"
          ]
        ]
      ]
    ]
  },
  "fields": null,
  "details": {
    "name": "WSS",
    "summary": [
      "计算各时相的壁面剪切应力。",
      "Calculate wall shear stress at each phase."
    ],
    "path": "Planes & Measurements → Actions → Step parameters → Advanced Metrics → Basic → Calculate → WSS",
    "output": [
      "Content → WSS (Pa) 显示壁面分布，Plane Curve → WSS Mean (Pa) 显示切面均值。",
      "Content → WSS (Pa) shows the wall distribution. Plane Curve → WSS Mean (Pa) shows the mean at each cut."
    ],
    "params": [
      [
        "动力黏度",
        "float",
        ""
      ],
      [
        "壁面重建与迭代次数",
        "enum / int",
        ""
      ],
      [
        "法线估计与高斯平滑尺度",
        "enum / float",
        ""
      ],
      [
        "采样距离方式",
        "enum",
        ""
      ],
      [
        "距离倍数与固定步长",
        "float / float",
        ""
      ],
      [
        "按管径限制采样深度",
        "bool",
        ""
      ],
      [
        "速度插值方式",
        "enum",
        ""
      ],
      [
        "壁面导数算法",
        "enum",
        ""
      ],
      [
        "壁面梯度采样方式",
        "enum",
        ""
      ],
      [
        "切向投影",
        "display",
        ""
      ]
    ],
    "returns": [
      "run_case 返回单个病例的结果字典。",
      "run_case returns a result dictionary for one case."
    ],
    "python": "from pingu import PINGUConfig, run_case\n\ncfg = PINGUConfig.from_config_dir(\n    requested_metrics=[\"wss\"],\n    background_phase_write_cache=False,\n    write_segmentation_cache=False,\n)\nsummary = run_case(\"demo_data.h5\", config=cfg)"
  },
  "methods": [
    {
      "title": [
        "壁面重建与法向",
        "Wall reconstruction and normals"
      ],
      "body": [
        "每个时相用原始分辨率的分割确定血管壁。默认提取二值分割表面，做 15 次拉普拉斯平滑，再利用平滑后的分割梯度确定朝向管腔的法线。SDF + Taubin 是另一种可选表面方法。",
        "For each phase, PINGU uses the native-resolution segmentation. By default it extracts the binary mask surface, applies 15 Laplacian smoothing passes and uses the gradient of a blurred mask to orient the inward normals. SDF + Taubin is an alternative surface method."
      ]
    },
    {
      "title": [
        "近壁速度采样",
        "Near-wall velocity sampling"
      ],
      "body": [
        "默认步长 h 取沿法线方向的速度体素间距，且不超过沿该方向连续管腔深度 D 的四分之一。用三线性插值在 h、2h、3h 处取得速度。过窄、采样越界或缺少有效速度时，该点可能留空。",
        "The default step h is the directional voxel pitch of the velocity grid, capped at one quarter of the continuous lumen depth D along the normal. Trilinear interpolation gives velocities at h, 2h and 3h. Insufficient depth, an out-of-bounds probe or missing velocities may leave a gap."
      ]
    },
    {
      "title": [
        "速度梯度与剪切应力",
        "Velocity gradients and shear"
      ],
      "body": [
        "默认把壁面速度设为零，用三个采样点做二次最小二乘拟合。取壁面处导数的切向分量，乘以动力黏度 μ。若 u₁、u₂、u₃ 表示同一切向分量，速度用 m/s，h 用 m，μ 用 Pa·s，则该方向应力如下。色图显示剪切应力向量的模。",
        "The default quadratic least-squares fit uses three samples and zero velocity at the wall. Multiply the tangential part of the wall derivative by dynamic viscosity μ. For one tangential component u₁, u₂, u₃ in m/s, h in m and μ in Pa·s, this gives the shear component below. The map displays the vector magnitude."
      ],
      "formula": "τ = μ (31u₁ + 26u₂ − 15u₃) / (38h)"
    },
    {
      "title": [
        "单点计算",
        "Single-point calculation"
      ],
      "body": [
        "假设步长为 2 mm，三个采样点沿同一切向的速度依次为 0.10、0.18、0.24 m/s。拟合得到壁面剪切率 55 s⁻¹。动力黏度取 4 mPa·s 时，该方向应力为 0.22 Pa。",
        "For an illustrative 2 mm step and tangential velocities of 0.10, 0.18 and 0.24 m/s, the fitted wall shear rate is 55 s⁻¹. A dynamic viscosity of 4 mPa·s gives 0.22 Pa along this direction."
      ]
    }
  ]
});
