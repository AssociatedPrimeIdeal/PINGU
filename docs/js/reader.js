"use strict";

const $ = (s) => document.querySelector(s);
const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch],
  );
const pref = (key, fallback) => {
  try {
    return localStorage.getItem("af-handbook-" + key) || fallback;
  } catch {
    return fallback;
  }
};
let lang = pref("language", "en") === "zh" ? 0 : 1,
  mouse = 0,
  topic = "input",
  panel = "guide";
const t = (zh, en) => (lang ? en : zh),
  loc = (pair) => pair[lang],
  current = () => data.topics.find((x) => x[0] === topic) || data.topics[0];
const uri = key => key.startsWith("gui/") ? data.guiImages[key.slice(4)] : key.startsWith("walk/") ? data.walkthrough[key.slice(5)] : data.images[key];
function mediaUrl(src){
  if(!src.startsWith("data:"))return src;
  const bytes=Uint8Array.from(atob(src.split(",")[1]),c=>c.charCodeAt(0));
  return URL.createObjectURL(new Blob([bytes], {type:"video/webm"}));
}
const photo = (key, caption) =>
  '<button type="button" class="photo" data-zoom="' +
  esc(key) +
  '" aria-label="' +
  esc(t("放大：", "Enlarge: ") + caption) +
  '"><img data-image="' +
  esc(key) +
  '" alt="' +
  esc(caption) +
  '"></button>';
const imageCache = new Map();
function imageURL(key) {
  if (!imageCache.has(key)) imageCache.set(key, uri(key));
  return imageCache.get(key);
}
function bindImages(root) {
  root.querySelectorAll("img[data-image]").forEach((im) => {
    im.src = imageURL(im.dataset.image);
    if (!im.closest("button")) {
      const b = document.createElement("button");
      b.className = "photo";
      b.dataset.zoom = im.dataset.image;
      b.setAttribute("aria-label", t("放大界面截图", "Enlarge interface screenshot"));
      im.replaceWith(b);
      b.append(im);
    }
  });
}
function title(key) {
  const v = data.topics.find((x) => x[0] === key);
  return v[2 + lang];
}


const variant="E";
const inWalk=()=>panel==="guide";
const isModule=()=>["ref","py","cli"].includes(panel);
function pageLabels() {
  document.documentElement.lang=t("zh-CN","en");
  document.title="PINGU · "+(inWalk()?"Demo":isModule()?title(topic):t("操作手册","Manual"));
  document.body.dataset.variant=variant;
  $("#bookName").textContent=data.version;
  $("#closeZoom").textContent=t("关闭","Close");
  $("#zh").setAttribute("aria-pressed",String(!lang));
  $("#en").setAttribute("aria-pressed",String(!!lang));
  $(".shell").classList.toggle("start",inWalk());
  $(".shell").classList.toggle("feature",isModule());
  const key=isModule()||panel==="references"?topic:"input";
  const modes=[["guide","Demo"],["ref",t("GUI 手册","GUI manual")],["cli",t("CLI 命令","CLI")],["py",t("Python 函数手册","Python API")],["references",t("参考文献","References")]];
  $("#panels").innerHTML=modes.map(([id,label])=>{
    const href=id==="references"?"#references":id==="guide"?"#guide":panel===id&&location.hash.startsWith("#"+id+"/")?location.hash:"#"+id+"/"+key;
    return '<a href="'+esc(href)+'"'+(panel===id?' aria-current="page"':'')+'>'+label+'</a>';
  }).join("");
  if(!inWalk()&&panel!=="references")$("#panels").insertAdjacentHTML("beforeend",'<button id="toggleDiagram" aria-controls="diagram"></button>');


}

