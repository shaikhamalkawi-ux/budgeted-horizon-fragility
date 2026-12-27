// R12 worked-example QA: source-ledger reconciliation + actual app handlers in a minimal DOM.
// Run from any directory: node docs/test-certification-walkthroughs.js
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=process.argv[2]||path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'docs/certification.html'),'utf8');
const get=id=>html.match(new RegExp('<script id="'+id+'" type="application/json">([\\s\\S]*?)</script>'))[1];
const records=JSON.parse(get('historical-cases'));
const csv=p=>{const lines=fs.readFileSync(path.join(root,p),'utf8').trim().split(/\r?\n/).map(l=>l.split(','));let h=lines.shift();return lines.map(l=>Object.fromEntries(h.map((k,i)=>[k,l[i]])))};
const cohort=csv('ctc-v0.13.0/data/eia_r12/cohort_2023_24.csv'),reference=csv('ctc-v0.13.0/data/eia_r12/reference_contrasts.csv'),ledger=csv('r11/release/results/R11_robust_audit_scenarios.csv');
const i10=x=>Math.round(Number(x)*10);let reconciled=0;
for(const c of records){
  let a=0,b=0,nA=0,nB=0,u=0,weights=[];
  for(const row of cohort){const m=Number(row.capacity_tenth),x=Number(row['sel_'+c.a]),y=Number(row['sel_'+c.b]);nA+=x;nB+=y;if(row.label==='D'){a+=m*x;b+=m*y}if(row.label==='?'){u++;if(x!==y)weights.push(m*(x-y))}}
  const d=a-b,lo=d+weights.reduce((s,w)=>s+Math.min(w,0),0),hi=d+weights.reduce((s,w)=>s+Math.max(w,0),0);
  const ref=reference.find(r=>r.baseline==='2023'&&r.horizon==='24'&&r.policy===c.a&&r.ref===c.b);
  assert.deepEqual([c.knownA,c.knownB,c.offset,c.lo,c.hi,c.numberReviewed,c.unknown],[a,b,d,lo,hi,nA,u]);assert.equal(nA,nB);assert.deepEqual(c.coefficients,weights);assert.equal(lo,i10(ref.lo_MW));assert.equal(hi,i10(ref.hi_MW));
  for(const s of c.scenarios){const r=ledger.find(r=>r.baseline==='2023'&&r.horizon==='24'&&r.policy===c.a&&r.ref===c.b&&Number(r.budget_units)===s.budget&&Number(r.failures)===s.f);assert.ok(r);assert.deepEqual([s.optimal,s.coefficient,s.capacity,s.perfect,s.attempts,s.cost],[i10(r.opt_MW),i10(r.coefficient_per_cost_MW),i10(r.size_per_cost_MW),i10(r.perfect_success_plan_MW),Number(r.selected_n),Number(r.selected_cost)]);reconciled++}
}
class El{constructor(){this.textContent='';this.value='';this.children=[];this.disabled=false}append(...x){this.children.push(...x)}replaceChildren(...x){this.children=x}setAttribute(){}click(){if(this.onclick)this.onclick()}scrollIntoView(){}}
const els={};for(const id of [...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]))els[id]=new El();for(const k of ['examples','data','historical-cases','certification-example-data'])els[k].textContent=get(k);
for(const [k,v] of Object.entries({preset:'energy',priority:'coefficient',maskmode:'uniform',maskfrac:'0.1',failure:'1',budget:'25',planbudget:'8',planfail:'1',realcase:'width',realbudget:'15',realfail:'1'}))els[k].value=v;
let blob=null;const ctx={document:{getElementById:id=>els[id],createElement:()=>new El()},console,Blob:class{constructor(x){blob=x.join('')}},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},setTimeout:fn=>fn()};vm.createContext(ctx);for(const m of html.matchAll(/<script>\s*([\s\S]*?)<\/script>/g))vm.runInContext(m[1],ctx);
const val=id=>els[id].textContent,mw=n=>(n/10).toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1});
assert.equal(val('realgain'),'812.9 MW');assert.equal(val('realremaining'),'913.9');assert.equal(val('realpercent'),'47.1% of initial width');
let filters=0;for(const c of records){els.realcase.value=c.key;els.realcase.onchange();for(const s of c.scenarios){els.realbudget.value=String(s.budget);els.realfail.value=String(s.f);els.realbudget.onchange();assert.equal(val('realgain'),mw(s.optimal)+' MW');assert.equal(val('realremaining'),mw(c.hi-c.lo-s.optimal));assert.equal(val('realattempts'),String(s.attempts));assert.equal(els.realrules.children.length,4);assert.equal(els.realrules.children[2].children[1].textContent,mw(s.capacity));filters++}
  els.realinspect.click();assert.equal(val('ctc'),'0');assert.equal(val('status'),'Alternative A certified superior');assert.equal(els.rows.children.length,c.coefficients.length);assert.ok(els.rows.children.every(r=>r.children[5].children.every(b=>b.disabled)));els.export.click();
  let cert=JSON.parse(blob);assert.deepEqual(cert.interval,[c.lo/10,c.hi/10]);assert.equal(cert.walkthrough_context.mode,'recorded_bounds');assert.ok(cert.records.every(x=>x.label==='U'));
  els.realpractice.click();assert.equal(val('paid'),0);assert.ok(els.rows.children.every(r=>r.children[5].children.every(b=>!b.disabled)));assert.ok(val('planout').includes('Guaranteed width reduction'));
  els.rows.children[0].children[5].children[2].click();assert.equal(val('fails'),1);assert.equal(val('paid'),1);els.export.click();cert=JSON.parse(blob);assert.deepEqual(cert.interval,[c.lo/10,c.hi/10]);assert.equal(cert.walkthrough_context.mode,'hypothetical_practice');
  els.rows.children[1].children[5].children[0].click();els.export.click();cert=JSON.parse(blob);assert.equal(cert.interval[0],(c.lo-Math.min(c.coefficients[1],0))/10);assert.equal(cert.interval[1],(c.hi-Math.max(c.coefficients[1],0))/10);assert.equal(cert.walkthrough_context.mode,'hypothetical_practice');
  els.preset.value='energy';els.demo.click();els.export.click();assert.equal(JSON.parse(blob).walkthrough_context,null);
}
console.log(JSON.stringify({status:'PASS',historical_cases:records.length,source_scenario_rows_reconciled:reconciled,interactive_filter_checks:filters,observed_bounds_unavailable:true,training_and_export_provenance:true,synthetic_resets_context:true},null,2));

