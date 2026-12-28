const tourLayers={
  "file-menu":["wave","file-menu",10,31,267,346],
  "save-labels":["wave","save-labels",10,31,267,346],
  "engine-menu":["welcome","engine-menu",104,31,214,162],
  "add-menu":["curve","add-menu",125,120,290,187],
  "review":["wave","review",232,31,250,346],
  "quality":["wave","review",232,31,250,346]
};
function tourMarks(key){
 const all={
  welcome:[[665,507,98,47,505,530,"Open H5…"],[734,555,243,31,1107,699,t("拖入 demo_data.h5","Drop demo_data.h5")]],
  loaded:[[262,76,140,49,540,292,"Analyze case"]],
  "engine-menu":[[103,1,73,29,462,51,"Settings"],[107,66,209,33,543,191,"Prepare TensorRT Engine…"]],
  curve:[[77,586,104,36,341,511,t("选择 AAO 1","Select AAO 1")],[997,378,106,102,861,266,t("切面位置","Plane location")],[1295,286,386,84,1100,172,t("流量设置","Curve settings")]],
  wave:[[1487,103,165,55,1104,181,t("每搏净血量","Net volume per beat")],[1301,350,375,280,1129,605,t("流量曲线","Flow rate curve")],[904,879,285,42,851,789,t("拖到第 23 期","Drag to phase 23")]],
  quality:[[231,1,121,29,690,31,"Review & Export"],[234,36,246,32,805,97,"View QC Report"]],
  report:[[48,303,203,43,200,216,t("选择 AAO 1","Select AAO 1")],[1032,222,135,46,849,150,"Open in 3D"]],
  "file-menu":[[9,1,46,29,395,45,"File"],[13,221,260,31,605,251,"Save Workspace    Ctrl+S"]],
  "save-labels":[[9,1,46,29,395,45,"File"],[13,281,260,31,606,302,"Save Segmentation As…"]],
  "make-stream":[[851,81,90,38,659,60,"Actions"],[855,124,174,32,1228,209,"Generate Streamlines"],[312,880,36,38,508,822,t("播放","Play")]],
  "make-path":[[79,378,98,32,362,321,t("右击 AAO 1","Right-click AAO 1")],[203,514,245,33,828,529,"Generate Pathlines for This Plane"]],
  "multi-path":[[79,168,98,32,432,129,t("多选后右击","Right-click selection")],[203,334,296,33,908,365,"Generate Pathlines for Selected Planes (5)"]],
  review:[[232,1,119,29,637,43,"Review & Export"],[234,96,245,32,696,183,t("自动结果目录","Results folder")],[234,129,245,122,659,368,t("另存报告或数据","Export HTML or JSON")]],
  "add-menu":[[122,78,98,46,433,68,"+ Add plane"],[128,124,284,33,641,241,"After previous plane"]],
  "manual-adjust":[[1288,159,202,49,1102,135,"Apply"],[1288,276,395,130,1080,543,t("中心与法向","Center and normal")],[516,397,47,47,413,325,t("移动中心","Move center")]],
  "manual-result":[[77,649,110,36,340,547,"AAO 4"],[1291,438,191,61,1111,540,t("新切面的流量","New plane flow")]],
  "manual-draft":[[1289,498,148,44,1078,617,"Adjust plane"]]
 };
 return all[key]||[];
}
function overlayMarkup(key,width,height){
 const tags=tourMarks(key);
 const marker="guide-tip-"+key;
 const labels=tags.map(([x,y,w,h,cx,cy,label])=>{
   const font=key==="report"?21:27;
   const bw=Math.ceil([...label].reduce((sum,c)=>sum+(/[^\x00-\x7f]/.test(c)?1:.57),0)*font+40);
   const bh=font+25;
   const x1=x+w/2,y1=y+h/2,dx=cx-x1,dy=cy-y1;
   const ratio=Math.min((w/2+8)/Math.max(Math.abs(dx),.001),(h/2+8)/Math.max(Math.abs(dy),.001));
   const tx=x1+dx*ratio,ty=y1+dy*ratio;
   return '<g class="cue"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="6" fill="none" stroke="#ffce59" stroke-width="4"/>'+
     '<path d="M'+cx+' '+cy+' L'+tx+' '+ty+'" stroke="#ffce59" stroke-width="4" fill="none" marker-end="url(#'+marker+')"/>'+
     '<rect x="'+(cx-bw/2)+'" y="'+(cy-bh/2)+'" width="'+bw+'" height="'+bh+'" rx="9" fill="#ffda7a"/>'+
     '<text x="'+cx+'" y="'+(cy+font*.35)+'" text-anchor="middle" font-size="'+font+'" font-weight="650" fill="#182939">'+esc(label)+'</text></g>';
 }).join("");
 return '<svg aria-hidden="true" viewBox="0 0 '+width+' '+height+'"><defs><marker markerUnits="userSpaceOnUse" id="'+marker+'" refX="15" refY="8" markerWidth="16" markerHeight="16" orient="auto"><path d="M0 0L16 8 0 16 3 8Z" fill="#ffce59"/></marker></defs>'+labels+'</svg>';
}
function tourFigure(key,alt){
 const [base,menu,x,y,w,h]=tourLayers[key]||[key];
 const W=key==="report"?1224:1712,H=key==="report"?824:972;
 const shot=document.createElement("button");
 shot.type="button";shot.className="tour-shot";
 shot.dataset.shot=key;
 shot.setAttribute("aria-label",t("放大 · ","Enlarge · ")+alt);
 const layer=menu?'<img class="tour-menu" alt="" style="left:'+(x*100/W)+'%;top:'+(y*100/H)+'%;width:'+(w*100/W)+'%" src="'+imageURL("walk/"+menu)+'">':"";
 shot.innerHTML='<span class="tour-stage" style="aspect-ratio:'+W+'/'+H+'"><img class="tour-canvas" alt="'+esc(alt)+'" src="'+imageURL("walk/"+base)+'">'+layer+overlayMarkup(key,W,H)+'</span>';
 shot.onclick=()=>{
   const container=$("#zoomContent");
   const clone=shot.firstElementChild.cloneNode(true);
   const arrow=clone.querySelector("marker");
   arrow.id+="-zoom";
   clone.querySelectorAll("[marker-end]").forEach(el=>el.setAttribute("marker-end","url(#"+arrow.id+")"));
   container.replaceChildren(clone);
   $("#zoom").showModal();
   const region=clone.querySelector("svg").getBBox();
   const first=clone.querySelector(".cue").getBBox();
   const scale=Math.max(690,Math.min(1200,(container.clientWidth-20)*W/region.width));
   clone.style.width="max(100%,"+scale+"px)";
   const center=region.width*clone.clientWidth/W<container.clientWidth-8?region:first;
   container.scrollLeft=(center.x+center.width/2)*clone.clientWidth/W-container.clientWidth/2;
   container.scrollTop=(center.y+center.height/2)*clone.clientHeight/H-container.clientHeight/2;
 };
 return shot;
}
function walkthroughImage(image) {
 const key=image.dataset.walk.split(".")[0];
 if(key==="save-format"){
   image.src=imageURL("walk/save-format");image.className="format-example";image.width=754;image.height=104;
   const button=document.createElement("button");button.type="button";button.className="format-zoom";
   button.setAttribute("aria-label",image.alt);
   button.onclick=()=>{$("#zoomContent").replaceChildren(image.cloneNode());$("#zoom").showModal()};
   image.closest("p").replaceWith(button);button.append(image);return;
 }
 const frame=tourFigure(key,image.alt);
 image.closest("p").replaceWith(frame);
}
function demoBoost(){
 const extra=document.createElement("details");
 extra.dataset.open="engine";
 extra.className="tour-engine";
 extra.innerHTML='<summary>'+t("可选 · 提前编译 TensorRT 引擎","Optional · Prepare TensorRT in advance")+'</summary>'+
  '<p>'+t("在支持 CUDA 的电脑上，默认使用 TensorRT FP16 加速推理。Auto 会选择空闲显存最多的 GPU。首次使用时自动编译。","On CUDA systems, TensorRT FP16 accelerates inference by default. Auto selects the GPU with the most free memory. The engine is built on first use.")+'</p>'+
  '<p>'+t("要缩短第一次分析的等待时间，打开顶部 <strong>Settings → Prepare TensorRT Engine…</strong>，选择 GPU 和精度，点 <strong>Prepare</strong>。模型、GPU 型号、精度和运行环境不变时，只需编译一次，重启后仍可复用。","To shorten the wait for the first analysis, choose <strong>Settings → Prepare TensorRT Engine…</strong>, select the GPU and precision, then click <strong>Prepare</strong>. With the same model, GPU type, precision and runtime, the engine is built once and reused across sessions.")+'</p>';
 extra.append(tourFigure("engine-menu","Settings → Prepare TensorRT Engine…"));
 return extra;
}

