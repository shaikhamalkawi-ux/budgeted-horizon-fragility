const assert=require('node:assert/strict'), C=require('./calendar.js'),B=require('./bhf.js');
const data=B.csv('record_id,capacity,planned_year,planned_month\nA,30,2030,12\nB,20,2030,\nC,50,2029,6');
const x=C.calculate(data,2030,'0.1');
assert.equal(x.annual.worst,'0');assert.equal(x.conditional_lower.worst,'3/10');assert.equal(x.conditional_upper.worst,'1/2');assert.equal(x.conditional_lower.ihfi,'13/60');assert.equal(x.conditional_upper.ihfi,'11/36');assert.equal(x.year_only_upper.worst,'1/2');
assert.throws(()=>C.calculate([{...data[0],planned_month:'13'}],2030,'0.1'));assert.throws(()=>C.calculate([data[0],data[0]],2030,'0.1'));assert.throws(()=>C.calculate(data,2020,'0.1'));
const y=C.calculate(data.map(r=>({...r,planned_month:r.planned_month||'12'})),2030,'0.1');assert.deepEqual(y.conditional_lower,y.conditional_upper);
console.log('10/10 calendar calculator assertions PASS');
