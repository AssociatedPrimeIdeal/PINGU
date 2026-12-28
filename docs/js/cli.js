const measureState={plan:"standard",metrics:[],solver:"ppe"};
const aaoPlan=JSON.stringify({label_rules:{AAO:{plane_mode:"uniform",plane_count:1}}},null,2);
function measureControls(){
 const options=measures.map(([key,cn,en])=>'<option value="'+key+'">'+esc(t(cn,en))+'</option>').join("");
 const checks=metricChoices.map(([key,cn,en])=>'<label><input type="checkbox" value="'+key+'">'+esc(t(cn,en))+' <code>'+key+'</code></label>').join("");
 return '<div class="measure-form"><label class="plan-select">'+t("切面方案","Plane placement")+'<select id="plan">'+options+'</select></label><p id="plan-note"></p><fieldset><legend>'+t("附加指标","Additional metrics")+'</legend>'+checks+'</fieldset><label class="plan-select" id="solver-wrap" hidden>'+t("压力算法","Pressure solver")+'<select id="solver"><option value="ppe">PPE</option><option value="ste">STE</option><option value="wls">WLS · '+t("实验性","Experimental")+'</option></select></label><div id="measure-line" aria-live="polite"></div><div id="plan-file" hidden><a download="aao.json" href="data:application/json;charset=utf-8,'+encodeURIComponent(aaoPlan)+'">'+t("下载","Download")+' aao.json ↓</a>'+command(aaoPlan)+'</div></div>';
}
function bindMeasure(){
 const form=$(".measure-form");
 if(!form)return;
 const state=measureState,checks=[...form.querySelectorAll("input")];
 $("#plan").value=state.plan;$("#solver").value=state.solver;
 for(const c of checks)c.checked=state.metrics.includes(c.value);
 function update(){
  state.plan=$("#plan").value;state.solver=$("#solver").value;
  state.metrics=checks.filter(c=>c.checked).map(c=>c.value);
  const [, , ,args,cn,en]=measures.find(p=>p[0]===state.plan);
  const pressure=state.metrics.includes("pg");
  $("#solver-wrap").hidden=!pressure;
  $("#plan-file").hidden=state.plan!=="plan";
  $("#plan-note").innerHTML=inlineValue(t(cn,en));
  let suffix=state.metrics.length?" --with "+state.metrics.join(","):"";
  if(pressure)suffix+=" --pressure-method "+state.solver;
  const out="results/"+state.plan;
  const cmd="pingu-run measure demo_data.h5 "+args+suffix+" --joint-inference-engine pytorch --output-dir "+out+" --no-cache-write";
  let hint=state.metrics.length?t("附加指标由 --with 选择。","Extra metrics are enabled with --with."):t("不加 --with 时只计算基本切面指标。","Omit --with for basic plane metrics alone.");
  if(state.metrics.includes("tke"))hint+=t(" TKE 需要速度离散度或已有 TKE 数据。"," TKE requires velocity dispersion or existing TKE data.");
  if(state.metrics.includes("pwv"))hint+=t(" PWV 需要同一路径上多个有效切面。"," PWV requires multiple valid planes on the same path.");
  $("#measure-line").innerHTML=command(cmd)+'<p class="call-needs">'+esc(hint)+'</p><p>'+t("结果目录","Results")+'　<code>'+out+'/demo_data/</code></p>';
  copyCommand($("#measure-line pre"));
 }
 form.onchange=update;update();
}
