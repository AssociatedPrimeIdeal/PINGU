function purposeShort(id,k){
 const f=data.catalog.items[id],label=data.purposes[id];
 if(f?.name==="PipelineEngine.run_step"&&data.calls.steps[k]){
   const row=data.calls.groups[k].find(r=>r[0]===f.name);
   if(k==="skeleton")return t("选择骨架提取或血管图生成","Run skeleton or graph construction");
   return t(row?.[1]||label[0],data.calls.steps[k][1]);
 }
 return label?loc(label):(f?srcName(f):id);
}
function purposePanel(id,k){
 const f=data.catalog.items[id],note=data.purposes[id]||[],guide=data.pythonGuide.notes[id]||[];
 const row=data.calls.groups[k]?.find(r=>r[0]===(f?.example||id));
 const title=purposeShort(id,k);
 let use=note[lang+2]||"",out=note[lang+4]||guide[lang+2]||row?.[lang+2]||"";
 if(!use&&guide[lang]&&guide[lang].replace(/[。.]+$/,"")!==title)use=guide[lang];
 if(f?.name==="PipelineEngine.run_step"){
   use=k==="skeleton"?t("从分割生成骨架用 GENERATE_SKELETON。已有骨架后，用 GENERATE_GRAPH 连边并清理血管图。","Use GENERATE_SKELETON on a segmentation, then GENERATE_GRAPH to connect points and clean the graph."):
    data.calls.steps[k]?t("在已有工作区中执行 "+data.calls.steps[k][0]+"。","Run "+data.calls.steps[k][0]+" on an existing workspace."):"";
 }
 const upstream=f?.owner||f?.callers?.find(([key])=>data.catalog.items[key].home===f.home)?.[0]||f?.callers?.[0]?.[0];
 if(!use&&upstream&&upstream!==id&&!row){

   const desc=purposeShort(upstream,k);
   if(desc!==title)use=t("调用场景　","Used in　")+desc;
 }
 if(!use&&f?.kind==="constructor")use=t("创建 "+f.name.split('.')[0]+" 实例时调用。","Called when constructing "+f.name.split('.')[0]+".");
 const writes=f?.writes||[];
 let state="";
 if(!out&&writes.length)state='<p class="outcome"><b>'+t("更新","Updates")+'</b>　'+writes.slice(0,3).map(x=>'<code>'+esc(x)+'</code>').join(' · ')+'</p>';
 if(!out&&!state&&f?.result==="None"&&!f.expr?.length&&f.kind!=="constructor")out=t("无返回值。","No return value.");
 const link=id==="algorithms.data.noise.ensure_measurement_noise_mask"?"algorithms.data.noise.build_measurement_noise_mask":id==="algorithms.data.noise.build_measurement_noise_mask"?"algorithms.data.noise.ensure_measurement_noise_mask":null;
 let hint=link?'<p><a href="'+definitionLink(link,k)+'">'+(link.includes(".build_")?t("只有数组时如何生成掩膜","Build from arrays"):t("直接使用工作区缓存","Reuse the workspace cache"))+' →</a></p>':"";
 const sentence=/[。.!?？]$/.test(title)?title:title+t("。",".");
 return '<div class="purpose"><p class="what">'+inlineValue(sentence)+'</p>'+
 (use?'<p>'+inlineValue(use)+'</p>':"")+
 (out?'<p class="outcome"><b>'+t("结果","Result")+'</b>　'+inlineValue(out)+'</p>':state)+hint+'</div>';
}

