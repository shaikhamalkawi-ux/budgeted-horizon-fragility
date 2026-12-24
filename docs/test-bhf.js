'use strict';
const assert=require('node:assert/strict'), B=require('./bhf.js'),fs=require('fs');
const fixtures=JSON.parse(fs.readFileSync(0,'utf8'));
let checks=0;
for(let f of fixtures){
 const r=B.analyze(f.rows,2030,f.beta,'0.95',f.k,true);
 for(let [key,expected] of Object.entries(f.expected)){
  if(key==='records'){for(let j=0;j<expected.length;j++)for(let [field,v] of Object.entries(expected[j])){assert.deepEqual(r.records[j][field],v);checks++}}
  else {assert.deepEqual(r[key],expected);checks++}
 }
}
assert.throws(()=>B.analyze(B.csv('record_id,capacity,planned_year\nA,1,2031'),2030,'0.5','0.95',1,false),/No incumbent/);
assert.throws(()=>B.csv('record_id,capacity,planned_year\nA,1'),/width mismatch/);
assert.throws(()=>B.analyze(B.csv('record_id,capacity,planned_year\nA,1,2030\nA,2,2029'),2030,'0.5','0.95',1,false),/unique/);
console.log(fixtures.length+' Python/JS exact fixture cases, '+checks+' exact comparisons, 3 invalid-input checks: PASS');
