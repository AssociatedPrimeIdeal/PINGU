function refPath(k,id){return id==="papers"?referencesPath(k):"#ref/"+k+"/"+id}
function guiPath(k,record) {
 const right=t("右击 ","Right-click ");
 const special={
    smooth:"Centerline & Planes → "+right+"Place planes → Advanced → Path smoothing",
    placement:"Centerline & Planes → "+right+"Place planes → Basic → Placement method",
    unwrap:"Preprocessing → "+right+"Unwrap phase",noise:"Preprocessing → "+right+"Noise removal",
    edit:"Browser → "+t("右击切面","Right-click a plane")+" → Edit Plane",
    workspace:"File → Save Workspace   (Ctrl+S)"
 };
 if(["wss","tke","pressure","vortex","dissipation"].includes(k))
   return "Planes & Measurements → "+right+"Advanced metrics → Basic → Calculate → "+record.name;
 return special[k]||record.path;
}
function definition(k,row,i){
 const [native,initial,zh,en]=row;
 const [name]=data.functionInfo[k].params[i];
 const def=initial==="—"?"":'<span class="arg-default">'+t("默认 ","Default ")+'<code>'+esc(initial)+'</code></span>';
 return '<div class="arg-line" id="option-'+i+'"><dt><a href="'+refPath(k,'option-'+i)+'">'+inlineValue(native)+'</a>'+
   (lang?"":'<span class="arg-zh">'+esc(name)+'</span>')+def+'</dt><dd>'+inlineValue(t(zh,en))+'</dd></div>';
}
function technicalDetails(k,group){
 const rows=group.options.map(i=>{
   const [name,type]=data.functionInfo[k].params[i];
   const [,json=""]=data.lessons.fields[k]?.[i]||[];
   const fields=json.split(" | ").filter(Boolean).map(key=>key.replace(/^([^.]+)\./,"$1.json → "));
   const kind=type.replaceAll("action",t("操作","action")).replaceAll("display",t("只读","read-only"));
   const lines=[["JSON",fields]];
   const mapping=lines.filter(([,vals])=>vals.length).map(([label,vals])=>'<div><b>'+label+'</b><span>'+
     vals.map(value=>'<code>'+esc(value)+'</code>').join("<br>")+'</span></div>').join("");
   if(!mapping)return "";
   return '<div id="arg-'+i+'"><dt>'+inlineValue(t(name,data.modules[k].options[i][0]))+
     ' <span class="arg-type">'+esc(kind)+'</span></dt><dd>'+mapping+'</dd></div>';
 }).join("");
 if(!rows)return "";
 return '<details class="operation-config" data-open="config-'+group.options[0]+'"><summary>'+
   t("参数类型与配置","Parameter types and configuration")+'</summary><dl>'+rows+'</dl></details>';
}