function copyCommand(pre) {
  const button = document.createElement("button");
  const line = pre.querySelector("code");
  if(line && !line.childElementCount && line.textContent.startsWith("pingu-run ")) {
    line.innerHTML=line.textContent.trimEnd().split(/(\s+)/).map((v,i)=>i%2?esc(v):'<span class="flag">'+esc(v)+'</span>').join("");
  }
  button.className = "copy";
  button.textContent = t("复制","Copy");
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(pre.textContent.trim());
      button.textContent = t("已复制","Copied");
    } catch {
      const range = document.createRange();
      range.selectNodeContents(pre);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = t("按 Ctrl+C","Ctrl+C");
    }
  };
  const wrap = document.createElement("div");
  wrap.className = "snippet";
  pre.replaceWith(wrap);
  wrap.append(pre,button);
}
let walkListeners;
function walkLayout(main, body, steps) {
  const grid=document.createElement("div");
  grid.className="walk-grid";
  const nav=document.createElement("nav");
  nav.className="walk-nav";
  nav.setAttribute("aria-label",t("本页步骤","On this page"));
  nav.innerHTML=steps.map(([el,href,name,optional],i) =>
    (optional && !steps[i-1]?.[3]?'<h3>'+t("可选","Optional")+'</h3>':"")+
    '<a href="'+href+'" '+(optional?'class="optional" ':"")+'data-step="'+el.id+'">'+(optional?'':'<b class="step-ordinal">'+String(i+1).padStart(2,"0")+'</b>')+esc(name)+'</a>').join("");
  body.classList.add("walk-body");
  main.append(grid);
  grid.append(nav,body);
  const links=[...nav.querySelectorAll("a")];
  const update=()=>{
    let active=0;
    const bottom=scrollY>0 && scrollY+innerHeight>=document.documentElement.scrollHeight-2;
    steps.forEach(([el],i)=>{
      if (el.getClientRects().length && (bottom || el.getBoundingClientRect().top < Math.max(150,innerHeight*.36))) active=i;
    });
    links.forEach((a,i)=>{
      if (i===active) a.setAttribute("aria-current","step");
      else a.removeAttribute("aria-current");
    });
  };
  walkListeners=new AbortController();
  for (const event of ["scroll","resize"]) window.addEventListener(event,update,{passive:true,signal:walkListeners.signal});
  body.addEventListener("toggle",update,{capture:true,signal:walkListeners.signal});
  update();
}

