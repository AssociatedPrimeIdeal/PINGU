function wrapTables() {
  $("#content")
    .querySelectorAll("table")
    .forEach((table) => {
      const labels = [...table.querySelectorAll("thead th")].map(th => th.textContent);
      const heading = table.previousElementSibling?.id;
      const inputs = table.closest(".format-guide") || ["what-to-provide","dicom-exports"].includes(heading);
      if (inputs && labels.length === 3) {
        table.classList.add("case-table");
        for (const row of table.querySelectorAll("tbody tr"))
          [...row.cells].forEach((cell,i) => {cell.dataset.col = labels[i] || "";});
      }
      if (labels.length >= 5) {
        table.classList.add("wide");
        if (labels.length === 6) table.classList.add("six");
        for (const row of table.querySelectorAll("tbody tr")) {
          [...row.cells].forEach((cell,i) => {
            cell.dataset.col = labels[i] || "";
            const value = document.createElement("div");
            value.append(...cell.childNodes);
            cell.append(value);
          });
        }
      }
      const wrap = document.createElement("div");
      wrap.className = "table-scroll";
      wrap.tabIndex = 0;
      table.replaceWith(wrap);
      wrap.append(table);
    });
}
function render() {
  graphResize?.disconnect();
  const lastPanel=$(".fn-panel");
  if(lastPanel?.open)lastPanel.close();
  walkListeners?.abort();
  pageLabels();
  indexNav();
  setReadingMargin();
  if (panel==="references") showReferences();
  else if (panel==="ref") reference();
  else if(panel==="py"||panel==="cli")apiPage();

  else if (panel === "controls") guide();
  else quickstart();
  $("#content").querySelectorAll("details:not([data-open])").forEach((d,i)=>{
    d.dataset.open="body-"+lang+"-"+i;
  });
}
history.scrollRestoration = "manual";
const positions = new Map();
let view = "", lastHash, entry = null;
function viewKey(hash) {
  const [kind,id,part] = hash.slice(1).split("/");
  if (!kind) return "guide";
  if (kind === "map"||kind==="references") return hash;
  if(kind==="ref")return "ref/"+id;
  if(kind==="py"||kind==="cli"||/^guide\/(15|segmentation)(\/|$)/.test(hash.slice(1)))return hash;

  return kind;
}
function sectionById(id) {
  return document.getElementById(id);
}
function rowByKey(key) {
  return [...document.querySelectorAll("#content tr[data-anchor]")].find(r=>r.dataset.anchor===key);
}
function openParents(el) {
  for (let d=el?.closest("details"); d; d=d.parentElement.closest("details")) d.open=true;
}
function place(el, center=false) {
  if (!el) return scrollTo(0,0);
  const cfg=el.querySelector?.("details[data-open^=cfg-item-]"); if(cfg)cfg.open=true;
  openParents(el);
  if (!inWalk() && panel!=="map") el.classList.add("match");
  el.scrollIntoView({block:center?"center":"start"});
}
function readingPosition() {
  const items=[...document.querySelectorAll("#content .reader-pane .papers li,#content .reader-pane section[id],#content .walk-step,#content .stage,#content [id^=option-],#content [data-open],#content h2[id],#content h3[id],#content tr[data-anchor]")];
  const mark=items.find(el=>el.classList.contains("match") && el.getBoundingClientRect().bottom>heightOfHeader() &&
    el.getBoundingClientRect().top<innerHeight);
  const anchor=mark || items.filter(el=>el.getClientRects().length && el.getBoundingClientRect().top<heightOfHeader()+40).pop();
  return {
    graph:treeSnapshot(),sheet:$(".fn-panel .reader-pane")?.scrollTop,lang, y:scrollY, header:heightOfHeader(), top:anchor?.getBoundingClientRect().top,
    row:anchor?.dataset.anchor, id:anchor?.id, detail:anchor?.dataset.open, matched:!!mark,
    branches:[...document.querySelectorAll('.tree-label button[aria-expanded=true]')].map(b=>[b.dataset.dir||"",b.dataset.seen||"",b.nextElementSibling.dataset.uid]),
    open:[...document.querySelectorAll("#content details[open]")].map(d=>d.dataset.open)
  };
}
const disclosure = id => [...document.querySelectorAll("#content details[data-open]")].find(d=>d.dataset.open===id);
function restore(pos) {
  for(const [dir,seen,id]of pos.branches||[]){
    const btn=[...document.querySelectorAll('.tree-label button[aria-expanded=false]')].find(b=>
      (b.dataset.dir||"")===dir&&(b.dataset.seen||"")===seen&&b.nextElementSibling.dataset.uid===id);
    if(btn)btn.click();
  }
  for (const d of document.querySelectorAll("#content details")) d.open=pos.open.includes(d.dataset.open);
  if(pos.graph&&$(".function-graph")){
    const pane=$(".fn-panel .reader-pane");
    if(pane)pane.scrollTop=pos.sheet||0;
    scrollTo(0,pos.y||0);
    return;
  }
  const el=pos.row ? rowByKey(pos.row) : pos.id ? sectionById(pos.id) :
    pos.detail ? disclosure(pos.detail) : null;
  if (el) {
    openParents(el.parentElement);
    if (pos.matched) el.classList.add("match");
    scrollBy(0,el.getBoundingClientRect().top-pos.top-(heightOfHeader()-(pos.header||heightOfHeader())));
  } else if (pos.lang!==lang && pos.row) {
    place(document.getElementById("parameters") || document.getElementById("zh-controls"));
  } else scrollTo(0,pos.y);
}
function showReturn() {
  const item=entry?.from, back=$("#return");
  back.hidden=!item;
  if (!item) return;
  const label=item.topic ? title(item.topic) : item.labels?.[lang] || item.label;
  back.textContent="← "+t("返回","Back to ")+label;
  back.title=back.textContent;
  back.onclick=()=>history.go(-item.distance);
}
function sourceLabel() {
  const where=$("#content .walk-nav [aria-current=step]") || $(".operation:not([hidden]) h1") || $("#content h1");
  let labels;
  if (panel==="guide" && where?.dataset.step) {
    const step=Number(where.dataset.step.split("-")[1]);
    labels=data.quickstart.map(g=>(g.GUI[demoSteps.indexOf(step)]||g.Manual[step-8]||g.CLI[step-11])?.[0]);
  }
  if(panel==="references")labels=["参考文献","References"];
  return {labels,label:where?.textContent.trim() || t("上一页","previous page"),
    topic:isModule()?topic:"", distance:1};
}
function navigate(hash, topLevel=false) {
  const same=(panel==="references"&&hash.startsWith("#references")) || viewKey(hash)===view || (isModule() && /^#(?:py|cli|ref|map)\//.test(hash));
  if (hash!==location.hash) {
    const from=topLevel ? null : !same ? sourceLabel() :
      entry?.from ? {...entry.from,distance:entry.from.distance+1} : null;
    history.replaceState({...entry,position:readingPosition()},"");
    const treeOrigin="#py/"+topic;
    const fromTree=panel==="py"&&hash.startsWith(treeOrigin+"/")&&(!$(".fn-panel")||entry?.treeOrigin===treeOrigin);
    const branch=fromTree?{treeOrigin,treeDistance:(entry.treeDistance||0)+1}:{};
    history.pushState({id:performance.timeOrigin+performance.now(),from,...branch},"",hash);
  }
  route();
}
document.addEventListener("click", event=>{
  if(event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const a=event.target.closest('a[href^="#"]');
  if(!a || a.target || a.hasAttribute("download")) return;
  event.preventDefault();
  navigate(a.hash,!!a.closest("#panels>a,.brand"));
});
function route(resume=false) {
  if ($("#zoom").open) $("#zoom").close();
  if (entry && entry.id!==history.state?.id) {
    positions.set(entry.id,readingPosition());
    if (positions.size>100) positions.delete(positions.keys().next().value);
  }
  if (!history.state?.id) history.replaceState({id:performance.timeOrigin+performance.now()},"");
  entry=history.state;
  if(/^#py\/[^/]+\/all$/.test(location.hash)){
    history.replaceState(entry,"",location.hash.slice(0,-4));
  }
  const oldCite=location.hash.match(/^#ref\/([^/]+)\/papers(?:\/.*)?$/);
  if(oldCite)history.replaceState(entry,"",referencesPath(oldCite[1]));
  const h=location.hash.slice(1);
  lastHash=location.hash;
  const dest=/^guide\/(15|segmentation)(\/|$)/.test(h)?["ref","segment","task-12"]:h && !h.startsWith("doc/") ? h.split("/") : ["guide"];
  const nextView=viewKey(lastHash);
  const reuse=view===nextView && (panel==="guide" || panel==="ref");
  view=nextView;
  if (dest[0]==="controls" && data.mice[Number(dest[1])]) mouse=Number(dest[1]);
  panel=dest[0]==="guide"?"guide":"map";
  if(dest[0]==="references"){
    panel="references";
    if(dest[1]==="topic" && data.modules[dest[2]]) topic=dest[2];
  }else if(dest[0]==="index" || dest[0]==="map"){
    topic=dest[0]==="map"?mapTopic():"input";
    panel=dest[0]==="index"?"py":"ref";
  }
  else if (["ref","py","cli"].includes(dest[0])) {
    panel=dest[0];
    topic=data.topics.some(v=>v[0]===dest[1])?dest[1]:"input";
  } else if (["demo","stage","controls"].includes(dest[0]) || /^[1-5]-/.test(h)) panel="controls";
  if (panel==="map") { panel="ref"; topic="input"; }
  if(panel==="ref" && (dest[2]==="cli" || (["dicom","bgc","interfaces","phantoms"].includes(topic)&&data.groupsByTopic[topic].some(g=>isTerminalGroup(topic,g)&&(operationId(g)===dest[2]||g.options.some(i=>dest[2]==="option-"+i)))))){
    history.replaceState(entry,"","#cli/"+topic);
    return route(resume);
  }
  const previous=positions.get(entry.id) || entry.position;
  if(resume&&panel==="py"&&previous?.graph?.k===topic)restoreTree(previous.graph);
  if (reuse) {
    for (const el of document.querySelectorAll("#content .match,#content .focus-lane,#content .current-step"))
      el.classList.remove("match","focus-lane","current-step");
  } else {
    render();
  }
  showReturn();

  if (panel==="guide"&&["streamlines","pathlines"].includes(dest[1])&&!(resume&&previous)) {
    document.getElementById("walk-14").showFlowHow(dest[1]==="pathlines"?1:0,["a","b","c","all"].includes(dest[2])?dest[2]:"a");
  }
  if(panel==="guide"&&dest[1]==="styles"&&!(resume&&previous))document.getElementById("walk-14").showFlowHow(dest[2]==="sl"?0:1,"all");
  if (resume && previous) {
    if (panel==="ref") selectOperation(dest[2],dest[3]);
    return restore(previous);
  }
  const stage=dest[0]==="stage"?Number(dest[1]):Number(h.match(/^([1-5])-/)?.[1]);
  if (panel==="ref") {
    return landLesson(dest[2],dest[3]);
  } else if (panel==="guide" && dest[1]) {
    const step=document.getElementById("walk-"+Math.max(2,guideStep(dest)));
    place(step);
  } else if (dest[0]==="controls" && dest[1]) $("#gestures").scrollIntoView();
  else if (panel==="controls" && stage>=1 && stage<=5) $("#stage-"+stage).scrollIntoView();
  else scrollTo(0,0);
}
function language(to) {
  if (lang===to) return;
  const pos=readingPosition();
  const shot=$(".atlas-tabs [aria-pressed=true]")?.dataset.atlasTab;
  lang=to;
  try {localStorage.setItem("af-handbook-language",lang?"en":"zh");} catch {}
  render();
  showReturn();
  if(shot) document.querySelector('[data-atlas-tab="'+shot+'"]')?.click();
  restore(pos);

}
$("#zh").onclick = () => language(0);
$("#en").onclick = () => language(1);
$("#content").onclick = (e) => {
  const m = e.target.closest("[data-mouse]");
  if (m) {
    mouse = Number(m.dataset.mouse);
    $("#mouseGuide").innerHTML = mouseGuide();
    $('#mouseGuide [data-mouse="' + mouse + '"]').focus();
  }
  const b = e.target.closest("[data-zoom]");
  if (b) {
    const im = new Image();
    im.src = imageURL(b.dataset.zoom);
    im.alt = b.getAttribute("aria-label") || "";
    $("#zoomContent").replaceChildren(im);
    $("#zoom").showModal();
  }
};
$("#closeZoom").onclick = () => $("#zoom").close();
$("#zoom").addEventListener("close", () => {
  $("#zoomContent").replaceChildren();
});
window.addEventListener("popstate",()=>route(true));
window.addEventListener("hashchange",()=>{ if (lastHash!==location.hash) route(true); });

async function startReader(){
  const fallback=()=>JSON.parse($("#reference-data").textContent);
  if(location.protocol==="file:" || document.documentElement.hasAttribute("data-bundled")){
    data.references=fallback();
  }else{
    try{
      const response=await fetch("content/references.json");
      if(!response.ok)throw new Error("Cannot read references");
      data.references=await response.json();
    }catch{data.references=fallback()}
  }
  route();
}
startReader();
