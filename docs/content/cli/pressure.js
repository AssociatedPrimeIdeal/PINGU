handbook.cli({
  "topic": "pressure",
  "cli": "measure case.h5 --with pg --pressure-method ppe --output-dir results/pressure --no-cache-write",
  "note": [
    "`--with pg` 输出压力梯度和相对压力场。切面对及方向在 GUI 选择。",
    "`--with pg` exports the pressure gradient and relative pressure field. Select ordered plane pairs in the GUI."
  ]
});
