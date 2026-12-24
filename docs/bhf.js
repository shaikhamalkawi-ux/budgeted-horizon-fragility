/* Exact BHF single-view calculator; CC0-1.0. */
(function(root){
'use strict';
const abs=x=>x<0n?-x:x, gcd=(a,b)=>{a=abs(a);b=abs(b);while(b){[a,b]=[b,a%b]}return a||1n};
class Q{
 constructor(n,d=1n){n=BigInt(n);d=BigInt(d);if(!d)throw Error('Zero denominator');if(d<0n){n=-n;d=-d}let g=gcd(n,d);this.n=n/g;this.d=d/g}
 add(b){b=asQ(b);return new Q(this.n*b.d+b.n*this.d,this.d*b.d)}
 sub(b){b=asQ(b);return this.add(new Q(-b.n,b.d))}
 mul(b){b=asQ(b);return new Q(this.n*b.n,this.d*b.d)}
 div(b){b=asQ(b);return new Q(this.n*b.d,this.d*b.n)}
 cmp(b){b=asQ(b);const a=this.n*b.d-b.n*this.d;return a<0n?-1:a>0n?1:0}
 floor(){return this.n/this.d}
 str(){return this.d===1n?String(this.n):this.n+'/'+this.d}
 num(){return Number(this.n)/Number(this.d)}
}
const asQ=x=>x instanceof Q?x:new Q(x);
function dec(s){s=String(s).trim();if(!/^\+?(?:\d+(?:\.\d*)?|\.\d+)$/.test(s)||s.length>100)throw Error('Use finite nonnegative decimal numbers (max 100 characters).');s=s.replace(/^\+/,'');let [a,b='']=s.split('.');return new Q(BigInt((a||'0')+b),10n**BigInt(b.length))}
function csv(s){s=s.replace(/^\uFEFF/,'');let rows=[],row=[],x='',q=false;for(let i=0;i<s.length;i++){let ch=s[i];if(q){if(ch==='"'&&s[i+1]==='"'){x+='"';i++}else if(ch==='"')q=false;else x+=ch}else if(ch==='"'){if(x!=='')throw Error('Invalid CSV quote');q=true}else if(ch===','){row.push(x);x=''}else if(ch==='\n'||ch==='\r'){if(ch==='\r'&&s[i+1]==='\n')i++;row.push(x);if(row.some(z=>z.trim()))rows.push(row);row=[];x=''}else x+=ch}if(q)throw Error('Unclosed CSV quote');row.push(x);if(row.some(z=>z.trim()))rows.push(row);if(rows.length<2)throw Error('CSV must include header and records');let h=rows.shift().map(z=>z.trim());if(new Set(h).size!==h.length||!['record_id','capacity','planned_year'].every(z=>h.includes(z)))throw Error('Required unique columns: record_id, capacity, planned_year');return rows.map(r=>{if(r.length!==h.length)throw Error('CSV row width mismatch');return Object.fromEntries(h.map((v,i)=>[v,r[i].trim()]))})}
function scaled(vals){let v=vals.map(dec);if(v.some(q=>q.n<=0n))throw Error('All capacities must be positive');let scale=v.reduce((s,q)=>s*q.d/gcd(s,q.d),1n), w=v.map(q=>q.n*(scale/q.d));return {w,scale}}
function curve(c,w,B){let a=Array(B+1).fill(0n);for(let j=0;j<c.length;j++){let k=c[j];for(let b=B;b>=k;b--){let v=a[b-k]+w[j];if(v>a[b])a[b]=v}}return a}
function audit(c,w,B){let n=c.length,F=[Array(B+1).fill(0n)],G=Array(n+1);G[n]=F[0].slice();
 function extend(a,k,v){let z=a.slice();for(let b=k;b<=B;b++)if(a[b-k]+v>z[b])z[b]=a[b-k]+v;return z}
 for(let j=0;j<n;j++)F.push(extend(F[j],c[j],w[j]));for(let j=n-1;j>=0;j--)G[j]=extend(G[j+1],c[j],w[j]);
 let V=F[n][B],E=[],A=[];for(let j=0;j<n;j++){let e=0n,a=null;for(let b=0;b<=B;b++){let z=F[j][b]+G[j+1][B-b];if(z>e)e=z;if(b<=B-c[j]){z=F[j][b]+G[j+1][B-c[j]-b]+w[j];if(a===null||z>a)a=z}}if((a!==null&&a>e?a:e)!==V)throw Error('Certificate invariant failed');E.push(e);A.push(a)}return {V,E,A}}
function coupling(c,w,B,g){let groups=new Map();for(let i=0;i<c.length;i++){let key=g?g[i]:'all';if(!groups.has(key))groups.set(key,[]);groups.get(key).push(i)}let l=w.slice(),h=w.slice();for(let a of groups.values()){let ids=a.slice().sort((i,j)=>c[i]-c[j]),v=a.map(i=>w[i]).sort((i,j)=>i<j?-1:i>j?1:0);ids.forEach((i,j)=>{l[i]=v[j];h[i]=v[v.length-1-j]})}return [curve(c,l,B),curve(c,h,B)]}
function ihfi(a,C,n,beta){let T=asQ(beta).mul(n),K=Number(T.floor());return new Q(a.slice(0,K).reduce((s,v)=>s+v,0n)).add(T.sub(K).mul(a[K])).div(T.mul(C))}
function split(c,w,k,B){let cc=[],ww=[];for(let i=0;i<c.length;i++){let left=k,m=1;while(left){let x=Math.min(m,left);cc.push(c[i]*x);ww.push(w[i]*BigInt(x));left-=x;m*=2}}return curve(cc,ww,B)}
function fractional(c,w,beta){let T=beta.mul(c.length),C=w.reduce((a,b)=>a+b,0n),order=c.map((_,i)=>i).sort((i,j)=>{let a=w[i]*BigInt(c[j]),b=w[j]*BigInt(c[i]);return a>b?-1:a<b?1:0});let area=new Q(0n),b=0,v=0n;for(let i of order){if(T.cmp(b)<=0)break;let end=b+c[i],d=T.cmp(end)<0?T.sub(b):new Q(c[i]);area=area.add(d.mul(v)).add(d.mul(d).mul(w[i]).div(2*c[i]));b=end;v+=w[i]}if(T.cmp(b)>0)area=area.add(T.sub(b).mul(C));return area.div(T.mul(C))}
function analyze(rows,H,beta,eta,k,useGroups){
 if(!Number.isSafeInteger(H)||H<0||H>9999)throw Error('Horizon must be an integer from 0 to 9999');if(!Number.isSafeInteger(k)||k<1||k>20)throw Error('Split factor must be 1–20');
 beta=dec(beta);eta=dec(eta);if(beta.cmp(0)<=0||eta.cmp(0)<=0||eta.cmp(1)>0)throw Error('Require beta > 0 and 0 < severity ≤ 1');
 let ids=new Set();for(let r of rows){if(!r.record_id||ids.has(r.record_id))throw Error('Record IDs must be unique and nonempty');ids.add(r.record_id);if(!/^-?\d+$/.test(r.planned_year)||!Number.isSafeInteger(Number(r.planned_year))||Number(r.planned_year)<0||Number(r.planned_year)>9999)throw Error('Years must be integers 0–9999');if(dec(r.capacity).cmp(0)<=0)throw Error('Capacities must be positive')}
 let inc=rows.filter(r=>Number(r.planned_year)<=H),n=inc.length;if(!n)throw Error('No incumbent records at this horizon');let c=inc.map(r=>H-Number(r.planned_year)+1),{w,scale}=scaled(inc.map(r=>r.capacity)),C=w.reduce((a,b)=>a+b,0n), B=Number(beta.mul(n).floor()),sum=c.reduce((a,b)=>a+b,0),SB=Number(beta.mul(n*k).floor());
 if(!Number.isSafeInteger(B)||B>10000||sum>100000||n*Math.max(sum+1,B+1)>3000000||n*(B+1)>800000||n*Math.ceil(Math.log2(k+1))*(SB+1)>3000000)throw Error('Exact computation exceeds browser resource guard. Use a smaller cohort or budget, or the Python toolkit.');
 let a=curve(c,w,Math.max(sum,B)),{V,E,A}=audit(c,w,B),[l,u]=coupling(c,w,B),g=useGroups?inc.map(r=>r.group):null;if(g&&g.some(x=>!x))throw Error('Group labels required for all incumbent rows');
 let [gl,gu]=g?coupling(c,w,B,g):[l,u],score=ihfi(a,C,n,beta),ss=ihfi(split(c,w,k,SB),C*BigInt(k),n*k,beta),frac=fractional(c,w,beta),gap=new Q(w.reduce((a,b)=>a>b?a:b),C*BigInt(k));
 if(frac.sub(ss).cmp(0)<0||frac.sub(ss).cmp(gap)>0)throw Error('Split certificate invariant failed');
 const L=new Q(V).mul(eta), critical={};for(let q of ['0.1','0.2','0.5','1'])critical[q]=a.findIndex(v=>new Q(v,C).cmp(dec(q))>=0);
 return {horizon:H,beta:beta.str(),severity:eta.str(),n,excluded:rows.length-n,capacity:new Q(C,scale).str(),B,worst:new Q(V,C).str(),IHFI:score.str(),global:[ihfi(l,C,n,beta).str(),ihfi(u,C,n,beta).str()],stratified:g?[ihfi(gl,C,n,beta).str(),ihfi(gu,C,n,beta).str()]:null,critical,split:{factor:k,IHFI:ss.str(),fractional:frac.str(),gap_bound:gap.str()},profile:a.slice(0,B+1).map((v,b)=>({budget:b,actual:new Q(v,C).str(),lower:new Q(l[b],C).str(),upper:new Q(u[b],C).str(),group_lower:new Q(gl[b],C).str(),group_upper:new Q(gu[b],C).str()})),records:inc.map((r,j)=>({record_id:r.record_id,capacity:r.capacity,year:r.planned_year,cost:c[j],possible:V?A[j]!==null&&new Q(A[j]).cmp(L)>=0:null,necessary:V?new Q(E[j]).cmp(L)<0:null,exclusion:new Q(V-E[j],C).str(),best_excluding:new Q(E[j],scale).str(),best_including:A[j]===null?null:new Q(A[j],scale).str()}))};
}
const api={Q,dec,csv,scaled,curve,audit,coupling,ihfi,split,fractional,analyze};if(typeof module!=='undefined')module.exports=api;else root.BHF=api;
})(globalThis);
