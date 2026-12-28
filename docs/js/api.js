function manualMode(){return panel==="py"||panel==="cli"?panel:"ref"}
function apiPage(){
 const mode=manualMode(),py=mode==="py",k=topic,mod=data.modules[k];
 const [, ,part]=location.hash.slice(1).split("/");
 const rows=data.calls.groups[k];
 const code=x=>'<code>'+esc(x)+'</code>';
 const h2=x=>'<h2>'+esc(x)+'</h2>';
 const table=(labels,body)=>'<div class="call-table"><table><thead><tr>'+labels.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+body+'</tbody></table></div>';
 const side=(name,label,entries,body)=>{
  if(py)return functionDetail(k,name.startsWith('@')?name.slice(1):sourceCatalog.aliases[name]||name,body,label);
  const nav=entries.map(([id,caption])=>'<a data-target="'+esc(id)+'" href="#cli/'+k+'/'+esc(id)+'"'+(id===name?' aria-current="page"':'')+'>'+esc(caption)+'</a>').join('');
  const pick=entries.map(([id,caption])=>'<option value="'+esc(id)+'"'+(id===name?' selected':'')+'>'+esc(caption)+'</option>').join('');
  $("#content").innerHTML='<div class="module edition fn call-doc"><nav class="chapter-nav"><h2>'+esc(title(k))+'</h2>'+nav+'</nav><select class="chapter-pick" aria-label="'+esc(title(k))+'">'+pick+'</select><div class="reader-pane"><section class="call-body" id="call-'+esc(name)+'">'+body+'</section></div></div>';
  $('.chapter-pick').onchange=e=>navigate('#'+mode+'/'+k+'/'+e.target.value);
  const scope=cliTopic(k,name);
  if(hasReferences(scope))$(".call-body").insertAdjacentHTML("afterbegin",relatedLink(scope));
  document.querySelectorAll('.call-body pre').forEach(copyCommand);
  const currentLink=$(".chapter-nav a[aria-current=page]");
  if(currentLink){
    const bar=currentLink.closest("nav");
    if(currentLink.getBoundingClientRect().bottom>bar.getBoundingClientRect().bottom)bar.scrollTop+=currentLink.getBoundingClientRect().top-bar.getBoundingClientRect().top-110;
  }
  document.title='PINGU · '+label;
 };
 if(py){
  const id=part?.startsWith("@")?part.slice(1):sourceCatalog.aliases[part]||part;
  const node=functionModel(k).functions.get(id);
  if(!node)return functionTree(k);
  if(node.route.startsWith("@"))return side("@"+id,srcName(node.f),[],catalogueBody(id,table,code,h2));
  const [name,zh,result,en]=rows.find(r=>r[0]===node.route);
  const f=data.calls.functions[name];
  const module=f.public?t("公开接口","Public API"):t("底层函数","Low-level function");
  let body='<div class="call-kind">'+module+' · '+esc(f.module)+'</div><h1>'+esc(name)+'</h1>';
  const isStep=name==="PipelineEngine.run_step";
  body+=purposePanel(sourceCatalog.aliases[name]||name,k);
  body+='<div class="call-signature">'+code(f.signature)+'</div>';
  body+=h2(t('调用示例','Example'));
  if(f.needs?.length){
    const ws=f.needs.includes('ws');
    const names=f.needs.filter(n=>n!=='ws');
    if(ws&&name!=='save_workspace_file')body+='<p class="call-needs">'+t('将 workspace.pingu 换成你的','Replace workspace.pingu with a ')+ '<a href="#py/workspace/load_workspace_file">'+t('已保存工作区','saved workspace')+'</a>'+t('路径。',' path.')+'</p>';
    if(names.length)body+='<p class="call-needs">'+t("需先准备 ","Provide ")+names.map(code).join(", ")+t("，见下方参数表。"," as described below.")+'</p>';
  }
  let example=f.code;
  if(f.needs.includes('ws') && name!=='save_workspace_file'){
    example='from pingu.io.workspace import load_workspace_file\n'+example.replace('\n\n','\n\nws = load_workspace_file("workspace.pingu")\n');
  }
  if(name==="save_workspace_file")body+='<p class="call-needs">'+t('传入当前工作区 ws，另存时请使用新的文件名。','Pass the current workspace as ws and choose a new filename to save a copy.')+'</p>';
  if(isStep)example=example.replace("StepId.GENERATE_PLANES","StepId."+data.calls.steps[k][0]);
  if(k==="placement"&&isStep)body+='<p class="call-needs">'+t('先完成中心线和血管图。此调用会按当前规则重新布面，并写入工作区的结果目录。','Build the centerlines and graph first. This step places planes using the current settings and writes to the workspace results directory.')+'</p>';
  if(name==="generate_label_planes")body+='<p class="call-needs">'+t('这里单独演示原始网格上的标签规则。完整自动布面还会使用分析网格、分组信息及过滤条件。要复现 GUI 的布面流程，请用 ','This example applies label rules on the native grid. For the full GUI workflow with analysis geometry, groups and filters use ')+'<a href="#py/placement/PipelineEngine.run_step">PipelineEngine.run_step</a>'+t('。','.')+'</p>';
  if(name==="pathline_display")body+='<p class="call-needs">'+t('将上一例得到的 tracks 传给 mesh。这里的默认值属于底层函数，GUI 新病例使用球形粒子和 100 ms 渐细尾迹。','Use the tracks from the generation example as mesh. These defaults belong to the low-level function. The GUI starts with spheres and 100 ms tapered trails.')+'</p>';
  if(name==="compute_tke_metrics")body+='<p class="call-needs">'+t('需要实测的速度离散度 sigma 或已有的 tke_array。','Supply measured velocity dispersion (sigma) or an existing tke_array.')+'</p>';
  if(k==="phantoms")example=example.replaceAll('demo_data.h5','data/phantoms/circle_1x1x1mm.h5');
  if(k==="unwrap"&&name==="run_case")example=example.replace('output_dir=', 'phase_unwrap_method="lap4D",\n    output_dir=');
  body+=command(example);
  if(["PINGUConfig.from_config_dir","run_case","run_batch","build_workspace"].includes(name))body+='<a href="#py/interfaces/PINGUConfig">'+t("查看 PINGUConfig 的全部字段及默认值","All PINGUConfig fields and defaults")+'</a>';
  if(f.params.length){
    body+=h2(t('参数','Parameters'));
    if(name==='PINGUConfig')body+='<p>'+t('表中为直接构造时的默认值。from_config_dir() 会先读取 JSON，再应用显式传入的参数。','Constructor defaults are shown. from_config_dir() reads JSON before applying overrides.')+'</p>';
    body+=table([t('参数','Argument'),t('类型','Type'),t('默认值','Default'),t('作用','Meaning')],f.params.map(([key,type,d,cn,eng])=>'<tr><td>'+code(key)+'</td><td>'+esc(type||'—')+'</td><td>'+(d===null?'<b>'+t('必填','Required')+'</b>':code(d))+'</td><td>'+esc(t(cn||eng||'—',eng||'—'))+'</td></tr>').join(''));
  }
  if(k==="skeleton" && ["build_graph_from_points","PipelineEngine.run_step","generate_skeleton_from_mask3d"].includes(name)){
    const at=body.indexOf(h2(t("参数","Parameters")));
    body=at<0?body+graphSteps():body.slice(0,at)+graphSteps()+body.slice(at);
  }
  const sourceKey=sourceCatalog.aliases[name];
  if(sourceKey)body+='<p>'+srcLine(sourceKey)+'</p>';
  side(name,name,[],body);
 }else{
  const basics=[
   ['inspect','inspect demo_data.h5','预览 H5 的采集组和标定信息，不写入文件。','Preview H5 acquisitions and calibration without writing to the file.'],
   ['run','run demo_data.h5 --output-dir results --joint-inference-engine pytorch --no-cache-write','分析病例并在 results 下保存结果。','Analyze the scan and save the results under results.'],
   ['segment','segment demo_data.h5 --joint-inference-engine pytorch --output-dir results/segment --no-cache-write','执行分割及背景校正，跳过布面和测量。','Run segmentation and background correction only.'],
   ['measure','measure demo_data.h5 --plane-mode by_label --joint-inference-engine pytorch --output-dir results/standard --no-cache-write','',''],
   ['video','video demo_data.h5 --video plane --fps 10 --plane-rotation-frames 180 --joint-inference-engine pytorch --output-dir results/video --no-cache-write','以每秒 10 帧导出切面视频。','Export the plane video at 10 frames per second.'],
   ['engine','engine --joint-inference-engine tensorrt-fp16 --autoseg-device cuda:0','为可用的 NVIDIA GPU 预编译 TensorRT FP16 引擎。','Prepare a TensorRT FP16 engine for a compatible NVIDIA GPU.']
  ];
  const entries=[['feature',t('当前功能示例','Feature examples')],...basics.map(([key])=>[key,'pingu-run '+key]),['flags',t('全部选项','All options')]];
  const task=entries.some(([key])=>key===part)?part:(k==='placement'?'measure':'feature');
  const basic=basics.find(([key])=>key===task);
  const cli=task==='feature'?mod.cli:basic?.[1];
  const cmd=cli?(cli.startsWith('python ')?cli:'pingu-run '+cli):'';
  const label=task==='feature'?title(k):task==='flags'?t('全部选项','All options'):'pingu-run '+task;
  let body='<h1>'+esc(label)+'</h1>';
  if(task==="measure")body+=measureControls();
  else if(cmd){
    body+=command(cmd)+'<p>'+inlineValue(basic?t(basic[2],basic[3]):loc(mod.note))+'</p>';
  }else if(task!=='flags')body+='<p>'+t('该功能没有独立的 CLI 命令。','No dedicated CLI command for this feature.')+' <a href="#ref/'+k+'">'+t("GUI 操作","GUI")+'</a>　<a href="#py/'+k+'">'+t("Python 函数","Python")+'</a></p>';
  body+=taskGuide(task,h2);
  if(task==="feature"&&cmd&&cli.startsWith("measure "))body+='<p><a href="#cli/'+k+'/measure">'+t('选择切面方案与附加指标','Choose plane placement and metrics')+' →</a></p>';
  const examples=task==='feature'?mod.more||[]:[];
  if(task==='feature'&&k==='phantoms')body+=h2(t('生成体模','Generate phantoms'))+command('python data/scripts/regenerate_all_phantoms.py --output data/phantoms');
  for(const item of examples)body+=h2(loc(item.title))+command((item.cli.startsWith("python ")?"":"pingu-run ")+item.cli)+'<p>'+inlineValue(loc(item.note))+'</p>';
  const choices=task==="measure"?measures.map(m=>m[3]).join(" ")+" --with --pressure-method --export-planes --plane-spacing-ratio":"";
  const words=[cmd,choices,...examples.map(x=>x.cli).filter(x=>!x.startsWith("python "))].join(" ").split(/\s+/);
  const groups=task==='feature'?data.groupsByTopic[k].filter(g=>isTerminalGroup(k,g)):[];
  for(const group of groups)body+=h2(loc(group.title))+table([t("参数","Parameter"),t("默认值","Default"),t("作用","Meaning")],group.options.map(i=>{
    const [key,d,cn,en]=mod.options[i];
    return '<tr><td>'+code(key)+'</td><td>'+code(d)+'</td><td>'+inlineValue(t(cn,en))+'</td></tr>';
  }).join(''));
  const shown=new Set(groups.flatMap(g=>g.options.map(i=>mod.options[i][0])));
  const flags=data.calls.flags.filter(([opt])=>task==='flags'||opt.split(', ').some(x=>words.includes(x)&&!shown.has(x)));
  if(flags.length)body+=(task==="flags"?"":h2(t("命令选项","Options")))+table([t('选项','Option'),t('取值','Value'),t('默认值','Default'),t('作用','Meaning')],flags.map(([opt,key,help,choices,flag,meta,cn,kind,initial,initialEn])=>'<tr><td>'+code(opt)+'</td><td>'+esc(flag?t('开关','Switch'):choices.length?choices.join(' / '):t(kind,meta))+'</td><td>'+code(t(initial,initialEn))+'</td><td>'+esc(t(cn||help,help))+'</td></tr>').join(''));
  if(cmd||task==="flags")body+=h2(t('终端帮助','Help'))+command(task==='flags'?'pingu-run --help-all':'pingu-run '+cli.split(' ')[0]+' --help');
  side(task,label,entries,body);
  if(task==='measure')bindMeasure();
 }
}