const demoSteps=[2,3,4,5,14,6,7,13];
let flowFrame=23,flowHow=0,flowLook="c";
function flowWalk(step) {
 const signal=walkListeners.signal;
 const nav=document.createElement("div");
 nav.className="flow-methods";
 nav.setAttribute("role","group");
 nav.setAttribute("aria-label",t("血流显示","Flow view"));
 const player=document.createElement("div");
 player.className="flow-player";
 step.querySelector("p").after(nav,player);
 const panels=[...step.querySelectorAll("h4")].map((heading,i)=>{
   const panel=document.createElement("div");
   panel.className="flow-how";panel.id="flow-how-"+i;
   const button=document.createElement("button");
   button.type="button";button.textContent=heading.textContent;
   button.setAttribute("aria-controls",panel.id);
   nav.append(button);
   heading.replaceWith(panel);
   while(panel.nextElementSibling&&panel.nextElementSibling.tagName!=="H4")panel.append(panel.nextElementSibling);
   const shot=panel.querySelector(".tour-shot");
   panel.lastElementChild.remove();shot.remove();
   button.onclick=()=>select(i,flowLook);
   player.before(panel);
   return {button,panel,shot};
 });
 const reveal=document.createElement("button");
 reveal.type="button";reveal.className="flow-locate";
 reveal.textContent=t("查看菜单位置","Show menu location");
 nav.append(reveal);
 const variants=[
  ["a",t("A · 单切面","A · One plane"),"10% · 100 ms",
   t("只从 AAO 1 释放。默认显示 10% 的起点，球形粒子后保留 100 ms 的渐细尾迹。","Release from AAO 1. The defaults show 10% of seeds with spherical heads and 100 ms tapered trails.")],
  ["b",t("B · 五切面短尾迹","B · Five planes, short"),"1.6% · 95 ms",
   t("显示 1.6% 的起点。尾迹保留 95 ms，最长 22 mm。","Show 1.6% of seeds. Trails last 95 ms and extend up to 22 mm.")],
  ["c",t("C · 五切面长尾迹","C · Five planes, long"),"1.2% · 190 ms",
   t("显示 1.2% 的起点。尾迹保留 190 ms，最长 45 mm。","Show 1.2% of seeds. Trails last 190 ms and extend up to 45 mm.")],
  ["all",t("同屏对比","Compare"),"",
   t("A 从 AAO 1 释放，B、C 从五个切面释放。点任意一列看完整界面。","A uses AAO 1. B and C use five planes. Select a column for the full window.")]
 ];
 const multiShot=data.flowDemo['c-pl']?tourFigure("multi-path",t("多选切面后生成路径线","Generate pathlines for selected planes")):null;
 const singleInstruction=panels[1].panel.firstElementChild.innerHTML;
 const multiInstruction=t('隐藏流线，按住 <strong>Ctrl</strong> 选中 <strong>AAO 1、AAO 3、DAO 1、DAO 2、DAO 3</strong>。右击选 <strong>Generate Pathlines for Selected Planes (5)</strong>。打开这五个切面的眼睛图标，展开并选中各自的 <strong>pathline</strong>，点 <strong>▶</strong> 播放。','Hide streamlines. Ctrl-select <strong>AAO 1, AAO 3, DAO 1, DAO 2 and DAO 3</strong>, right-click and choose <strong>Generate Pathlines for Selected Planes (5)</strong>. Show all five planes with their eye icons. Expand them, select their <strong>pathline</strong> layers and press <strong>▶</strong>.');
 player.innerHTML='<div class="window-preview"><div class="capture-box">'+
  '<div class="compare-scroll"><video width="1712" height="972" muted playsinline loop preload="auto" tabindex="-1" disablepictureinpicture></video><div class="flow-columns"></div></div>'+
  '</div>'+
  '<div class="phase-controls"><button type="button" class="flow-start"></button>'+
  '<button class="one-phase" data-n="-1" aria-label="'+t("上一期","Previous phase")+'">‹</button>'+
  '<input type="range" min="1" max="30" step="1" aria-label="'+t("心动时相","Cardiac phase")+'">'+
  '<button class="one-phase" data-n="1" aria-label="'+t("下一期","Next phase")+'">›</button><output></output>'+
  '<button type="button" class="flow-expand" aria-label="'+t("放大界面","Enlarge window")+'">⤢</button>'+
  '</div></div>'+
  '<div class="flow-styles" role="group" aria-label="'+t("对比显示样式","Compare styles")+'">'+
  variants.filter(([id])=>data.flowDemo[id+"-pl"]).map(([id,name])=>'<button type="button" data-look="'+id+'">'+name+'</button>').join("")+
  '</div><p class="flow-description"></p>';
 player.prepend(player.querySelector(".flow-styles"));
 const video=player.querySelector("video"),range=player.querySelector("input"),btn=player.querySelector(".flow-start"),readout=player.querySelector("output");
 const enlarge=player.querySelector(".flow-expand");
 const labels=[t("流线","Streamlines"),t("路径线","Pathlines")];
 const columns=player.querySelector(".flow-columns");
 for (const [id,name,params] of variants.slice(0,3)){
   const b=document.createElement("button");b.type="button";
   b.textContent=id.toUpperCase()+"　"+params;
   b.setAttribute("aria-label",t("完整界面 · ","Full window · ")+name);
   b.onclick=()=>select(1,id);
   columns.append(b);
 }
 const urls=new Map();
 let active="",playWanted=false,waiting=false;
 const fps=7.5;
 function clipUrl(key){
   if(!urls.has(key)){
     urls.set(key,mediaUrl(data.flowDemo[key]));
   }
   return urls.get(key);
 }
 function showPhase(n){
   flowFrame=n;range.value=n;readout.textContent=String(n).padStart(2,"0")+" / 30";
 }
 function showPlay(){
   btn.textContent=playWanted?t("Ⅱ 暂停","Ⅱ Pause"):t("▶ 播放","▶ Play");
   btn.setAttribute("aria-pressed",String(playWanted));
 }
 function pause(){playWanted=false;video.pause();showPlay()}
 function play(){
   playWanted=true;showPlay();
   if(waiting)return;
   const key=active;
   video.play().catch(()=>{if(active===key)pause()});
 }
 function seek(n){
   showPhase(1+((n+29)%30));
   if(video.readyState>=1)video.currentTime=(flowFrame-.5)/fps;
 }
 function select(i,look){
   if(!data.flowDemo[look+"-pl"])look="a";
   flowHow=i;
   if(i)flowLook=look;
   const key=i?look+"-pl":"sl";
   panels.forEach(({button,panel},index)=>{
     button.setAttribute("aria-pressed",String(i===index));
     panel.hidden=i!==index;
   });
   const multi=i===1&&look!=="a";
   panels[1].panel.firstElementChild.innerHTML=multi?multiInstruction:singleInstruction;
   player.querySelector(".flow-styles").hidden=!i||!data.flowDemo["b-pl"];
   for(const b of player.querySelectorAll("[data-look]")){
     b.setAttribute("aria-pressed",String(look===b.dataset.look));
   }
   const row=variants.find(item=>item[0]===look);
   video.setAttribute("aria-label","PINGU · "+labels[i]+(i?" · "+row[1]:""));
   player.querySelector(".flow-description").textContent=i?row[3]:t("每隔 3 个体素布点，管径为最小体素边长的 0.18 倍。本例管径为 0.45 mm，Jet 色条表示流速。","Seeds are spaced three voxels apart. The tube diameter is 0.18 times the smallest voxel spacing, or 0.45 mm here. Jet encodes speed.");
   const comparing=i===1&&look==="all";
   player.classList.toggle("comparing",comparing);
   if(key===active)return;
   active=key;
   const box=player.querySelector(".capture-box");
   const frameBox=()=>{box.scrollLeft=player.classList.contains("expanded")&&!comparing?Math.max(0,box.scrollWidth*(i ? .60 : .56)-box.clientWidth*.5):0};
   frameBox();
   video.onloadeddata=frameBox;
   waiting=true;video.pause();video.src=clipUrl(key);video.load();
 }
 video.addEventListener("loadedmetadata",()=>seek(flowFrame),{signal});
 video.addEventListener("seeked",()=>{
   if(video.seeking)return;
   waiting=false;
   if(playWanted)play();
 },{signal});
 function refresh(now,meta){
   if(signal.aborted)return;
   if(!waiting&&!video.seeking&&playWanted)showPhase(Math.min(30,1+Math.round(meta.mediaTime*fps)));
   video.requestVideoFrameCallback(refresh);
 }
 if(video.requestVideoFrameCallback)video.requestVideoFrameCallback(refresh);
 else video.ontimeupdate=()=>{if(!waiting&&!video.seeking&&playWanted)showPhase(Math.min(30,1+Math.floor(video.currentTime*fps)))};
 const toggle=()=>playWanted?pause():play();
 video.onclick=btn.onclick=toggle;
 range.oninput=()=>{pause();seek(Number(range.value))};
 for(const b of player.querySelectorAll("[data-n]"))b.onclick=()=>{pause();seek(flowFrame+Number(b.dataset.n))};
 for(const b of player.querySelectorAll("[data-look]"))b.onclick=()=>select(flowHow,b.dataset.look);
 reveal.onclick=()=>{pause();(flowHow===1&&flowLook!=="a"?multiShot:panels[flowHow].shot).click()};
 function expand(){
   const full=!player.classList.contains("expanded");
   player.classList.toggle("expanded",full);
   document.documentElement.classList.toggle("show-gui",full);
   enlarge.textContent=full?"×":"⤢";
   enlarge.setAttribute("aria-label",full?t("退出放大","Exit enlarged view"):t("放大界面","Enlarge window"));
   requestAnimationFrame(()=>{
     const box=player.querySelector(".capture-box");
     box.scrollLeft=full&&!player.classList.contains("comparing")?Math.max(0,box.scrollWidth*(flowHow ? .60 : .56)-box.clientWidth*.5):0;
   });
 }
 enlarge.onclick=expand;
 document.addEventListener("keydown",e=>{if(e.key==="Escape"&&player.classList.contains("expanded"))expand()},{signal});
 const io=new IntersectionObserver(([e])=>{if(!e.isIntersecting && !player.classList.contains("expanded"))pause()});
 io.observe(player);
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()},{signal});
 signal.addEventListener("abort",()=>{
   pause();io.disconnect();document.documentElement.classList.remove("show-gui");
   video.removeAttribute("src");video.load();for(const url of urls.values())if(url.startsWith("blob:"))URL.revokeObjectURL(url);
 },{once:true});
 step.showFlowHow=(index,look=flowLook)=>select(index,look);
 showPlay();showPhase(flowFrame);select(flowHow,flowLook);
}