const sourceCatalog=data.catalog;
const sourceTopics=new Map();
for(const [uid,f] of Object.entries(sourceCatalog.items)){
  if(!sourceTopics.has(f.home))sourceTopics.set(f.home,[]);
  sourceTopics.get(f.home).push([uid,f]);
}
function typeLabel(f){
 const labels={function:["模块函数","Module function"],method:["实例方法","Instance method"],class:["类方法","Class method"],static:["静态方法","Static method"],constructor:["构造方法","Constructor"],nested:["局部函数","Nested function"],property:["属性读取","Property getter"],setter:["属性赋值","Property setter"],deleter:["属性删除","Property deleter"]};
 const kind=loc(labels[f.kind]);
 return (f.private&&f.kind!=="nested"?t("内部 · ","Internal · "):"")+kind;
}
function srcRoute(id){
 const f=sourceCatalog.items[id];
 return "#py/"+f.home+"/@"+id;
}
function srcName(f){
 return f.name+(f.kind==="setter"?" (set)":f.kind==="deleter"?" (del)":"");
}
function srcLine(id){
 const f=sourceCatalog.items[id];
 return '<span class="src-line">'+esc(f.file)+' · L'+f.line+'–'+f.end+'</span>';
}
function srcLinks(ids){
 return ids.map(id=>'<a href="'+esc(srcRoute(id))+'"><code>'+esc(srcName(sourceCatalog.items[id]))+'</code></a>').join(" ");
}
function definitionLink(id,k=topic){
 const f=sourceCatalog.items[id];
 const host=data.calls.groups[k]?.some(row=>row[0]===f.example)?k:f.home;
 if(f.example&&data.calls.groups[host]?.some(row=>row[0]===f.example))return "#py/"+host+"/"+f.example;
 return srcRoute(id);
}
function relationRows(id,direction,seen=[id],step=""){
 const rec=sourceCatalog.items[id];
 const upstream=direction==="callers";
 const list=[...(rec[direction]||[])];
 if(rec.name==="PipelineEngine.run_step"&&!step)step=data.calls.steps[topic]?.[0]||"";
 if(!upstream&&rec.name.startsWith("PipelineEngine._step_")){
   const score=([key])=>{
     const other=sourceCatalog.items[key];
     if(other.home!==rec.home)return 0;
     if(other.module===rec.module)return 1;
     return other.private?2:3;
   };
   list.sort((a,b)=>score(b)-score(a));
 }
 if(!upstream&&step){
   const focus=kind=>kind==="StepId."+step?2:step==="GENERATE_SKELETON"&&kind==="StepId.GENERATE_GRAPH"?1:0;
   list.sort((a,b)=>focus(b[2])-focus(a[2]));
 }
 const item=([to,line,kind])=>{
   const other=sourceCatalog.items[to],path=upstream?other.file:rec.file;
   const canOpen=!seen.includes(to)&&other[direction]?.some(([dest])=>!seen.includes(dest)&&dest!==to);
   const shared=list.some(([key])=>key!==to&&sourceCatalog.items[key].name===other.name);
   const label=(shared?other.module.replace(/^pingu[.]/,"")+".":"")+srcName(other);
   const expandable=canOpen?'<button type="button" aria-expanded="false" data-rel="'+esc(to)+'" data-dir="'+direction+'" data-seen="'+esc(seen.join("|"))+'" aria-label="'+esc(t("展开或收起 ","Toggle ")+label)+'"></button>':'';
   const meta=kind==="callback"?t("回调","Callback"):kind==="lambda"?t("匿名函数内","In lambda"):kind==="engine"?t("引擎分派","Engine dispatch"):kind.startsWith("StepId.")?kind.slice(7):"";
   const note=meta?'<small>'+esc(meta)+'</small>':'';
   const title=other.module+" · "+t("调用点 ","Call site ")+path+":"+line;
   return '<div class="rel-node"><div class="tree-label">'+expandable+'<a title="'+esc(title)+'" data-uid="'+esc(to)+'" href="'+esc(definitionLink(to))+'">'+esc(label)+note+'</a></div></div>';
 };
 const n=step&&!upstream?(step==="GENERATE_SKELETON"?2:1):4;
 const rest=list.length>n?'<details class="more-edges" data-open="rel-'+esc(direction+"-"+seen.join("|"))+'"><summary>'+t("另有 "+(list.length-n)+" 项","Show "+(list.length-n)+" more")+'</summary>'+list.slice(n).map(item).join("")+'</details>':"";
 return list.slice(0,n).map(item).join("")+rest;
}
function callMap(id,k){
 const f=sourceCatalog.items[id];
 if(!f)return "";
 let groups="";
 for(const [side,zh,en]of [["callers","调用方","Called by"],["edges","调用的函数","Calls"]]){
   const count=f[side]?.length;
   if(!count)continue;
   const step=f.name==="PipelineEngine.run_step"?data.calls.steps[k]?.[0]:"";
   groups+='<div class="rel-group"><h3 title="'+t("由源码静态解析，实际调用取决于参数和执行路径。","Resolved from source. Calls depend on settings and execution path.")+'">'+t(zh,en)+' <small>'+count+'</small></h3>'+relationRows(id,side,[id],step)+'</div>';
 }
 if(!groups)return "";
 return '<section class="call-map" aria-label="'+t("调用关系","Call relationships")+'">'+groups+'</section>';
}
function bindTree(id,k){
 const area=$(".call-body"),signature=area.querySelector(".call-signature");
 if(signature)signature.insertAdjacentHTML("afterend",callMap(id,k));
 $(".call-doc").addEventListener("click",event=>{
   const button=event.target.closest(".tree-label button");
   if(!button)return;
   const expanding=button.getAttribute("aria-expanded")==="false";
   let branch=button.parentElement.nextElementSibling;
   if(!branch&&button.dataset.rel){
     branch=document.createElement("div");
     branch.className="call-branch";
     const {rel,dir,seen}=button.dataset;
     branch.innerHTML=relationRows(rel,dir,[...seen.split("|"),rel]);
     button.parentElement.after(branch);
   }
   if(branch){branch.hidden=!expanding;button.setAttribute("aria-expanded",String(expanding))}
 });
}

