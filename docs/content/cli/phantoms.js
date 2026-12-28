handbook.cli({
  "topic": "phantoms",
  "cli": "measure data/phantoms/circle_1x1x1mm.h5 --output-dir results/phantom --no-cache-write",
  "more": [
    {
      "title": [
        "双切面压差基准",
        "Two-plane pressure benchmark"
      ],
      "cli": "python data/scripts/pressure_benchmark.py --kinds straight --cases 30 --sampling average --measure --output data/pressure_phantoms",
      "note": [
        "使用直管几何 30，体素内平均采样，生成后执行测量。",
        "Generate straight geometry 30 with voxel averaging and run all estimators."
      ]
    }
  ],
  "note": [
    "在源码根目录执行。生成器使用新目录，测量输入为 1 mm 各向同性圆管。",
    "Run from the source root with a new output folder. The measurement input is the isotropic 1 mm circular tube."
  ]
});
