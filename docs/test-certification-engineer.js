// Node QA for the actual inline app, including real ZIP-compressed OOXML test workbooks.
// Run: node docs/test-certification-engineer.js [path/to/certification.html]
// Optional: set CTC_XLSX_TEST to a value-only workbook and CTC_XLSX_FORMULA to a workbook with a formula.
// The dependency-free tests run without a browser. The optional XLSX parser checks use xml-js
// as a Node DOM adapter; production uses the browser's own DOMParser.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const html=fs.readFileSync(process.argv[2]||path.join(__dirname,'certification.html'),'utf8');
const get=id=>html.match(new RegExp('<script id="'+id+'" type="application/json">([\\s\\S]*?)</script>'))[1];
class El{constructor(){this.textContent='';this.value='';this.children=[];this.disabled=false;this.hidden=false}append(...x){this.children.push(...x)}replaceChildren(...x){this.children=x}setAttribute(){}click(){if(this.onclick)this.onclick()}scrollIntoView(){}}
const els={};for(const id of [...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]))els[id]=new El();
for(const k of ['examples','data','historical-cases','certification-example-data'])els[k].textContent=get(k);
for(const [k,v] of Object.entries({preset:'energy',priority:'coefficient',maskmode:'uniform',maskfrac:'0.1',failure:'1',budget:'25',planbudget:'8',planfail:'1',realcase:'width',realbudget:'15',realfail:'1',thirdfailure:'1'}))els[k].value=v;
const ctx={document:{getElementById:id=>els[id],createElement:()=>new El()},console,Blob,TextDecoder,DecompressionStream,URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},setTimeout:fn=>fn(),ctcTestHooks:{}};
vm.createContext(ctx);for(const m of html.matchAll(/<script>\s*([\s\S]*?)<\/script>/g))vm.runInContext(m[1],ctx);
const val=id=>els[id].textContent;
assert.equal(val('thirddecision'),'Undecided');assert.equal(val('thirdbounds'),'[-5,002.6, 15.6]');
let replayPatterns=0;
for(const f of [0,1,2]){els.thirdfailure.value=String(f);els.thirdfailure.onchange();assert.equal(val('thirddecision'),'Undecided');els.thirdnext.click();if(f===1){assert.equal(val('thirddecision'),'Undecided');assert.equal(val('thirdcost'),'3 / 275')}else assert.equal(val('thirddecision'),'Size certified');els.thirdnext.click();assert.equal(val('thirddecision'),'Size certified');assert.equal(val('thirdcost'),'5 / 275');assert.equal(els.thirdnext.disabled,true);replayPatterns++}
els.thirdfailure.value='1';els.thirdfailure.onchange();els.thirdnext.click();els.thirdnext.click();assert.equal(val('thirdbounds'),'[-5,002.6, -384.4]');
assert.ok(els['engineer-rows'].children.length===5);els['add-engineer'].click();assert.equal(els['engineer-rows'].children.length,6);
let edit=els['engineer-rows'].children[5].children;edit[0].children[0].value='7.125';edit[1].children[0].value='1';edit[2].children[0].value='';edit[3].children[0].value='?';els['apply-engineer'].click();
assert.equal(val('bounds'),'[-50, 67.125]');assert.ok(val('engineer-message').includes('Loaded 6'));
let r=els['engineer-rows'].children[0].children;r[1].children[0].value='0';els['apply-engineer'].click();assert.ok(val('engineer-message').includes('Previous loaded data unchanged'));assert.equal(val('bounds'),'[-50, 67.125]');
els['report-show'].click();assert.equal(els['decision-report'].hidden,false);assert.ok(val('report-body').includes('Remaining width: 117.125'));assert.ok(val('report-body').includes('Suggested first audit'));
els.plan.onclick();els['report-show'].click();assert.ok(val('report-body').includes('Exact width batch'));
els.rows.children[0].children[5].children[2].onclick();els['report-show'].click();assert.ok(val('report-body').includes('Inconclusive attempts: 1'));
const json=x=>JSON.stringify(x),hooks=ctx.ctcTestHooks;
assert.equal(json(hooks.tabularRecords(hooks.parseCSV('\uFEFFcoefficient,cost,probability,label\r\n"1.005",2,,?\r\n-9,3,0.2,1'))),json([['1.005','2','','?'],['-9','3','0.2','1']]));
assert.equal(json(hooks.tabularRecords(hooks.parseCSV('coefficient;cost;label\n5;1;U'))),json([['5','1','','U']]));
assert.throws(()=>hooks.tabularRecords(hooks.parseCSV('coefficient,cost,wrong\n5,2,0')));
assert.throws(()=>hooks.validRecord('2.1234',1,'','?'));assert.throws(()=>hooks.validRecord('3',0,'','?'));
async function testXLSX(){
 let workbookChecks=0;
 if(process.env.CTC_XLSX_TEST){
  // Minimal standards-compatible local XML DOM adapter using an installed parser; only QA uses this.
  const xml=require('xml-js');
  function element(n){return {getAttribute:k=>n.attributes?.[k]??null,getAttributeNS:(ns,k)=>n.attributes?.['r:'+k]??n.attributes?.[k]??null,get textContent(){return (n.elements||[]).map(x=>x.type==='text'||x.type==='cdata'?String(x.text??x.cdata??''):x.type==='element'?element(x).textContent:'').join('')},getElementsByTagNameNS:(ns,k)=>find(n,k),getElementsByTagName:k=>find(n,k)}}
  function find(n,k){let out=[];for(const child of (n.elements||[])){if(child.type==='element'){if(child.name.split(':').pop()===k)out.push(element(child));out.push(...find(child,k))}}return out}
  ctx.DOMParser=class{parseFromString(s){return element(xml.xml2js(s,{compact:false}))}};
  const ab=p=>{const b=fs.readFileSync(p);return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
  for(const p of process.env.CTC_XLSX_TEST.split(path.delimiter)){const m=await hooks.parseXLSX(ab(p));assert.equal(json(hooks.tabularRecords(m)),json([['1.005','2','','?'],['-9','3','0.2','1']]));workbookChecks++}
  if(process.env.CTC_XLSX_FORMULA){await assert.rejects(()=>hooks.parseXLSX(ab(process.env.CTC_XLSX_FORMULA)),/Formulas/);workbookChecks++}
  await assert.rejects(()=>hooks.parseXLSX(new Uint8Array([1,2,3]).buffer),/Invalid/);workbookChecks++;
 }
 console.log(JSON.stringify({status:'PASS',real_replay_failure_patterns:replayPatterns,table_edit_and_validation:true,csv_quoted_semicolon_and_optional_probability:true,report_snapshot_and_audit_history:true,actual_xlsx_workbook_checks:workbookChecks},null,2));
}
testXLSX().catch(e=>{console.error(e);process.exit(1)});
