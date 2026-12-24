/* BHF calendar precision; original software CC0-1.0. */
(function(root){
'use strict';
const B=typeof module!=='undefined'?require('./bhf.js'):root.BHF;
function calculate(rows,H,betaText){
 const beta=B.dec(betaText);if(beta.cmp(0)<=0||beta.cmp(2)>0)throw Error('Budget must be in (0,2] record-years per record.');
 if(!Number.isSafeInteger(H)||H<1||H>9999)throw Error('Invalid horizon');
 const ids=new Set();
 for(const r of rows){if(!r.record_id||ids.has(r.record_id))throw Error('Record IDs must be unique and nonempty');ids.add(r.record_id);if(!/^\d+$/.test(r.planned_year)||Number(r.planned_year)<1||Number(r.planned_year)>9999)throw Error('Invalid planned year');if(B.dec(r.capacity).cmp(0)<=0)throw Error('Positive capacity required');if(r.planned_month&&!/^(?:[1-9]|1[012])$/.test(r.planned_month))throw Error('Month must be 1–12 or blank');}
 const inc=rows.filter(r=>Number(r.planned_year)<=H),n=inc.length;if(!n)throw Error('No incumbent records');
 const b=Number(beta.mul(12*n).floor());if(b>10000||n*(b+1)>3000000)throw Error('Exact computation exceeds browser resource guard; use the Python toolkit.');
 const {w,scale}=B.scaled(inc.map(r=>r.capacity)),C=w.reduce((a,v)=>a+v,0n),jan=inc.map(r=>12*(H-Number(r.planned_year)+1)),dec=jan.map(c=>c-11);
 const hi=jan.map((c,i)=>inc[i].planned_month?c-Number(inc[i].planned_month)+1:c),lo=dec.map((c,i)=>inc[i].planned_month?hi[i]:c);
 const [annual,lower,upper,yearUpper]=[jan,hi,lo,dec].map(c=>B.curve(c,w,b));
 const f=a=>({worst:new B.Q(a[b],C).str(),ihfi:B.ihfi(a,C,n,beta.mul(12)).str(),critical10:a.findIndex(v=>v*10n>=C)});
 return {n,known:inc.filter(r=>r.planned_month).length,capacity:new B.Q(C,scale).str(),budget_months:b,annual:f(annual),conditional_lower:f(lower),conditional_upper:f(upper),year_only_upper:f(yearUpper)};
}
const api={calculate};if(typeof module!=='undefined'){module.exports=api;return}root.BHFCalendar=api;
const $=id=>document.getElementById(id),pct=x=>{let [a,b='1']=String(x).split('/');return (100*Number(a)/Number(b)).toFixed(2)+'%'},number=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:2});
let data;
function render(){
 const a=data.summary.find(x=>x.cohort===$('snapshot').value&&x.H===Number($('horizon').value));
 const p=data.profiles.filter(x=>x.cohort===a.cohort&&x.H===a.H);
 const rows=[['Incumbent generators',number(a.n)],['Capacity (MW)',number(a.capacity_MW)],['Exact monthly IHFI',a.monthly_IHFI_pct.toFixed(2)+'%'],['Year-only IHFI range',a.annual_IHFI_pct.toFixed(2)+'–'+a.year_only_upper_IHFI_pct.toFixed(2)+'%'],['Year + technology histogram',a.year_tech_hist_lower_IHFI_pct.toFixed(2)+'–'+a.year_tech_hist_upper_IHFI_pct.toFixed(2)+'%'],['Exact worst loss',a.monthly_worst_pct.toFixed(2)+'%']];
 $('metrics').replaceChildren(...rows.map(([k,v])=>{let e=document.createElement('div');e.className='metric';let l=document.createElement('small'),s=document.createElement('strong');l.textContent=k;s.textContent=v;e.append(l,s);return e}));
 const can=$('chart'),dpr=window.devicePixelRatio||1,W=can.clientWidth,h=300;can.width=W*dpr;can.height=h*dpr;let ctx=can.getContext('2d');ctx.scale(dpr,dpr);let L=48,R=W-12,T=18,D=h-35,ym=Math.max(10,Math.ceil(Math.max(...p.map(x=>x.upper))/10)*10);const X=b=>L+(R-L)*b/a.budget_months,Y=v=>D-(D-T)*v/ym;
 ctx.font='11px system-ui';ctx.fillStyle='#526a72';ctx.strokeStyle='#dbe5e6';for(let v=0;v<=ym;v+=ym/5){ctx.beginPath();ctx.moveTo(L,Y(v));ctx.lineTo(R,Y(v));ctx.stroke();ctx.fillText(v.toFixed(0)+'%',8,Y(v)+4)}
 for(let i=0;i<=5;i++){let b=a.budget_months*i/5;ctx.fillText((.1*i/5).toFixed(2),X(b)-12,D+19)}
 function band(l,u,color){ctx.beginPath();p.forEach((z,i)=>i?ctx.lineTo(X(z.budget_months),Y(z[l])):ctx.moveTo(X(z.budget_months),Y(z[l])));[...p].reverse().forEach(z=>ctx.lineTo(X(z.budget_months),Y(z[u])));ctx.closePath();ctx.fillStyle=color;ctx.fill()}
 band('annual','upper','#d5e7e6');band('hist_lower','hist_upper','#edc68b');ctx.lineWidth=2.5;ctx.strokeStyle='#007b80';ctx.beginPath();p.forEach((z,i)=>i?ctx.lineTo(X(z.budget_months),Y(z.monthly)):ctx.moveTo(X(z.budget_months),Y(z.monthly)));ctx.stroke();
 $('detail').textContent='At β = 0.10 record-years per incumbent ('+number(a.budget_months)+' record-months), the first 10% loss requires '+(a.monthly_critical10_months??'more than the search limit of 0.50 record-years per incumbent')+' '+(a.monthly_critical10_months==null?'':'record-months')+'. The bands are attained conditional bounds, not confidence intervals.';
}
$('run').addEventListener('click',()=>{try{const x=calculate(B.csv($('csv').value),Number($('customH').value),$('beta').value);$('err').textContent='';$('custom').textContent=x.n+' incumbents, '+x.known+' known months; '+x.budget_months+' record-months. Year-only IHFI '+pct(x.annual.ihfi)+'–'+pct(x.year_only_upper.ihfi)+'; supplied calendar IHFI '+pct(x.conditional_lower.ihfi)+'–'+pct(x.conditional_upper.ihfi)+'; supplied-calendar worst loss '+pct(x.conditional_lower.worst)+'–'+pct(x.conditional_upper.worst)+'.';}catch(e){$('err').textContent=e.message;$('custom').textContent=''}});
$('file').addEventListener('change',async e=>{if(e.target.files[0])$('csv').value=await e.target.files[0].text()});
$('snapshot').addEventListener('change',()=>data&&render());$('horizon').addEventListener('change',()=>data&&render());window.addEventListener('resize',()=>data&&render());
fetch('r07_eia_results.json').then(r=>{if(!r.ok)throw Error('Data unavailable');return r.json()}).then(x=>{data=x;render()}).catch(e=>$('detail').textContent=e.message);
})(globalThis);
