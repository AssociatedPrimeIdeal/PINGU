function taskGuide(name,h2){
 const p=(cn,en)=>'<p>'+inlineValue(t(cn,en))+'</p>';
 const next=(key,cn,en)=>'<p><a href="#cli/'+topic+'/'+key+'">'+esc(t(cn,en))+' →</a></p>';
 const example=(cn,en,line,zh,eng)=>h2(t(cn,en))+command("pingu-run "+line)+p(zh,eng);
 switch(name){
 case "inspect":
  return h2(t("先核对输入","Check the acquisition"))+
  p("逐组查看 H5 路径、矩阵、时相数、空间轴顺序、体素间距、RR 和 VENC。Demo 应显示根组 `/`、30 个时相和三个方向各 150 cm/s。先解决预览中的错误，再开始处理。","Read the H5 group, matrix, phases, axis order, voxel spacing, RR and VENC for each acquisition. The demo has one root group `/`, 30 phases and 150 cm/s on each axis. Resolve any preview errors before processing.")+
  example("一次检查多个文件","Inspect several files","inspect scan1.h5 scan2.h5","在同一条命令后依次列出文件。发现读取错误时退出码为 1。这个子命令只读 H5，不需要输出目录。","List the files in order. A read error returns exit code 1. This read-only H5 command takes no output directory.")+
  p("已有分割时先核对标签。缺少分割的兼容复数 H5 可使用 v1 模型。DICOM 目录可直接交给 `run`。","Review any existing labels. A compatible complex H5 without labels can use the v1 model. Pass DICOM directories directly to `run`.")+next("run","开始分析","Run the analysis");
 case "run":
  return h2(t("运行范围","What runs"))+
  p("从输入加载到自动布面和基础切面测量。默认读取随程序提供的配置。用 `--config-dir` 指向整套配置目录，命令行显式指定的值优先。单独更换切面方案可直接使用 `--plane-config`。","Loads the scan, places planes and calculates basic plane metrics. Bundled settings apply by default. Use `--config-dir` for a complete configuration directory. Explicit flags override those settings. Use `--plane-config` to replace just the vessel plan.")+
  example("批量处理","Process a batch","run ./cases --joint-inference-engine pytorch --output-dir results/batch --no-cache-write","把 H5 放进 `cases`。在 `results/batch/batch_report.html` 查看每例状态。单例结果在对应子目录的 `analysis_report.html`，实际参数见 `config.json`。","Place the H5 files in `cases`. Review each status in `results/batch/batch_report.html`. Each case folder contains `analysis_report.html` and the effective settings in `config.json`.")+
  example("双 VENC 输入","Dual-VENC input","run dual.h5 --dual-venc-mode dv --dual-venc-method sdv --output-dir results/dv --no-cache-write","在双 VENC 文件中用 `dv` 联合重建，`sdv` 为标准方案，`odv` 为优化方案。只看低 VENC 或高 VENC 采集时分别使用 `lv` 或 `hv`。","Use `dv` for combined reconstruction. Choose standard `sdv` or optimal `odv`. Use `lv` for the low-VENC acquisition alone or `hv` for the high-VENC acquisition alone.")+next("measure","选择切面方案与指标","Choose a plane placement method and metrics");
 case "segment":
  return h2(t("复用与重算","Reuse or recompute"))+
  p("这一步加载或生成分割，按需完成背景相位校正，随后停止。检查病例目录下 `summary.json` 的 `segmentation_source` 和 `segmentation_output`。复用已有标签时，可能没有新生成的分割文件。","Loads or generates a segmentation, applies background correction as needed, then stops. Check `segmentation_source` and `segmentation_output` in the case’s `summary.json`. Reusing existing labels may produce no new mask file.")+
  example("只重算自动生成的缓存","Refresh generated caches","segment demo_data.h5 --joint-inference-engine pytorch --autoseg-device cpu --force-recompute-seg --force-recompute-corr --output-dir results/refresh --no-cache-write","需要兼容的复数 H5 和 v1 模型。`--force-recompute-seg` 保留原始或导入标签。若要本次忽略全部内嵌分割，用 `--ignore-embedded-segmentation`。","Requires a compatible complex H5 and the v1 model. `--force-recompute-seg` preserves original and imported labels. Use `--ignore-embedded-segmentation` to bypass all embedded labels for this run.")+
  p("`--no-cache-write` 允许读取缓存，阻止把新结果写回输入 H5。输出目录仍会保存结果。之后单独运行 `measure` 时，源文件若没有缓存，可能再次推理。","`--no-cache-write` allows cache reads and prevents new caches from being written back to the input H5. Results still go to the output folder. A later `measure` may run inference again if the source has no cache.");
 case "measure":
  return h2(t("核对结果","Check the result"))+
  p("在含有 `demo_data.h5` 的目录执行。相对路径从当前工作目录解析，含空格的路径用双引号括起。更换参数比较结果时，请同时更换 `--output-dir`。","Run in the folder containing `demo_data.h5`. Relative paths start in the working directory. Double-quote paths containing spaces. Use a different `--output-dir` when comparing settings.")+
  p("`plane_positions.json` 保存切面中心和法向，`plane_qc.json` 记录布面和跳过的原因，`plane_metrics.json` 保存测量。打开 `analysis_report.html` 核对位置和曲线。","`plane_positions.json` stores centers and normals. Check `plane_qc.json` for placement decisions and `plane_metrics.json` for measurements. Review positions and curves in `analysis_report.html`.")+
  p("要单独保存几何，可追加 `--export-planes positions.json`。规则文件决定如何生成新切面，位置文件用来复用已生成的切面。","Append `--export-planes positions.json` to save a separate copy of the geometry. A plan generates new planes. A positions file transfers existing planes.");
 case "video":
  return h2(t("选择视频内容","Choose the video"))+
  p("默认导出 `plane`。用逗号连接 `plane,wss,tke,pg,streamlines` 中所需的类型。播放帧率由 `--fps` 控制。上面的例子以 10 fps 播放 180 帧，时长 18 秒。","The default is `plane`. Choose a comma-separated subset of `plane,wss,tke,pg,streamlines`. Set playback speed with `--fps`. The 180-frame rotation above takes 18 seconds at 10 fps.")+
  example("固定视角导出流线","Export streamlines with a fixed camera","video demo_data.h5 --video streamlines --no-rotate-dynamic-video --fps 10 --joint-inference-engine pytorch --output-dir results/flow --no-cache-write","取消动态旋转时相机保持固定。要看压力场，使用 `--with pg --video pg`。在病例 `summary.json` 的 `videos` 下检查实际输出路径。","Disabling dynamic rotation keeps the camera fixed. Use `--with pg --video pg` for a pressure video. Check `videos` in the case’s `summary.json` for the output paths.");
 case "engine":
  return h2(t("在目标 GPU 上准备","Prepare on the target GPU"))+
  p("先安装 v1 权重和兼容的 NVIDIA 驱动、CUDA 与 TensorRT。此命令不读取病例，只构建或检查引擎缓存。成功后终端会列出缓存路径。","Install the v1 weights and compatible NVIDIA drivers, CUDA and TensorRT. This command builds or verifies the engine cache without loading a case. On success the terminal prints the cache paths.")+
  example("使用已准备的引擎","Use the prepared engine","run demo_data.h5 --joint-inference-engine tensorrt-fp16 --autoseg-device cuda:0 --output-dir results/trt --no-cache-write","保持设备和精度一致。需要 FP32 时两条命令都改用 `tensorrt-fp32`。没有 TensorRT 时直接用 `run` 或 `segment` 搭配 `--joint-inference-engine pytorch --autoseg-device cpu`，跳过预编译。","Use the same device and precision. For FP32 set `tensorrt-fp32` in both commands. Without TensorRT, skip precompilation and use `run` or `segment` with `--joint-inference-engine pytorch --autoseg-device cpu`.");
 default:return "";
 }
}