function quickstart() {
  const g = loc(data.quickstart);
  const main = $("#content");
  const demoLink = data.demo ? '<a class="download" download="demo_data.h5" id="download" href="' +
     esc(data.demo.file) + '">' + t("下载 Demo 数据","Download demo data") + ' ↓ <small>' +
     (data.demo.bytes/1048576).toFixed(2) + ' MiB</small></a>' : '<code>data/demo_data.h5</code>';
  main.replaceChildren();
  const body=document.createElement("div");
  const steps=[];
  const section=(n,[name,html],parent=body)=>{
    const el=document.createElement("section");
    el.id="walk-"+n;
    el.className="walk-step";
    el.innerHTML='<h2>'+esc(name)+'</h2>'+html;
    parent.append(el);
    if (parent===body) steps.push([el,"#guide/"+n,name]);
    return el;
  };
  g.GUI.forEach((item,i)=>{
    const step=section(demoSteps[i],item);
    if(i===0)step.querySelector("h2").insertAdjacentHTML("beforeend",demoLink);
    if(i===0)step.append(demoBoost());
  });
  for (const [start,title,items] of [
    [8,t("手动放置切面","Place a plane manually"),g.Manual],
    [11,t("用命令行运行示例","Run the demo from a terminal"),g.CLI]
  ]) {
    const block=document.createElement("details");
    block.className="walk-option";
    block.dataset.open="optional-"+start;
    block.innerHTML="<summary>"+title+"</summary>";
    body.append(block);
    items.forEach((item,i)=>section(start+i,item,block));
    steps.push([block.querySelector(".walk-step"),"#guide/"+start,
      start===8?t("手动放置切面","Manual planes"):t("命令行","CLI"),true]);
  }
  body.querySelectorAll(".walk-step p > img").forEach(walkthroughImage);
  body.querySelectorAll("pre").forEach(pre => {
    if (!pre.querySelector(".language-text")) copyCommand(pre);
  });
  walkLayout(main,body,steps);
  flowWalk(document.getElementById("walk-14"));
  wrapTables();
}
function guideStep(dest) {
  if (dest[0] !== "guide") return 1;
  if(["streamlines","pathlines","flow","styles"].includes(dest[1]))return 14;
  if (dest[1] === "cli") return Number(dest[2]) >= 3 ? 12 : 11;
  if (dest[1] === "windows" || dest[1] === "linux")
    return [1,2,2,3,4,5,6,7,7][Number(dest[2] || 1) - 1] || 1;
  const n = Number(dest[1]);
  return Number.isInteger(n) && n >= 1 && n <= 15 ? n : 1;
}
function mouseGuide() {
  const item = data.mice[mouse];
  return (
    '<div class="seg">' +
    data.mice
      .map(
        (x, i) =>
          '<button data-mouse="' +
          i +
          '" aria-pressed="' +
          (mouse === i) +
          '">' +
          esc(loc(x.title)) +
          "</button>",
      )
      .join("") +
    '</div><div class="gestures">' +
    item.rows
      .map(
        (r, i) => {
          return '<div class="gesture"><b>' + esc(r[lang]) + "</b><p>" + esc(r[2 + lang]) + "</p></div>";
        })
        .join("") +
    "</div>"
  );
}
function guide() {
  $("#content").innerHTML =
    '<section class="basic" id="gestures"><h1>' +
    t("鼠标与键盘", "Mouse and keyboard") +
    '</h1><div id="mouseGuide">' +
    mouseGuide() +
    '</div></section><div class="stages">' +
    data.stages
      .map(
        (s, i) =>
          '<section class="stage" id="stage-' +
          (i + 1) +
          '"><h2>' +
          (i + 1) +
          ". " +
          esc(s[lang]) +
          '</h2><div class="path">' +
          esc(s[2]) +
          "</div><p>" +
          esc(s[3 + lang]) +
          "</p>" +
          photo(s[5], s[lang]) +
          '<p><a class="ref" href="#ref/' +
          s[6] +
          '">' +
          t("功能选项", "Options") +
          ' →</a></p></section>',
      )
      .join("") +
    "</div>";
  bindImages($("#content"));
}