function examples(k){
 let html="";
 if(k==="workspace")html='<p>'+t("本例首次保存的建议路径（系统文档目录下）","Suggested path inside the system Documents folder for the demo")+'</p>'+command("PINGU/Results/demo_data/workspace.pingu")+
   '<p>'+t("在 Log 中查看 Workspace saved 后的实际路径。Review & Export → Open results folder 打开自动结果目录。","Find the saved path after Workspace saved in the log. Review & Export → Open results folder opens the automatic output folder.")+'</p>';
 if(k==="display")html='<p>'+t("要在所有时相使用同一灰阶范围，打开 Display → Image → Range，选择 Lock across phases。","To keep one grayscale range across phases, choose Display → Image → Range → Lock across phases.")+'</p>';
 if(k==="particles")html='<p>'+t("选中 AAO 1，选择 Inside current contour 和 Single batch，从当前时相释放一次粒子，再点 Play。","Select AAO 1. Choose Inside current contour and Single batch to release particles once at the current phase, then click Play.")+'</p>';
 return html;
}
function guiFigures(k,part){
 const rows=data.guiFigures[k+"/"+part];
 if(!rows?.length)return "";
 const page=([image,w,h,marks],i)=>{
  const legend=marks.map((mark,j)=>'<li><span>'+(j+1)+'</span>'+esc(mark[4+lang])+'</li>').join("");
  const spots=marks.map(([x,y,a,b],j)=>{
    const shared=marks.some(([x2,y2,w2,h2],m)=>m!==j&&Math.abs(y2+h2/2-y-b/2)<Math.min(23,(b+h2)/2)&&Math.abs(x2-x)>60);
    let where=shared&&y>35&&x>w*.12?' above':'';
    if(image==="gui/land"||image==="gui/layout")where=y<130?" under":x>180?" after":"";
    if(image==="gui/unwrap0"&&y>h*.75)where=" under";
    if(image==="gui/samplevideo"&&j===1)where=" after";
    if(image==="gui/samplevideo"&&j===0)where="";
    if(image==="gui/roi"&&x>200)where=" above";
    if(image==="gui/plane0"&&x>150)where=" after";
    if(image==="gui/input0"&&x>260)where=" above";
    return '<span class="gui-spot'+where+'" style="left:'+(x*100/w)+'%;top:'+(y*100/h)+'%;width:'+(a*100/w)+'%;height:'+(b*100/h)+'%"><b>'+(j+1)+'</b></span>';
  }).join("");
  const caption=marks.map(m=>m[4+lang]).join(' · ');
  return '<figure class="gui-figure'+(w>1080?' broad':'')+'" data-shot="'+esc(image)+'" style="--shot-width:'+Math.min(1160,Math.round(w*1.08+40))+'px;--detail-width:'+Math.max(410,Math.min(1780,Math.round(w*1.46+44)))+'px">'+
   '<button type="button" class="gui-image" aria-label="'+esc(t('放大标注图','Enlarge annotated screenshot')+' · '+caption)+'"><span class="gui-frame" style="aspect-ratio:'+w+'/'+h+'">'+
   '<img alt="'+esc(caption)+'" loading="lazy" decoding="async" width="'+w+'" height="'+h+'">'+
   '<span class="gui-overlay" aria-hidden="true">'+spots+'</span></span></button>'+
   '<figcaption><ol>'+legend+'</ol></figcaption></figure>';
 };
 return '<div class="gui-figures">'+rows.map(page).join("")+'</div>';
}
function bindGuiFigures(section){
 for(const fig of section.querySelectorAll(".gui-figure")){
  const image=fig.querySelector("img");
  if(image.hasAttribute("src"))continue;
  image.src=imageURL(fig.dataset.shot);
  const spots=fig.querySelectorAll(".gui-spot");
  fig.querySelectorAll("li").forEach((item,i)=>{
    item.onmouseenter=()=>{for(const [j,spot]of spots.entries())spot.classList.toggle("faint",j!==i)};
    item.onmouseleave=()=>spots.forEach(s=>s.classList.remove("faint"));
  });
  fig.querySelector(".gui-image").onclick=()=>{
   const home=$("#zoomContent"),modal=$("#zoom"),detail=fig.cloneNode(true);
   detail.querySelector("img").loading="eager";
   const close=detail.querySelector(".gui-image");
   close.setAttribute("aria-label",t("关闭","Close"));
   close.onclick=()=>modal.close();
   home.replaceChildren(detail);modal.showModal();
   const target=detail.querySelector(".gui-spot").getBoundingClientRect(),box=home.getBoundingClientRect();
   home.scrollLeft+=target.left-box.left+target.width/2-box.width/2;
   home.scrollTop+=target.top-box.top+target.height/2-box.height/2;
  };
 }
}

function isTerminalGroup(k,g){
 return k==="interfaces"||k==="phantoms"||g.options.every(i=>data.modules[k].options[i][0].startsWith("--"));
}