const shortTopics = {
  input:["打开 H5","Open H5"], dicom:["导入 DICOM","Import DICOM"], workspace:["工作区","Workspace"],
  segment:["血管分割","Segmentation"], bgc:["背景相位校正","Background correction"], unwrap:["解缠与双 VENC","Unwrap / dual VENC"],
  noise:["去噪与 PC-MRA","Noise & PC-MRA"], skeleton:["骨架与血管图","Skeleton & graph"],
  smooth:["中心线平滑","Centerline smoothing"], placement:["切面布置与复用","Plane placement"], edit:["切面与轮廓编辑","Plane editing"],
  flow:["流量与面积","Flow rate & area"], wss:["WSS","WSS"], pressure:["压力与压差","Pressure & Δp"], tke:["TKE","TKE"],
  pwv:["PWV","PWV"], vortex:["涡量","Vorticity"], dissipation:["黏性耗散","Dissipation"],
  display:["切片与三维视图","2D & 3D views"], stream:["流线","Streamlines"], particles:["粒子路径线","Pathlines"],
  quality:["Quick QC","Quick QC"], reports:["报告与数据导出","Reports & data"], videos:["视频","Videos"],
  interfaces:["批量处理","Batch processing"], phantoms:["体模验证","Phantoms"]
};
const shortStages=[
  ["打开数据","Open data"],["预处理","Preprocess"],["中心线与切面","Paths & planes"],
  ["测量","Measure"],["血流可视化","Visualize flow"],["复核与导出","Review & export"],["批处理与验证","Batch & tests"]
];
function diagramMarkup() {
  return stages.map((stage,i)=>{
    const nodes=stage.keys.map(key=>'<a href="#'+manualMode()+'/'+key+'" title="'+esc(title(key))+
      '" aria-label="'+esc(title(key))+'">'+esc(loc(shortTopics[key] || [title(key),title(key)]))+'</a>').join("");
    return '<div class="flow-column" data-lane="'+i+'"><a class="lane-title" href="#'+manualMode()+'/'+stage.keys[0]+'"><span>'+
      stage.number+'</span>'+esc(loc(shortStages[i]))+'</a><div class="lane-items">'+nodes+'</div></div>';
  }).join("");
}
let compactIndex=pref("collapse-index","no")==="yes";
const heightOfHeader=()=>Math.ceil($("header").getBoundingClientRect().height);
function setReadingMargin() {
  document.documentElement.style.setProperty("--reading-top",heightOfHeader()+14+"px");
}
new ResizeObserver(()=>{setReadingMargin();revealStage();}).observe($("header"));
function displayDiagram() {
  const toggle=$("#toggleDiagram");
  $("#diagram").hidden=compactIndex;
  toggle.textContent=compactIndex?t("展开流程图","Show workflow"):t("收起流程图","Hide workflow");
  toggle.title=toggle.textContent;
  toggle.setAttribute("aria-label",toggle.textContent);
  toggle.setAttribute("aria-expanded",String(!compactIndex));
  setReadingMargin();
}
function indexNav() {
  const dock=$("#indexNav");
  dock.hidden=inWalk()||panel==="references";
  if(dock.hidden){dock.replaceChildren();return}
  dock.innerHTML='<div id="diagram">'+diagramMarkup()+'</div>';
  $("#toggleDiagram").onclick=()=>{
    compactIndex=!compactIndex;
    try{localStorage.setItem("af-handbook-collapse-index",compactIndex?"yes":"no")}catch{}
    displayDiagram();
    revealStage();
  };
  const selection=isModule()?topic:null;
  const address=selection?"#"+manualMode()+"/"+selection:"#controls";
  const group=selection;
  const lane=group?stages.indexOf(stepFor(group)):-1;
  for (const a of dock.querySelectorAll("a")) {
    if (a.hash===address && !a.classList.contains("lane-title")) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  for (const col of dock.querySelectorAll(".flow-column")) col.classList.toggle("selected",Number(col.dataset.lane)===lane);
  displayDiagram();
  revealStage();
}
function revealStage() {
  const row=$("#diagram"), tab=$("#diagram .selected .lane-title");
  if (!tab || row.hidden) return;
  const active=$("#diagram .lane-items [aria-current=page]");
  if (active) {
    const list=active.parentElement;
    if (list.scrollWidth>list.clientWidth) {
      const offset=active.getBoundingClientRect().left-list.getBoundingClientRect().left;
      if (offset<0 || offset+active.offsetWidth>list.clientWidth) list.scrollLeft+=offset-(list.clientWidth-active.offsetWidth)/2;
    }
  }
  if (row.scrollWidth>row.clientWidth) {
    const left=tab.getBoundingClientRect().left-row.getBoundingClientRect().left;
    if (left<0 || left+tab.offsetWidth>row.clientWidth) row.scrollLeft+=left-(row.clientWidth-tab.offsetWidth)/2;
  }
}
function mapTopic() {
  const index=Number(location.hash.split("/")[1]);
  return stages[index]?.keys[0] || "input";
}

const stages = data.groups.map((name, i) => ({
  name, keys: data.topics.filter(row => row[1] === i).map(row => row[0]),
  number: i === data.groups.length-1 ? "+" : String(i+1)
}));
const stepFor = key => stages.find(stage => stage.keys.includes(key));
const moduleLink = (key, mode="", name="") =>
  '<a href="#ref/'+key+(mode ? "/"+mode : "")+'">'+esc(name || title(key))+'</a>';
function stageRows(mode="") {
  return '<ol class="flow-map">' + stages.map((stage,i) =>
    '<li id="lane-'+i+'"><div class="step-name"><span>'+stage.number+'</span>'+esc(loc(stage.name))+
    '</div><div class="map-nodes">'+stage.keys.map(key =>
      moduleLink(key,mode)).join("")+'</div></li>').join("")+'</ol>';
}
const inlineValue = value => value.split("`").map((piece,i) =>
  i%2 ? "<code>"+esc(piece)+"</code>" : esc(piece)).join("");
const command = code => "<pre><code>"+esc(code)+"</code></pre>";
