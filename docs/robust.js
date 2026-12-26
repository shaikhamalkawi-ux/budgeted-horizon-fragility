(function(){
function find(rows,y,h,p,q,b,f){return rows.find(r=>r.baseline===y&&r.horizon===h&&((r.policy===p&&r.ref===q)||(r.policy===q&&r.ref===p))&&r.fraction===b&&r.failures===f)}
if(typeof module!=='undefined'){module.exports={find};return}
const rows=window.R11_DATA,$=x=>document.getElementById(x),fmt=x=>x.toLocaleString('en-US',{maximumFractionDigits:2});
const cases=[...new Set(rows.map(r=>r.baseline+'/'+r.horizon))],policy=[...new Set(rows.flatMap(r=>[r.policy,r.ref]))].sort();
for(const [id,values] of [['case',cases],['policy',policy],['ref',policy]]) for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=v;$(id).appendChild(o)}
$('case').value='2023/24';$('policy').value='BHF_ind';$('ref').value='ratio';$('f').value='1';
function render(){const [y,h]=$('case').value.split('/').map(Number);let r=find(rows,y,h,$('policy').value,$('ref').value,Number($('fraction').value),Number($('f').value));if(!r){$('out').textContent='Select two different policies.';return} const list=[['Exact failure-robust optimum',r.opt_MW],['Coefficient per cost',r.coefficient_per_cost_MW],['Capacity per cost',r.size_per_cost_MW],['Perfect-success plan',r.perfect_success_plan_MW]];$('out').innerHTML='<p><strong>Initial width:</strong> '+fmt(r.width_MW)+' MW · '+r.budget_units+' cost units · up to '+r.failures+' failures.</p><table><thead><tr><th>Method</th><th>Secured reduction</th><th>Remaining width</th></tr></thead><tbody>'+list.map(([n,v])=>'<tr><td>'+n+'<div class="bar"><span style="width:'+(r.width_MW?100*v/r.width_MW:0)+'%"></span></div></td><td>'+fmt(v)+' MW</td><td>'+fmt(r.width_MW-v)+' MW</td></tr>').join('')+'</tbody></table><p>Exact plan attempts '+r.selected_n+' records at '+r.selected_cost+' cost units. Results do not predict whether evidence will be obtained.</p>'}
for(const id of ['case','policy','ref','fraction','f'])$(id).addEventListener('change',render);render()
})();