function operationId(group) {
  return "task-" + group.options[0];
}
function reference(){
  const k=topic,m=data.modules[k],item=data.functionInfo[k],groups=data.groupsByTopic[k].filter(g=>!isTerminalGroup(k,g));
  if(k==="interfaces"||k==="phantoms"){
    const phantom=k==="phantoms";
    const head=phantom?t("打开体模并测量","Measure a phantom"):t("批量处理","Batch processing");
    const text=phantom?t("用 File → Load H5 打开生成的体模文件，选择 Build Centerlines & Planes，再运行 Basic metrics。体模脚本及参数见 CLI 命令。","Open a generated phantom with File → Load H5, choose Build Centerlines & Planes, then run Basic metrics. See CLI for generation scripts."):t("在 GUI 中用 File → Load H5 打开一个病例，点击 Analyze case 进行分析。批量运行可用 Python 的 run_batch 或命令行。","Choose File → Load H5 and Analyze case to process one case. For a batch, use run_batch in Python or the CLI.");
    $("#content").innerHTML='<div class="module edition fn"><nav class="chapter-nav"><h2>'+esc(head)+'</h2></nav><div class="reader-pane"><section class="operation"><h1>'+esc(head)+'</h1><p>'+esc(text)+'</p>'+guiFigures(k,0)+'<p><a href="#py/'+k+'">Python</a>　<a href="#cli/'+k+'">CLI</a></p></section></div></div>';
    return;
  }
  const refs=hasReferences(k);
 const demoTargets={
   input:[2,t("打开 Demo 数据","Open the demo scan")],
   placement:[8,t("手动添加切面","Place a plane manually")],
   edit:[9,t("调整切面位置","Adjust a plane")],
   workspace:[7,t("保存与重开工作区","Save and reopen a workspace")],
   flow:[5,t("查看 AAO 1 流量曲线","View the AAO 1 flow rate curve")],
   stream:["streamlines",t("生成流线","Generate streamlines")],
   particles:["pathlines",t("从 AAO 1 释放粒子","Release particles from AAO 1")],
   quality:[6,t("查看质控报告","Review the QC report")],
   reports:[13,t("导出结果","Export results")]
 };
  const demoLink=demoTargets[k];
  const operations=groups.map(g=>[operationId(g),loc(g.title)]);
  const example=examples(k);
  const more=[["output",t("输出","Outputs")]];
  if(example)more.push(["examples",t("示例","Examples")]);
  if(refs)more.push(["papers",t("参考文献","References")]);
  const link=([id,text])=>'<a data-target="'+id+'" href="'+refPath(k,id)+'">'+esc(text)+'</a>';
  const option=([id,text])=>'<option value="'+id+'">'+esc(text)+'</option>';
  const nav='<nav class="chapter-nav" aria-label="'+esc(title(k))+'"><h2><a class="module-home" href="#ref/'+k+'">'+esc(title(k))+'</a></h2>'+
    operations.map(link).join("")+'<div class="more-links">'+more.map(link).join("")+'</div>'+
    (demoLink?'<a class="feature-demo" href="#guide/'+demoLink[0]+'">Demo · '+esc(demoLink[1])+'</a>':"")+'</nav>';
  const mobile='<select class="chapter-pick" aria-label="'+esc(title(k))+'"><optgroup label="'+esc(title(k))+'">'+
    operations.map(option).join("")+'</optgroup>'+more.map(option).join("")+'</select>';
  const parts=groups.map(group=>{
    const path=group.path||guiPath(k,item);
    const note=!(k==="placement"&&group.options[0]===20)&&(group===groups[0]||group.options.length>1||k==="quality")?loc(group.usage):"";
    const body=group.options.map(idx=>definition(k,m.options[idx],idx)).join("");
    const repeated=group.options.length===1&&m.options[group.options[0]][0]===path;
    const trail=repeated?"":'<div class="menu-path">'+path.split(" → ").map(esc).join(' <span aria-hidden="true">›</span> ')+'</div>';
    const head='<h1>'+esc(loc(group.title))+'</h1>'+trail;
    return '<section class="operation" hidden id="'+operationId(group)+'">'+head+
      (note?'<p class="operation-usage">'+inlineValue(note)+'</p>':'')+
      guiFigures(k,group.options[0])+'<dl class="arglist" aria-label="'+t("参数与操作","Parameters and actions")+'">'+body+'</dl>'+technicalDetails(k,group)+'</section>';
  }).join("");
  const panelHTML=(id,html)=>'<section id="'+id+'" hidden><h1>'+esc(more.find(row=>row[0]===id)[1])+'</h1>'+html+'</section>';
  let extra="";
  if(k==="workspace")extra='<p>'+t("工作区内含幅度图、速度场、分割、中心线、切面、轮廓、已算出的测量值、参数和当前时相。保留原 H5 用于重新载入和联合推理。HTML 报告、视频和外部逐像素结果各自保存。","The workspace contains magnitude, velocities, segmentation, centerlines, planes, contours, computed measurements, settings and the current phase. Keep the H5 for a source reload or new inference. Reports, videos and external pixelwise outputs stay separate.")+'</p>';
  if(k==="dicom")extra+='<details class="format-guide" data-open="vendors" id="vendors"><summary>'+t("支持的 DICOM 导出格式","Supported DICOM exports")+'</summary>'+loc(data.dicomFormats)+'</details>';
  const produced=panelHTML("output",'<p>'+inlineValue(loc(item.output))+'</p>'+extra);
  const demo=example?panelHTML("examples",example):"";

  $("#content").innerHTML='<div class="module edition fn">'+nav+mobile+
    '<div class="reader-pane">'+parts+produced+demo+'</div></div>';
  wrapTables();
  document.querySelectorAll("#examples pre").forEach(copyCommand);
  $(".chapter-pick").onchange=e=>navigate(refPath(k,e.target.value));
  const [, ,part,sub]=/^#guide\/(15|segmentation)(\/|$)/.test(location.hash)?["ref","segment","task-12"]:location.hash.slice(1).split("/");
  if(k==="segment"){
    const box=$("#task-12");
    if(data.labelDemo){
      const link=document.createElement("a");
      link.className="mask-example";link.download="labels.nii.gz";
      link.href=data.labelDemo;
      link.textContent=t("下载示例分割 · labels.nii.gz ↓","Download the sample mask · labels.nii.gz ↓");
      box.append(link);
    }
  }
  selectOperation(part,sub);
}
function selectOperation(part,sub){
  const k=topic;
  let target=part||"intro";
  const aliases={pair:"option-9",import:"option-5",cli:"examples",parameters:"intro",methods:"intro"};
  if(Object.hasOwn(aliases,target))target=aliases[target];
  if(target.startsWith("ref-")){
    const raw=current()[5][Number(target.slice(4))];
    if(raw&&sub?.startsWith("row-")){
      const name=data.referenceFields[raw]?.[lang]?.[Number(sub.slice(4))];
      const file=raw.match(/([a-z_]+)\.json$/)?.[1];
      const index=data.lessons.fields[k]?.findIndex(row=>row[1].split(" | ").includes(file+"."+name));
      if(index>=0)target="option-"+index;
    }
  }
  const pane=$(".fn .reader-pane");
  if(!$(".chapter-pick")){bindGuiFigures(pane.firstElementChild);return pane.firstElementChild}
  const anchor=document.getElementById(target)||disclosure(target);
  const selected=(anchor&&pane.contains(anchor)?anchor.closest(".reader-pane > section"):null)||pane.firstElementChild;
  for(const section of pane.children)section.hidden=section!==selected;
  bindGuiFigures(selected);
  $(".chapter-pick").value=selected.id;
  const nav=$(".fn .chapter-nav");
  for(const a of nav.querySelectorAll("[data-target]")){
    if(a.dataset.target===selected.id){
      a.setAttribute("aria-current","page");
      const top=a.getBoundingClientRect().top-nav.getBoundingClientRect().top;
      if(top<0||top+a.offsetHeight>nav.clientHeight)nav.scrollTop+=top-(nav.clientHeight-a.offsetHeight)/2;
    }else a.removeAttribute("aria-current");
  }
  document.title="PINGU · "+title(k)+" · "+selected.querySelector("h1").textContent;
  return anchor&&selected.contains(anchor)?anchor:selected;
}
function landLesson(part,sub){
  const el=selectOperation(part,sub);
  scrollTo(0,0);
  if(el.matches(".reader-pane > section"))return;
  openParents(el);
  if(el.id.startsWith("option-")||el.id.startsWith("paper-"))el.classList.add("match");
  if(el.getBoundingClientRect().bottom>innerHeight-12)el.scrollIntoView({block:"start"});
}
