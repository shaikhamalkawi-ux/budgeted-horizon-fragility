(function (root) {
'use strict';
const names={BHF_ind:'BHF · independent',IHFI_ind:'IHFI · independent',BHF_group:'BHF · common plant shift',IHFI_group:'IHFI · common plant shift',size:'Capacity (MW)',proximity:'Crossing proximity',ratio:'Capacity / crossing cost'};
function selectCase(data,y,h,b,k){
 const c=data.cohorts.find(x=>x.baseline===Number(y)&&x.horizon===Number(h));
 if(!c)throw new RangeError('Unavailable vintage and horizon');
 const ix=Object.fromEntries(data.columns.map((x,i)=>[x,i]));
 const rows=data.policies.filter(v=>v[ix.baseline]===Number(y)&&v[ix.horizon]===Number(h)&&v[ix.budget_mode]===b&&v[ix.K_mode]===k).map(v=>Object.fromEntries(data.columns.map((x,i)=>[x,v[i]])));
 if(rows.length!==7||!rows.every(x=>x.K===rows[0].K&&x.B===rows[0].B))throw new RangeError('Unavailable or inconsistent policy comparison');
 return {c,rows,K:rows[0].K,B:rows[0].B};
}
function shown(row,missing){
 if(missing==='definite')return [row.captured_definite_MW,row.captured_definite_MW];
 if(missing==='all-late')return [row.captured_upper_MW,row.captured_upper_MW];
 if(missing==='bounds')return [row.captured_definite_MW,row.captured_upper_MW];
 throw new RangeError('Unknown missing-label mode');
}
const fmt=(x,d=1)=>x===null?'—':Number(x).toLocaleString('en-US',{maximumFractionDigits:d});
function interval(a,b,d=1){return a===null||b===null?'—':Math.abs(a-b)<1e-10?fmt(a,d):fmt(a,d)+' – '+fmt(b,d);}
function render(data){
 const $=s=>document.getElementById(s), y=$('year'),h=$('horizon'),b=$('budget'),k=$('reviews'),m=$('missing');
 for(const v of [...new Set(data.cohorts.map(x=>x.baseline))])y.add(new Option(v,v)); y.value='2023';
 function sync(){
   const hs=data.cohorts.filter(x=>x.baseline===Number(y.value)).map(x=>x.horizon);
   const prev=h.value;h.replaceChildren();for(const v of hs)h.add(new Option(v+' months',v));if(hs.includes(Number(prev)))h.value=prev;
 }
 function draw(){
  try{
   const {c,rows,K,B}=selectCase(data,y.value,h.value,b.value,k.value);
   $('metrics').replaceChildren();
   const totalUncertain=c.definite_late_MW+c.unknown_MW;
   for(const [label,val,sub] of [['Cohort capacity',fmt(c.capacity_MW)+' MW',fmt(c.records,0)+' generators · '+fmt(c.plants,0)+' plants'],['Late capacity',interval(c.definite_late_MW,totalUncertain)+' MW','sharp range given unresolved labels'],['Review budget',fmt(K,0)+' generators',fmt(B,0)+' record-months'],['Incompatible plants',fmt(c.group_conflict_plants,0),'common-shift model']]){
    const d=document.createElement('section');let a=document.createElement('span'),v=document.createElement('strong'),s=document.createElement('small');a.textContent=label;v.textContent=val;s.textContent=sub;d.append(a,v,s);$('metrics').append(d);
   }
   $('calibration').textContent=b.value.startsWith('learned')?(c.calibration_fallback?'No mature training cohort; fixed 1.2 record-months per record fallback.':'Same-horizon mature training vintages: '+String(c.train_years).replaceAll(';',', ')+'. Budget is a crossing-cost proxy, not physical delay.'):'Fixed normalized budget. All selectors compare the same number of generator reviews.';
   const best=rows[0].strongest_observed_baseline;$('baseline').textContent='Strongest observed reference: '+names[best]+'. Selected retrospectively for comparison only.';
   const body=$('rows');body.replaceChildren();
   for(const r of rows){
     const tr=document.createElement('tr');const [lo,hi]=shown(r,m.value);
     const vals=[names[r.policy],interval(lo,hi)+' MW',interval(r.capture_fraction_lower===null?null:r.capture_fraction_lower*100,r.capture_fraction_upper===null?null:r.capture_fraction_upper*100)+'%',r.delta_best_MW===null?'—':fmt(r.delta_best_MW)+' MW',r.delta_best_lo_MW===null?'—':interval(r.delta_best_lo_MW,r.delta_best_hi_MW)+' MW'];
     for(const v of vals){const td=document.createElement('td');td.textContent=v;tr.append(td);}body.append(tr);
   }
   $('status').textContent='Verified aggregate data · '+data.release;
  }catch(e){$('status').textContent='Cannot display comparison: '+e.message;}
 }
 y.addEventListener('change',()=>{sync();draw();});[h,b,k,m].forEach(x=>x.addEventListener('change',draw));sync();draw();
}
if(typeof module==='object')module.exports={selectCase,shown,interval};else fetch('r09_results.json').then(r=>{if(!r.ok)throw new Error('Data not available');return r.json();}).then(render).catch(e=>document.getElementById('status').textContent=e.message);
})(typeof globalThis!=='undefined'?globalThis:this);
