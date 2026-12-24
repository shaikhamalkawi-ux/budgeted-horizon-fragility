const assert=require('node:assert/strict'),G=require('./grouped.js'),B=require('./bhf.js');
assert.deepEqual(G.grouped([1,2,1],[70n,20n,30n],['a','a','b'],4),[0n,30n,70n,100n,100n]);
const rows=B.csv('record_id,capacity,planned_year,planned_month,group\nA,70,2030,12,p\nB,20,2029,1,p\nC,30,2030,12,q');
const z=G.calculate(rows,2030,'0.5',1);assert.equal(z.B,1);assert.equal(z.independent.worst,'7/12');assert.equal(z.shared.worst,'1/4');
const y=G.calculate(rows.map(r=>({...r,group:r.record_id})),2030,'0.5',1);assert.deepEqual(y.shared,y.independent);
assert.throws(()=>G.calculate(rows,2020,'0.1',1));assert.throws(()=>G.calculate(rows.map(r=>({...r,group:''})),2030,'0.1',1));assert.throws(()=>G.calculate(rows.map(r=>({...r,planned_month:''})),2030,'0.1',12));
console.log('8/8 grouped calculator assertions PASS');
