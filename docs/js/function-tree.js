"use strict";

// One place per definition within a topic. Cross-module and shared calls stay in the detail view.
const treeModels = new Map(), treeViews = new Map();
function functionModel(k){
 if(treeModels.has(k))return treeModels.get(k);
 const index=new Map(),functions=new Map(),modules=new Map(),ranking=new Map(data.functionTree.focus[k].map((uid,i)=>[uid,i]));
 const group=(id,kind,caption,sub="")=>{
   const node={id,kind,caption,sub,children:[]};
   index.set(id,node);
   return node;
 };
 const root=group("topic/"+k,"topic",shortTopics[k]);
 function add(uid,route){
   if(functions.has(uid))return;
   const f=sourceCatalog.items[uid];
   const mod=f?.module||"pingu.api";
   if(!modules.has(mod))modules.set(mod,group("module/"+mod,"module",data.functionTree.labels[mod],mod.replace(/^pingu\.(algorithms\.)?/,"")));
   const node=group(uid,"function",null);
   Object.assign(node,{f,route,mod,key:ranking.has(uid),rank:ranking.get(uid)??Infinity,name:f?srcName(f):"PINGUConfig"});
   functions.set(uid,node);
   const owner=modules.get(mod);
   (owner.items??=[]).push(node);
   owner.rank=Math.min(owner.rank??Infinity,node.rank);
 }
 for(const [name] of data.calls.groups[k])add(sourceCatalog.aliases[name]||name,name);
 for(const [id] of sourceTopics.get(k)||[])add(id,"@"+id);
 const connect=(parent,child)=>{
   if(!parent||!child||child.parent)return;
   for(let p=parent;p;p=p.parent)if(p===child)return;
   parent.children.push(child);child.parent=parent;
 };
 const order=(x,y)=>x.rank-y.rank||Number(!!x.f?.private)-Number(!!y.f?.private);
 const sorted=Array.from(modules.values()).sort(order);
 for(const mod of sorted){
   mod.items.sort(order);
   const find=id=>functions.get(id)?.mod===mod.items[0].mod?functions.get(id):null;
   // A key operation is always one click from its module, even if another operation calls it.
   for(const node of mod.items)if(node.key)connect(mod,node);
   for(const node of mod.items)if(node.f?.owner)connect(find(node.f.owner),node);
   for(const node of mod.items){
     for(const [dest,,kind]of node.f?.edges||[])if(kind!=="callback")connect(node,find(dest));
   }
   const loose=mod.items.filter(node=>!node.parent);
   const classes=new Map();
   for(const node of loose){
     const cls=node.name.split(".")[0];
     if(node.name.includes("."))classes.set(cls,(classes.get(cls)||0)+1);
   }
   for(const node of loose){
     const cls=node.name.split(".")[0];
     if(classes.get(cls)>=3&&classes.size>1){
       const classId=mod.id+"/"+cls;
       const bucket=index.get(classId)||group(classId,"class",[cls,cls]);
       if(!bucket.parent)connect(mod,bucket);
       connect(bucket,node);
     }else connect(mod,node);
   }
   // Fold secondary branches in large modules without changing the recorded call edges.
   const tips=mod.children.filter(x=>!x.key);
   if(mod.rank<Infinity&&tips.length>(k==="noise"?2:1)){
     const extra=group("rest/"+mod.id,"rest",["其他分支","Other branches"]);
     mod.children=mod.children.filter(x=>x.key);
     connect(mod,extra);extra.children=tips;
     for(const node of tips)node.parent=extra;
   }
 }
 const packages=new Map();
 const pack=m=>{
   const key=m.items[0].mod.replace(/^pingu\./,"").split('.')[0];
   if(key==="algorithms")return ["algorithms","算法模块","Algorithms"];
   if(key==="ui")return ["ui","界面模块","Interface"];
   if(["io","reports","reporting","rendering","quality"].includes(key))return ["output","数据与输出","Data & output"];
   return ["core","配置与运行","Settings & runtime"];
 };
 for(const [i,mod]of sorted.entries()){
   if(i<2||sorted.length<=4){connect(root,mod);continue}
   const [key,zh,en]=pack(mod);
   if(!packages.has(key))packages.set(key,group("pack/"+key,"package",[zh,en]));
   connect(packages.get(key),mod);
 }
 for(const pack of packages.values()){
   if(pack.children.length===1){
     const child=pack.children[0];child.parent=null;connect(root,child);index.delete(pack.id);
   }else connect(root,pack);
 }
 function count(node){
   node.count=Number(node.kind==="function")+node.children.reduce((n,c)=>n+count(c),0);
   return node.count;
 }
 if(count(root)!==functions.size)throw Error("Incomplete tree for "+k);
 const model={root,index,functions,modules:sorted};
 treeModels.set(k,model);
 return model;
}
function treeDefaults(model){
 const open=new Set([model.root.id]);
 let slots=model.root.children.length;
 for(const mod of model.modules.slice(0,2)){
   if(mod.parent!==model.root||mod.rank===Infinity)continue;
   if(open.size===1||slots+mod.children.length-1<=10){
     open.add(mod.id);slots+=mod.children.length-1;
   }
 }
 for(const node of model.functions.values()){
   if(node.key&&open.has(node.parent.id)&&node.children.length&&node.children.length<=2&&slots+node.children.length-1<=8){
     open.add(node.id);slots+=node.children.length-1;
   }
 }
 // Complete short chains whenever all their leaves are already on screen.
 for(const n of model.index.values()){
   if(n.kind!=="function"||n.children.length!==1||n.children[0].children.length)continue;
   if(n.parent?.kind==="function"&&open.has(n.parent.id)&&open.has(n.parent.parent?.id)&&n.parent.parent.kind==="module")open.add(n.id);
 }
 return {open,scale:null,x:0,y:0,selected:""};
}
function treeLabel(node,k){
 return node.kind==="function"?purposeShort(node.id,k):loc(node.caption);
}
function treeView(k){
 if(!treeViews.has(k))treeViews.set(k,treeDefaults(functionModel(k)));
 return treeViews.get(k);
}
function treeSnapshot(){
 const graph=$(".function-graph");
 if(!graph)return null;
 const v=treeView(graph.dataset.topic),port=graph.querySelector(".graph-port");
 return {k:graph.dataset.topic,open:[...v.open],scale:v.scale,x:port.scrollLeft,y:port.scrollTop,selected:v.selected};
}
function restoreTree(s){
 if(!s)return;
 treeViews.set(s.k,{...s,open:new Set(s.open)});
}
function functionTree(k,selected=""){
 const model=functionModel(k),{root,index,functions,modules}=model;
 const state=treeView(k);

 const shown=functions.get(selected);
 const reveal=node=>{for(let p=node?.parent;p;p=p.parent)state.open.add(p.id)};
 if(shown){reveal(shown);state.selected=shown.id}
 const tool=(id,label,content)=>'<button type="button" data-tool="'+id+'" title="'+esc(label)+'" aria-label="'+esc(label)+'">'+content+'</button>';
 const intro='<div class="graph-tools"><div class="graph-tools-left">'+
  '<span class="key-swatch">'+t("关键函数","Key function")+'</span><span class="opened-count" aria-live="polite"></span></div>'+
  '<div class="graph-tools-right">'+tool("open",t("展开全部分支","Expand all branches"),t("展开全部","Expand all"))+
  tool("reset",t("恢复默认视图","Reset view"),t("复位","Reset"))+
  '<span class="scale-controls">'+tool("out",t("缩小","Zoom out"),"−")+tool("fit",t("适应窗口","Fit to view"),"100%")+tool("in",t("放大","Zoom in"),"+")+'</span></div></div>';
 $("#content").innerHTML='<div class="function-graph" data-topic="'+k+'">'+intro+
   '<div class="graph-port" tabindex="0" role="region" aria-label="'+esc(title(k)+t("函数树"," function tree"))+'"><div class="graph-paper"><div class="graph-canvas"></div></div></div></div>';
 const scene=$(".function-graph"),port=$(".graph-port"),paper=$(".graph-paper"),canvas=$(".graph-canvas");
 let boxes,width,height,scale=1,grab=null,focused=null;
 let compact=port.clientWidth<650;
 function widths(){return compact?{topic:132,module:133,function:257,package:131,rest:142,class:176}:{topic:178,module:210,function:298,package:178,rest:164,class:213}}
 function draw(){
   const w=widths();
   const list=[];
   function collect(n,d){
     const e={n,d,children:[]};list.push(e);
     if(state.open.has(n.id))e.children=n.children.map(c=>collect(c,d+1));
     e.count=Number(n.kind==="function")+e.children.reduce((sum,c)=>sum+c.count,0);
     return e;
   }
   const base=collect(root,0);
   const counter=scene.querySelector(".opened-count");
   counter.textContent=t("已展开 ","Expanded ")+base.count+" / "+root.count;
   counter.title=t("已展开的函数节点数 / 此主题的节点总数","Expanded function nodes / all entries in this topic");
   const deep=list.some(e=>e.d>=4);
   if(deep&&!compact){w.module=190;w.function=276;w.topic=164}
   const label=n=>treeLabel(n,k);
   const nodeMarkup=({n,d,count})=>{
     const fn=n.kind==="function",title=label(n),canOpen=!!n.children.length,expanded=state.open.has(n.id);
     const name=fn?n.name:label(n),type=n.kind;
     const desc=fn?title:n.sub;
     const aria=fn?(n.key?t("关键函数，","Key function, "):"")+name+" · "+title:title;
     const caption='<span class="node-label">'+(fn?esc(name).replace(/([._])/g,'$1<wbr>'):esc(name).replace('PC-MRA','PC&#8209;MRA'))+'</span>'+(desc?'<span class="node-sub">'+(fn?esc(desc):esc(desc).replace(/([._])/g,'$1<wbr>'))+'</span>':"");
     const countText=count+"/"+n.count;
     const full=count===n.count;
     const tally=fn||n.kind==="topic"?"":'<button type="button" class="node-total" data-tally title="'+esc(t("已展开 / 总数，点击","Expanded / total. Click to ")+(full?t("收起此分支","collapse branch"):t("展开此分支全部节点","expand entire branch")))+'" aria-label="'+esc(title+" "+countText+" "+(full?t("收起此分支","Collapse branch"):t("展开此分支全部节点","Expand entire branch")))+'">'+countText+'</button>';
     const link=fn?'<a class="node-card" data-uid="'+esc(n.id)+'" data-target="'+esc(n.route)+'" href="#py/'+k+'/'+esc(n.route)+'" title="'+esc(aria)+'" aria-label="'+esc(aria)+'"'+(state.selected===n.id?' aria-current="page"':'')+'>'+caption+'</a>':
       '<button class="node-card" type="button" data-fold aria-expanded="'+expanded+'" title="'+esc(n.kind==="module"?n.items[0].mod:aria)+'">'+caption+'</button>';
     const toggle=canOpen?'<button type="button" class="graph-toggle'+(fn&&!expanded?' has-count':'')+'" data-fold aria-expanded="'+expanded+'" aria-label="'+esc((expanded?t("收起 ","Collapse "):t("展开 ","Expand "))+name)+'" title="'+esc((expanded?t("收起","Collapse"):t("展开","Expand"))+" · "+(fn?n.count-1:n.children.length))+'"'+(fn?'':' tabindex="-1"')+'>'+(expanded?"−":fn?"+"+(n.count-1):"+")+'</button>':"";
     return '<div class="graph-box '+type+(n.key?' key-node':'')+(n.id===state.selected?' current-node':'')+'" data-node="'+esc(n.id)+'" data-depth="'+d+'" style="width:'+w[type]+'px">'+link+tally+toggle+'</div>';
   };
   canvas.innerHTML=list.map(nodeMarkup).join("");
   const els=canvas.querySelectorAll(".graph-box"),cols=[];
   boxes=new Map();
   list.forEach((item,i)=>{
     const {n,d}=item;
     item.el=els[i];item.h=els[i].offsetHeight;item.w=w[n.kind];cols[d]=Math.max(cols[d]||0,item.w);
     boxes.set(n.id,item);
   });
   const column=[compact?18:deep?22:32];cols.forEach((v,i)=>column.push(column[i]+v+(compact?40:deep?46:54)));
   const gap=compact?13:14;
   function measure(e){
     e.size=Math.max(e.h,e.children.reduce((acc,c)=>acc+measure(c),0)+Math.max(0,e.children.length-1)*gap);
     return e.size;
   }
   measure(base);
   let right=0;
   const paths=[];
   function position(e,y){
     e.x=column[e.d];e.y=y+e.size/2;
     right=Math.max(right,e.x+e.w);
     let top=y+(e.size-e.children.reduce((acc,c)=>acc+c.size,0)-(e.children.length-1)*gap)/2;
     for(const child of e.children){
       position(child,top);top+=child.size+gap;
     }
     if(e.children.length>1&&e.n.kind!=="topic")e.y=(e.children[0].y+e.children.at(-1).y)/2;
     if(e.children.length===1)e.y=e.children[0].y;
     e.el.style.left=e.x+"px";e.el.style.top=(e.y-e.h/2)+"px";
     for(const c of e.children){
       const a=e.x+e.w,b=c.x,span=(b-a)*.5;
       paths.push('<path data-edge="'+esc(c.n.id)+'" d="M'+a+' '+e.y+' C'+(a+span)+' '+e.y+','+(b-span)+' '+c.y+','+b+' '+c.y+'"/>');
     }
   }
   position(base,26);
   width=right+38;height=base.size+52;
   canvas.style.width=width+"px";canvas.style.height=height+"px";
   canvas.insertAdjacentHTML("afterbegin",'<svg aria-hidden="true" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'">'+paths.join("")+'</svg>');
   for(const path of canvas.querySelectorAll("path[data-edge]"))boxes.get(path.dataset.edge).edge=path;
   const btn=scene.querySelector('[data-tool="open"]');
   const full=boxes.size===index.size;
   btn.textContent=full?t("收起分支","Collapse"):t("展开全部","Expand all");
   btn.title=full?t("只显示模块","Show modules"):t("展开全部分支","Expand all branches");
   btn.setAttribute("aria-label",btn.title);
   btn.setAttribute("aria-expanded",String(full));
   mark(state.selected);
 }
 function mark(id){
   canvas.querySelectorAll(".on-path").forEach(e=>e.classList.remove("on-path"));
   for(let e=boxes.get(id);e;e=boxes.get(e.n.parent?.id)){
     e.edge?.classList.add("on-path");e.el.classList.add("on-path");
   }
 }
 const fit=()=>Math.min((port.clientWidth-4)/width,(port.clientHeight-4)/height);
 function resize(){
   scale=state.scale??(compact?Math.max(.74,Math.min(.91,(port.clientWidth-15)/456)):Math.max(.80,Math.min(1.08,fit())));
   const px=Math.max(port.clientWidth,Math.ceil(width*scale)),py=Math.max(port.clientHeight,Math.ceil(height*scale));
   paper.style.width=px+"px";paper.style.height=py+"px";
   canvas.style.left=Math.max(0,(px-width*scale)/2)+"px";canvas.style.top=Math.max(0,(py-height*scale)/2)+"px";
   canvas.style.transform="scale("+scale+")";
   const fitBtn=scene.querySelector('[data-tool="fit"]');fitBtn.textContent=Math.round(scale*100)+"%";
   scene.querySelector('[data-tool="in"]').disabled=scale>=1.8;
   scene.querySelector('[data-tool="out"]').disabled=scale<=.35;
 }
 function scroll(x,y){port.scrollLeft=x;port.scrollTop=y;save()}
 function save(){state.x=port.scrollLeft;state.y=port.scrollTop}
 function initial(){
   const first=boxes.get(modules[0].id);
   if(compact&&first&&first.children.length){
      const col=first.children[0];
      scroll(Math.max(0,(col.x+col.w+30)*scale-port.clientWidth),0);
   }else scroll(0,0);
 }
 function zoom(value,point){
   const rect=canvas.getBoundingClientRect(),p=port.getBoundingClientRect();
   const cx=point?.clientX??(p.left+port.clientWidth/2),cy=point?.clientY??(p.top+port.clientHeight/2);
   const x=(cx-rect.left)/scale,y=(cy-rect.top)/scale;
   state.scale=Math.min(1.8,Math.max(.35,value));resize();
   const after=canvas.getBoundingClientRect();
   scroll(port.scrollLeft+after.left+x*scale-cx,port.scrollTop+after.top+y*scale-cy);
 }
 function focus(n){
   const e=boxes.get(n.id);
   if(!e)return;
   const z=e.el.getBoundingClientRect(),p=port.getBoundingClientRect();
   if(z.left<p.left+4||z.right>p.right-15||z.top<p.top+4||z.bottom>p.bottom-12)
     scroll(port.scrollLeft+z.left-p.left-(port.clientWidth-z.width)/2,port.scrollTop+z.top-p.top-(port.clientHeight-z.height)/2);
   save();
 }
 function unfold(n){
   if(n.children.length){state.open.add(n.id);n.children.forEach(unfold)}
 }
 function fold(n,tab,all=false){
   const prev=boxes.get(n.id).el.getBoundingClientRect();
   const expanding=all?boxes.get(n.id).count<n.count:!state.open.has(n.id);
   if(expanding){
     if(all||n.kind==="function")unfold(n);
     else state.open.add(n.id);
   }else state.open.delete(n.id);
   if(state.scale===null)state.scale=scale;
   draw();resize();
   const e=boxes.get(n.id),z=e.el.getBoundingClientRect(),p=port.getBoundingClientRect();
   let dx=z.left-prev.left,dy=z.top-prev.top;
   const next=e.children[0];
   if(next){
     const edge=next.el.getBoundingClientRect();
     dx=Math.max(dx,edge.right-p.right+32);
     if(edge.top-dy<p.top)dy=edge.top-p.top-12;
   }
   scroll(port.scrollLeft+dx,port.scrollTop+dy);
   const target=e.el.querySelector(all?".node-total":tab?".graph-toggle":".node-card");
   target?.focus({preventScroll:true});
 }
 scene.onclick=e=>{
   const action=e.target.closest("[data-tool]")?.dataset.tool;
   if(action==="reset"){
     Object.assign(state,treeDefaults(model));draw();resize();initial();
   }else if(action==="open"){
     state.open=boxes.size===index.size?new Set([root.id,...Array.from(index.values()).filter(n=>n.kind==="package").map(n=>n.id)]):new Set(Array.from(index.values()).filter(n=>n.children.length).map(n=>n.id));
     state.scale=null;draw();resize();
     const anchor=boxes.get(state.selected)||boxes.get(modules[0].id);
     if(anchor&&boxes.size===index.size)scroll((anchor.x-52)*scale,anchor.y*scale-port.clientHeight/2);
     else scroll(0,0);
   }else if(action==="in"||action==="out")zoom(scale*(action==="in"?1.2:1/1.2));
   else if(action==="fit"){state.scale=Math.min(1.35,Math.max(.35,fit()));resize();scroll(0,0)}
   else if(e.target.closest("[data-fold],[data-tally]")){
     const n=index.get(e.target.closest("[data-node]").dataset.node);
     fold(n,!!e.target.closest(".graph-toggle"),!!e.target.closest("[data-tally]"));
   }
 };
 port.addEventListener("wheel",e=>{
   if(!e.ctrlKey&&!e.metaKey)return;
   e.preventDefault();zoom(scale*Math.exp(-e.deltaY*.002),e);
 },{passive:false});
 port.onpointerdown=e=>{
   if(e.pointerType==="touch"||e.button!==0||e.target.closest("a,button"))return;
   grab={x:e.clientX+port.scrollLeft,y:e.clientY+port.scrollTop};
   port.setPointerCapture(e.pointerId);port.classList.add("grabbing");
 };
 port.onpointermove=e=>{if(grab)scroll(grab.x-e.clientX,grab.y-e.clientY)};
 port.onlostpointercapture=()=>{grab=null;port.classList.remove("grabbing")};
 port.onscroll=save;
 canvas.onpointerover=e=>{const id=e.target.closest("[data-node]")?.dataset.node;if(!grab&&id!==focused){focused=id;mark(id||state.selected)}};
 canvas.onpointerleave=()=>{focused=null;mark(state.selected)};
 canvas.onfocusin=e=>mark(e.target.closest("[data-node]")?.dataset.node);
 canvas.onfocusout=()=>mark(state.selected);
 draw();resize();if(!state.x&&!state.y&&state.scale===null)initial();else scroll(state.x,state.y);
 if(shown)focus(shown);
 graphResize?.disconnect();
 graphResize=new ResizeObserver(()=>{
   if(!port.isConnected)return;
   const narrow=port.clientWidth<650;
   if(compact!==narrow){
     compact=narrow;state.scale=null;draw();resize();initial();
     if(shown)focus(shown);
   }else resize();
 });
 graphResize.observe(port);
 document.title="PINGU · "+title(k);
 return shown;
}
let graphResize;

function functionDetail(k,id,body,label){
 const node=functionTree(k,id);
 if(!node)return;
 const dialog=document.createElement("dialog");
 dialog.className="fn-panel module edition fn call-doc";
 dialog.setAttribute("aria-label",label);
 const back=t("返回函数树","Back to tree");
 dialog.innerHTML='<div class="fn-panel-tools"><button type="button" data-close autofocus>← '+back+'</button>'+
   '<span>'+esc(loc(shortTopics[k]))+'</span>'+
   '<button type="button" data-lang>'+t("English","中文")+'</button>'+
   '<button type="button" data-close aria-label="'+back+'">×</button></div>'+
   '<div class="reader-pane"><section class="call-body" id="call-'+esc(id)+'">'+body+'</section></div>';
 $("#content").append(dialog);
 if(hasReferences(k))$(".call-body").insertAdjacentHTML("afterbegin",relatedLink(k));
 bindTree(id,k);
 dialog.querySelectorAll(".call-body pre").forEach(copyCommand);
 const close=()=>{
   dialog.close();
   const dest="#py/"+k;
   if(history.state?.treeOrigin===dest&&history.state.treeDistance>0){
     history.go(-history.state.treeDistance);
   }else{
     history.replaceState({...history.state,treeOrigin:null,treeDistance:0,position:null},"",dest);
     route();
   }
 };
 dialog.addEventListener("cancel",e=>{e.preventDefault();close()});
 dialog.addEventListener("click",e=>{
   if(e.target.closest("[data-close]"))close();
   else if(e.target.closest("[data-lang]"))language(1-lang);
   else if(e.target===dialog){
     const r=dialog.getBoundingClientRect();
     if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();
   }
 });
 dialog.showModal();
 document.title="PINGU · "+label;
}
