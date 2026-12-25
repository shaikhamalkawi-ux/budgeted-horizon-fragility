const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const context={window:{}};vm.runInNewContext(fs.readFileSync(path.join(__dirname,'r10_data.js'),'utf8'),context);
const d=context.window.R10_DATA,{compare}=require('./evidence.js');
let n=0;
for(const c of d.contrasts){
 const t=compare(d,c.baseline,c.horizon,c.policy,c.ref);
 assert.equal(t.c.delta_MW,c.delta_MW);assert.equal(t.c.lo_MW,c.lo_MW);assert.equal(t.c.hi_MW,c.hi_MW);
 assert.ok(Math.abs(t.m.capture_MW-t.b.capture_MW-c.delta_MW)<0.0001);
 assert.equal(t.m.K,t.b.K);assert.ok(c.lo_MW<=c.hi_MW);
 assert.equal(t.classification,c.lo_MW>1e-8?'Robustly better':c.hi_MW< -1e-8?'Robustly worse':Math.abs(c.lo_MW)+Math.abs(c.hi_MW)<1e-8?'Exact tie':'Not certified');n++;
}
for(const m of d.models){let r=compare(d,m.baseline,m.horizon,m.policy,m.policy);assert.equal(r.classification,'Exact tie');n++;}
assert.throws(()=>compare(d,1990,12,'RF','size'));assert.equal(d.audit.length,16);assert.equal(d.activity.length,39);assert.equal(d.external.length,21);assert.equal(d.old.length,6);
console.log(JSON.stringify({pair_and_diagonal_checks:n,invalid_request_rejected:true,aggregate_counts:{audit:d.audit.length,activity:d.activity.length,external:d.external.length,old:d.old.length}}));
