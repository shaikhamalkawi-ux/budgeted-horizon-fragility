/* BHF R08 common-shift calculator; original software CC0-1.0. */
(function(root){
'use strict';
const B=typeof module!=='undefined'?require('./bhf.js'):root.BHF;
function grouped(c,w,groups,K){
 const map=new Map();for(let i=0;i<c.length;i++){if(!map.has(groups[i]))map.set(groups[i],[]);map.get(groups[i]).push([c[i],w[i]])}
 let a=Array(K+1).fill(0n);
 for(const items of map.values()){
  const prev=a;a=prev.slice();const opts=new Map();
  for(const [c,w] of items)opts.set(c,(opts.get(c)||0n)+w);
  let gain=0n;
  for(const [d,v] of [...opts].sort((x,y)=>x[0]-y[0])){gain+=v;const k=d*items.length;if(k>K)break;for(let b=k;b<=K;b++){const z=prev[b-k]+gain;if(z>a[b])a[b]=z}}
 }
 return a;
}
function calculate(rows,H,betaText,g){
 if(![1,12].includes(g)||!Number.isSafeInteger(H)||H<1||H>9999)throw Error('Choose integer year horizon and annual or monthly resolution.');
 const beta=B.dec(betaText);if(beta.cmp(0)<=0||beta.cmp(2)>0)throw Error('Normalized budget must be in (0,2].');
 const ids=new Set();for(const r of rows){if(!r.record_id||ids.has(r.record_id)||!r.group)throw Error('Unique record_id and nonempty group are required.');ids.add(r.record_id);if(!/^\d+$/.test(r.planned_year)||Number(r.planned_year)<1||Number(r.planned_year)>9999||B.dec(r.capacity).cmp(0)<=0)throw Error('Use positive capacity and integer year.');if(g===12&&!/^(?:[1-9]|1[012])$/.test(r.planned_month))throw Error('Monthly mode requires every month (1–12).')}
 const inc=rows.filter(r=>Number(r.planned_year)<=H),n=inc.length;if(!n)throw Error('No incumbent records.');
 const K=Number(beta.mul(g*n).floor());if(K>10000||n*(K+1)>3000000)throw Error('Exact computation exceeds browser resource guard; use Python toolkit.');
 const c=inc.map(r=>g*(H-Number(r.planned_year)+1)-(g===12?Number(r.planned_month)-1:0)), {w,scale}=B.scaled(inc.map(r=>r.capacity)),C=w.reduce((a,v)=>a+v,0n),groups=inc.map(r=>r.group);
 const i=B.curve(c,w,K),s=grouped(c,w,groups,K);const counts=new Map();for(const z of groups)counts.set(z,(counts.get(z)||0)+1);let m=Math.max(...counts.values());
 for(let k=0;k<=K;k++)if(s[k]>i[k]||s[k]<i[Math.floor(k/m)])throw Error('Internal bound violation');
 const metrics=a=>({worst:new B.Q(a[K],C).str(),ihfi:B.ihfi(a,C,n,beta.mul(g)).str(),critical10:a.findIndex(x=>10n*x>=C)});
 return {n,group_count:counts.size,B:K,units:g===12?'record-months':'record-years',capacity:new B.Q(C,scale).str(),independent:metrics(i),shared:metrics(s)};
}
if(typeof module!=='undefined'){module.exports={grouped,calculate};return}
const $=id=>document.getElementById(id),fmt=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:2}),pct=x=>fmt(x)+'%',frac=x=>{const [a,b='1']=x.split('/');return pct(100*Number(a)/Number(b))};
let data;
function render(){
 const source=$('source').value,H=Number($('year').value),a=data.grouped.find(x=>x.source===source&&x.H===H);
 if(!a){$('summary').textContent='No eligible records at this horizon.';return}
 $('summary').textContent=fmt(a.n)+' incumbent records, '+fmt(a.groups)+' groups; '+fmt(a.capacity)+' '+(source.startsWith('EIA')?'MW nameplate':'MWac')+'; '+fmt(a.B)+' '+(a.slots_per_year===12?'record-months':'record-years')+'.';
 const rows=[['Independent IHFI',pct(a.independent_IHFI_pct)],['Shared-shift IHFI',pct(a.shared_IHFI_pct)],['Reduction',fmt(a.gap_pp)+' pp'],['Independent worst loss',pct(a.independent_worst_pct)],['Shared-shift worst loss',pct(a.shared_worst_pct)],['Records in multi-record groups',fmt(a.multi_group_records)]];
 $('metrics').replaceChildren(...rows.map(([k,v])=>{const e=document.createElement('div'),l=document.createElement('small'),s=document.createElement('strong');e.className='metric';l.textContent=k;s.textContent=v;e.append(l,s);return e}));
 $('bars').replaceChildren(...[['Independent',a.independent_IHFI_pct],['Shared shift',a.shared_IHFI_pct]].map(([k,v],i)=>{let box=document.createElement('div'),lab=document.createElement('p'),track=document.createElement('div'),bar=document.createElement('div');lab.textContent=k+' · '+pct(v);track.className='track';bar.className='bar '+(i?'shared':'');bar.style.width=v+'%';track.append(bar);box.append(lab,track);return box}));
 $('threshold').textContent='10% critical budget: independent '+(a.independent_critical10??'not reached by β=.50')+'; shared '+(a.shared_critical10??'not reached by β=.50')+'. Units as above; threshold search extends to β=.50.';
}
function horizons(){const vals=data.grouped.filter(x=>x.source===$('source').value).map(x=>x.H);$('year').replaceChildren(...vals.map(v=>new Option(v,v)));$('year').value=vals.includes(2027)&&$('source').value.startsWith('EIA')?2027:vals[vals.length-1];render()}
function ccus(){
 const H=Number($('ccus_year').value),view=$('view').value;
 const rows=data.ccus.filter(x=>x.H===H&&x.view===view);
 $('ccus_rows').replaceChildren(...rows.map(x=>{const t=document.createElement('tr');[x.release,x.cohort.replaceAll('_',' '),fmt(x.n),fmt(x.capacity_MtCO2yr),pct(x.IHFI_pct)].forEach(v=>{const d=document.createElement('td');d.textContent=v;t.append(d)});return t}));
}
$('run').addEventListener('click',()=>{try{const x=calculate(B.csv($('csv').value),Number($('customH').value),$('beta').value,Number($('resolution').value));$('error').textContent='';$('custom').textContent=x.n+' records / '+x.group_count+' groups, B='+x.B+' '+x.units+'. Independent IHFI '+frac(x.independent.ihfi)+', shared IHFI '+frac(x.shared.ihfi)+'. Worst losses '+frac(x.independent.worst)+' vs '+frac(x.shared.worst)+'.'}catch(e){$('error').textContent=e.message;$('custom').textContent=''}});
$('file').addEventListener('change',async e=>{if(e.target.files[0])$('csv').value=await e.target.files[0].text()});
$('source').addEventListener('change',horizons);$('year').addEventListener('change',render);
$('ccus_year').addEventListener('change',ccus);$('view').addEventListener('change',ccus);
fetch('r08_results.json').then(r=>{if(!r.ok)throw Error('Unable to load evidence');return r.json()}).then(x=>{data=x;let sources=[...new Set(x.grouped.map(z=>z.source))];$('source').replaceChildren(...sources.map(v=>new Option(v.replaceAll('_',' '),v)));$('source').value='EIA_dec24';horizons();ccus()}).catch(e=>$('summary').textContent=e.message);
})(globalThis);
