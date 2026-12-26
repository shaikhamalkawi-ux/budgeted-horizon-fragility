// Exercise the actual standalone browser script, using a minimal DOM.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const html=fs.readFileSync(process.argv[2]||path.join(__dirname,'../app/certification.html'),'utf8');
const get=id=>html.match(new RegExp('<script id="'+id+'" type="application/json">([\\s\\S]*?)</script>'))[1];
const js=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
class El{constructor(){this.textContent='';this.value='';this.children=[];this.disabled=false}append(...x){this.children.push(...x)}replaceChildren(...x){this.children=x}setAttribute(){}click(){if(this.onclick)this.onclick()}}
const els={};for(const id of [...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]))els[id]=new El();
els.examples.textContent=get('examples');els.data.textContent=get('data');Object.assign(els.preset,{value:'energy'});els.priority.value='coefficient';els.maskmode.value='uniform';els.maskfrac.value='0.1';els.failure.value='1';els.budget.value='25';els.planbudget.value='8';els.planfail.value='1';
let blob=null;const ctx={document:{getElementById:id=>els[id],createElement:()=>new El()},console,Blob:class{constructor(x){blob=x.join('')}},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},setTimeout:fn=>fn()};vm.createContext(ctx);vm.runInContext(js,ctx);
const val=id=>els[id].textContent;
assert.equal(val('bounds'),'[-50, 60]');assert.equal(val('boundunit'),'MW');assert.equal(val('ctc'),'Not yet');assert.equal(els.benchmark.children.length,7);
const click=(i,j)=>els.rows.children[i].children[5].children[j].onclick();
click(0,1);assert.equal(val('bounds'),'[0, 60]');assert.equal(val('ctc'),'Not yet');
click(1,0);assert.equal(val('bounds'),'[30, 60]');assert.equal(val('ctc'),'5');assert.equal(val('status'),'Alternative A certified superior');
click(2,2);assert.equal(val('paid'),9);assert.equal(val('fails'),1);assert.equal(val('ctc'),'5');assert.equal(val('bounds'),'[30, 60]');
els.export.onclick();let cert=JSON.parse(blob);assert.equal(cert.cost_paid,9);assert.equal(cert.audit_history.length,3);assert.equal(cert.first_certificate_cost,5);assert.deepEqual(cert.interval,[30,60]);
for(let k of Object.keys(JSON.parse(els.examples.textContent))){els.preset.value=k;els.demo.onclick();assert.ok(els.rows.children.length>=5);assert.equal(val('paid'),0);els.plan.onclick();assert.ok(val('planout').includes('Guaranteed width reduction'));assert.ok(!val('error'))}
els.maskmode.value='MW_weighted';els.maskfrac.value='0.25';els.failure.value='2';els.budget.value='10';els.budget.onchange();assert.equal(els.benchmark.children.length,7);
els.offset.value='0';els.unit.value='impact';els.records.value='coefficient,cost,probability,label\n1.005,2,0.5,?\n-1.005,2,0.5,?';els.load.onclick();assert.equal(val('bounds'),'[-1.005, 1.005]');click(0,0);click(1,0);assert.equal(val('status'),'Exact tie (no strict winner)');assert.equal(val('ctc'),'Not yet');
els.records.value='10,0,0.5,?';els.load.onclick();assert.ok(val('error'));
// Independent exhaustive subset verifier for the browser's exact robust-width planner.
let seed=91213,checks=0;function rnd(n){seed=(1664525*seed+1013904223)>>>0;return seed%n}
for(let it=0;it<100;it++){let n=1+rnd(8),v=Array.from({length:n},()=>rnd(30)),c=Array.from({length:n},()=>1+rnd(5));for(let f=0;f<3;f++)for(let B=0;B<=10;B++){let best=0;for(let mask=0;mask<(1<<n);mask++){let V=[],cost=0;for(let j=0;j<n;j++)if(mask>>j&1){V.push(v[j]);cost+=c[j]}if(cost<=B){V.sort((a,b)=>b-a);best=Math.max(best,V.slice(f).reduce((s,x)=>s+x,0))}}let plan=vm.runInContext('exactPlan('+JSON.stringify(v)+','+JSON.stringify(c)+','+B+','+f+')',ctx);assert.equal(plan.value,best);let cv=Array.from(plan.ids).map(i=>v[i]).sort((a,b)=>b-a);assert.equal(cv.slice(f).reduce((s,x)=>s+x,0),best);assert.ok(Array.from(plan.ids).reduce((s,i)=>s+c[i],0)<=B);checks++}}
console.log(JSON.stringify({status:'PASS',synthetic_presets:6,historical_filter_rows:7,exhaustive_browser_batch_cases:checks,interactive_checks:'zero boundary, exact tie, failure cost, current certificate, custom precision, six presets, export, invalid input'},null,2));
