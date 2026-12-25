(function(){
const num=n=>Number(n).toLocaleString("en-US",{maximumFractionDigits:2});
function compare(data,y,h,p,ref){
const m=data.models.find(r=>r.baseline===y&&r.horizon===h&&r.policy===p);
const b=data.models.find(r=>r.baseline===y&&r.horizon===h&&r.policy===ref);
if(!m||!b)throw Error("Unavailable cohort or policy");
const c=p===ref?{delta_MW:0,lo_MW:0,hi_MW:0}:data.contrasts.find(r=>r.baseline===y&&r.horizon===h&&r.policy===p&&r.ref===ref);
if(!c)throw Error("Missing comparison");
return {m,b,c,classification:c.lo_MW>1e-8?"Robustly better":c.hi_MW< -1e-8?"Robustly worse":Math.abs(c.lo_MW)+Math.abs(c.hi_MW)<1e-8?"Exact tie":"Not certified"};
}
if(typeof module!=="undefined"){module.exports={compare};return;}
const data=window.R10_DATA, $=id=>document.getElementById(id), names={size:"Capacity",proximity:"Horizon proximity",ratio:"Capacity / crossing cost",BHF_ind:"BHF independent",IHFI_ind:"IHFI independent",BHF_group:"BHF grouped",IHFI_group:"IHFI grouped",stage:"Stage-only risk",logistic:"Logistic risk",RF:"Random forest risk",logistic_disjoint:"Logistic (plant-disjoint)"};
function options(el,entries,defaultValue){el.replaceChildren(...entries.map(([v,t])=>{let o=document.createElement("option");o.value=v;o.textContent=t;return o}));if(entries.some(e=>e[0]===defaultValue))el.value=defaultValue;}
const cases=[...new Set(data.models.map(r=>r.baseline+"-"+r.horizon))];
options($("cohort"),cases.map(k=>[k,k.replace("-"," / ")+" months"]),cases[cases.length-1]);
function policies(){let [y,h]=$("cohort").value.split("-").map(Number),p=data.models.filter(r=>r.baseline===y&&r.horizon===h).map(r=>r.policy);options($("policy"),p.map(x=>[x,names[x]||x]),"IHFI_ind");options($("reference"),p.map(x=>[x,names[x]||x]),"logistic");render();}
function metric(label,v,unit="MW"){return '<div class="metric"><b>'+num(v)+' '+unit+'</b><span>'+label+'</span></div>'}
function table(headers,rows){return "<table><thead><tr>"+headers.map(x=>"<th>"+x+"</th>").join("")+"</tr></thead><tbody>"+rows.map(row=>"<tr>"+row.map(c=>"<td>"+c+"</td>").join("")+"</tr>").join("")+"</tbody></table>"}
function render(){let [y,h]=$("cohort").value.split("-").map(Number),p=$("policy").value,b=$("reference").value,v=compare(data,y,h,p,b),{m,c}=v;
$("comparison").innerHTML='<div class="metrics">'+metric("Review budget",m.K,"records")+metric("Captured definite late",m.capture_MW)+metric("Paired difference",c.delta_MW)+metric("Lower bound",c.lo_MW)+metric("Upper bound",c.hi_MW)+'</div><p class="'+(c.lo_MW>0?"good":c.hi_MW<0?"bad":"note")+'"><strong>'+v.classification+'</strong> vs '+(names[b]||b)+'.</p>';
const a=data.audit.find(x=>x.baseline===y&&x.horizon===h&&x.policy===p&&x.ref===b);
$("audit").innerHTML=a?'<div class="metrics">'+metric("Unresolved records",a.unknown_n,"")+metric("Q ideal audits",a.Q,"")+metric("Initial interval width",a.width_MW)+metric("Best possible reduction",a.best_reduction_MW)+'</div><div class="bar"><i style="width:'+(a.width_MW?100*a.best_reduction_MW/a.width_MW:0)+'%"></i></div><p>Capacity-first reduction: '+num(a.size_reduction_MW)+' MW; random expected reduction: '+num(a.random_mean_reduction_MW)+' MW. Selected cases with independently recorded activity evidence: '+a.info_available_best+' (not COD proof).</p>':'<p>Audit-budget analysis is available for IHFI-independent or random forest versus logistic. Select one of those comparisons.</p>';
$("activity").innerHTML=table(["Annual label","Records","EIA-923 activity","EPA activity","Either source"],data.activity.filter(x=>x.baseline===y&&x.horizon===h).map(x=>[{A:"Commissioned",D:"Not commissioned","?":"Unresolved"}[x.outcome],num(x.n),num(x.gen_within_n),num(x.epa_within_n),num(x.union_activity_n)]));
}
const labels={ERCOT_revision:"ERCOT: projection revision",LBNL_latest_retrospective:"LBNL: latest-only records",LBNL_2024_survivorship:"LBNL: 2024–2026 matched survivors",IEA_matched_2025_26:"IEA CCUS: reported date",H2_matched_2021_23:"Hydrogen: reported date",GEM_single_2026:"GEM: single-vintage uncertainty"};
options($("external"),Object.entries(labels),"ERCOT_revision");
function external(){let src=$("external").value;let x=data.external.filter(r=>r.source===src&&r.policy==="ratio");let old=data.old.filter(r=>r.source===src);if(x.length){$("transfer").innerHTML=table(["Baseline / months","Records","Unknown","Ratio capture MW","Difference vs MW","Lower","Upper"],x.map(r=>[r.baseline+" / "+r.horizon,num(r.n),num(r.unknown),num(r.capture_MW),num(r.delta_size_MW),num(r.lo_MW),num(r.hi_MW)]));} else {$("transfer").innerHTML=table(["Baseline / cutoff","Records","Unit","Unknown","Ratio capture","Difference","Lower","Upper"],old.map(r=>[r.baseline+" / "+r.horizon,num(r.n),r.unit,num(r.unknown),num(r.ratio_capture),num(r.delta_ratio_size),num(r.lo),num(r.hi)]));}
$("externalnote").textContent=src==="ERCOT_revision"?"Normalized mirror of archived filings; outcome = future reported projected date crosses horizon. Not actual COD. Absent and conflicting IDs remain unresolved.":src.startsWith("LBNL")?"Retrospective queue records; the proposed date may have been revised. The matched subset is conditioned on survivorship. Not a true vintage-held-out prediction.":src==="GEM_single_2026"?"One source snapshot; all actual outcomes unresolved. These are scenario bounds only.":"Matched record projection-date revision, not verified physical delivery. No cross-domain pooling.";
}
$("cohort").addEventListener("change",policies);$("policy").addEventListener("change",render);$("reference").addEventListener("change",render);$("external").addEventListener("change",external);policies();external();
})();
