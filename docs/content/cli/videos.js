handbook.cli({
  "topic": "videos",
  "cli": "video case.h5 --video plane,streamlines --fps 10 --output-dir results/videos --no-cache-write",
  "note": [
    "分别输出切面和流线 MP4，示例帧率 10 fps。GUI 相机和图层需用 Current 3D View 导出。",
    "Export separate plane and streamline videos at 10 fps. Use Current 3D View to capture GUI layers and camera settings."
  ]
});
