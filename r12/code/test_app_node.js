// Exercise the real browser script with a minimal DOM, no network or private inputs.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(process.argv[2] || require('path').join(__dirname,'../app/certification.html'),'utf8');
let data=html.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1], js=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
class El{constructor(){this.textContent='';this.value='';this.children=[];this.disabled=false}append(...x){this.children.push(...x)}replaceChildren(...x){this.children=x}setAttribute(){}}
const els={};for(const id of [...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]))els[id]=new El();
Object.assign(els.offset,{value:'-10'});els.records.value='50,3,0.8,?\n-30,2,0.3,?\n20,4,0.6,?\n-10,2,0.5,U\n8,2,0.5,0';els.priority.value='directional';els.maskmode.value='uniform';els.maskfrac.value='0.1';els.failure.value='1';els.budget.value='25';els.data.textContent=data;
let ctx={document:{getElementById:id=>els[id],createElement:()=>new El()},console};vm.createContext(ctx);vm.runInContext(js,ctx);
const val=id=>els[id].textContent;
assert.equal(val('bounds'),'[-50.0, 60.0]');assert.equal(val('ctc'),'Not yet');assert.equal(els.benchmark.children.length,7);
const click=(i,j)=>els.rows.children[i].children[5].children[j].onclick();
click(0,1);assert.equal(val('bounds'),'[0.0, 60.0]');assert.equal(val('ctc'),'Not yet');
click(1,0);assert.equal(val('bounds'),'[30.0, 60.0]');assert.equal(val('ctc'),'5');assert.equal(val('status'),'First policy certified superior');
click(2,2);assert.equal(val('paid'),9);assert.equal(val('fails'),1);assert.equal(val('ctc'),'5');assert.equal(val('bounds'),'[30.0, 60.0]');
els.maskmode.value='MW_weighted';els.maskfrac.value='0.25';els.failure.value='2';els.budget.value='10';els.budget.onchange();assert.equal(els.benchmark.children.length,7);
els.offset.value='0';els.records.value='10,2,0.5,?\n-10,2,0.5,?';els.load.onclick();click(0,0);click(1,0);assert.equal(val('status'),'Exact tie (no strict winner)');assert.equal(val('ctc'),'Not yet');
els.records.value='10,0,0.5,?';els.load.onclick();assert.ok(val('error'));
console.log(JSON.stringify({status:'PASS',test:'Node VM + minimal DOM; real browser script',checks:'signed bounds, strict zero boundary, positive certificate, first cost, failure cost and unchanged bounds, filter values, exact tie, invalid input',benchmarkRows:7},null,2));
