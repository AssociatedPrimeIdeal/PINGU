handbook.cli({
  "topic": "edit",
  "cli": "measure case.h5 --add-plane-with-normal 12 36 80 0 0 1 --plane-coordinates local --output-dir results/manual --no-cache-write",
  "note": [
    "六个示例值依次为局部中心坐标（mm）与法向分量。轮廓编辑仅限 GUI。",
    "The six sample values give the local center in mm followed by the normal vector. Contour editing requires the GUI."
  ]
});
