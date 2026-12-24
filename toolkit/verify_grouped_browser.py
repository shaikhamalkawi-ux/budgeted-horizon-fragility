"""Cross-language exact group curve verification (100 seeded fixtures)."""
import json,random,subprocess
from pathlib import Path
from bhf_toolkit.grouped import grouped_curve
P=Path(__file__).resolve().parent
rng=random.Random(80808);cases=[]
for _ in range(100):
    n=rng.randint(1,10);c=[rng.randint(1,12) for i in range(n)];w=[rng.randint(1,10**5) for i in range(n)];g=[str(rng.randint(0,3)) for i in range(n)];B=rng.randint(0,70)
    expected=[str(x) for x in grouped_curve(c,w,g,B)]
    cases.append(dict(c=c,w=[str(x) for x in w],g=g,B=B,expected=expected))
script="""const assert=require('node:assert/strict'),G=require(process.argv[1]),fs=require('fs');const cases=JSON.parse(fs.readFileSync(0,'utf8'));let n=0;for(const x of cases){assert.deepEqual(G.grouped(x.c,x.w.map(BigInt),x.g,x.B).map(String),x.expected);n+=x.expected.length}console.log(cases.length+' grouped Python/JS fixtures, '+n+' budget values: PASS');"""
subprocess.run(['node','-e',script,str(P.parent/'docs/grouped.js')],input=json.dumps(cases),text=True,check=True)