function graphSteps(){
 const rows=data.pythonGuide.stages.flatMap(row=>row[2]);
 const order=["build_graph_from_points","remove_triangle_cycles","simplify_junction_clusters","clip_graph_to_working_mask","remove_terminal_rings","open_redundant_cycles","remove_intralabel_cycles","remove_lowest_flow_loop_paths","remove_short_terminal_branches","remove_terminal_rings","segment_vessels_from_graph_and_mask","build_workspace_hierarchy"];
 const captions=[["按邻域建图","Build the voxel graph"],["建图内部收缩三角环","Contract triangles inside the graph builder"],["简化分叉","Simplify junctions"],["裁剪至工作掩膜","Clip to the working mask"],["去除末梢环","Remove terminal rings"],["打开冗余环路","Open redundant cycles"],["按 Flow C 筛选","Screen by Flow C"],["按组启用的低流量环路清理","Optional per-group loop cleanup"],["修剪短末梢","Prune short endpoints"],["修剪后再清理末梢环","Remove rings again after pruning"],["分配分支并提取路径","Assign branches and extract paths"],["汇总工作区分支层级","Build the workspace hierarchy"]];
 const links=order.map((n,j)=>{
   const id=rows.find(v=>sourceCatalog.items[v].name===n);
   return '<li><a href="'+definitionLink(id)+'"><span>'+esc(loc(captions[j]))+'</span><code>'+esc(n)+'</code></a></li>';
 }).join("");
 return '<div class="graph-procedure"><h2>'+t("按工作区设置建图并清理","Build and clean the graph in a workspace")+'</h2><p>'+t("在已有分割和骨架的工作区副本上运行。建图会清除原有切面和相关测量。","Use a copy with a segmentation and skeleton. Rebuilding the graph clears existing planes and their measurements.")+'</p>'+command('from pingu.io.workspace import load_workspace_file\nfrom pingu.core.pipeline import PipelineEngine\nfrom pingu.core.models import StepId\n\nws = load_workspace_file("workspace.pingu")\nresult = PipelineEngine().run_step(ws, StepId.GENERATE_GRAPH, log=print)\nprint(result.success, result.message)')+'<h2>'+t("按血管组执行的处理顺序","Graph workflow by vessel group")+'</h2><ol>'+links+'</ol></div>';
}
function catalogueBody(id,table,code,h2){
 const f=sourceCatalog.items[id],guide=data.pythonGuide,notes=guide.notes[id]||[];
 let html='<div class="call-kind">'+esc(typeLabel(f))+' · '+esc(f.module)+'</div><h1>'+esc(srcName(f))+'</h1>';
 html+=purposePanel(id,topic);
 html+='<div class="call-signature">'+code(f.signature)+'</div>';
 if(f.kind==="nested"){
   html+=h2(t("所属函数","Enclosing function"))+'<p>'+t("局部定义，在外层函数内部使用。","Local definition used inside its enclosing function.")+'</p>'+srcLinks([f.owner]);
 }else{
   let example=f.code;
   const custom=f.home==="skeleton"&&guide.scripts[f.name];
   if(custom)example='from '+f.module+' import '+f.name+'\n\n'+custom;
   html+=h2(t("调用方式","Call pattern"));
   const instance=["method","property","setter","deleter"].includes(f.kind);
   if(instance)html+='<p class="call-needs">'+t('obj 代表已有的 ','Use an existing ')+code(f.name.split(".").slice(0,-1).join("."))+t(' 实例。',' instance as obj.')+'</p>';
   if(f.params.some(([key,_,d,mode])=>!["self","cls"].includes(key)&&d===null&&mode!=="many"))html+='<p class="call-needs">'+t("调用模板中的变量需要先赋值。","Supply the indicated variables before using this call pattern.")+'</p>';
   html+=command(example);
 }
 const result=notes[lang+2]||(!f.expr?f.result:"");
 if(!result&&f.expr?.length&&!data.purposes[id]?.[4]){
   html+='<details class="source-return"><summary>'+t("查看返回表达式","Return expressions")+'</summary><div class="call-signature">'+f.expr.map(row=>code(row)).join("<br>")+'</div></details>';
 }
 if(result&&result!=="None"&&!notes.length&&!data.purposes[id]?.[4]&&!f.example)html+='<p><b>'+t("返回值　","Returns　")+'</b>'+esc(result)+'</p>';
 if(f.example){
   const exampleKey=Object.keys(data.calls.groups).find(k=>data.calls.groups[k].some(row=>row[0]===f.example));
   if(exampleKey)html+='<p><a href="#py/'+exampleKey+'/'+f.example+'">'+t('查看示例和参数说明','See the example and annotated parameters')+' →</a></p>';
 }
 const showMeaning=f.home==="skeleton"&&f.module.startsWith('pingu.algorithms.centerline.');
 if(f.params.length){
  const header=[t("参数","Parameter"),t("类型注解","Annotation"),t("默认值","Default"),t("传参方式","Binding")];
  const args=f.params.map(([n,a,d,mode],i)=>{
   const receiver=!i&&(n==="self"||n==="cls")&&f.kind!=="function";
   const required=!receiver&&mode!=="many"&&d===null;
   let hint=receiver?t("自动绑定","Bound automatically"):mode==="kw"?t("仅关键字","Keyword only"):mode==="pos"?t("仅位置","Positional only"):mode==="many"?t("可变参数","Variadic"):t("位置或关键字","Positional or keyword");
   if(showMeaning&&guide.terms[n])hint+='<br>'+esc(loc(guide.terms[n]));
   return '<tr><td>'+code(n)+'</td><td>'+esc(a||"—")+'</td><td>'+(required?'<b>'+t("必填","Required")+'</b>':d===null?'—':code(d))+'</td><td>'+hint+'</td></tr>';
  }).join("");
  html+=h2(t("参数","Parameters"))+table(header,args);
 }

 html+='<p>'+srcLine(id)+'</p>';
 return html;
}
