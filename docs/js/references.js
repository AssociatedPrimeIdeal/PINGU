"use strict";
function referencesPath(k){return "#references/topic/"+k}
function hasReferences(k){return data.references.papers.some(r=>r.topics.includes(k))}
function cliTopic(k,task){
 if(task==="feature")return k;
 if(task==="measure")return ["wss","pressure","dissipation","pwv","vortex","tke","flow","placement"].includes(k)?k:"placement";
 return ({inspect:"input",run:"flow",segment:"segment",video:"videos"})[task];
}
function relatedLink(k){
 return '<a class="related" href="'+referencesPath(k)+'">'+t("相关文献","References")+' ↗</a>';
}
function paperRow(r,index){
 const authors=r.authors.length>6?r.authors.slice(0,3).join(", ")+", et al.":r.authors.join(", ")+".";
 const url=r.url||"https://doi.org/"+encodeURI(r.doi);
 const source=[r.journal,r.year,r.volume,r.pages].filter(Boolean).join(" · ");
 const routes=r.topics.slice(0,2).map(k=>'<a href="#ref/'+k+'">'+esc(loc(shortTopics[k]))+'</a>').join("");
 return '<li class="citation" id="paper-'+esc(r.id)+'"><span class="paper-number">'+String(index+1).padStart(2,"0")+'</span><div>'+
   '<a class="paper-title" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(r.title)+'</a>'+
   '<p class="byline" title="'+esc(r.authors.join(", "))+'">'+esc(authors)+' <i>'+esc(source)+'</i></p>'+
   '<p class="paper-use">'+esc(loc(r.note))+'</p>'+
   '<div class="paper-links"><a class="paper-doi" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(r.doi?"DOI "+r.doi:t("会议摘要","Abstract"))+' ↗</a>'+routes+'</div></div></li>';
}
function showReferences(){
 const {papers,categories}=data.references;
 const [,filter,key]=location.hash.slice(1).split("/");
 const active=filter==="topic"&&data.modules[key]&&hasReferences(key)?key:null;
 const cat=filter==="category"&&categories.find(g=>g.id===key);
 const pageTitle=t("参考文献","References");
 const label=active?title(active):cat?loc(cat.name):pageTitle;
 document.title="PINGU · "+pageTitle+(label===pageTitle?"":" · "+label);
 const selected=active?papers.filter(r=>r.topics.includes(active)):cat?papers.filter(r=>r.category===cat.id):papers;
 let links="",opts="";
 function add(route,name,n,yes){
   links+='<a href="'+route+'"'+(yes?' aria-current="page"':'')+'>'+esc(name)+'<span>'+n+'</span></a>';
   opts+='<option value="'+route+'"'+(yes?' selected':'')+'>'+esc(name)+' ('+n+')</option>';
 }
 add("#references",t("全部文献","All references"),papers.length,!active&&!cat);
 if(active)add(referencesPath(active),title(active),selected.length,true);
 for(const category of categories)add("#references/category/"+category.id,loc(category.name),papers.filter(r=>r.category===category.id).length,cat===category);
 const groups=categories.map(g=>{
   const group=selected.filter(r=>r.category===g.id);
   if(!group.length)return "";
   const head=cat?"":'<h2>'+esc(loc(g.name))+'</h2>';
   return '<section class="paper-section" id="refs-'+g.id+'">'+head+'<ol>'+group.map(r=>paperRow(r,papers.indexOf(r))).join("")+'</ol></section>';
 }).join("");
 $("#content").innerHTML='<div class="literature"><nav aria-label="'+esc(pageTitle)+'">'+links+'</nav><select aria-label="'+esc(t("文献分类","Reference category"))+'">'+opts+'</select><article><h1>'+esc(label)+'</h1>'+groups+'</article></div>';
 $(".literature select").onchange=e=>navigate(e.target.value);
}
