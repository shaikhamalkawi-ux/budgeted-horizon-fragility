const assert=require('node:assert/strict'),fs=require('node:fs'),{selectCase,shown,interval}=require('./followup.js');
const d=JSON.parse(fs.readFileSync(__dirname+'/r09_results.json','utf8'));
let n=0;
for(const c of d.cohorts)for(const b of ['learned','learned_upper','fixed05','fixed10','fixed20','fixed50'])for(const k of ['pct05','pct10','pct20','K10','K25','K50']){
 const x=selectCase(d,c.baseline,c.horizon,b,k);assert.equal(x.rows.length,7);assert(x.K>0&&x.K<=c.records);for(const r of x.rows){
 assert(r.captured_upper_MW>=r.captured_definite_MW);assert(r.captured_upper_MW<=c.definite_late_MW+c.unknown_MW+1e-6);
 assert.deepEqual(shown(r,'bounds'),[r.captured_definite_MW,r.captured_upper_MW]);
 assert.deepEqual(shown(r,'definite'),[r.captured_definite_MW,r.captured_definite_MW]);
 if(r.delta_best_MW!==null)assert(r.delta_best_lo_MW-1e-7<=r.delta_best_MW&&r.delta_best_MW<=r.delta_best_hi_MW+1e-7);
 }n++;
}
assert.throws(()=>selectCase(d,2024,24,'learned','pct10'));assert.throws(()=>selectCase(d,2023,12,'invalid','pct10'));assert.throws(()=>shown({},'bad'));assert.equal(interval(null,1),'—');assert.deepEqual(shown({captured_definite_MW:0,captured_upper_MW:0},'all-late'),[0,0]);console.log(n+' exact selector combinations; '+n*7+' aggregate policy rows, boundaries passed');
